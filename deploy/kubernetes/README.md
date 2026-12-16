# CyberShield Kubernetes deployment

Ubuntu-only checkout: /home/a14/CET322-CyberShield-kubernetes.
Namespace cybershield; existing Minikube profile minikube.
Approved image cybershield-app:docker-stage2 is reused without rebuilding.
App Deployment has two replicas; PostgreSQL has one replica, ClusterIP Service
and a 1Gi PVC. App NodePort is 30100. Existing VM :80 and Docker :8080 stay separate.

Read docs/KUBERNETES_STUDY_GUIDE_AR.md for course sources, explanations and the
manual demo, and docs/KUBERNETES_HANDOVER_AR.md for actual results and limitations.

## Resume an existing deployment

```bash
minikube start -p minikube --keep-context
kubectl --context=minikube get nodes -o wide
kubectl --context=minikube -n cybershield get all,pvc
```

After boot, wait for actual Pod Ready conditions; Deployment status can briefly
retain old availability values. Do not delete or recreate the cluster or PVC.

Windows browser: http://192.168.18.130:8081/
Ubuntu NodePort: http://192.168.49.2:30100/
The LAN access uses an Ubuntu-only TCP relay. If it is not already listening:

```bash
python3 deploy/kubernetes/expose_nodeport.py
```

Keep that process running. A stopped Ubuntu session stops the relay. Its PID/log
are ignored local files. It is not an installed boot service.

## Manifests and secrets

Apply only postgres-config.yaml, postgres-pvc.yaml, postgres.yaml and webapp.yaml,
in that order, after namespace and real Secret creation. Never apply the entire
directory: postgres-secret.example.yaml contains fake placeholders.
Real secrets are created from ignored .local files using kubectl create secret
generic --from-file. Never publish actual secrets, even base64.

The five YAML files define ordinary configuration, example credentials, persistent
storage, the one database Deployment/Service, and the app Deployment/NodePort.
The ConfigMap includes the unchanged schema and non-secret bootstrap SQL script.
Disabling automatic ServiceAccount token mounting avoids a /run/secrets mount
collision; the app does not use Kubernetes API.

## Verification and manual demo

```bash
kubectl --context=minikube -n cybershield get pods -o wide -w
kubectl --context=minikube -n cybershield delete pod ACTUAL_APP_POD_NAME
kubectl --context=minikube -n cybershield scale deployment webapp-deployment --replicas=4
kubectl --context=minikube -n cybershield get endpointslices -l kubernetes.io/service-name=webapp-service
kubectl --context=minikube -n cybershield scale deployment webapp-deployment --replicas=2
```

Use actual project Pod names only. The study guide explains PostgreSQL Pod
replacement while retaining the PVC and exact commands for checking real SQL rows.
One database Pod can be temporarily unavailable during replacement. Local PVC
persistence is not database HA, backup or protection against losing the Node.

The original 50-test Job is preserved. Do not recreate it just to repeat evidence.
verify.py and measure_startup.py preserve their original results; resume_check.py
performs a smaller post-boot check without creating quiz results. It refuses to
overwrite its saved resume evidence. Application source and schema stay unchanged.
No Commit or Push is authorized until the owner's separate approval.
