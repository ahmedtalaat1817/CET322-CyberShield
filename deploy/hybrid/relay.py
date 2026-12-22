"""Ubuntu-only TCP relay to the actual Minikube NodePort; no app changes."""
import argparse
import select
import socket
import socketserver

parser = argparse.ArgumentParser()
parser.add_argument('--bind', default='192.168.18.130')
parser.add_argument('--port', type=int, default=8081)
parser.add_argument('--node', default='192.168.49.2')
parser.add_argument('--node-port', type=int, default=30101)
parser.add_argument('--allow-source', default=None)
args = parser.parse_args()

class Relay(socketserver.BaseRequestHandler):
    def handle(self):
        if args.allow_source and self.client_address[0] != args.allow_source:
            return
        with socket.create_connection((args.node, args.node_port), timeout=5) as upstream:
            upstream.settimeout(None)
            peers = [self.request, upstream]
            while True:
                ready, _, _ = select.select(peers, [], [], 60)
                if not ready:
                    return
                for current in ready:
                    data = current.recv(65536)
                    if not data:
                        return
                    (upstream if current is self.request else self.request).sendall(data)

class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

with Server((args.bind, args.port), Relay) as server:
    print('Forwarding Ubuntu LAN port to Minikube NodePort', flush=True)
    server.serve_forever()
