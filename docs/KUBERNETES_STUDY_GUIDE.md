# Kubernetes technical study guide and demonstration

## Architecture and course alignment
Course project page 3, proposal slides 6–7, Lecture 5 pages 7–10, 11–18, 22–31, Study Guide pages 1–5 and 14, and Lab 5 pages 3–10 and 13–17 support this design. The official stage requires Minikube, two replicas, a Service, self-healing, scaling to four and repository YAML. ConfigMap, Secret and PVC follow the project design and laboratory techniques.
The control plane manages desired state. API server validates requests, etcd stores cluster state, scheduler selects a node, and controllers reconcile the actual state. Worker kubelet ensures assigned Pods run through containerd; kube-proxy implements Service routing. Minikube has one node performing both roles. ReplicaSet maintains the number of Pods defined by a Deployment; a new Pod has a new UID. A Service selects ready Pods by label and provides a stable endpoint. ClusterIP is internal; NodePort is reachable on the node. ConfigMap provides ordinary configuration; Secret provides credentials (Base64 encoding is not encryption). PV is storage, PVC requests it; the local PVC survives Pod replacement, not necessarily node/disk loss.
## YAML
postgres-config.yaml defines DB_HOST=postgres-service, DB_PORT=5432, database and app user plus initialization/schema files. postgres-secret.example.yaml contains placeholders only. postgres-pvc.yaml requests 1Gi RWO standard storage. postgres.yaml runs one database with Recreate and ClusterIP; database files are mounted on /var/lib/postgresql with PG18 data in 18/docker. webapp.yaml runs two replicas of the local approved image and a NodePort Service, service/target port 5000 and nodePort 30100. Selectors match labels. Secret mounts supply the password and the entrypoint builds DATABASE_URL; readiness checks DB and liveness checks the app. Resource requests/limits: app 100m/64Mi to 500m/256Mi; DB 100m/128Mi to 1 CPU/512Mi. Automatic ServiceAccount token mounting is disabled because Pods do not need API access and to prevent a mount conflict.
## Course commands
| Command | Purpose and source |
|---|---|
| minikube start --driver=docker / minikube status | Start cluster and inspect, Lecture p25, Lab p3 |
| kubectl get node -o wide | Inspect nodes, Lecture pp25/31, Study Guide p14 |
| kubectl apply -f FILE | Apply desired state, Lecture p30, Lab p4 |
| kubectl get all / get pod / get svc | Inspect workloads and services, Lecture p31, Study Guide p14 |
| kubectl get pod -o wide -w | Watch Pods and IPs, Lab pp4/6 |
| kubectl get configmap / get secret | Inspect metadata, Lecture p31; avoid printing real values |
| kubectl describe pod / describe service / logs | Diagnose events and endpoints, Lecture p31, Lab pp4/6–7 |
| kubectl delete pod NAME | Observe replacement, Lab pp6/8 |
| kubectl scale deployment NAME --replicas=4 | Scale, Lab pp7/11 |
| kubectl get pvc | Check storage, Lab p9 |
| minikube ip / minikube service NAME | Access app, Lecture pp30–31, Lab p5 |
| kubectl rollout restart deployment NAME | Restart deployment, Lab p8 |
Additional project commands: hostname, whoami, cat /etc/os-release, free -m, df -h, minikube version/profile list/image load/image ls, kubectl config get-contexts/create namespace/create secret generic --from-file/rollout status/wait/exec/get endpointslices, get --raw summary API, crictl images, docker stats, git clone/ls-remote, python3 -m py_compile, curl and psql. Context/namespace flags scope actions, selectors select resources. The relay forwards LAN 8081 to Minikube NodePort and must be restarted after reboot.
## Demonstration and discussion
Use the commands below in Ubuntu, with actual Pod names in place of placeholders. Show Node Ready, Deployment 2/2, ReplicaSet, NodePort, PVC Bound. Solve a quiz from port 8081, show SQL, delete one app Pod and watch replacement, scale to four and back to two, then replace the database Pod while preserving PVC and compare SQL. Confirm earlier services. Do not use broad cleanup or delete the PVC.
Expected questions: self-healing restores desired count; scaling changes it. etcd stores Kubernetes state, PostgreSQL stores results. Multiple Pods on one node are not multiple VMs. Deployment-managed Pod deletion replaces its UID, while kubelet may restart a container within the same Pod. A single PostgreSQL replica can become briefly unavailable; replicas alone do not configure DB replication. Reapplying YAML with replicas:2 returns the desired count to two. The relay allows Windows access without Windows networking changes. The approved image and source fingerprints remain unchanged. Performance measurements differ in scope and should not be interpreted as a universal benchmark.

## Recorded commands, outputs and diagrams

```bash
minikube start -p minikube --keep-context
minikube status
kubectl --context=minikube get node -o wide
minikube image load cybershield-app:docker-stage2
minikube image load postgres:18.7-bookworm
/home/a14/CET322-CyberShield/.venv/bin/python deploy/kubernetes/prepare.py
kubectl --context=minikube create namespace cybershield
kubectl --context=minikube -n cybershield create secret generic postgres-secret --from-file=admin_password=.local/admin_password --from-file=app_password=.local/app_password
kubectl --context=minikube apply -f deploy/kubernetes/postgres-config.yaml
kubectl --context=minikube apply -f deploy/kubernetes/postgres-pvc.yaml
kubectl --context=minikube apply -f deploy/kubernetes/postgres.yaml
kubectl --context=minikube apply -f deploy/kubernetes/webapp.yaml
kubectl --context=minikube -n cybershield rollout status deployment/postgres-deployment
kubectl --context=minikube -n cybershield rollout status deployment/webapp-deployment
```

```bash
cd /home/a14/CET322-CyberShield-kubernetes
kubectl --context=minikube get node -o wide
kubectl --context=minikube -n cybershield get all
kubectl --context=minikube -n cybershield get pvc
kubectl --context=minikube -n cybershield get configmap
kubectl --context=minikube -n cybershield get secret
kubectl --context=minikube -n cybershield describe service webapp-service
```

```bash
kubectl --context=minikube -n cybershield exec deployment/postgres-deployment -- psql -U cybershield_admin -d cybershield -c "SELECT id,score,total,created_at FROM quiz_results ORDER BY created_at DESC;"
```

```bash
kubectl --context=minikube -n cybershield get pod -o wide -w
```

```bash
kubectl --context=minikube -n cybershield delete pod NAME
```

```bash
kubectl --context=minikube -n cybershield scale deployment webapp-deployment --replicas=4
kubectl --context=minikube -n cybershield get pod -o wide
kubectl --context=minikube -n cybershield get endpointslices -l kubernetes.io/service-name=webapp-service
kubectl --context=minikube -n cybershield scale deployment webapp-deployment --replicas=2
```

```bash
kubectl --context=minikube -n cybershield get pod -l app=postgres
kubectl --context=minikube -n cybershield delete pod DATABASE_POD_NAME
kubectl --context=minikube -n cybershield get pvc
kubectl --context=minikube -n cybershield rollout status deployment/postgres-deployment
```

## Network access and closing checks

Browser URL: http://192.168.18.130:8081/. Direct Ubuntu NodePort: http://192.168.49.2:30100/. The expose_nodeport.py helper relays TCP from Ubuntu port 8081 because Windows cannot automatically route to the internal Docker network 192.168.49.0/24. This helper is separate from Kubernetes Ingress, LoadBalancer and quiz grading. Finish the demonstration by checking http://192.168.18.130/ and http://192.168.18.130:8080/.
