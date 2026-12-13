"""Backend tests: real Flask/scoring; no real database accessed by default."""
from datetime import datetime, timezone
from uuid import uuid4
import os

import psycopg
import pytest

from app import create_app
from questions import QUESTIONS, grade


@pytest.fixture
def client(monkeypatch):
    def forbidden_connect(*args, **kwargs):
        raise AssertionError('Grading in the current phase must not access PostgreSQL')
    monkeypatch.setattr(psycopg, 'connect', forbidden_connect)
    return create_app({'TESTING': True, 'DATABASE_URL': None, 'RESULT_STORAGE': 'disabled'}).test_client()


def answers():
    return {q['id']: q['answer'] for q in QUESTIONS}


CASES = [
    (answers(), 5),
    ({q['id']: 3 for q in QUESTIONS}, 0),
    ({**answers(), 'updates': 3, 'data': 3}, 3),
    ({q['id']: q['answer'] for q in QUESTIONS[:4]}, 4),
    ({q['id']: q['answer'] for q in QUESTIONS[:2]}, 2),
    ({}, 0),
]


@pytest.mark.parametrize('selections, expected', CASES)
def test_scoring(selections, expected):
    assert grade(selections) == expected


@pytest.mark.parametrize('selections, expected', CASES)
def test_real_flask_submission_without_database(client, selections, expected):
    response = client.post('/api/results', json={'answers': selections})
    assert response.status_code == 200
    assert response.json == {'score': expected, 'total': 5, 'percentage': expected * 20,
                             'saved': False, 'storage': 'disabled'}
    assert 'id' not in response.json


@pytest.mark.parametrize('payload', [None, [], 'text', 3, True, {'unknown': 0},
    {**answers(), 'score': 5}, {**answers(), 'data': True}, {**answers(), 'data': False},
    {**answers(), 'data': -1}, {**answers(), 'data': 4}, {**answers(), 'data': '2'},
    {**answers(), 'data': None}, {**answers(), 'data': 2.0}, {**answers(), 'data': []},
    {**answers(), 'data': {}}])
def test_invalid_answers(client, payload):
    with pytest.raises(ValueError):
        grade(payload)
    response = client.post('/api/results', json={'answers': payload})
    assert response.status_code == 400
    assert isinstance(response.json['error'], str)


@pytest.mark.parametrize('payload', [[], None, 5, 'text', {}, {'name': 'Synthetic'},
    {'answers': answers(), 'score': 5}, {'answers': answers(), 'percentage': 100},
    {'answers': answers(), 'name': 'Synthetic'}])
def test_invalid_envelopes(client, payload):
    # Explicit serialization keeps None as JSON null, rather than an absent body.
    import json
    response = client.post('/api/results', data=json.dumps(payload), content_type='application/json')
    assert response.status_code == 400
    assert 'error' in response.json


def test_page_and_public_questions(client):
    response = client.get('/')
    assert response.status_code == 200
    assert b'CyberShield' in response.data
    assert "default-src 'self'" in response.headers['Content-Security-Policy']
    public = client.get('/api/questions').json['questions']
    assert len(public) == 5
    assert all(len(q['options']) == 4 for q in public)
    assert all(set(q) == {'id', 'topic', 'text', 'options'} for q in public)
    assert client.get('/static/app.js').status_code == 200
    assert client.get('/static/style.css').status_code == 200
    js = client.get('/static/app.js').get_data(as_text=True)
    assert 'showResult(3, 5' not in js
    assert 'DEMO RESULT' not in js


def test_health_and_disabled_retrieval(client):
    assert client.get('/health/live').status_code == 200
    assert client.get('/health/ready').json == {'status': 'ready', 'storage': 'disabled'}
    assert client.get('/api/results/not-a-uuid').status_code == 404
    assert client.get('/api/results/' + str(uuid4())).status_code == 503


def test_bad_json_and_size_limits(client):
    assert client.post('/api/results', data='hello').status_code == 415
    malformed = client.post('/api/results', data='{', content_type='application/json')
    assert malformed.status_code == 400
    assert 'error' in malformed.json
    oversized = client.post('/api/results', data='x' * 5000, content_type='application/json')
    assert oversized.status_code == 413
    assert 'error' in oversized.json
    # Invalid requests must not break subsequent valid submissions.
    assert client.post('/api/results', json={'answers': answers()}).json['score'] == 5


def test_future_storage_outage_does_not_discard_score(monkeypatch):
    def unavailable(*args, **kwargs):
        raise psycopg.OperationalError('private connection details must not be returned')
    monkeypatch.setattr(psycopg, 'connect', unavailable)
    client = create_app({'TESTING': True, 'RESULT_STORAGE': 'postgresql',
                         'DATABASE_URL': 'test-only-placeholder'}).test_client()
    response = client.post('/api/results', json={'answers': answers()})
    assert response.status_code == 200
    assert response.json == {'score': 5, 'total': 5, 'percentage': 100,
                             'saved': False, 'storage': 'unavailable'}
    assert 'private' not in response.get_data(as_text=True)
    assert client.get('/health/ready').status_code == 503


def test_future_storage_success_with_test_adapter(monkeypatch):
    """Tests response/commit handling with an adapter, not real PostgreSQL."""
    events = []

    class StorageStandIn:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            events.append('commit' if args[0] is None else 'rollback')
            return False

        def execute(self, sql, params):
            result_id, score, total = params
            self.row = {'id': result_id, 'score': score, 'total': total,
                        'created_at': datetime.now(timezone.utc)}
            return self

        def fetchone(self):
            return self.row

    monkeypatch.setattr(psycopg, 'connect', lambda *args, **kwargs: StorageStandIn())
    client = create_app({'TESTING': True, 'RESULT_STORAGE': 'postgresql',
                         'DATABASE_URL': 'test-adapter-only'}).test_client()
    response = client.post('/api/results', json={'answers': answers()})
    assert response.status_code == 201
    assert response.json['score'] == response.json['total'] == 5
    assert response.json['percentage'] == 100
    assert response.json['saved'] is True
    assert events == ['commit']


def test_rejects_invalid_storage_config():
    with pytest.raises(ValueError):
        create_app({'RESULT_STORAGE': 'unexpected'})


@pytest.mark.skipif(os.environ.get('RUN_POSTGRES_TESTS') != '1' or not os.environ.get('TEST_DATABASE_URL'),
                    reason='Real PostgreSQL access requires separate explicit opt-in and a dedicated test database')
def test_real_postgresql_persistence():
    url = os.environ['TEST_DATABASE_URL']
    app = create_app({'TESTING': True, 'DATABASE_URL': url, 'RESULT_STORAGE': 'postgresql'})
    # The app role must not own schema or run DDL. Provision before this test
    # through the separate setup role, then test real app INSERT/SELECT only.
    client = app.test_client()
    assert client.get('/health/ready').status_code == 200
    saved = client.post('/api/results', json={'answers': answers()})
    assert saved.status_code == 201
    result = saved.json
    assert result['score'] == result['total'] == 5
    assert result['percentage'] == 100
    assert datetime.fromisoformat(result['created_at']).tzinfo is not None
    fresh = create_app({'TESTING': True, 'DATABASE_URL': url, 'RESULT_STORAGE': 'postgresql'}).test_client()
    fetched = fresh.get('/api/results/' + result['id']).json
    assert all(fetched[key] == result[key] for key in fetched)
    assert fresh.get('/api/results/' + str(uuid4())).status_code == 404
    with psycopg.connect(url) as conn:
        stored = conn.execute('SELECT score, total FROM quiz_results WHERE id = %s', (result['id'],)).fetchone()
    assert stored == (5, 5)
