"""Real Kubernetes checks, scoped to cybershield; no app or prior-stage changes."""
import hashlib
import json
from pathlib import Path
import subprocess
import threading
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'docs/kubernetes-evidence'
BASE = 'http://192.168.49.2:30100'
LAN = 'http://192.168.18.130:8081'
COMMANDS = []

def run(args, data=None):
    COMMANDS.append(' '.join(args))
    result = subprocess.run(args,input=data,text=True,capture_output=True,cwd=ROOT)
    if result.returncode:
        raise RuntimeError('Command failed: '+' '.join(args))
    return result.stdout.strip()

def k(*args, data=None):
    return run(['kubectl','--context=minikube','-n','cybershield',*args],data)

def obj(*args):
    return json.loads(k(*args,'-o','json'))

def http(base=BASE,path='/health/ready',payload=None):
    body=None if payload is None else json.dumps(payload).encode()
    req=urllib.request.Request(base+path,data=body,headers={'Content-Type':'application/json'} if body else {})
    try:
        with urllib.request.urlopen(req,timeout=2) as r:
            return r.status,json.loads(r.read())
    except urllib.error.HTTPError as exc:
        return exc.code,json.loads(exc.read())

def pods(app):
    return [p for p in obj('get','pods','-l','app='+app)['items']
            if not p['metadata'].get('deletionTimestamp')
            and p['status']['phase']=='Running'
            and any(c['type']=='Ready' and c['status']=='True' for c in p['status'].get('conditions',[]))]

def until(condition):
    deadline=time.monotonic()+150
    while time.monotonic()<deadline:
        try:
            if condition(): return
        except OSError:
            pass
        time.sleep(0.25)
    raise RuntimeError('Readiness condition timed out')

def ready(n=2):
    until(lambda:len(pods('webapp'))==n and len(pods('postgres'))==1)
    until(lambda:http()[0]==200)

def rows():
    p=pods('webapp')[0]['metadata']['name']
    code="""import json,os,psycopg
with psycopg.connect(os.environ['DATABASE_URL']) as c: rows=c.execute('SELECT id,score,total,created_at FROM quiz_results ORDER BY id').fetchall()
print(json.dumps([[str(v) for v in r] for r in rows]))
"""
    return json.loads(k('exec','-i',p,'--','python','/app/container_entrypoint.py','python','-',data=code))

def write(name,value):
    (OUT/name).write_text(json.dumps(value,indent=2)+'\n')

def summary():
    data=json.loads(run(['kubectl','--context=minikube','get','--raw','/api/v1/nodes/minikube/proxy/stats/summary']))
    live={p['metadata']['uid'] for label in ['webapp','postgres'] for p in pods(label)}
    return {'node_memory':data['node'].get('memory'), 'pods':[
        {'name':p['podRef']['name'],'uid':p['podRef']['uid'],'memory':p.get('memory'),'cpu':p.get('cpu')}
        for p in data['pods'] if p['podRef']['uid'] in live]}

def monitor(action):
    readings=[]
    done=threading.Event()
    def poll():
        while not done.is_set():
            for url in [BASE,LAN]:
                try: status=http(url)[0]
                except OSError: status=0
                readings.append({'elapsed':round(time.monotonic()-started,3),'url':url,'status':status})
            done.wait(0.2)
    started=time.monotonic()
    thread=threading.Thread(target=poll)
    thread.start()
    try: action()
    finally:
        done.set()
        thread.join(timeout=5)
    return {'elapsed_seconds':round(time.monotonic()-started,3),'samples':len(readings),
            'non_200':sum(r['status']!=200 for r in readings),'readings':readings}

