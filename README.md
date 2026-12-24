# CyberShield | One Service, Four Ways

[![Python tests](https://github.com/ahmedtalaat1817/CET322-CyberShield/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/ahmedtalaat1817/CET322-CyberShield/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB)
![Flask](https://img.shields.io/badge/Flask-Backend-000000)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1)
![Docker](https://img.shields.io/badge/Docker-Containers-2496ED)
![Kubernetes](https://img.shields.io/badge/Kubernetes-Orchestration-326CE5)

**A security awareness quiz deployed across four infrastructure models.**

CET322 — Introduction to Cloud Computing · SUTech · Cybersecurity track

CyberShield is a compact full-stack application that presents a five-question security awareness quiz, grades answers on a Python Flask server, and stores anonymous scores in PostgreSQL. The same application and database schema are used throughout the project. The academic focus is deployment, persistence, scaling, recovery and measured trade-offs rather than application feature count.

**Highlights:** 4 deployment models · 50 tests in the full suite · persistent anonymous results · measured scaling and recovery.

[Deployment portfolio](#deployment-portfolio) · [Performance comparison](#performance-comparison) · [My contribution](#my-contribution) · [Run locally](#local-development-optional)

![CyberShield quiz result](docs/database-evidence/gui-saved-result.png)

## Deployment portfolio

All four models were implemented and demonstrated in an Ubuntu VM on VMware. The addresses below are **private lab endpoints**, not public hosting links.

| Model | Architecture | Lab port | Documentation and evidence |
|---|---|---:|---|
| **1. Virtual machine** | Nginx → Flask/Waitress → native PostgreSQL | 80 | [Branch](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/vm) · [Setup](https://github.com/ahmedtalaat1817/CET322-CyberShield/blob/vm/deploy/vm/README.md) · [Evidence](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/vm/docs/vm-evidence) |
| **2. Docker** | App and PostgreSQL containers, Docker network, named volume | 8080 | [Branch](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/docker) · [Setup](https://github.com/ahmedtalaat1817/CET322-CyberShield/blob/docker/deploy/docker/README.md) · [Evidence](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/docker/docs/docker-evidence) |
| **3. Kubernetes** | Minikube Deployment with two replicas, Service and PostgreSQL PVC | 8081 | [Branch](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/kubernetes) · [Setup](https://github.com/ahmedtalaat1817/CET322-CyberShield/blob/kubernetes/deploy/kubernetes/README.md) · [Evidence](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/kubernetes/docs/kubernetes-evidence) |
| **4. Hybrid** | Kubernetes app replicas reuse the Docker image and connect to PostgreSQL on the VM | 8082 | [Branch](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/hybrid) · [Setup](https://github.com/ahmedtalaat1817/CET322-CyberShield/blob/hybrid/deploy/hybrid/README.md) · [Evidence](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/hybrid/docs/hybrid-evidence) |

## System architecture

```mermaid
flowchart LR
  Browser["Browser"]
  subgraph Ubuntu["Ubuntu VM on VMware"]
    N["Nginx :80"] --> A["Flask / Waitress"]
    A --> VDB[("Native PostgreSQL")]
    DA["Docker app :8080"] --> DDB[("PostgreSQL + volume")]
    subgraph K["Minikube"]
      KA["Kubernetes app replicas"] --> KDB[("PostgreSQL + PVC")]
      HA["Hybrid app replicas"]
    end
    HA --> R["Restricted bridge relay"]
    R --> VDB
  end
  Browser --> N
  Browser --> DA
  Browser -->|"8081 via relay and Service"| KA
  Browser -->|"8082 via relay and Service"| HA
```

The hybrid model deliberately keeps the existing VM database, rather than deploying a new database inside its namespace. The local relay restricts access at the Minikube node level. Neither the database nor the quiz is exposed publicly.

## Verified results

- VM, Docker and Kubernetes: 50 application tests passed in each stage, including PostgreSQL integration checks.
- Native VM persistence, Docker named-volume persistence and Kubernetes PVC persistence were tested.
- Hybrid: two application replicas scaled to four in 3.678 s; application Pod replacement took 3.640 s, with zero unsuccessful responses among 19 HTTP samples during the replacement test.
- All four endpoints were reported ready at final technical handover on December 22, 2026.

These are observed local-lab results, not production availability guarantees. Startup definitions, memory scopes, storage accounting and scaling baselines differ across deployment models. See the [four-way measurement table and its limitations](https://github.com/ahmedtalaat1817/CET322-CyberShield/blob/hybrid/docs/MASTER_HANDOVER.md) and [live demonstration guide](https://github.com/ahmedtalaat1817/CET322-CyberShield/blob/hybrid/docs/DEMO_GUIDE.md).

## Performance comparison

Recorded observations from the December 22, 2026 lab handover, using the same service on four infrastructure models.

| Metric | VM | Docker | Kubernetes | Hybrid |
|---|---|---|---|---|
| App startup | 0.233 s | 3.984 s | 3.028 s | 3.484 s |
| App idle memory | 29.48 MiB (systemd) | 32.81 MiB (Docker stats) | 32.85 + 33.41 MiB (two Pods) | 51.84 + 33.34 MiB (two Pods) |
| Scaling observation | 0.739 s (four additional copies) | 2.152 s (four additional copies) | 3.093 s (four total replicas) | 3.678 s (four total replicas) |
| Failure observation | Nginx 502 | Connection unavailable | 3.160 s recovery; 0/30 failed HTTP samples | 3.640 s recovery; 0/19 failed HTTP samples |
| Persistent storage | Native PostgreSQL cluster | Named Docker volume | PostgreSQL PVC | Reused VM PostgreSQL |

**Measurement limitations:** startup conditions, memory measurement scopes and scaling baselines were different. These are individual laboratory observations, not a standardized performance benchmark or a production SLA. The zero-failure samples are limited observations during the recorded replacement tests. See the [complete evidence and disk measurements](https://github.com/ahmedtalaat1817/CET322-CyberShield/blob/hybrid/docs/MASTER_HANDOVER.md).

### Screenshots from the actual deployments

[VM saved result](https://github.com/ahmedtalaat1817/CET322-CyberShield/blob/vm/docs/vm-evidence/saved-result-5-of-5.jpg) · [Docker saved result](https://github.com/ahmedtalaat1817/CET322-CyberShield/blob/docker/docs/docker-evidence/saved-result-5-of-5.jpg) · [Kubernetes saved result](https://github.com/ahmedtalaat1817/CET322-CyberShield/blob/kubernetes/docs/kubernetes-evidence/saved-result-5-of-5.jpg) · [Hybrid saved result](https://github.com/ahmedtalaat1817/CET322-CyberShield/blob/hybrid/docs/hybrid-evidence/saved-result.jpg)

## Technology and design

**Application:** HTML, CSS, JavaScript, Python, Flask, Waitress, PostgreSQL and Psycopg.  
**Infrastructure:** Ubuntu, VMware, Nginx, Docker, Docker Compose, Minikube and Kubernetes.  
**Verification:** pytest, actual HTTP/API and SQL checks, browser tests and recorded persistence/recovery observations.

Answers are validated and graded on the server. PostgreSQL receives anonymous scores, not student names. The app uses parameterized SQL, narrowly scoped database privileges and runtime credentials kept out of Git. This is an educational demo with a fixed question set and a browser-side timer, not an authentication system or a production exam platform.

## My contribution

**Ahmed Ehab Talaat — Team Leader**

- Coordinated project planning, team responsibilities and checkpoint preparation.
- Contributed to application architecture and integration decisions, including the Flask service, PostgreSQL persistence and the four deployment models.
- Coordinated technical verification, evidence collection and the project handover.

CyberShield is a collaborative university project. The implementation and deployment results are a team achievement, not an individual claim of sole authorship.

## Continuous integration

The [Python tests workflow](https://github.com/ahmedtalaat1817/CET322-CyberShield/actions/workflows/tests.yml) runs on pushes to and pull requests targeting `main`. It installs the pinned dependencies and provisions a disposable PostgreSQL 17 database with a restricted application role, exercising both the application and database integration tests. CI credentials are test-only and have no connection to the original lab deployment. The four infrastructure deployments are documented separately and are not redeployed by this workflow.

## Repository navigation

- `main` holds the shared application baseline.
- `vm`, `docker`, `kubernetes` and `hybrid` hold the individual deployment instructions, configuration, handovers and evidence.
- [Application documentation](docs/INDEX.md) · [Database handover](docs/DATABASE_HANDOVER.md) · [API implementation](app.py) · [Schema](schema.sql)

Dated handovers document the state at the time of each measurement. An earlier note about an incomplete or unpublished stage is historical, not the current project status.

## Local development (optional)

**Quick start on Linux/macOS (grading-only mode):**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m pytest -q
python app.py
```

Open http://127.0.0.1:5000/. Without a configured database, grading runs without saving results and seven database integration tests are skipped.

The following historical Windows-local setup is useful for reproducing the shared baseline. For the four assessed Ubuntu deployments, follow the branch-specific instructions above.

<details>
<summary>Expand original local development, database, API and testing instructions</summary>

## First run without a database

In a fresh checkout on Windows, use PowerShell from the repository root. This starts the quiz in grading-only mode. Leave the storage variables unset for this first run.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe app.py
```

Open [the quiz](http://127.0.0.1:5000/) and [readiness check](http://127.0.0.1:5000/health/ready). With storage disabled, the readiness response reports `storage=disabled`. Stop the server with Ctrl+C before switching modes.

For saved results on a new machine, follow [initial provisioning](#initial-provisioning-and-reproduction) first. For an existing installation, use the restart instructions below.

## Local PostgreSQL configuration

- PostgreSQL 17.12 portable binaries, verified against the publisher SHA-256.
- Dedicated database: `cybershield`, listening only on `127.0.0.1:55432`.
- App role: `cybershield_app`, allowed CONNECT, schema USAGE, table SELECT/INSERT.
- Separate setup administrator and non-login owner; Flask uses neither.
- One unchanged table: `quiz_results(id UUID PRIMARY KEY, score SMALLINT,
  total SMALLINT, created_at TIMESTAMPTZ)` with the original constraints.
- No names or personal information are sent to Flask or stored in PostgreSQL.
- Runtime, data, generated credentials and download archive are under `.local/`,
  already excluded by `.gitignore`. No Windows service or global PATH change.

## Restart a configured installation

From this folder, using the existing project-local virtual environment:

```powershell
.\.venv\Scripts\python.exe scripts/local_postgres.py start
.\.venv\Scripts\python.exe scripts/run_local.py app
```

Open http://127.0.0.1:5000/?phase=database-review . If PostgreSQL is already
running, use `status` rather than a second `start`. Stop Flask with Ctrl+C.
Stop PostgreSQL cleanly with:

```powershell
.\.venv\Scripts\python.exe scripts/local_postgres.py stop
```

`restart` performs a clean `pg_ctl` fast shutdown followed by startup; it does
not remove the data directory. Never delete the directory to restart the server.

The local launcher supplies DATABASE_URL and RESULT_STORAGE=postgresql through
the child environment. Passwords are generated in a private, ignored credentials
file; they are not command arguments or source literals. `.env.example` contains
placeholders only and is not loaded automatically.

For grading-only operation without storage, `python app.py` retains the default
RESULT_STORAGE=disabled unless explicitly overridden in the environment.

## Initial provisioning and reproduction

Obtain the Windows x64 archive from the official EDB binaries page, verify its publisher checksum, and extract bin/lib/share into `.local/postgresql/runtime/pgsql/`. See the [database handover](docs/DATABASE_HANDOVER.md) for the recorded version and checksum.

`scripts/local_postgres.py setup` initializes only this project's private cluster
when verified binaries are present, generates passwords, configures SCRAM and
loopback-only access, creates the dedicated roles/database, executes the original
schema as the owner, then grants only SELECT/INSERT to the app role. An existing
completed setup is preserved. It does not modify databases for other projects.

After placing the verified binaries in the runtime directory, run the setup command from the repository root.

```powershell
.\.venv\Scripts\python.exe scripts/local_postgres.py setup
.\.venv\Scripts\python.exe scripts/local_postgres.py status
```

Use the project setup script for schema creation. The app account intentionally
cannot run schema creation or migrations. The older Flask init-db command is
retained but is not needed or used with this restricted account.

Runtime assets
and local credentials are not portable source artifacts and should not be committed.

## API

| Endpoint | Behavior |
| --- | --- |
| `GET /api/questions` | Original five questions, four choices, no answer keys |
| `POST /api/results` | Validate and grade, commit result, return score/total/percentage/id/date and saved=true (HTTP 201) |
| `GET /api/results/<uuid>` | Retrieve saved anonymous result; GUI lookup remains removed |
| `GET /health/live` | Process liveness |
| `GET /health/ready` | PostgreSQL/table readiness when storage enabled |

Example partial submission: `{"answers":{"phishing":0,"passwords":0}}`.
It scores 2/5 and 40%; omitted questions count as incorrect. Empty answers score 0/5.
Only `answers` is accepted, with known question IDs and integer choices 0–3.
Invalid input returns 400; non-JSON 415; bodies over 4096 bytes 413.
Names and client-supplied scores are rejected. The browser timer is not a separate
server-enforced timing/session system; no login/admin feature was added.

Storage success is returned only after the connection context commits. If a future
storage outage occurs, real grading still works and the response explicitly says
saved=false/storage=unavailable. No demo or fabricated score is substituted.

## Tests and inspection

```powershell
.\.venv\Scripts\python.exe scripts/run_local.py tests
.\.venv\Scripts\python.exe scripts/local_postgres.py inspect
```

The full test launcher sets RUN_POSTGRES_TESTS=1 and TEST_DATABASE_URL privately.
It uses this project's dedicated synthetic-data database and app role. Tests append
anonymous result rows; they do not clear existing data or alter schema. Constraint
and duplicate-key tests roll back their attempted writes.

For browser integration tests, keep Flask running and use Microsoft Edge with a local Playwright package.

```powershell
# Use the Playwright package installed in this project or set PLAYWRIGHT_PATH to its location.
.\.venv\Scripts\python.exe scripts/run_local.py browser
```

Success responses come from actual Flask and PostgreSQL, with API retrieval checks.
The older GUI-stage smoke scripts are preserved historical checks; the current
integration suite is tests/backend-browser.cjs. See tests/test_postgresql.py for
real role permissions, schema, storage, constraints and independent-attempt checks.

## Evidence and stage boundary

See [Database report and teaching notes](docs/DATABASE_HANDOVER.md) and
`docs/database-evidence/`. Screenshots of SQL output are transparent captures of
actual psql transcripts, not mock data or a claim of using pgAdmin.

At the database handover, the full suite passed 50 tests, including the formerly skipped real PostgreSQL
test. The same 12 rows survived both Flask and PostgreSQL restarts unchanged;
7 browser-created attempts matched direct SELECT and API retrieval. A final test
rerun added 5 more valid synthetic rows (17 total at handover).

| Evidence | What to compare |
| --- | --- |
| [Before restart](docs/database-evidence/before-restarts.png) | Baseline result rows |
| [After Flask restart](docs/database-evidence/after-flask-restart.json) | Saved results returned after restarting the app |
| [After PostgreSQL restart](docs/database-evidence/after-postgres-restart.png) | Results retained across the database restart |
| [Final SQL capture](docs/database-evidence/final-select.png) | Final query output at handover |

</details>
