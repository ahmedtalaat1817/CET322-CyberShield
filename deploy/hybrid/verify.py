import json,time,threading,urllib.request,subprocess,hashlib
from pathlib import Path
r=Path('/home/a14/CET322-CyberShield-hybrid')
out=r/'docs/hybrid-evidence'
if (out/'verification.json').exists(): raise SystemExit('Existing evidence preserved; review before repeating.')
K=['kubectl','--context=minikube','-n','cybershield-hybrid']
def k(*args): return subprocess.check_output(K+list(args),text=True).strip()
def req(path='/health/ready',data=None,base='http://192.168.18.130:8082'):
 q=urllib.request.Request(base+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(q,timeout=3) as f:return f.status,json.load(f)
def pods():
 return [p for p in json.loads(k('get','pods','-l','app=webapp','-o','json'))['items'] if not p['metadata'].get('deletionTimestamp') and any(c['type']=='Ready' and c['status']=='True' for c in p['status'].get('conditions',[]))]
def wait(n,old=None):
 start=time.monotonic()
 while time.monotonic()-start<90:
  p=pods()
  if len(p)==n and (old is None or old not in [x['metadata']['uid'] for x in p]):
   try:
    if req()[0]==200:return p
   except OSError:pass
  time.sleep(.2)
 raise RuntimeError('not ready')
def sql(p):
 code="import os,json,psycopg; c=psycopg.connect(os.environ['DATABASE_URL']); print(json.dumps({'server':str(c.execute('SELECT inet_server_addr()').fetchone()[0]),'rows':[[str(v) for v in x] for x in c.execute('SELECT id,score,total,created_at FROM quiz_results ORDER BY id').fetchall()]}))"
 return json.loads(k('exec',p['metadata']['name'],'--','python','/app/container_entrypoint.py','python','-c',code))
before=sql(wait(2)[0]); questions=req('/api/questions')[1]['questions']
status,result=req('/api/results',{'answers':{q['id']:0 for q in questions}})
assert status==201 and result['saved'] and result['score']==5
baseline=sql(pods()[0]); assert len(baseline['rows'])==len(before['rows'])+1
report={'before_count':len(before['rows']),'saved_result':result,'after_count':len(baseline['rows']),'db_server':baseline['server']}
samples=[]; done=threading.Event()
def monitor():
 while not done.is_set():
  try: samples.append(req()[0])
  except OSError:samples.append(0)
  done.wait(.2)
old=pods()[0]; start=time.monotonic(); t=threading.Thread(target=monitor);t.start()
try:
 k('delete','pod',old['metadata']['name'],'--wait=false'); p=wait(2,old['metadata']['uid'])
finally:done.set();t.join()
report['self_heal']={'seconds':round(time.monotonic()-start,3),'deleted':old['metadata']['name'],'replacement': [x['metadata']['name'] for x in p],'http':samples}
assert sql(p[0])==baseline
time.sleep(10)
def memory():
 raw=json.loads(subprocess.check_output(['kubectl','--context=minikube','get','--raw','/api/v1/nodes/minikube/proxy/stats/summary'],text=True))
 return {p['podRef']['name']:p['memory']['workingSetBytes'] for p in raw['pods'] if p['podRef']['namespace']=='cybershield-hybrid' and 'memory' in p}
report['idle_two_pod_working_set_bytes']=memory()
try:
 start=time.monotonic();k('scale','deployment','webapp-deployment','--replicas=4');p=wait(4)
 report['scale_seconds']=round(time.monotonic()-start,3)
 report['four_pods']=[x['metadata']['name'] for x in p]
 assert all(sql(x)==baseline for x in p)
 report['four_read_same_db']=True
 report['four_endpoints']=json.loads(k('get','endpointslices','-l','kubernetes.io/service-name=webapp-service','-o','json'))['items'][0]['endpoints']
finally:k('scale','deployment','webapp-deployment','--replicas=2');wait(2)
for pod in pods():
 olduid=pod['metadata']['uid'];k('delete','pod',pod['metadata']['name'],'--wait=false');wait(2,olduid)
assert sql(pods()[0])==baseline
assert req('/api/results/'+result['id'])[1]['score']==5
report['all_rows_preserved']=True
report['vm_http']=req(base='http://192.168.18.130')[0]
report['docker_http']=req(base='http://192.168.18.130:8080')[0]
report['kubernetes_http']=req(base='http://192.168.18.130:8081')[0]
report['hybrid_http']=req()[0]
report['disk']=subprocess.check_output(['df','-h','/'],text=True)
report['host_memory']=subprocess.check_output(['free','-m'],text=True)
report['resources']=k('get','all','-o','wide')
report['app_image_status']= [(x['metadata']['name'],x['status']['containerStatuses'][0]['imageID']) for x in pods()]
# Compare actual host database rows without exposing the credential.
vm_code="import json,psycopg; from pathlib import Path; e=dict(l.split('=',1) for l in Path('/etc/cybershield/app.env').read_text().splitlines() if l and not l.startswith('#')); c=psycopg.connect(e['DATABASE_URL']); print(json.dumps([[str(v) for v in row] for row in c.execute('SELECT id,score,total,created_at FROM quiz_results ORDER BY id').fetchall()]))"
host_rows=json.loads(subprocess.check_output(['/home/a14/CET322-CyberShield/.venv/bin/python','-c',vm_code],text=True))
assert host_rows==baseline['rows'];report['matches_original_vm_sql']=True
(out/'rows.json').write_text(json.dumps(baseline['rows'],indent=2))
(out/'verification.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k not in ['four_endpoints','resources','app_image_status']},indent=2))
