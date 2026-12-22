# CyberShield — demonstration guide
Discussion scheduled for December 23, 2026 at 13:00. Execute the command blocks below in Ubuntu. Start the existing Minikube profile, restore relays with resume.py, and verify Node Ready. Open the four URLs: http://192.168.18.130/, http://192.168.18.130:8080/, http://192.168.18.130:8081/, http://192.168.18.130:8082/.
Stage 1: show Nginx, Flask and PostgreSQL active, then query the original database. Stage 2: show separate healthy containers, Docker network, volume and SQL. Stage 3: show two application replicas, Service, PVC and demonstrate the quiz. Stage 4: show independent namespace, configuration and Secret metadata, never its values. The bridge IP 192.168.49.1:15432 reaches the original loopback database through the node-filtered relay. Submit a Hybrid quiz and show its result using Stage 1 SQL.
Watch the Hybrid Pods in one terminal; in another delete an actual application Pod and observe replacement. Scale to four using a single command, verify the endpoints and restore two. Repeat SELECT to prove persistence. References: course project p3, slides 6–7, Lecture 5 pp25–31, Study Guide p14, Lab5 pp6–9. Namespace/context/relay and EndpointSlice inspection are project-specific additions. Explain the single node/shared database limitations; the same app image is used throughout.

## Recorded commands, outputs and diagrams

```bash
hostname
minikube status
minikube start -p minikube --keep-context
cd /home/a14/CET322-CyberShield-hybrid
python3 deploy/hybrid/resume.py
kubectl --context=minikube get node
```

```bash
systemctl is-active nginx cybershield postgresql@18-main
curl http://192.168.18.130/health/ready
sudo -u postgres psql -d cybershield -c "SELECT id,score,total,created_at FROM quiz_results ORDER BY created_at DESC;"
```

```bash
cd /home/a14/CET322-CyberShield-docker
docker compose ps
docker network inspect cybershield_docker_net
docker volume ls
docker compose exec -T db psql -U cybershield_admin -d cybershield -c "SELECT count(*) FROM quiz_results;"
```

```bash
kubectl --context=minikube -n cybershield get all,pvc
kubectl --context=minikube -n cybershield describe service webapp-service
kubectl --context=minikube -n cybershield get pod -o wide
```

```bash
kubectl --context=minikube -n cybershield-hybrid get all
kubectl --context=minikube -n cybershield-hybrid get configmap
kubectl --context=minikube -n cybershield-hybrid get secret
ss -ltn
```

```bash
kubectl --context=minikube -n cybershield-hybrid get pod -o wide -w
```

```bash
kubectl --context=minikube -n cybershield-hybrid delete pod ACTUAL_POD_NAME
kubectl --context=minikube -n cybershield-hybrid scale deployment webapp-deployment --replicas=4
kubectl --context=minikube -n cybershield-hybrid get pod -o wide
kubectl --context=minikube -n cybershield-hybrid get endpointslices -l kubernetes.io/service-name=webapp-service
kubectl --context=minikube -n cybershield-hybrid scale deployment webapp-deployment --replicas=2
```

## Database connection detail

The original VM database remains on 127.0.0.1:5432. The relay exposes the restricted bridge endpoint 192.168.49.1:15432.
