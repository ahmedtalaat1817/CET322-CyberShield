"""Manage only this project's portable, loopback-only PostgreSQL cluster.

Secrets are generated locally under the Git-ignored .local directory and are
never printed or passed as process arguments. This is not a Windows service.
"""
import argparse
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys

import psycopg
from psycopg import sql
from psycopg.conninfo import make_conninfo

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / '.local' / 'postgresql'
BIN = LOCAL / 'runtime' / 'pgsql' / 'bin'
DATA = LOCAL / 'data'
CREDS = LOCAL / 'credentials.json'
PORT = 55432
DB = 'cybershield'
ADMIN = 'cybershield_admin'
OWNER = 'cybershield_owner'
APP = 'cybershield_app'


def settings():
    return json.loads(CREDS.read_text(encoding='utf-8'))


def connection_info(admin=False, database=DB):
    local = settings()
    return make_conninfo(host='127.0.0.1', port=PORT, dbname=database,
                         user=ADMIN if admin else APP,
                         password=local['admin_password' if admin else 'app_password'],
                         connect_timeout=5)


def app_environment():
    env = os.environ.copy()
    env.update(DATABASE_URL=connection_info(), RESULT_STORAGE='postgresql')
    return env


def pg_ctl(action):
    command = [str(BIN / 'pg_ctl.exe'), action, '-D', str(DATA), '-w', '-t', '30']
    if action in {'start', 'restart'}:
        command += ['-l', str(LOCAL / 'server.log')]
    if action in {'stop', 'restart'}:
        # Fast is a clean shutdown with rollback/checkpoint; never use immediate.
        command += ['-m', 'fast']
    subprocess.run(command, check=True, cwd=ROOT)


def cluster_is_running():
    result = subprocess.run([str(BIN / 'pg_ctl.exe'), 'status', '-D', str(DATA)],
                            capture_output=True, text=True)
    return result.returncode == 0


def ensure_local_cluster(conn):
    actual = Path(conn.execute('SHOW data_directory').fetchone()[0]).resolve()
    if actual != DATA.resolve():
        raise RuntimeError('Refusing to change a cluster outside this project.')


