# Hybrid deployment

Existing Ubuntu VM database + existing Docker image + Minikube Deployment in namespace cybershield-hybrid.
The VM bridge address 192.168.49.1 is reachable by the Minikube node 192.168.49.2.
A TCP relay binds only that bridge on port 15432 and accepts only the node IP; PostgreSQL remains on loopback :5432. PostgreSQL authenticates the existing limited app role. This is node-level filtering, not namespace-level isolation, and uses local network TCP. No new database or PVC.

First setup only (after checking no namespace exists):

```bash
cd /home/a14/CET322-CyberShield-hybrid
minikube status
kubectl --context=minikube create namespace cybershield-hybrid
python3 deploy/hybrid/prepare_secret.py
python3 deploy/hybrid/resume.py
kubectl --context=minikube apply -f deploy/hybrid/hybrid-config.yaml
kubectl --context=minikube apply -f deploy/hybrid/webapp.yaml
kubectl --context=minikube -n cybershield-hybrid rollout status deployment/webapp-deployment
```

Never apply the example Secret. Image is already loaded from Stage 2. If the VM is restarted, start existing Minikube and run resume.py after checking the node and bridge addresses. Relays are user processes and stop on reboot. No sudo was needed. URLs: VM :80, Docker :8080, Kubernetes :8081, Hybrid :8082. Hybrid actual NodePort :30101.
verify.py creates one synthetic result in the original VM database and performs Pod replacements and scaling; preserve existing evidence before running again. See the master handover and demo guide.
