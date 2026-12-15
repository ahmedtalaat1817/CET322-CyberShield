"""Capture a read-only baseline before starting this Docker project."""
import json
from pathlib import Path
import subprocess

import psycopg

root = Path(__file__).resolve().parents[2]
out = root / '.local/original-resources.json'

def run(*args):
    return subprocess.check_output(args, text=True).strip()

if out.exists():
    raise SystemExit('Existing baseline preserved; do not replace it.')
if run('docker','ps','-aq','--filter','label=com.docker.compose.project=cybershield-docker'):
    raise SystemExit('Stage containers already exist. Capture the baseline before deployment.')
config = dict(line.split('=', 1) for line in Path('/etc/cybershield/app.env').read_text().splitlines()
              if line and not line.startswith('#'))
with psycopg.connect(config['DATABASE_URL']) as conn:
    rows = conn.execute('SELECT id, score, total, created_at FROM quiz_results ORDER BY id').fetchall()
containers = []
for cid in run('docker','ps','-aq').splitlines():
    obj = json.loads(run('docker','inspect',cid))[0]
    containers.append(dict(id=obj['Id'], name=obj['Name'], image=obj['Image'],
                           status=obj['State']['Status'], started=obj['State']['StartedAt'],
                           finished=obj['State']['FinishedAt']))
data = dict(hostname=run('hostname'), os_release=Path('/etc/os-release').read_text(),
            vm_service=run('systemctl','show','cybershield','-p','MainPID','-p','NRestarts','-p','ActiveState'),
            vm_rows=[[str(v) for v in row] for row in rows], containers=containers,
            image_ids=run('docker','image','ls','-q','--no-trunc').splitlines(),
            networks=run('docker','network','ls','--format','{{.ID}} {{.Name}}').splitlines(),
            volumes=run('docker','volume','ls','--format','{{.Name}}').splitlines())
out.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
out.write_text(json.dumps(data,indent=2)+'\n')
print('Read-only baseline captured. No VM rows or existing Docker resources were modified.')
