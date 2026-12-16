"""Run the unchanged existing tests as an isolated Kubernetes Job."""
import argparse
import json
from pathlib import Path
import subprocess

root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument('--name',default='cybershield-tests')
args=parser.parse_args()
prefix=['kubectl','--context=minikube','-n','cybershield']
if subprocess.run([*prefix,'get','job',args.name],capture_output=True).returncode==0:
    raise SystemExit('Job already exists; preserve its evidence. Inspect logs or choose a new name.')
deployment=json.loads(subprocess.check_output([*prefix,'get','deployment','webapp-deployment','-o','json'],text=True))
spec=deployment['spec']['template']['spec']
spec['restartPolicy']='Never'
c=spec['containers'][0]
c.update(name='tests',image='cybershield-tests:docker-stage2',args=['python','-m','pytest','-q','-p','no:cacheprovider'])
c['env'].append({'name':'RUN_POSTGRES_TESTS','value':'1'})
for key in ['readinessProbe','livenessProbe','ports']: c.pop(key,None)
job={'apiVersion':'batch/v1','kind':'Job','metadata':{'name':args.name,'namespace':'cybershield'},'spec':{'backoffLimit':0,'template':{'metadata':{'labels':{'app':'cybershield-tests'}},'spec':spec}}}
subprocess.run([*prefix,'apply','-f','-'],input=json.dumps(job),text=True,check=True)
subprocess.run([*prefix,'wait','--for=condition=complete','job/'+args.name,'--timeout=120s'],check=True)
subprocess.run([*prefix,'logs','job/'+args.name],check=True)