def setup():
    if not (BIN / 'initdb.exe').exists():
        raise RuntimeError('Verified PostgreSQL binaries are not extracted yet.')
    LOCAL.mkdir(parents=True, exist_ok=True)
    if os.name == 'nt':
        account = subprocess.check_output(['whoami'], text=True).strip()
        subprocess.run(['icacls', str(LOCAL), '/inheritance:r', '/grant:r',
                        f'{account}:(OI)(CI)F'], check=True, capture_output=True)
    if not CREDS.exists():
        CREDS.write_text(json.dumps({'admin_password': secrets.token_urlsafe(36),
                                     'app_password': secrets.token_urlsafe(36)}), encoding='utf-8')
    local = settings()
    if not (DATA / 'PG_VERSION').exists():
        with socket.socket() as probe:
            probe.bind(('127.0.0.1', PORT))
        password_file = LOCAL / 'bootstrap-password.tmp'
        password_file.write_text(local['admin_password'] + '\n', encoding='utf-8')
        try:
            subprocess.run([str(BIN / 'initdb.exe'), '-D', str(DATA), '-U', ADMIN,
                            '--encoding=UTF8', '--locale=C', '--auth=scram-sha-256',
                            '--pwfile=' + str(password_file), '--no-clean'], check=True)
        finally:
            password_file.unlink(missing_ok=True)
        with (DATA / 'postgresql.conf').open('a', encoding='utf-8') as config:
            config.write("\n# CyberShield portable local-only configuration\n"
                         "listen_addresses = '127.0.0.1'\n"
                         f"port = {PORT}\n"
                         "password_encryption = 'scram-sha-256'\n"
                         "log_statement = 'none'\nlog_min_error_statement = 'panic'\n"
                         "fsync = on\nsynchronous_commit = on\nfull_page_writes = on\n")
        (DATA / 'pg_hba.conf').write_text(
            f'host all {ADMIN} 127.0.0.1/32 scram-sha-256\n'
            f'host {DB} {APP} 127.0.0.1/32 scram-sha-256\n'
            'host all all 127.0.0.1/32 reject\n', encoding='utf-8')
    if not cluster_is_running():
        pg_ctl('start')
    if (LOCAL / 'setup-complete.json').exists():
        print('Existing project database preserved; setup already complete.')
        return
    with psycopg.connect(connection_info(admin=True, database='postgres'), autocommit=True) as conn:
        ensure_local_cluster(conn)
        if conn.execute('SELECT 1 FROM pg_roles WHERE rolname = %s', (OWNER,)).fetchone() is None:
            conn.execute(sql.SQL('CREATE ROLE {} NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS').format(sql.Identifier(OWNER)))
        if conn.execute('SELECT 1 FROM pg_roles WHERE rolname = %s', (APP,)).fetchone() is None:
            conn.execute(sql.SQL('CREATE ROLE {} LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 10 PASSWORD {}').format(sql.Identifier(APP), sql.Literal(local['app_password'])))
        if conn.execute('SELECT 1 FROM pg_database WHERE datname = %s', (DB,)).fetchone() is None:
            conn.execute(sql.SQL('CREATE DATABASE {} OWNER {}').format(sql.Identifier(DB), sql.Identifier(OWNER)))
        conn.execute(sql.SQL('REVOKE ALL ON DATABASE {} FROM PUBLIC').format(sql.Identifier(DB)))
        conn.execute(sql.SQL('GRANT CONNECT ON DATABASE {} TO {}').format(sql.Identifier(DB), sql.Identifier(APP)))
    with psycopg.connect(connection_info(admin=True)) as conn:
        ensure_local_cluster(conn)
        conn.execute(sql.SQL('ALTER SCHEMA public OWNER TO {}').format(sql.Identifier(OWNER)))
        conn.execute('REVOKE ALL ON SCHEMA public FROM PUBLIC')
        conn.execute(sql.SQL('SET ROLE {}').format(sql.Identifier(OWNER)))
        conn.execute((ROOT / 'schema.sql').read_text(encoding='utf-8-sig'))
        conn.execute('RESET ROLE')
        conn.execute(sql.SQL('GRANT USAGE ON SCHEMA public TO {}').format(sql.Identifier(APP)))
        conn.execute(sql.SQL('GRANT SELECT, INSERT ON TABLE public.quiz_results TO {}').format(sql.Identifier(APP)))
    (LOCAL / 'setup-complete.json').write_text(json.dumps({'database': DB, 'port': PORT,
        'app_role': APP, 'owner_role': OWNER, 'schema_unchanged': True}), encoding='utf-8')
    print('Database cybershield ready. App role: SELECT/INSERT only. Secrets not displayed.')


def inspect():
    # psql prints only the result set and the explicitly safe SQL below.
    env = os.environ.copy()
    env['PGPASSWORD'] = settings()['app_password']
    query_file = ROOT / 'scripts' / 'inspect_database.sql'
    subprocess.run([str(BIN / 'psql.exe'), '-X', '-w', '-h', '127.0.0.1', '-p', str(PORT),
                    '-U', APP, '-d', DB, '-P', 'pager=off', '-P', 'footer=on',
                    '-v', 'ON_ERROR_STOP=1', '-a', '-f', str(query_file)], env=env, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['setup', 'start', 'stop', 'restart', 'status', 'inspect'])
    action = parser.parse_args().action
    if action == 'setup':
        setup()
    elif action == 'inspect':
        inspect()
    elif action == 'status':
        print('Project PostgreSQL: ' + ('running' if cluster_is_running() else 'stopped'))
    else:
        pg_ctl(action)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        # Avoid accidental connection/password exposure in command output.
        print(f'Local database operation failed ({type(exc).__name__}).', file=sys.stderr)
        sys.exit(1)
