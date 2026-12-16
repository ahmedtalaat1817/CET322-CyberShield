"""Prepare local-only Kubernetes credentials and safety baselines without printing secrets."""
import json
import os
from pathlib import Path
import secrets
import subprocess

import psycopg

root=Path(__file__).resolve().parents[2]
local=root/'.local'
local.mkdir(exist_ok=True,mode=0o700)
os.chmod(local,0o700)
def run(args,data=None):
    return subprocess.check_output(args,input=data,text=True,cwd=root).strip()

if not (local/'previous-stages.json').exists():
    check=subprocess.run(['kubectl','--context=minikube','get','namespace','cybershield'],capture_output=True)
    if check.returncode==0:
        raise SystemExit('Namespace already exists; inspect before capturing a new baseline.')
    env=dict(line.split('=',1) for line in Path('/etc/cybershield/app.env').read_text().splitlines() if line and not line.startswith('#'))
    with psycopg.connect(env['DATABASE_URL']) as c:
        rows=c.execute('SELECT id,score,total,created_at FROM quiz_results ORDER BY id').fetchall()
    code="import json,os,psycopg\nwith psycopg.connect(os.environ['DATABASE_URL']) as c: r=c.execute('SELECT id,score,total,created_at FROM quiz_results ORDER BY id').fetchall()\nprint(json.dumps([[str(v) for v in row] for row in r]))"
    docker=json.loads(run(['docker','compose','-f','/home/a14/CET322-CyberShield-docker/compose.yaml','exec','-T','app','python','/app/container_entrypoint.py','python','-'],code))
    state={'vm_rows':[[str(v) for v in row] for row in rows],'docker_rows':docker,'vm_service':run(['systemctl','show','cybershield','-p','MainPID','-p','NRestarts','-p','ActiveState'])}
    (local/'previous-stages.json').write_text(json.dumps(state,indent=2)+'\n')
    (local/'cluster-baseline.json').write_text(run(['kubectl','--context=minikube','get','deployments,statefulsets,daemonsets,services,pvc','-A','-o','json'])+'\n')
else:
    print('Original baselines preserved.')
for name in ['admin_password','app_password']:
    path=local/name
    if path.exists():
        print('Existing private secret preserved:',name)
        continue
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as stream: stream.write(secrets.token_hex(32))
    print('Independent private secret generated:',name)
