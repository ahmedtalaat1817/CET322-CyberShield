"""Run the existing test suite with real VM PostgreSQL; do not print credentials."""
import os
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
env = os.environ.copy()
for line in Path('/etc/cybershield/app.env').read_text().splitlines():
    if line and not line.startswith('#'):
        key, value = line.split('=', 1)
        env[key] = value
env['RUN_POSTGRES_TESTS'] = '1'
env['TEST_DATABASE_URL'] = env['DATABASE_URL']
raise SystemExit(subprocess.call([str(root / '.venv/bin/python'), '-m', 'pytest', '-q'],
                                cwd=root, env=env))
