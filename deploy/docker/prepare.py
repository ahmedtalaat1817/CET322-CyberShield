"""Generate independent local secrets once; do not print values."""
from pathlib import Path
import os
import secrets

root = Path(__file__).resolve().parents[2]
directory = root / '.local/docker-secrets'
directory.mkdir(parents=True, exist_ok=True, mode=0o700)
os.chmod(root / '.local', 0o700)
os.chmod(directory, 0o700)
for name in ['admin_password', 'app_password']:
    path = directory / name
    if path.exists():
        print('Preserved existing secret:', name)
        continue
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o444)
    with os.fdopen(fd, 'w') as stream:
        stream.write(secrets.token_hex(32) + '\n')
    # Bind-mounted Compose secrets preserve host ownership/mode. The app runs
    # as UID 10001; read access is allowed inside its container, while host
    # directory mode 0700 prevents other ordinary host users traversing it.
    os.chmod(path, 0o444)
    print('Generated private local secret:', name)
