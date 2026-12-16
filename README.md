# CET322-CyberShield
CyberShield - Security Awareness Quiz | CET322 Cloud Computing | One Service, Four Ways.

A five-question cybersecurity awareness exam for CET322. The approved
HTML/CSS/JavaScript GUI, Python Flask backend and real PostgreSQL persistence
are integrated locally. Correct answers remain option A as requested.

## Current local setup

- PostgreSQL 17.12 portable binaries, verified against the publisher SHA-256.
- Dedicated database: `cybershield`, listening only on `127.0.0.1:55432`.
- App role: `cybershield_app`, allowed CONNECT, schema USAGE, table SELECT/INSERT.
- Separate setup administrator and non-login owner; Flask uses neither.
- One unchanged table: `quiz_results(id UUID PRIMARY KEY, score SMALLINT,
  total SMALLINT, created_at TIMESTAMPTZ)` with the original constraints.
- No names or personal information are sent to Flask or stored in PostgreSQL.
- Runtime, data, generated credentials and download archive are under `.local/`,
  already excluded by `.gitignore`. No Windows service or global PATH change.

## Start after restarting the computer (PowerShell)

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

`scripts/local_postgres.py setup` initializes only this project's private cluster
when verified binaries are present, generates passwords, configures SCRAM and
loopback-only access, creates the dedicated roles/database, executes the original
schema as the owner, then grants only SELECT/INSERT to the app role. An existing
completed setup is preserved. It does not modify databases for other projects.

Use the project setup script for schema creation. The app account intentionally
cannot run schema creation or migrations. The older Flask init-db command is
retained but is not needed or used with this restricted account.

For another machine, obtain the Windows x64 archive from the official EDB binaries
page, verify its publisher checksum, and extract bin/lib/share into
`.local/postgresql/runtime/pgsql/` before running setup. The current archive's
version and SHA-256 are recorded in docs/DATABASE_HANDOVER_AR.md. Runtime assets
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

For browser integration tests, keep Flask running, use an installed Microsoft Edge
and a local Playwright package:

```powershell
$env:PLAYWRIGHT_PATH = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\playwright"
.\.venv\Scripts\python.exe scripts/run_local.py browser
```

Success responses come from actual Flask and PostgreSQL, with API retrieval checks.
The older GUI-stage smoke scripts are preserved historical checks; the current
integration suite is tests/backend-browser.cjs. See tests/test_postgresql.py for
real role permissions, schema, storage, constraints and independent-attempt checks.

## Evidence and stage boundary

See [Arabic database report and teaching notes](docs/DATABASE_HANDOVER_AR.md) and
`docs/database-evidence/`. Screenshots of SQL output are transparent captures of
actual psql transcripts, not mock data or a claim of using pgAdmin.

The full suite passed 50 tests, including the formerly skipped real PostgreSQL
test. The same 12 rows survived both Flask and PostgreSQL restarts unchanged;
7 browser-created attempts matched direct SELECT and API retrieval. A final test
rerun added 5 more valid synthetic rows (17 total at handover).

Await Ahmed and the Project Manager's approval before Docker. No Docker,
Kubernetes, VM/hybrid implementation, push, publication or invitations were done.
The local portable setup is not evidence of those deployment rubric items.


## Kubernetes deployment

This branch adds an Ubuntu-only Kubernetes deployment, independent from the
unchanged VM :80 and Docker :8080 services. App: http://192.168.18.130:8081/.
See [deployment instructions](deploy/kubernetes/README.md),
[Arabic handover](docs/KUBERNETES_HANDOVER_AR.md),
[Arabic study guide and manual demo](docs/KUBERNETES_STUDY_GUIDE_AR.md), and
[post-reboot verification](docs/kubernetes-evidence/resume-20261216.json).
The earlier stage-boundary text describes the historical base application.
Commit and push still require owner approval.
