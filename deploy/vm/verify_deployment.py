"""Verify real VM persistence and measure service operations. Run locally with sudo."""
import json
import os
import pwd
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.request

import psycopg

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/vm-evidence'
BASE = 'http://192.168.18.130'

def command(*args):
    return subprocess.check_output(args, text=True).strip()

def request(path):
    try:
        with urllib.request.urlopen(BASE + path, timeout=5) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode()

def rows(url):
    with psycopg.connect(url) as conn:
        return conn.execute('SELECT id, score, total, created_at FROM quiz_results ORDER BY created_at, id').fetchall()

def wait_ready():
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        try:
            if request('/health/ready')[0] == 200:
                return
        except (OSError, urllib.error.URLError):
            pass
        time.sleep(0.1)
    raise RuntimeError('Application did not become ready within 30 seconds.')

def snapshot(name, records):
    path = OUT / (name + '.json')
    path.write_text(json.dumps([
        dict(id=str(row[0]), score=row[1], total=row[2], created_at=row[3].isoformat())
        for row in records], indent=2) + '\n')
    return len(records)

def properties(unit):
    return dict(line.split('=', 1) for line in command(
        'systemctl', 'show', unit, '-p', 'MemoryCurrent', '-p', 'ActiveState',
        '-p', 'MainPID', '-p', 'NRestarts').splitlines())

def main():
    if os.geteuid() != 0:
        raise SystemExit('Run with sudo .venv/bin/python deploy/vm/verify_deployment.py')
    env = {}
    for line in Path('/etc/cybershield/app.env').read_text().splitlines():
        if line and not line.startswith('#'):
            key, value = line.split('=', 1)
            env[key] = value
    url = env['DATABASE_URL']
    clusters = [line.split() for line in command('pg_lsclusters', '--no-header').splitlines()]
    if len(clusters) != 1 or clusters[0][2] != '5432':
        raise SystemExit('Unexpected PostgreSQL clusters; review before restarting.')
    cluster_unit = 'postgresql@' + clusters[0][0] + '-' + clusters[0][1]
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT / 'verification.json').exists():
        raise SystemExit('Verification evidence already exists; preserve it and review before repeating.')
    before = rows(url)
    if not before:
        raise RuntimeError('No stored results exist to test persistence.')
    report = {'timestamp': command('date', '--iso-8601=seconds'),
              'cluster_unit': cluster_unit, 'before_count': snapshot('before-restarts', before)}
    start = time.monotonic()
    subprocess.run(['systemctl', 'restart', 'cybershield'], check=True)
    wait_ready()
    report['app_restart_to_http_ready_seconds'] = round(time.monotonic() - start, 3)
    after_app = rows(url)
    assert after_app == before, 'Rows changed across application restart'
    report['after_app_count'] = snapshot('after-app-restart', after_app)
    start = time.monotonic()
    subprocess.run(['systemctl', 'restart', cluster_unit], check=True)
    wait_ready()
    report['postgres_restart_to_http_ready_seconds'] = round(time.monotonic() - start, 3)
    after_db = rows(url)
    assert after_db == before, 'Rows changed across PostgreSQL restart'
    report['after_postgres_count'] = snapshot('after-postgres-restart', after_db)
    for row in after_db:
        status, body = request('/api/results/' + str(row[0]))
        assert status == 200 and json.loads(body)['score'] == row[1]
    report['retrieved_saved_references'] = len(after_db)
    try:
        subprocess.run(['systemctl', 'stop', 'cybershield'], check=True)
        report['nginx_status_while_app_stopped'] = request('/')[0]
        assert report['nginx_status_while_app_stopped'] == 502
    finally:
        start = time.monotonic()
        subprocess.run(['systemctl', 'start', 'cybershield'], check=True)
        wait_ready()
        report['app_start_to_http_ready_seconds'] = round(time.monotonic() - start, 3)
    # One quiet 10-second observation, not an average or a stress benchmark.
    time.sleep(10)
    report['idle_sample_delay_seconds'] = 10
    report['units'] = {unit: properties(unit) for unit in ['cybershield', 'nginx', cluster_unit]}
    report['vm_memory_mib'] = command('free', '-m')
    report['root_disk'] = command('df', '-h', '/')
    report['checkout_disk'] = command('du', '-sh', str(ROOT))
    report['postgres_data_disk'] = command('du', '-sh', '/var/lib/postgresql/' + clusters[0][0] + '/' + clusters[0][1])
    report['all_prior_rows_unchanged'] = rows(url) == before
    assert report['all_prior_rows_unchanged']
    (OUT / 'verification.json').write_text(json.dumps(report, indent=2) + '\n')
    lines = ['Actual PostgreSQL query:',
             'SELECT id, score, total, created_at FROM quiz_results ORDER BY created_at, id;',
             '', 'id | score | total | created_at']
    lines += [' | '.join(map(str, row)) for row in after_db]
    (OUT / 'results-select.txt').write_text('\n'.join(lines) + '\n')
    for path in OUT.iterdir():
        if path.is_file():
            owner = pwd.getpwnam('a14')
            os.chown(path, owner.pw_uid, owner.pw_gid)
    print(json.dumps(report, indent=2))
    print('Persistence and restart checks passed; no passwords were included.')

if __name__ == '__main__':
    main()
