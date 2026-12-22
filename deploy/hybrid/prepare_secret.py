"""Create the Hybrid Secret from the original VM app credential; never print it."""
import base64
import json
from pathlib import Path
import subprocess
from urllib.parse import urlparse, unquote
env = dict(line.split('=', 1) for line in Path('/etc/cybershield/app.env').read_text().splitlines() if line and not line.startswith('#'))
url = urlparse(env['DATABASE_URL'])
assert url.hostname == '127.0.0.1' and url.username == 'cybershield_app'
secret = {'apiVersion': 'v1', 'kind': 'Secret', 'metadata': {'namespace': 'cybershield-hybrid', 'name': 'hybrid-secret'}, 'type': 'Opaque', 'data': {'app_password': base64.b64encode(unquote(url.password).encode()).decode()}}
subprocess.run(['kubectl','--context=minikube','create','-f','-'], input=json.dumps(secret), text=True, check=True)
