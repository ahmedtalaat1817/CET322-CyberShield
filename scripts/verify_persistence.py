"""Compare genuine PostgreSQL rows before and after safe process restarts."""
import json
from pathlib import Path
import sys
from urllib.request import urlopen

import psycopg
from psycopg.rows import dict_row

from local_postgres import LOCAL, connection_info


def snapshot():
    with psycopg.connect(connection_info(), row_factory=dict_row) as conn:
        records = conn.execute('SELECT id, score, total, created_at FROM quiz_results ORDER BY id').fetchall()
        actual = [{**row, 'id': str(row['id']), 'created_at': row['created_at'].isoformat()} for row in records]
        assert actual and len({row['id'] for row in actual}) == len(actual)
    return actual


def main():
    stage = sys.argv[1]
    actual = snapshot()
    browser = json.loads((LOCAL / 'browser-results.json').read_text(encoding='utf-8'))
    by_id = {row['id']: row for row in actual}
    for attempt in browser:
        row = by_id[attempt['id']]
        assert all(row[key] == attempt[key] for key in row)
        with urlopen('http://127.0.0.1:5000/api/results/' + row['id'], timeout=5) as response:
            recovered = json.load(response)
        assert all(recovered[key] == row[key] for key in row)
    if stage == 'baseline':
        (LOCAL / 'persistence-baseline.json').write_text(json.dumps(actual, indent=2), encoding='utf-8')
    elif stage in {'after-flask-restart', 'after-postgres-restart'}:
        expected = json.loads((LOCAL / 'persistence-baseline.json').read_text(encoding='utf-8'))
        assert actual == expected, 'Row content/count changed across restart'
    else:
        raise ValueError('Use baseline, after-flask-restart, or after-postgres-restart')
    report = {'stage': stage, 'stored_rows': len(actual), 'browser_attempts_verified': len(browser),
              'api_retrieval_verified': True, 'rows': actual}
    (LOCAL / f'{stage}.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(f'PASS {stage}: {len(actual)} genuine stored rows; {len(browser)} browser attempts match direct SELECT and API retrieval.')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'Persistence check failed ({type(exc).__name__}).', file=sys.stderr)
        sys.exit(1)
