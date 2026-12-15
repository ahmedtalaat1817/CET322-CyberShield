# CyberShield Docker deployment

All runtime work is inside Ubuntu on VMware (docker-host, 192.168.18.130).
The independent checkout is /home/a14/CET322-CyberShield-docker on branch docker.
The original VM checkout /home/a14/CET322-CyberShield stays on branch vm.
The app source, five questions, grading logic, GUI, requirements and schema are unchanged.

## Architecture

Windows browser -> 192.168.18.130:8080 -> app (Waitress/Flask :5000)
-> db:5432 on cybershield_docker_net -> cybershield_docker_pgdata named volume.
The DB publishes no host port. The VM's Nginx :80 and PostgreSQL :5432 are separate.

## Reproduce on the approved VM

Do not duplicate an existing checkout. Inspect hostname, /etc/os-release, Docker
resources and port 8080 first. For a new checkout of this branch:

```bash
git clone --branch docker --single-branch git@github.com:ahmedtalaat1817/CET322-CyberShield.git /home/a14/CET322-CyberShield-docker
cd /home/a14/CET322-CyberShield-docker
python3 deploy/docker/prepare.py
/home/a14/CET322-CyberShield/.venv/bin/python deploy/docker/capture_baseline.py
COMPOSE_BAKE=false docker compose build app
docker compose up -d --wait --wait-timeout 120 app db
docker compose ps
curl -f http://192.168.18.130:8080/health/ready
```

The baseline helper is specific to this existing VM stage and uses its Python
environment read-only to compare the original service and rows. It must run
before creating Docker-stage resources and never overwrites a saved baseline.
This deployment does not install anything on Windows or change the VM service.

## Tests and evidence

```bash
COMPOSE_BAKE=false docker compose --profile test build tests
docker compose --profile test run --rm --no-deps tests
python3 deploy/docker/verify.py
```

The test image is separate from the runtime image and executes the existing tests
against the real db service. Test rows contain synthetic scores/references only.
The verification script tests real HTTP scoring and validation, records actual SQL
rows, restarts only this project's app/db containers, checks persistence, measures
startup and idle memory, temporarily stops the app, and runs four extra app copies.
It compares the original VM's service PID/rows and all pre-existing Docker resources.
Evidence is written to docs/docker-evidence; existing evidence is never overwritten.
A reviewed second run can use DOCKER_EVIDENCE_DIR with a fresh evidence directory.
Never run verification concurrently with other quiz submissions when comparing row equality.

## Four-copy effort

```bash
docker compose --profile scale up -d --no-deps --scale copy=4 copy
docker compose --profile scale ps
docker compose --profile scale stop copy
```

This starts FOUR ADDITIONAL containers; five app containers exist at peak including
the published main app. Copies use loopback-only dynamically assigned host ports,
the existing image/network/DB/volume, and no new VM installations. There is no load
balancer or automatic traffic distribution. Stopped copies are retained.
Preparation time is not separately measured; one command performs the launch.

## Files and concepts

- Dockerfile: recipe for the Python runtime, dependencies, approved app and
  non-root UID 10001. The test stage adds pytest/tests; the runtime stage does not.
- Image: reusable built artifact cybershield-app:docker-stage2.
- Container: a running instance of an image. app and db are separate containers.
- Network: the Docker bridge cybershield_docker_net provides service DNS name db.
- Volume: cybershield_docker_pgdata stores PG18 data outside the container's writable layer.
- Compose: compose.yaml declares the services, health checks, mounts and startup order.
- entrypoint.py: deployment adapter constructs DATABASE_URL from a mounted secret;
  application files are unchanged. The application never uses the bootstrap admin.
- init-db.sh: first-start provisioning only. Creates a NOLOGIN owner and a separate
  limited SELECT/INSERT application role, and executes unchanged schema.sql.
- prepare.py: creates independent random admin/app secrets, preserving existing files.
- capture_baseline.py and verify.py: reproducible safety baseline and real checks.

## Secrets and persistence

Secrets are host files under .local/docker-secrets, excluded by both Git and the
whitelisted Docker build context. Compose bind-mounts only the granted secret files.
The app receives no real password in Docker's configured environment or build args.
The secret's host parent directories are mode 0700. Secret files are mode 0444 so
UID 10001 can read the bind mount; host directory permissions prevent ordinary
other users from traversing the host path. Root/Docker administrators remain trusted.
Local Compose secrets are not an encrypted secret vault; retain local files privately.

PG18 uses a named volume mounted at /var/lib/postgresql (data under 18/docker).
Initialization scripts run only on an empty volume. Never delete the volume or
replace secrets for an initialized database. Never run prune or down -v.
The recorded test verifies restart persistence, not host reboot or disk-loss recovery.

## Shutdown and retained resources

STOPSIGNAL SIGINT allows Waitress running as container PID 1 to exit cleanly.
Initial SIGTERM-based stops reached Docker's timeout; both attempts are retained
in evidence. The final verification records graceful zero exit codes for all copies.
To stop this stage only, use docker compose stop app db; restart with
docker compose up -d --wait app db. Do not stop Docker itself or the VM services.
No pre-existing containers, images, networks or volumes are removed.

## References

- [PostgreSQL official image and PG18 volume layout](https://hub.docker.com/_/postgres)
- [Compose secrets](https://docs.docker.com/compose/how-tos/use-secrets/)
- [Compose startup and health checks](https://docs.docker.com/compose/how-tos/startup-order/)

See ../../docs/DOCKER_HANDOVER_AR.md and ../../docs/docker-evidence/final/verification.json
for final actual results, limitations and measurements. No commit/push is authorized yet.
