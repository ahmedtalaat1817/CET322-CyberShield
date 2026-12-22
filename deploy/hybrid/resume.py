"""Restore the three LAN/DB relays after Ubuntu has booted and Minikube is ready."""
from pathlib import Path
import socket
import subprocess
root = Path(__file__).resolve().parents[2]
stage3 = Path('/home/a14/CET322-CyberShield-kubernetes')
relays = [
    (stage3, 'nodeport-relay', stage3/'deploy/kubernetes/expose_nodeport.py', '192.168.18.130', 8081, []),
    (root, 'db-relay', root/'deploy/hybrid/relay.py', '192.168.49.1', 15432, ['--bind','192.168.49.1','--port','15432','--node','127.0.0.1','--node-port','5432','--allow-source','192.168.49.2']),
    (root, 'web-relay', root/'deploy/hybrid/relay.py', '192.168.18.130', 8082, ['--bind','192.168.18.130','--port','8082','--node','192.168.49.2','--node-port','30101'])]
assert subprocess.check_output(['minikube','ip'],text=True).strip() == '192.168.49.2'
for folder, name, script, host, port, args in relays:
    with socket.socket() as probe:
        probe.settimeout(1)
        if probe.connect_ex((host,port)) == 0:
            print('Already listening:',host,port)
            continue
    with (folder/'.local'/(name+'.log')).open('ab') as log:
        process=subprocess.Popen(['python3',str(script),*args],cwd=folder,stdout=log,stderr=log,start_new_session=True)
    (folder/'.local'/(name+'.pid')).write_text(str(process.pid))
    print('Started:',host,port)
