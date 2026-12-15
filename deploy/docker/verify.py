"""Real Docker deployment checks; preserve the original VM and pre-existing resources."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / os.environ.get('DOCKER_EVIDENCE_DIR', 'docs/docker-evidence')
BASE = 'http://192.168.18.130:8080'
VM = 'http://192.168.18.130'
COMMANDS = []

def run(args, data=None):
    COMMANDS.append(' '.join(args))
    result = subprocess.run(args, input=data, capture_output=True, text=True, cwd=ROOT,
                            env={**os.environ, 'COMPOSE_BAKE': 'false'})
    if result.returncode:
        raise RuntimeError('Command failed: ' + ' '.join(args))
    return result.stdout.strip()

def compose(*args):
    return run(['docker', 'compose', *args])

def http(base, path='/health/ready', payload=None):
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(base + path, data=data,
        headers={'Content-Type': 'application/json'} if data is not None else {})
    try:
        with urllib.request.urlopen(request, timeout=4) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read())

def wait(base=BASE):
    until = time.monotonic() + 60
    while time.monotonic() < until:
        assert http(VM)[0] == 200, 'Original VM service became unavailable'
        try:
            if http(base)[0] == 200:
                return
        except OSError:
            pass
        time.sleep(0.1)
    raise RuntimeError('HTTP readiness timeout')

def db_rows():
    code = """import json,os,psycopg
with psycopg.connect(os.environ['DATABASE_URL']) as c:
    rows=c.execute('SELECT id,score,total,created_at FROM quiz_results ORDER BY id').fetchall()
print(json.dumps([[str(v) for v in row] for row in rows]))
"""
    return json.loads(run(['docker','compose','exec','-T','app','python',
                          '/app/container_entrypoint.py','python','-'],code))

def write(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2) + '\n')

def inspect(cid):
    return json.loads(run(['docker','inspect',cid]))[0]

def vm_rows():
    code = """import json
from pathlib import Path
import psycopg
env=dict(line.split('=',1) for line in Path('/etc/cybershield/app.env').read_text().splitlines() if line and not line.startswith('#'))
with psycopg.connect(env['DATABASE_URL']) as c:
    r=c.execute('SELECT id,score,total,created_at FROM quiz_results ORDER BY id').fetchall()
print(json.dumps([[str(v) for v in row] for row in r]))
"""
    return json.loads(run(['/home/a14/CET322-CyberShield/.venv/bin/python','-'],code))

def main():
    if (OUT/'verification.json').exists():
        raise SystemExit('Existing evidence preserved; inspect before repeating.')
    OUT.mkdir(parents=True, exist_ok=True)
    baseline=json.loads((ROOT/'.local/original-resources.json').read_text())
    report={'timestamp':run(['date','--iso-8601=seconds']), 'hostname':run(['hostname']),
            'os_release':Path('/etc/os-release').read_text(), 'vm_health_checks_during_scale':0}
    wait()
    app_id=compose('ps','-q','app')
    db_id=compose('ps','-q','db')
    app,db=inspect(app_id),inspect(db_id)
    assert app['State']['Health']['Status']=='healthy'
    assert db['State']['Health']['Status']=='healthy'
    assert app['Config']['User']=='10001:10001'
    assert not db['HostConfig']['PortBindings'], 'DB port must not be published'
    assert 'cybershield_docker_net' in app['NetworkSettings']['Networks']
    assert 'cybershield_docker_net' in db['NetworkSettings']['Networks']
    volume=next(m for m in db['Mounts'] if m['Type']=='volume')
    assert volume['Name']=='cybershield_docker_pgdata'
    assert volume['Destination']=='/var/lib/postgresql'
    report['volume_mount']={k:volume[k] for k in ['Type','Name','Destination','RW']}
    report['app_container_id']=app_id
    report['db_container_id']=db_id
    report['network']=json.loads(run(['docker','network','inspect','cybershield_docker_net']))[0]['Name']
    network_code="""import json,os,socket,psycopg
