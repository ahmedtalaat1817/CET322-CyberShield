"""CyberShield: one Flask application and PostgreSQL schema for all deployments."""
import os
from pathlib import Path
from uuid import UUID, uuid4

import click
import psycopg
from psycopg.rows import dict_row
from flask import Flask, jsonify, render_template, request
from werkzeug.exceptions import BadRequest, RequestEntityTooLarge

from questions import QUESTIONS, grade


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE_URL=os.environ.get('DATABASE_URL'),
        RESULT_STORAGE=os.environ.get('RESULT_STORAGE', 'disabled'),
        MAX_CONTENT_LENGTH=4096,
    )
    if config:
        app.config.update(config)
    if app.config['RESULT_STORAGE'] not in {'disabled', 'postgresql'}:
        raise ValueError('RESULT_STORAGE must be disabled or postgresql.')

    def connect():
        if not app.config['DATABASE_URL']:
            raise psycopg.OperationalError('Database not configured')
        return psycopg.connect(app.config['DATABASE_URL'], connect_timeout=3, row_factory=dict_row)

    @app.cli.command('init-db')
    def init_db():
        with connect() as conn:
            conn.execute(Path(__file__).with_name('schema.sql').read_text(encoding='utf-8'))
        click.echo('Database schema ready.')

    @app.get('/')
    def index():
        return render_template('index.html')

    @app.get('/health/live')
    def live():
        return jsonify(status='ok')

    @app.get('/health/ready')
    def ready():
        if app.config['RESULT_STORAGE'] == 'disabled':
            return jsonify(status='ready', storage='disabled')
        with connect() as conn:
            conn.execute('SELECT id FROM quiz_results LIMIT 0')
        return jsonify(status='ready')

    @app.get('/api/questions')
    def questions():
        return jsonify(questions=[{k: v for k, v in q.items() if k != 'answer'} for q in QUESTIONS])

    @app.post('/api/results')
    def submit():
        if not request.is_json:
            return jsonify(error='Send a JSON request.'), 415
        payload = request.get_json()
        if not isinstance(payload, dict) or set(payload) != {'answers'}:
            return jsonify(error='Provide only an answers object.'), 400
        try:
            score = grade(payload['answers'])
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        # Scoring works independently of storage. No DB connection is attempted
        # in the current phase; PostgreSQL requires explicit future opt-in.
        computed = {'score': score, 'total': len(QUESTIONS),
                    'percentage': round(score / len(QUESTIONS) * 100), 'saved': False}
        if app.config['RESULT_STORAGE'] == 'disabled':
            return jsonify({**computed, 'storage': 'disabled'}), 200
        result_id = uuid4()
        try:
            with connect() as conn:
                result = conn.execute(
                    'INSERT INTO quiz_results (id, score, total) VALUES (%s, %s, %s) RETURNING *',
                    (result_id, score, len(QUESTIONS)),
                ).fetchone()
        except psycopg.Error as exc:
            app.logger.warning('Result storage failed (%s)', type(exc).__name__)
            return jsonify({**computed, 'storage': 'unavailable'}), 200
        return jsonify({**serialize(result), 'saved': True, 'storage': 'postgresql'}), 201

    @app.get('/api/results/<result_id>')
    def retrieve(result_id):
        try:
            result_id = UUID(result_id)
        except ValueError:
            return jsonify(error='Result not found.'), 404
        if app.config['RESULT_STORAGE'] == 'disabled':
            return jsonify(error='Result storage is disabled.'), 503
        with connect() as conn:
            result = conn.execute('SELECT * FROM quiz_results WHERE id = %s', (result_id,)).fetchone()
        if result is None:
            return jsonify(error='Result not found.'), 404
        return jsonify(serialize(result))

    @app.errorhandler(psycopg.Error)
    def database_error(error):
        # Do not expose database connection strings or server error details.
        app.logger.warning('Database operation failed (%s)', type(error).__name__)
        return jsonify(error='Results storage is unavailable. Please try again shortly.'), 503

    @app.errorhandler(BadRequest)
    def invalid_json(error):
        return jsonify(error='Send a valid JSON object.'), 400

    @app.errorhandler(RequestEntityTooLarge)
    def oversized_request(error):
        return jsonify(error='Request body exceeds the 4096-byte limit.'), 413

    @app.after_request
    def headers(response):
        response.headers['Content-Security-Policy'] = "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'self'"
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'no-referrer'
        response.headers['Cache-Control'] = 'no-store'
        return response

    return app


def serialize(result):
    return {'id': str(result['id']), 'score': result['score'], 'total': result['total'],
            'percentage': round(result['score'] / result['total'] * 100),
            'created_at': result['created_at'].isoformat()}


if __name__ == '__main__':
    from waitress import serve
    serve(create_app(), host=os.environ.get('HOST', '127.0.0.1'), port=int(os.environ.get('PORT', '5000')))