def main():
    if (OUT/'verification.json').exists():
        raise SystemExit('Preserve previous evidence; review before repeating.')
    ready()
    report={'timestamp':run(['date','--iso-8601=seconds']),'hostname':run(['hostname']),
            'os_release':Path('/etc/os-release').read_text(),
            'nodeport_url':BASE,'windows_url':LAN}
    report['node']=json.loads(run(['kubectl','--context=minikube','get','nodes','-o','json']))
    report['initial_two_pods']=pods('webapp')
    service_before=obj('get','service','webapp-service')['metadata']['uid']
    pvc_before=obj('get','pvc','postgres-pvc')
    report['pvc_before']={'uid':pvc_before['metadata']['uid'],'pv':pvc_before['spec']['volumeName'],'phase':pvc_before['status']['phase']}
    questions=http(path='/api/questions')[1]['questions']
    cases=[]
    for choices,score in [({q['id']:0 for q in questions},5),({q['id']:3 for q in questions},0),({q['id']:0 for q in questions[:3]},3)]:
        status,result=http(path='/api/results',payload={'answers':choices})
        assert status==201 and result['saved'] and result['score']==score
        cases.append({'status':status,'result':result})
    write('api-cases.json',cases)
    original=rows()
    write('before-pod-tests.json',original)
    report['rows_before']=len(original)
    time.sleep(15)
    report['idle_two_replicas']=summary()
    victim=pods('webapp')[0]
    uid=victim['metadata']['uid']
    def heal():
        k('delete','pod',victim['metadata']['name'],'--wait=false')
        until(lambda:len(pods('webapp'))==2 and uid not in {p['metadata']['uid'] for p in pods('webapp')})
        ready()
    report['self_healing']=monitor(heal)
    report['self_healing']['deleted_name']=victim['metadata']['name']
    report['self_healing']['deleted_uid']=uid
    report['self_healing']['replacement_pods']=[{'name':p['metadata']['name'],'uid':p['metadata']['uid'],'ip':p['status'].get('podIP')} for p in pods('webapp')]
    assert rows()==original
    write('after-self-healing.json',rows())
    try:
        started=time.monotonic()
        k('scale','deployment','webapp-deployment','--replicas=4')
        ready(4)
        report['scale_four_ready_seconds']=round(time.monotonic()-started,3)
        endpoints=obj('get','endpointslices','-l','kubernetes.io/service-name=webapp-service')
        addresses=[a for item in endpoints['items'] for e in item['endpoints'] if e.get('conditions',{}).get('ready') for a in e['addresses']]
        assert len(addresses)==4
        report['four_service_endpoints']=addresses
        report['four_pod_database_checks']=[]
        for p in pods('webapp'):
            name=p['metadata']['name']
            code="""import json,os,psycopg
with psycopg.connect(os.environ['DATABASE_URL']) as c:
    ident=c.execute('SELECT current_database(),current_user,inet_server_addr()').fetchone()
    count=c.execute('SELECT count(*) FROM quiz_results').fetchone()[0]
print(json.dumps({'database':ident[0],'role':ident[1],'server_ip':str(ident[2]),'row_count':count}))
"""
            data=json.loads(k('exec','-i',name,'--','python','/app/container_entrypoint.py','python','-',data=code))
            assert data['database']=='cybershield' and data['role']=='cybershield_app' and data['row_count']==len(original)
            data.update(name=name,uid=p['metadata']['uid'],ip=p['status']['podIP'])
            report['four_pod_database_checks'].append(data)
        assert len({p['server_ip'] for p in report['four_pod_database_checks']})==1
        time.sleep(15)
        report['idle_four_replicas']=summary()
        report['four_copy_effort']={'command':'kubectl -n cybershield scale deployment webapp-deployment --replicas=4','commands_to_scale':1,'before':2,'after':4,'new_images':0,'new_databases':0,'new_pvc':0,'note':'Four total app Pods on the same one-node cluster, not four extra Pods.'}
    finally:
        k('scale','deployment','webapp-deployment','--replicas=2')
        ready(2)
    report['all_application_pods_replaced']=[]
    for p in pods('webapp'):
        uid=p['metadata']['uid']
        k('delete','pod',p['metadata']['name'],'--wait=false')
        until(lambda:len(pods('webapp'))==2 and uid not in {q['metadata']['uid'] for q in pods('webapp')})
        ready()
        assert rows()==original
        report['all_application_pods_replaced'].append({'name':p['metadata']['name'],'uid':uid,'rows_unchanged':True})
    write('after-all-app-replacements.json',rows())
    db_victim=pods('postgres')[0]
    db_uid=db_victim['metadata']['uid']
    def replace_db():
        k('delete','pod',db_victim['metadata']['name'],'--wait=false')
        until(lambda:len(pods('postgres'))==1 and pods('postgres')[0]['metadata']['uid']!=db_uid)
        ready(2)
    report['database_replacement']=monitor(replace_db)
    report['database_replacement']['before_uid']=db_uid
    report['database_replacement']['after_uid']=pods('postgres')[0]['metadata']['uid']
    assert rows()==original
    write('after-db-replacement.json',rows())
    pvc_after=obj('get','pvc','postgres-pvc')
    assert pvc_after['metadata']['uid']==pvc_before['metadata']['uid']
    assert pvc_after['spec']['volumeName']==pvc_before['spec']['volumeName']
    report['same_pvc_and_pv_after_database_replacement']=True
    report['rows_after_all_tests']=len(rows())
    for row in original:
        status,result=http(path='/api/results/'+row[0])
        assert status==200 and result['score']==int(row[1])
    report['retrieved_saved_references']=len(original)
    assert obj('get','service','webapp-service')['metadata']['uid']==service_before
    report['service_identity_unchanged']=True
    baseline=json.loads((ROOT/'.local/previous-stages.json').read_text())
    vm_code="""import json,psycopg
from pathlib import Path
env=dict(line.split('=',1) for line in Path('/etc/cybershield/app.env').read_text().splitlines() if line and not line.startswith('#'))
with psycopg.connect(env['DATABASE_URL']) as c: r=c.execute('SELECT id,score,total,created_at FROM quiz_results ORDER BY id').fetchall()
print(json.dumps([[str(v) for v in row] for row in r]))
"""
    vm_rows=json.loads(run(['/home/a14/CET322-CyberShield/.venv/bin/python','-'],vm_code))
    assert vm_rows==baseline['vm_rows']
    docker_code="""import json,os,psycopg
with psycopg.connect(os.environ['DATABASE_URL']) as c: r=c.execute('SELECT id,score,total,created_at FROM quiz_results ORDER BY id').fetchall()
print(json.dumps([[str(v) for v in row] for row in r]))
"""
    docker_rows=json.loads(run(['docker','compose','-f','/home/a14/CET322-CyberShield-docker/compose.yaml','exec','-T','app','python','/app/container_entrypoint.py','python','-'],docker_code))
    assert docker_rows==baseline['docker_rows']
    assert run(['systemctl','show','cybershield','-p','MainPID','-p','NRestarts','-p','ActiveState'])==baseline['vm_service']
    assert http('http://192.168.18.130')[0]==200 and http('http://192.168.18.130:8080')[0]==200
    report['vm_rows_preserved']=len(vm_rows)
    report['docker_rows_preserved']=len(docker_rows)
    report['vm_service_unchanged']=True
    previous=json.loads((ROOT/'.local/cluster-baseline.json').read_text())['items']
    for old in previous:
        current=json.loads(run(['kubectl','--context=minikube','-n',old['metadata']['namespace'],'get',old['kind'],old['metadata']['name'],'-o','json']))
        assert current['metadata']['uid']==old['metadata']['uid']
    report['preexisting_workloads_services_pvcs_preserved']=True
    hashes={}
    pod=pods('webapp')[0]['metadata']['name']
    for name in ['app.py','questions.py','schema.sql','templates/index.html','static/app.js','static/style.css']:
        value=k('exec',pod,'--','python','-c',"import hashlib;print(hashlib.sha256(open("+repr('/app/'+name)+",'rb').read()).hexdigest())")
        assert value==hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
        hashes[name]=value
    write('source-integrity.json',hashes)
    run(['git','diff','--exit-code','HEAD','--','app.py','questions.py','schema.sql','static','templates','tests','requirements.txt','requirements-dev.txt'])
    db=pods('postgres')[0]['metadata']['name']
    report['postgres_data_usage_kib']=k('exec',db,'--','du','-sk','/var/lib/postgresql').split()[0]
    report['host_disk']=run(['df','-h','/'])
    report['host_memory_mib']=run(['free','-m'])
    report['approved_docker_image_id']=run(['docker','image','inspect','cybershield-app:docker-stage2','--format','{{.Id}}'])
    report['final_pods']=pods('webapp')
    report['final_replicas']=obj('get','deployment','webapp-deployment')['spec']['replicas']
    assert report['final_replicas']==2
    report['resources_text']=k('get','all,pvc','-o','wide')
    write('verification.json',report)
    (OUT/'commands.txt').write_text('\n'.join(COMMANDS)+'\n')
    (OUT/'results-select.txt').write_text('Actual query against Kubernetes PostgreSQL:\nSELECT id,score,total,created_at FROM quiz_results ORDER BY id;\n'+'\n'.join(' | '.join(r) for r in original)+'\n')
    print(json.dumps({key:report[key] for key in ['rows_before','rows_after_all_tests','scale_four_ready_seconds','same_pvc_and_pv_after_database_replacement','retrieved_saved_references','vm_rows_preserved','docker_rows_preserved','final_replicas']},indent=2))
    print('APP_SELF_HEAL',report['self_healing']['elapsed_seconds'],'HTTP_FAILURES',report['self_healing']['non_200'])
    print('DATABASE_REPLACEMENT',report['database_replacement']['elapsed_seconds'],'HTTP_FAILURES',report['database_replacement']['non_200'])

if __name__=='__main__':
    main()
