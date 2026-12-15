"""Measure four temporary loopback copies without restarting the approved service."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import socket
import subprocess
import time
import urllib.request

import psycopg

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/vm-evidence/four-copies.json'
PORTS = [5101, 5102, 5103, 5104]

def get(url):
    with urllib.request.urlopen(url, timeout=3) as response:
        return json.loads(response.read())

def service():
    return dict(line.split('=', 1) for line in subprocess.check_output(
        ['systemctl', 'show', 'cybershield', '-p', 'MainPID', '-p', 'ActiveState', '-p', 'NRestarts'],
        text=True).splitlines())

def records(url):
    with psycopg.connect(url) as conn:
        return conn.execute('SELECT id, score, total, created_at FROM quiz_results ORDER BY id').fetchall()

def rss(pid):
    for line in Path('/proc/' + str(pid) + '/status').read_text().splitlines():
        if line.startswith('VmRSS:'):
            return int(line.split()[1])

def main():
    if OUT.exists():
        raise SystemExit('Existing measurement evidence preserved; review before repeating.')
    for port in PORTS:
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', port))
    env = os.environ.copy()
    for line in Path('/etc/cybershield/app.env').read_text().splitlines():
        if line and not line.startswith('#'):
            key, value = line.split('=', 1)
            env[key] = value
    env['HOST'] = '127.0.0.1'
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    before_service = service()
    assert before_service['ActiveState'] == 'active'
    before_rows = records(env['DATABASE_URL'])
    report = {'timestamp': subprocess.check_output(['date', '--iso-8601=seconds'], text=True).strip(),
              'method': 'Four additional temporary processes in one existing VM, same code/venv/database; not four VMs.',
              'ports': PORTS, 'approved_service_before': before_service,
              'row_count_before': len(before_rows), 'additional_instances': 4,
              'peak_total_app_instances': 5,
              'existing_service_http_checks': 0, 'existing_service_http_failures': 0}
    procs = []
    samples = []
    begin = time.monotonic()
    try:
        for port in PORTS:
            child_env = env.copy()
            child_env['PORT'] = str(port)
            started = time.monotonic()
            proc = subprocess.Popen([str(ROOT / '.venv/bin/python'), 'app.py'],
                                    cwd=ROOT, env=child_env,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            procs.append((port, proc, started))
        pending = {port: (proc, started) for port, proc, started in procs}
        deadline = begin + 30
        while pending and time.monotonic() < deadline:
            for port, (proc, started) in list(pending.items()):
                if proc.poll() is not None:
                    raise RuntimeError('Temporary instance exited: port ' + str(port))
                try:
                    if get('http://127.0.0.1:' + str(port) + '/health/ready')['status'] == 'ready':
                        samples.append({'port': port, 'pid': proc.pid,
                                        'start_to_ready_seconds': round(time.monotonic() - started, 3)})
                        del pending[port]
                except OSError:
                    pass
            try:
                report['existing_service_http_checks'] += 1
                assert get('http://192.168.18.130/health/ready')['status'] == 'ready'
            except Exception:
                report['existing_service_http_failures'] += 1
                raise
            time.sleep(0.05)
        assert not pending, 'Some temporary instances did not become ready'
        report['all_four_ready_seconds'] = round(time.monotonic() - begin, 3)
        for port, proc, started in procs:
            questions = get('http://127.0.0.1:' + str(port) + '/api/questions')['questions']
            assert len(questions) == 5 and all('answer' not in q for q in questions)
            if before_rows:
                result = get('http://127.0.0.1:' + str(port) + '/api/results/' + str(before_rows[0][0]))
                assert result['score'] == before_rows[0][1]
        idle_start = time.monotonic()
        while time.monotonic() - idle_start < 10:
            report['existing_service_http_checks'] += 1
            assert get('http://192.168.18.130/health/ready')['status'] == 'ready'
            time.sleep(0.5)
        for sample in samples:
            sample['rss_kib_after_10_seconds'] = rss(sample['pid'])
        report['instances'] = sorted(samples, key=lambda item: item['port'])
        report['total_temporary_process_rss_kib'] = sum(item['rss_kib_after_10_seconds'] for item in samples)
        report['rss_caveat'] = 'RSS per process includes shared pages; not equal to unique physical memory or systemd MemoryCurrent.'
        report['effort'] = {'manual_invocations_after_preparation': 1,
                            'temporary_process_launch_operations': 4,
                            'port_overrides': 4, 'extra_checkouts': 0,
                            'extra_virtualenvs': 0, 'extra_databases': 0,
                            'extra_nginx_or_systemd_configs': 0,
                            'persistent_services_created': 0}
    finally:
        cleanup_start = time.monotonic()
        for port, proc, started in procs:
            if proc.poll() is None:
                proc.terminate()
        for port, proc, started in procs:
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
        report['cleanup_seconds'] = round(time.monotonic() - cleanup_start, 3)
        report['temporary_processes_stopped'] = all(proc.poll() is not None for _, proc, _ in procs)
    report['approved_service_after'] = service()
    report['approved_service_pid_unchanged'] = before_service == report['approved_service_after']
    report['all_existing_rows_unchanged'] = records(env['DATABASE_URL']) == before_rows
    report['final_existing_service_ready'] = get('http://192.168.18.130/health/ready')['status'] == 'ready'
    assert report['approved_service_pid_unchanged'] and report['all_existing_rows_unchanged']
    assert report['existing_service_http_failures'] == 0
    for port in PORTS:
        with socket.socket() as probe:
            assert probe.connect_ex(('127.0.0.1', port)) != 0, 'Temporary port still listening'
    report['temporary_ports_closed'] = True
    report['total_measurement_seconds'] = round(time.monotonic() - begin, 3)
    OUT.write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    main()
