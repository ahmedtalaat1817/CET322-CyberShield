"""Deployment-only adapter: build DATABASE_URL from a mounted secret."""
import os
from pathlib import Path
import sys
from urllib.parse import quote

password = Path(os.environ.get('APP_PASSWORD_FILE', '/run/secrets/app_password')).read_text().strip()
if not password:
    raise SystemExit('Application database secret is empty.')
os.environ['DATABASE_URL'] = (
    'postgresql://' + quote(os.environ.get('DB_USER', 'cybershield_app'), safe='') +
    ':' + quote(password, safe='') + '@' + os.environ.get('DB_HOST', 'db') +
    ':' + os.environ.get('DB_PORT', '5432') + '/' + os.environ.get('DB_NAME', 'cybershield'))
if os.environ.get('RUN_POSTGRES_TESTS') == '1':
    os.environ['TEST_DATABASE_URL'] = os.environ['DATABASE_URL']
os.execvp(sys.argv[1], sys.argv[1:])
