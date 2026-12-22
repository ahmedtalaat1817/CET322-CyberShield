# Stage 2 — Docker deployment
December 16, 2026. Ubuntu 26.04.1 on VMware; Docker 29.1.3, Compose 2.40.3, Python in image 3.12.16 and PostgreSQL 18.7. The stage was approved and committed as 3914919. The independent branch began at c3c5058.
The app image cybershield-app:docker-stage2 uses python:3.12-slim-bookworm, with a non-root UID 10001. The database image postgres:18.7-bookworm runs separately on cybershield_docker_net. The app publishes port 8080; DB is private, uses a limited application role and named volume cybershield_docker_pgdata mounted at /var/lib/postgresql (PGDATA /var/lib/postgresql/18/docker). The original source and schema are unchanged. Compose reads independent local secrets; host directories are 0700 and mounted files 0444. No credentials appear in image metadata or reports.
Dockerfile builds runtime/test stages, compose.yaml declares services, .dockerignore restricts context, entrypoint.py configures DATABASE_URL, init-db.sh provisions the roles/schema, prepare.py creates secrets, capture_baseline.py and verify.py capture resource and persistence evidence.
## Actual tests and metrics
50 tests passed without skips in 0.72s. Windows Chrome produced a saved 5/5 result. Real HTTP cases 5/5, 0/5, 3/5, 2/5 and unanswered 0/5 returned 201 and saved=true; invalid input returned 400 without row changes. Network DNS resolved db; actual DB server was 172.18.0.2 with the app role. Final round retained all 16 rows, volume and container identities across restarts; 16/16 references were retrieved. App stop made port 8080 unavailable; VM remained ready. Four additional containers read the same database and then exited 0. Initial SIGTERM exit 137 was resolved with Dockerfile STOPSIGNAL SIGINT. Both rounds are preserved. VM retained six rows and PID 15434, zero restarts; existing Minikube and hello-world resources remained intact.
| Metric | Final observation |
|---|---|
| App start to ready | 3.984 s |
| App/DB restart to ready | 1.236 s |
| App / DB idle memory | 32.81 / 24.18 MiB |
| App / DB / test image listing | 212 / 656 / 231 MB |
| App / DB inspect size | 51746644 / 163657131 bytes |
| PG volume | 64192 KiB (62.69 MiB) |
| Host memory / available disk | 1711 of 7889 MiB / 13 GiB |
| Four additional copies | 2.152 s, one command |
Four copies used 32.24, 32.24, 32.47 and 32.01 MiB; 19 sampled health checks succeeded. Total peak app count was five. Measurements are single 10-second idle samples; initial image download/build time was not measured. Docker warned about optional buildx/Bake; existing Docker succeeded without additional installation. Image sizes are different views of shared layers; no unique disk sum. No host reboot, DB container recreation, disk loss, backup recovery or full browser timeout was tested. See [final evidence](docker-evidence/final/verification.json) and [initial evidence](docker-evidence/verification.json).

## Recorded commands, outputs and diagrams

```mermaid
flowchart LR
    W["Windows Chrome"] -->|"VM IP :8080"| A["app container / Waitress + Flask :5000"]
    subgraph U["Ubuntu VM / VMware — docker-host"]
        subgraph D["cybershield_docker_net"]
            A -->|"db:5432"| P["PostgreSQL container"]
        end
        P --> V[("cybershield_docker_pgdata")]
        N["Existing VM Nginx :80"] --> F["Existing VM Flask :5000"]
        F --> Q[("Existing VM PostgreSQL :5432")]
    end
```

```bash
hostname
cat /etc/os-release
docker version
docker compose version
docker ps -a
docker image ls
docker network ls
docker volume ls
git clone --branch docker --single-branch git@github.com:ahmedtalaat1817/CET322-CyberShield.git /home/a14/CET322-CyberShield-docker
cd /home/a14/CET322-CyberShield-docker
python3 deploy/docker/prepare.py
/home/a14/CET322-CyberShield/.venv/bin/python deploy/docker/capture_baseline.py
COMPOSE_BAKE=false docker compose build app
docker compose up -d --wait --wait-timeout 120 app db
COMPOSE_BAKE=false docker compose --profile test build tests
docker compose --profile test run --rm --no-deps tests
python3 deploy/docker/verify.py
docker compose --profile scale up -d --no-deps --scale copy=4 copy
docker compose --profile scale stop copy
DOCKER_EVIDENCE_DIR=docs/docker-evidence/final python3 deploy/docker/verify.py
```

## Additional recorded verification details

Browser URL: http://192.168.18.130:8080/. Ubuntu 26.04.1 LTS, host docker-host, user a14, kernel 7.0.0-42-generic. The 50 tests passed against real PostgreSQL in 0.72 seconds with no skips.