with psycopg.connect(os.environ['DATABASE_URL']) as c:
    row=c.execute('SELECT current_database(),current_user,inet_server_addr(),version()').fetchone()
print(json.dumps({'db_dns':socket.gethostbyname('db'),'database':row[0],'app_role':row[1],'server_ip':str(row[2]),'server_version':row[3]}))
"""
    report['network_database_check']=json.loads(run(['docker','compose','exec','-T','app','python','/app/container_entrypoint.py','python','-'],network_code))
    questions=http(BASE,'/api/questions')[1]['questions']
    assert len(questions)==5 and all('answer' not in q for q in questions)
    cases=[('all-correct',{q['id']:0 for q in questions},5),
           ('all-wrong',{q['id']:3 for q in questions},0),
           ('partial-three',{q['id']:0 for q in questions[:3]},3),
           ('timeout-two-answered',{q['id']:0 for q in questions[:2]},2),
           ('unanswered',{},0)]
    api=[]
    for name,answers,score in cases:
        status,body=http(BASE,'/api/results',{'answers':answers})
        assert status==201 and body['saved'] is True and body['score']==score
        assert body['total']==5 and body['percentage']==score*20
        api.append({'case':name,'http_status':status,'result':body})
    previous=db_rows()
    status,body=http(BASE,'/api/results',{'answers':{'unknown':0}})
    assert status==400 and db_rows()==previous
    api.append({'case':'invalid-answer-id','http_status':status,'result':body})
    write('api-cases.json',api)
    before=db_rows()
    write('before-restart.json',before)
    report['rows_before_restart']=len(before)
    started=time.monotonic()
    compose('restart','app','db')
    wait()
    report['restart_to_http_ready_seconds']=round(time.monotonic()-started,3)
    after=db_rows()
    assert after==before
    write('after-restart.json',after)
    report['rows_after_restart']=len(after)
    report['same_container_ids_after_restart']=(compose('ps','-q','app')==app_id and compose('ps','-q','db')==db_id)
    report['same_volume_after_restart']=any(m.get('Name')=='cybershield_docker_pgdata' for m in inspect(db_id)['Mounts'])
    for row in after:
        assert http(BASE,'/api/results/'+row[0])[1]['score']==int(row[1])
    report['references_retrieved_after_restart']=len(after)
    try:
        compose('stop','app')
        try:
            http(BASE)
        except OSError:
            report['app_stop_behavior']='Connection unavailable on 8080; VM still ready'
        else:
            raise AssertionError('Docker app unexpectedly reachable while stopped')
        assert http(VM)[0]==200
    finally:
        started=time.monotonic()
        compose('start','app')
        wait()
        report['app_start_to_http_ready_seconds']=round(time.monotonic()-started,3)
    time.sleep(10)
    report['idle_sample_delay_seconds']=10
    report['idle_stats']=run(['docker','stats','--no-stream','--format','{{json .}}',app_id,db_id])
    report['images']=[]
    for image in ['cybershield-app:docker-stage2','postgres:18.7-bookworm']:
        obj=json.loads(run(['docker','image','inspect',image]))[0]
        report['images'].append({'tag':image,'id':obj['Id'],'size_bytes':obj['Size'],'repo_digests':obj.get('RepoDigests',[])})
    report['volume_usage_kib']=compose('exec','-T','db','du','-sk','/var/lib/postgresql').split()[0]
    report['vm_memory_mib']=run(['free','-m'])
    report['disk']=run(['df','-h','/'])
    report['docker_disk_summary']=run(['docker','system','df'])
    copies=[]
    started=time.monotonic()
    try:
        compose('--profile','scale','up','-d','--no-deps','--scale','copy=4','copy')
        ids=compose('--profile','scale','ps','-q','copy').splitlines()
        assert len(ids)==4
        for cid in ids:
            obj=inspect(cid)
            binding=obj['NetworkSettings']['Ports']['5000/tcp'][0]
            assert binding['HostIp']=='127.0.0.1'
            base='http://127.0.0.1:'+binding['HostPort']
            wait(base)
            assert len(http(base,'/api/questions')[1]['questions'])==5
            assert http(base,'/api/results/'+after[0][0])[1]['score']==int(after[0][1])
            copies.append({'id':cid,'host_port':binding['HostPort'],'ready':True})
        report['four_copies_ready_seconds']=round(time.monotonic()-started,3)
        quiet=time.monotonic()
        while time.monotonic()-quiet<10:
            assert http(VM)[0]==200 and http(BASE)[0]==200
            report['vm_health_checks_during_scale']+=1
            time.sleep(0.5)
        report['four_copies_stats']=run(['docker','stats','--no-stream','--format','{{json .}}',*ids])
        report['four_copy_effort']={'command':'docker compose --profile scale up -d --no-deps --scale copy=4 copy','invocations_after_preparation':1,'additional_app_containers':4,'peak_total_app_containers':5,'new_images_needed':0,'new_databases':0,'new_volumes':0,'new_vm_installations':0,'preparation_time_measured':False,'note':'Four extra containers in the same Ubuntu VM, shared stage DB; not four VMs or load balancing.'}
    finally:
        compose('--profile','scale','stop','copy')
    report['copies']=copies
    assert all(inspect(copy['id'])['State']['Status']=='exited' for copy in copies)
    report['copy_exit_codes'] = [inspect(copy['id'])['State']['ExitCode'] for copy in copies]
    report['copy_oom_killed'] = [inspect(copy['id'])['State']['OOMKilled'] for copy in copies]
    assert report['copy_exit_codes'] == [0, 0, 0, 0], 'Application copies did not stop gracefully'
    report['temporary_copies_stopped_not_deleted']=True
    assert db_rows()==before
    report['all_stage_rows_unchanged_after_measurements']=True
    report['vm_service_after']=run(['systemctl','show','cybershield','-p','MainPID','-p','NRestarts','-p','ActiveState'])
    assert report['vm_service_after']==baseline['vm_service']
    assert vm_rows()==baseline['vm_rows']
    report['original_vm_rows_unchanged']=True
    for saved in baseline['containers']:
        obj=inspect(saved['id'])
        assert obj['Image']==saved['image'] and obj['State']['Status']==saved['status']
        assert obj['State']['StartedAt']==saved['started'] and obj['State']['FinishedAt']==saved['finished']
    current_images=set(run(['docker','image','ls','-q','--no-trunc']).splitlines())
    assert set(baseline['image_ids'])<=current_images
    assert set(baseline['volumes'])<=set(run(['docker','volume','ls','--format','{{.Name}}']).splitlines())
    assert set(baseline['networks'])<=set(run(['docker','network','ls','--format','{{.ID}} {{.Name}}']).splitlines())
    report['all_preexisting_docker_resources_preserved']=True
    source_files=['app.py','questions.py','schema.sql','templates/index.html','static/app.js','static/style.css']
    hashes={}
    for name in source_files:
        actual=compose('exec','-T','app','python','-c',"import hashlib;print(hashlib.sha256(open("+repr('/app/'+name)+",'rb').read()).hexdigest())")
        expected=hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
        assert actual==expected
        hashes[name]=actual
    run(['git','diff','--exit-code','HEAD','--','app.py','questions.py','schema.sql','static','templates','tests','requirements.txt','requirements-dev.txt'])
    write('source-integrity.json',hashes)
    report['app_image_matches_approved_source']=True
    report['final_docker_ready']=http(BASE)[0]==200
    report['final_vm_ready']=http(VM)[0]==200
    report['container_status']=compose('--profile','scale','ps','--all')
    write('verification.json',report)
    (OUT/'commands.txt').write_text('\n'.join(COMMANDS)+'\n')
    (OUT/'results-select.txt').write_text('Actual query inside app container against db on cybershield_docker_net:\nSELECT id, score, total, created_at FROM quiz_results ORDER BY id;\n\nid | score | total | created_at\n'+'\n'.join(' | '.join(row) for row in after)+'\n')
    print(json.dumps(report,indent=2))

if __name__=='__main__':
    main()
