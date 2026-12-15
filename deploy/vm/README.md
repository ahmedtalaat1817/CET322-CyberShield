# Ubuntu VM deployment

This branch reuses the approved app, five questions, frontend and schema unchanged.
Current verified environment: VMware, Ubuntu 26.04.1 LTS, user a14, host docker-host,
LAN address 192.168.18.130. The project brief is reported to name VirtualBox;
instructor acceptance of VMware has not been confirmed.

## Architecture

Windows browser -> Nginx :80 -> Waitress/Flask 127.0.0.1:5000
-> PostgreSQL 127.0.0.1:5432, all services inside one Ubuntu VM.

## Historical initial baseline on 2026-12-15 (then Ubuntu 24.04.5)

- GitHub SSH account: ahmedtalaat1817.
- Checkout: /home/a14/CET322-CyberShield, branch vm.
- Base commit: c3c505818b25a308691bc2eb5138ba578232a123.
- Python 3.12.3; Git 2.43.0; Nginx 1.24.0.
- Before deployment: Nginx active; PostgreSQL not installed.
- VM RAM 7889 MiB total, 1327 MiB used at one observed idle sample.
- Root filesystem 30 GiB, 15 GiB used, 14 GiB available (rounded by df).
- Python environment created; dependencies installed from requirements-dev.txt.
- Actual baseline test result: 43 passed, 7 PostgreSQL tests skipped.

## Reproduce

Use this existing checkout; do not clone again when it is already present.
For a new VM, clone branch vm from the approved private repository using an
SSH key authorized for ahmedtalaat1817, then run:

```bash
cd /home/a14/CET322-CyberShield
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
sudo python3 deploy/vm/provision.py
.venv/bin/python deploy/vm/check.py
```

The provisioning script refreshes apt metadata and installs PostgreSQL server
and client without a general OS upgrade. It creates a dedicated cybershield
DB, a NOLOGIN owner and a limited SELECT/INSERT application role. It runs the
existing schema.sql without editing it. A random database password is stored
only in /etc/cybershield/app.env (root:a14, 0640; directory 0750).
Never print, copy into reports or commit that file.

Existing Nginx configuration is backed up under /var/backups/cybershield
(root-only). The default site is retained; an additional server block matches
the VM IP and hostname. Flask uses Waitress under systemd as user a14.
Provisioning refuses to replace existing CyberShield roles, database or config;
a partial failure requires inspection rather than blind repeated execution.

## Operation and verification

```bash
systemctl status cybershield --no-pager
curl -f http://192.168.18.130/health/ready
.venv/bin/python deploy/vm/check.py
sudo -u postgres psql -d cybershield -c "SELECT id, score, total, created_at FROM quiz_results ORDER BY created_at;"
sudo systemctl restart cybershield
pg_lsclusters
```

After recording saved references and row counts, restart only the dedicated
PostgreSQL cluster shown by pg_lsclusters, then compare records again.
Do not restart unrelated workloads. Browser/DB persistence tests, screenshots,
and deployed service metrics are now recorded in docs/VM_HANDOVER_AR.md and
docs/vm-evidence/. See those files for actual tested scope and limitations. The test suite inserts synthetic result rows and never
stores frontend names.

## Files

- cybershield.service: systemd/Waitress service.
- nginx.conf: reverse proxy, app listens on loopback only.
- provision.py: privileged one-time setup, to be run interactively by the owner.
- check.py: loads private local config without printing secrets and executes
  the existing suite against real PostgreSQL.

No push, main changes, Docker, Kubernetes or Hybrid work is part of this step.

## Completed verification

Current OS is Ubuntu 26.04.1 LTS, different from the initial baseline.
PostgreSQL 18.7 is installed. All 50 tests passed without skips.
Windows Chrome displayed a saved 5/5 result. Six records survived both
service restarts and all six references were retrieved successfully.

Run the reviewed persistence check once with:

    sudo .venv/bin/python deploy/vm/verify_deployment.py

It preserves existing evidence and refuses blind repeats.
See ../../docs/VM_HANDOVER_AR.md for measurements and the complete report.

## Four-copy effort measurement (2026-12-16)

Run once with the existing private VM environment available:

    .venv/bin/python deploy/vm/measure_four_copies.py

Four additional temporary Waitress processes use loopback ports 5101-5104,
the same code, virtualenv and PostgreSQL DB. The original service stays live,
so peak total instances is five. This is not four VM installations or a load
balancer/HA test. No schema changes or database writes are performed.
After preparation, one command performs four launches with four port overrides;
zero new checkouts, virtualenvs, databases, Nginx configs or systemd units.
All four were HTTP-ready within 0.739 seconds; per-process times were
0.604, 0.631, 0.654 and 0.675 seconds. The preparation time was not separately
measured. Total measurement duration was 11.221 seconds including a 10-second
idle observation. Original service: 27 successful health checks, zero failures,
same PID 15434, zero restarts. Six existing rows remained unchanged.
All four processes were stopped and temporary ports verified closed.
Combined process RSS was 205112 KiB (200.30 MiB); shared pages may be counted
more than once. This is not unique physical RAM or systemd MemoryCurrent.
Evidence: ../../docs/vm-evidence/four-copies.json and os-release-20261216.txt.
