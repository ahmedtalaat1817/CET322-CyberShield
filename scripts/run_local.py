"""Supply local secrets through the environment, never through command arguments."""
import os
import subprocess
import sys

from local_postgres import ROOT, app_environment, connection_info


def main():
    action = sys.argv[1] if len(sys.argv) > 1 else 'app'
    env = app_environment()
    if action == 'app':
        command = [sys.executable, 'app.py']
    elif action == 'tests':
        env.update(RUN_POSTGRES_TESTS='1', TEST_DATABASE_URL=connection_info())
        command = [sys.executable, '-m', 'pytest', '-q', '--tb=short', '-p', 'no:cacheprovider']
    elif action == 'browser':
        # Browser tests use HTTP only; do not propagate DB secrets to Chromium.
        env.pop('DATABASE_URL', None)
        env.pop('TEST_DATABASE_URL', None)
        env['EXPECTED_STORAGE'] = 'postgresql'
        command = ['node', 'tests/backend-browser.cjs']
    else:
        raise ValueError('Use app, tests, or browser.')
    return subprocess.call(command, cwd=ROOT, env=env)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as exc:
        print(f'Local launch failed ({type(exc).__name__}).', file=sys.stderr)
        sys.exit(1)
