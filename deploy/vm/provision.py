"""Run once as root on the approved Ubuntu VM; no application code changes."""
import grp
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
CONFIG = Path('/etc/cybershield')
ENV = CONFIG / 'app.env'

def run(args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)

def sql(statement, database='postgres'):
    result = subprocess.run(
        ['runuser', '-u', 'postgres', '--', 'psql', '-X', '-q', '-t', '-A',
         '-v', 'ON_ERROR_STOP=1', '-d', database],
        input=statement, text=True, capture_output=True, cwd='/tmp')
    if result.returncode:
        raise RuntimeError('PostgreSQL provisioning failed; inspect the local PostgreSQL log.')
    return result.stdout.strip()

def main():
    if os.geteuid() != 0:
        sys.exit('Run with sudo python3 deploy/vm/provision.py')
    if str(ROOT) != '/home/a14/CET322-CyberShield':
        sys.exit('Unexpected checkout location; review the service paths first.')
    if not (ROOT / '.venv/bin/python').exists():
        sys.exit('Create the Python environment first.')
    if ENV.exists() or Path('/etc/systemd/system/cybershield.service').exists():
        sys.exit('Existing CyberShield configuration found. Stopping without replacing it.')
    for path in ['/etc/nginx/sites-available/cybershield',
                 '/etc/nginx/sites-enabled/cybershield']:
        if os.path.lexists(path):
            sys.exit('Existing CyberShield Nginx configuration found; review it first.')

    # Refresh package metadata only; do not upgrade the OS or installed packages.
    run(['apt-get', 'update'])
    run(['apt-get', 'install', '-y', '--no-install-recommends',
         'postgresql', 'postgresql-client'])
    run(['systemctl', 'start', 'postgresql'])
    if sql("SELECT count(*) FROM pg_database WHERE datname='cybershield';") != '0':
        sys.exit('Database cybershield already exists. No database was replaced.')
    if sql("SELECT count(*) FROM pg_roles WHERE rolname IN ('cybershield_owner','cybershield_app');") != '0':
        sys.exit('CyberShield role names already exist. No role was replaced.')
    if sql('SHOW port;') != '5432':
        sys.exit('Unexpected PostgreSQL port. Review before provisioning.')

    backup = Path('/var/backups/cybershield') / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    backup.mkdir(parents=True, mode=0o700)
    os.chmod(backup.parent, 0o700)
    shutil.copytree('/etc/nginx', backup / 'nginx', symlinks=True)
    # Hex contains no SQL metacharacters. Secret is supplied through stdin, not argv.
    password = secrets.token_hex(32)
    sql("CREATE ROLE cybershield_owner NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;")
    sql("CREATE ROLE cybershield_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 10 PASSWORD '" + password + "';")
    sql("CREATE DATABASE cybershield OWNER cybershield_owner;")
    sql("REVOKE ALL ON DATABASE cybershield FROM PUBLIC; GRANT CONNECT ON DATABASE cybershield TO cybershield_app;")
    schema = (ROOT / 'schema.sql').read_text()
    sql("BEGIN; ALTER SCHEMA public OWNER TO cybershield_owner; "
        "REVOKE ALL ON SCHEMA public FROM PUBLIC; SET ROLE cybershield_owner;\n"
        + schema + "\nRESET ROLE; GRANT USAGE ON SCHEMA public TO cybershield_app; "
        "GRANT SELECT, INSERT ON TABLE public.quiz_results TO cybershield_app; COMMIT;",
        'cybershield')
    CONFIG.mkdir(mode=0o750)
    os.chown(CONFIG, 0, grp.getgrnam('a14').gr_gid)
    os.chmod(CONFIG, 0o750)
    content = ('DATABASE_URL=postgresql://cybershield_app:' + password +
               '@127.0.0.1:5432/cybershield\nRESULT_STORAGE=postgresql\n'
               'HOST=127.0.0.1\nPORT=5000\n')
    # Replace escaped newlines in this generated deployment template.
    content = content
    descriptor = os.open(ENV, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o640)
    with os.fdopen(descriptor, 'w') as stream:
        stream.write(content)
    os.chown(ENV, 0, grp.getgrnam('a14').gr_gid)
    shutil.copyfile(ROOT / 'deploy/vm/cybershield.service', '/etc/systemd/system/cybershield.service')
    shutil.copyfile(ROOT / 'deploy/vm/nginx.conf', '/etc/nginx/sites-available/cybershield')
    Path('/etc/nginx/sites-enabled/cybershield').symlink_to('/etc/nginx/sites-available/cybershield')
    run(['nginx', '-t'])
    run(['systemctl', 'daemon-reload'])
    run(['systemctl', 'enable', '--now', 'cybershield.service'])
    run(['systemctl', 'reload', 'nginx'])
    print('Provisioning finished. Secrets were written only to /etc/cybershield/app.env.')
    print('Existing default Nginx site retained; backup: ' + str(backup))
    print('Site: http://192.168.18.130/ -- functional checks are still required.')

if __name__ == '__main__':
    main()
