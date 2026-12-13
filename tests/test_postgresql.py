"""Real PostgreSQL checks: only enabled explicitly for the database stage."""
import os
from uuid import uuid4

import psycopg
import pytest

from app import create_app
from questions import QUESTIONS

pytestmark = pytest.mark.skipif(
    os.environ.get('RUN_POSTGRES_TESTS') != '1' or not os.environ.get('TEST_DATABASE_URL'),
    reason='Dedicated real PostgreSQL database not enabled',
)


def test_app_role_is_limited_and_schema_is_unchanged():
    with psycopg.connect(os.environ['TEST_DATABASE_URL']) as conn:
        flags = conn.execute('SELECT rolsuper, rolcreatedb, rolcreaterole, rolreplication, rolbypassrls FROM pg_roles WHERE rolname = current_user').fetchone()
        assert flags == (False, False, False, False, False)
        privileges = conn.execute("SELECT has_table_privilege(current_user, 'quiz_results', 'SELECT'), has_table_privilege(current_user, 'quiz_results', 'INSERT'), has_table_privilege(current_user, 'quiz_results', 'UPDATE'), has_table_privilege(current_user, 'quiz_results', 'DELETE'), has_table_privilege(current_user, 'quiz_results', 'TRUNCATE'), has_schema_privilege(current_user, 'public', 'CREATE'), has_database_privilege(current_user, current_database(), 'CREATE'), has_database_privilege(current_user, current_database(), 'TEMP')").fetchone()
        assert privileges == (True, True, False, False, False, False, False, False)
        columns = conn.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_schema = 'public' AND table_name = 'quiz_results' ORDER BY ordinal_position").fetchall()
        assert columns == [('id', 'uuid'), ('score', 'smallint'), ('total', 'smallint'), ('created_at', 'timestamp with time zone')]
        tables = conn.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE'").fetchall()
        assert tables == [('quiz_results',)]


def test_real_independent_attempts_and_invalid_requests():
    url = os.environ['TEST_DATABASE_URL']
    client = create_app({'TESTING': True, 'DATABASE_URL': url, 'RESULT_STORAGE': 'postgresql'}).test_client()
    all_correct = {q['id']: q['answer'] for q in QUESTIONS}
    attempts = []
    for selections, expected in [(all_correct, 5), ({q['id']: 3 for q in QUESTIONS}, 0), ({q['id']: q['answer'] for q in QUESTIONS[:3]}, 3), ({}, 0)]:
        response = client.post('/api/results', json={'answers': selections})
        assert response.status_code == 201
        record = response.json
        assert record['saved'] is True
        assert record['score'] == expected
        assert record['percentage'] == expected * 20
        attempts.append(record)
        with psycopg.connect(url) as conn:
            stored = conn.execute('SELECT score, total, created_at FROM quiz_results WHERE id = %s', (record['id'],)).fetchone()
        assert stored[:2] == (expected, 5)
        assert stored[2].isoformat() == record['created_at']
    assert len({record['id'] for record in attempts}) == 4
    with psycopg.connect(url) as conn:
        before = conn.execute('SELECT count(*) FROM quiz_results').fetchone()[0]
    assert client.post('/api/results', json={'answers': {"x'; DROP TABLE quiz_results; --": 0}}).status_code == 400
    assert client.get("/api/results/0%27%20OR%201=1--").status_code == 404
    with psycopg.connect(url) as conn:
        assert conn.execute('SELECT count(*) FROM quiz_results').fetchone()[0] == before


@pytest.mark.parametrize('score,total', [(-1, 5), (6, 5), (0, 0)])
def test_real_database_rejects_invalid_scores(score, total):
    with psycopg.connect(os.environ['TEST_DATABASE_URL']) as conn:
        with pytest.raises(psycopg.errors.CheckViolation):
            with conn.transaction():
                conn.execute('INSERT INTO quiz_results (id, score, total) VALUES (%s, %s, %s)', (uuid4(), score, total))


def test_primary_key_prevents_duplicate_references():
    result_id = uuid4()
    with psycopg.connect(os.environ['TEST_DATABASE_URL']) as conn:
        with pytest.raises(psycopg.errors.UniqueViolation):
            with conn.transaction():
                conn.execute('INSERT INTO quiz_results (id, score, total) VALUES (%s, %s, %s)', (result_id, 1, 5))
                conn.execute('INSERT INTO quiz_results (id, score, total) VALUES (%s, %s, %s)', (result_id, 2, 5))
        assert conn.execute('SELECT count(*) FROM quiz_results WHERE id = %s', (result_id,)).fetchone()[0] == 0
