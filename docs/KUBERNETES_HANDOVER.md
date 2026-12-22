# Stage 3 — Kubernetes deployment
December 16, 2026. Ubuntu 26.04.1, Minikube 1.39.0, kubectl 1.37.3, Kubernetes 1.37.0, containerd 2.3.4. Existing single node uses 2 CPU and 4 GiB; original resources were preserved. Approved commit 4b20c9c.
Course project page 3 requires Minikube, Deployment with two replicas and Service, Pod replacement, scaling 2 to 4 in one command and YAML in the repository. Presentation slides 6–7 specify persistent storage and the metrics. Lecture 5, Lab 5 and Study Guide pages 1–5/14 were reviewed; project-specific ConfigMap/Secret/PVC implement the approved design.
Namespace cybershield contains webapp-deployment, ReplicaSet, NodePort 30100, one PostgreSQL Deployment with Recreate strategy, ClusterIP service and 1Gi RWO PVC on standard StorageClass. Image cybershield-app:docker-stage2 was loaded without rebuild; source fingerprints were verified. Ubuntu LAN relay :8081 forwards to NodePort. No Windows settings changed. The ServiceAccount automatic token mount was disabled for these Pods to resolve the /run/secrets collision, since the app does not call Kubernetes API. No secrets in source.
## Verification
50 tests passed in 1.24s, no skips. Browser 5/5, 100%, saved; real HTTP 5/5, 0/5 and 3/5. Nine rows remained identical after individual and all app Pod replacements and after database Pod replacement with identical PVC/PV; 9/9 retrieved. App replacement 3.160s, zero failures in 30 HTTP samples. DB replacement 6.802s, 13 non-200 or unavailable samples out of 18; one DB replica does not provide HA. Four Pods and endpoints ready in 3.093s after one scale command, all checked same DB and nine rows; restored two. VM six rows, Docker 16 preserved and previous resource UIDs remained. Post-boot validation retained all nine rows and PVC/PV, self-healed in 3.398s without HTTP failure; scale in 2.784s and restored two. Browser opened again. Git identity was prepared locally before approval.
| Metric | Actual |
|---|---|
| App 0 to 2 with DB/images ready | 3.028 s |
| Initial setup including mount fix | 73.212 s |
| Two App Pods working set | 32.85 / 33.41 MiB |
| PostgreSQL Pod working set | 39.17 MiB |
| Combined three Pods | 105.43 MiB |
| Minikube container | 1022 MiB of 4 GiB |
| PVC / data used | 1 GiB requested / 64192 KiB (62.69 MiB) |
| Host memory / free disk | 2464 of 7889 MiB / 12 GiB |
| Scale 2 to 4 | 3.093 s, one command |
Working-set sample after 15 seconds; shared scopes and tools differ. No cluster/disk-loss recovery or full browser timeout demonstration. Local PVC survives Pod deletion but is not a remote backup. Relay must be restarted after Ubuntu boot. See [verification](kubernetes-evidence/verification.json) and [resume evidence](kubernetes-evidence/resume-20261216.json).

## Recorded commands, outputs and diagrams

```mermaid
flowchart LR
    W["Windows browser"] -->|"Ubuntu :8081 TCP relay"| NP["Minikube NodePort :30100"]
    subgraph U["Ubuntu VM / VMware"]
        subgraph M["Existing Minikube single node"]
            CP["API Server / Scheduler / Controllers / etcd"]
            NP --> S["webapp-service"]
            D["Deployment replicas 2"] --> R["ReplicaSet"]
            R --> A["Flask Pod 1"]
            R --> B["Flask Pod 2"]
            S --> A
            S --> B
            A --> DS["postgres-service / ClusterIP"]
            B --> DS
            DS --> P["PostgreSQL Pod / replicas 1"]
            P --> PVC["PVC → local PV"]
            CM["ConfigMap"] -.-> A
            SEC["Secret"] -.-> A
            SEC -.-> P
        end
        OLD["VM :80 and Docker :8080 preserved"]
    end
```

```bash
hostname
cat /etc/os-release
minikube version
kubectl version --client
minikube profile list -o json
minikube status -o json
kubectl config get-contexts
minikube start -p minikube --keep-context --alsologtostderr=false
minikube -p minikube kubectl -- get nodes -o wide
kubectl --context=minikube get deployments,statefulsets,daemonsets,pods,services,pvc -A -o wide
kubectl --context=minikube get pv,storageclass
git clone --branch kubernetes --single-branch git@github.com:ahmedtalaat1817/CET322-CyberShield.git /home/a14/CET322-CyberShield-kubernetes
minikube -p minikube image load cybershield-app:docker-stage2
minikube -p minikube image load postgres:18.7-bookworm
minikube -p minikube image load cybershield-tests:docker-stage2
kubectl --context=minikube create namespace cybershield
kubectl --context=minikube -n cybershield create secret generic postgres-secret --from-file=admin_password=.local/admin_password --from-file=app_password=.local/app_password
kubectl --context=minikube apply -f deploy/kubernetes/postgres-config.yaml
kubectl --context=minikube apply -f deploy/kubernetes/postgres-pvc.yaml
kubectl --context=minikube apply -f deploy/kubernetes/postgres.yaml
kubectl --context=minikube apply -f deploy/kubernetes/webapp.yaml
kubectl --context=minikube -n cybershield rollout status deployment/postgres-deployment
kubectl --context=minikube -n cybershield rollout status deployment/webapp-deployment
kubectl --context=minikube apply -f .local/test-job.json
kubectl --context=minikube -n cybershield wait --for=condition=complete job/cybershield-tests --timeout=120s
kubectl --context=minikube -n cybershield logs job/cybershield-tests
python3 deploy/kubernetes/verify.py
python3 deploy/kubernetes/measure_startup.py
```

## Additional recorded verification details

Browser URL: http://192.168.18.130:8081/. Actual NodePort: http://192.168.49.2:30100/. Ubuntu 26.04.1 LTS, host docker-host, user a14, kernel 7.0.0-42-generic. The Kubernetes Job passed all 50 tests against real PostgreSQL in 1.24 seconds with no skips. Measured application Pod self-healing: 3.160 seconds.
