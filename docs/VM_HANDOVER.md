# Stage 1 — Virtual machine deployment
December 15–16, 2026. VMware Ubuntu 26.04.1 LTS (initial observation 24.04.5), kernel 7.0.0-42-generic; Python 3.12.3, Git 2.43.0, Nginx 1.24.0, PostgreSQL 18.7. The approved course brief specifies VirtualBox; acceptance of VMware was not independently confirmed. The original VM deployment was subsequently approved and committed as 65b6633.
The application runs through Nginx on port 80, Waitress/Flask on loopback 5000 and PostgreSQL on loopback 5432. systemd manages the application. The same source, schema and requirements are retained. Dedicated NOLOGIN owner and limited SELECT/INSERT app role use private randomized credentials. No personal data is stored; access is LAN HTTP.
Provisioning, service and proxy files reside in deploy/vm; check.py runs the test suite and verify_deployment.py records persistence and resources. The prior Nginx configuration was backed up in /var/backups/cybershield/20261215T214903Z. The database directory is /var/lib/postgresql/18/main.
## Actual results
43 tests passed and 7 skipped before PostgreSQL; all 50 passed in 0.55s afterwards. The original baseline ran in 0.33s. Browser navigation, answer retention, timer, grading, and saving worked (5/5, 100%). Six SQL rows were retained across both application and database restart and retrieved successfully. Stopping the app gave Nginx HTTP 502 until it restarted. Time-expiry browser test was not repeated; incomplete submissions passed server/database checks. Initial systemd dependency error disappeared once PostgreSQL was installed. Repeating verification intentionally refuses to overwrite evidence.
| Metric | Recorded result |
|---|---|
| App start/restart to ready | 0.233 / 0.251 s |
| PostgreSQL restart | 2.350 s |
| App/Nginx/PostgreSQL memory | 29.48 / 5.79 / 25.33 MiB |
| VM memory | 1564 of 7889 MiB |
| Checkout / PG cluster | 51 / 63 MiB |
| Disk | 30 GiB total, 15 used, 14 available |
| Four additional copies | 0.739 s; one command; four port overrides |
Four additional processes used ports 5101–5104, shared the code, environment and DB, passed 27 health checks, retained the six rows and stopped. Combined RSS 205112 KiB includes shared pages. The startup and memory observations are single samples after 10s idle. No claim of node-level redundancy. Original verification, images and SQL are in [vm-evidence](vm-evidence/verification.json).

## Recorded commands, outputs and diagrams

```mermaid
flowchart LR
    W["Windows browser"] -->|"LAN HTTP :80"| N["Nginx"]
    subgraph VM["Ubuntu VM — VMware"]
        N -->|"127.0.0.1:5000"| F["Waitress + Flask / systemd"]
        F -->|"127.0.0.1:5432"| P[("PostgreSQL / cybershield")]
    end
```

```bash
git ls-remote --heads git@github.com:ahmedtalaat1817/CET322-CyberShield.git
git clone --branch vm --single-branch git@github.com:ahmedtalaat1817/CET322-CyberShield.git /home/a14/CET322-CyberShield
cd /home/a14/CET322-CyberShield
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
sudo python3 deploy/vm/provision.py
.venv/bin/python deploy/vm/check.py
sudo .venv/bin/python deploy/vm/verify_deployment.py
systemctl is-active cybershield nginx postgresql@18-main
curl -fsS http://192.168.18.130/health/ready
pg_lsclusters
ss -ltn
python3 -m py_compile deploy/vm/provision.py deploy/vm/check.py deploy/vm/verify_deployment.py
systemd-analyze verify deploy/vm/cybershield.service
git diff --exit-code HEAD -- app.py questions.py schema.sql static templates tests requirements.txt requirements-dev.txt
```

## Additional recorded verification details

Before PostgreSQL integration: 43 passed, 7 skipped in 0.33 seconds. After integration: 50 passed, no skips, in 0.55 seconds.
