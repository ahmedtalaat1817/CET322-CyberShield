"""Post-reboot validation only; preserve earlier evidence and all data."""
import json
from pathlib import Path
import socket
import subprocess
import time
import verify as v

p=v.OUT/'resume-20261216.json'
if p.exists(): raise SystemExit('Preserve existing resume evidence.')
v.ready(2)
before=v.rows()
assert before==json.loads((v.OUT/'before-pod-tests.json').read_text())
r={'timestamp':v.run(['date','--iso-8601=seconds']),'persisted_rows_after_host_reboot':len(before)}
pvc=v.obj('get','pvc','postgres-pvc')
old=json.loads((v.OUT/'verification.json').read_text())
assert pvc['metadata']['uid']==old['pvc_before']['uid'] and pvc['spec']['volumeName']==old['pvc_before']['pv']
r['original_pvc_and_pv_retained']=True
with socket.socket() as probe:
    listening=probe.connect_ex(('192.168.18.130',8081))==0
if not listening:
    log=(v.ROOT/'.local/nodeport-relay.log').open('ab')
    proc=subprocess.Popen(['python3','deploy/kubernetes/expose_nodeport.py'],cwd=v.ROOT,stdout=log,stderr=log,start_new_session=True)
    (v.ROOT/'.local/relay.pid').write_text(str(proc.pid))
v.until(lambda:v.http(v.LAN)[0]==200)
victim=v.pods('webapp')[0]
def heal():
    v.k('delete','pod',victim['metadata']['name'],'--wait=false')
    v.until(lambda:len(v.pods('webapp'))==2 and victim['metadata']['uid'] not in {x['metadata']['uid'] for x in v.pods('webapp')})
    v.ready(2)
r['self_healing']=v.monitor(heal)
try:
    started=time.monotonic()
    v.k('scale','deployment','webapp-deployment','--replicas=4')
    v.ready(4)
    r['scale_four_ready_seconds']=round(time.monotonic()-started,3)
    r['four_pods']=[x['metadata']['name'] for x in v.pods('webapp')]
    assert v.rows()==before
    eps=v.obj('get','endpointslices','-l','kubernetes.io/service-name=webapp-service')
    addresses=[a for item in eps['items'] for e in item['endpoints'] if e.get('conditions',{}).get('ready') for a in e['addresses']]
    assert len(addresses)==4
    r['four_ready_endpoints']=addresses
finally:
    v.k('scale','deployment','webapp-deployment','--replicas=2')
    v.ready(2)
db=v.pods('postgres')[0]
def replace_db():
    v.k('delete','pod',db['metadata']['name'],'--wait=false')
    v.until(lambda:len(v.pods('postgres'))==1 and v.pods('postgres')[0]['metadata']['uid']!=db['metadata']['uid'])
    v.ready(2)
r['database_replacement']=v.monitor(replace_db)
assert v.rows()==before
r['rows_after_tests']=len(v.rows())
r['final_replicas']=v.obj('get','deployment','webapp-deployment')['spec']['replicas']
assert r['final_replicas']==2
assert v.obj('get','pvc','postgres-pvc')['metadata']['uid']==pvc['metadata']['uid']
r['vm_ready']=v.http('http://192.168.18.130')[0]==200
r['docker_ready']=v.http('http://192.168.18.130:8080')[0]==200
assert r['vm_ready'] and r['docker_ready']
p.write_text(json.dumps(r,indent=2)+'\n')
(v.OUT/'resume-resources.txt').write_text(v.k('get','all,pvc','-o','wide')+'\n')
print('POST_REBOOT_ROWS',len(before),'SELF_HEAL_SECONDS',r['self_healing']['elapsed_seconds'],'SELF_HEAL_FAILURES',r['self_healing']['non_200'],'SCALE_SECONDS',r['scale_four_ready_seconds'],'FINAL_REPLICAS',r['final_replicas'])
