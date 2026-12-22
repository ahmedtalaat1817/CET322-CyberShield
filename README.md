# CyberShield · Security Awareness Quiz

**CET322 Cloud Computing · One Service, Four Ways**

CyberShield grades five questions in Flask and can save anonymous attempts in PostgreSQL. The browser submits answers, and the server calculates the score. The current milestone covers local development and database persistence.

[Run locally](#first-run-without-a-database) · [API](#api) · [Database evidence](docs/database-evidence) · [Database handover](docs/DATABASE_HANDOVER.md) · [Documentation index](docs/INDEX.md)

![Quiz result saved by CyberShield](docs/database-evidence/gui-saved-result.png)

## Request flow

```mermaid
sequenceDiagram
    participant UI as Quiz browser
    participant API as Flask
    participant DB as PostgreSQL
    UI->>API: GET /api/questions
    API-->>UI: Five questions without answer keys
    UI->>API: POST /api/results
    API->>API: Validate answers and calculate score
    alt Storage enabled and working
        API->>DB: Insert anonymous result
        DB-->>API: Commit succeeds
        API-->>UI: 201 with score, ID and saved=true
    else Storage disabled or unavailable
        API-->>UI: 200 with score and saved=false
    end
```

The [browser](static/app.js), [Flask routes](app.py), [grading logic](questions.py) and [database schema](schema.sql) are separate parts of the same application. For the current classroom question set, the correct option is A for every question.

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

Docker, Kubernetes and VM or hybrid deployment are separate course milestones. See the vm, docker, kubernetes and hybrid branches for the subsequent deployment milestones. The evidence above covers the local Flask and PostgreSQL setup only.
