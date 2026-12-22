# PostgreSQL integration report — December 13, 2026

## Outcome
The local Windows baseline integrated the approved interface, Flask grading and actual PostgreSQL 17.12 storage. The dedicated cybershield database listened on 127.0.0.1:55432 with no personal data. The portable archive was checked against the publisher checksum. Sources: [PostgreSQL Windows downloads](https://www.postgresql.org/download/windows/), [EDB binaries](https://www.enterprisedb.com/download-postgresql-binaries), [archive checksum](https://get.enterprisedb.com/postgresql/postgresql-17.12-4-windows-x64-binaries.zip.sha256), [pg_ctl](https://www.postgresql.org/docs/17/app-pg-ctl.html).

## Schema and authorization
quiz_results contains id UUID PRIMARY KEY, score SMALLINT NOT NULL, total SMALLINT NOT NULL and created_at TIMESTAMPTZ NOT NULL with automatic timestamp. Constraints require total > 0 and 0 <= score <= total. UUIDs distinguish attempts; duplicate references were rejected. There are no name, email or student ID columns. Percentages are derived. Original schema remained unchanged.
cybershield_admin provisions; cybershield_owner is NOLOGIN; cybershield_app has CONNECT, USAGE, SELECT and INSERT only. Tests confirmed no superuser, CREATE, UPDATE, DELETE or TRUNCATE privileges. Loopback access uses SCRAM-SHA-256. No Windows service or PATH change was needed.

## Storage and security
scripts/run_local.py app reads the ignored local credentials and supplies DATABASE_URL and RESULT_STORAGE=postgresql to Flask. The browser sends answers only. Flask validates, grades, generates UUID and executes the parameterized INSERT. RETURNING retrieves the timestamp; the successful transaction context commits before HTTP 201/saved=true. GET /api/results/<uuid> retrieves the record. PostgreSQL errors do not claim success. Bound parameters protect against SQL injection. Unknown IDs and invalid result references return 400 and 404, with no row changes. See [provisioning SQL](database_setup.sql).

## Verification
| Check | Actual result |
|---|---|
| Full suite before and after persistence tests | 50 passed each, no skips |
| Browser scores | 5/5, 0/5, 3/5, 4/5; saved=true |
| Timeouts | 2/5 (40%) and 0/5 (0%) persisted |
| Independent attempts | Seven browser attempts, distinct UUIDs, matched SELECT/API |
| Before restart | 12 rows (five Python tests, seven browser attempts) |
| Flask restart | Same 12 rows; all seven references retrieved |
| PostgreSQL restart | pg_ctl restart -m fast; same 12 rows |
| Final count | 17 rows; rerun added five |
| Constraints/network | Invalid scores and duplicate UUID rolled back; only simulated network failure showed an error |
Actual results came from Flask/PostgreSQL. Older isolated storage tests remain separate from persistence evidence.
Evidence: [GUI result](database-evidence/gui-saved-result.png), [before restart](database-evidence/before-restarts.png), [after PostgreSQL restart](database-evidence/after-postgres-restart.png), [final SELECT](database-evidence/final-select.png), [psql transcript](database-evidence/final-select.txt), [Flask comparison](database-evidence/after-flask-restart.json), [PostgreSQL comparison](database-evidence/after-postgres-restart.json). SQL screenshots are rendered real transcripts.

## Implementation and operation
.env.example documents safe settings; tests/test_app.py, tests/test_postgresql.py and tests/backend-browser.cjs validate the limited role, schema, storage and browser. scripts/local_postgres.py manages the portable instance, scripts/run_local.py starts Flask and tests, scripts/verify_persistence.py compares stored rows, scripts/inspect_database.sql inspects them and scripts/capture_database_evidence.cjs renders real transcripts.
Application source, questions, design and schema were unchanged. Local files under .local/postgresql are ignored. After reboot start the database then Flask; use status if already running and stop cleanly. Initial restricted-token and cache-access issues were resolved; the final run was clean. No deployment was completed at this historical base checkpoint. Preview: http://127.0.0.1:5000/?phase=database-review.

## Recorded commands, outputs and diagrams

```text
a8cc32b7b87f849fe02f53a07a08f5f3fea1941bd607d347f1454e0502806a08
```

```text
FEDEEA1E12813A0444D360E167A75056A09A37EDF1F8BB320CFD48220ADE5798
```

```python
conn.execute(
    'INSERT INTO quiz_results (id, score, total) VALUES (%s, %s, %s) RETURNING *',
    (result_id, score, 5),
)
```

```python
conn.execute('SELECT * FROM quiz_results WHERE id = %s', (result_id,))
```

```sql
SELECT id, score, total, created_at
FROM quiz_results
ORDER BY created_at DESC;

SELECT count(*) AS saved_attempts,
       count(DISTINCT id) AS independent_references
FROM quiz_results;
```

```powershell
.\.venv\Scripts\python.exe scripts/run_local.py tests
$env:PLAYWRIGHT_PATH = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\playwright"
.\.venv\Scripts\python.exe scripts/run_local.py browser
.\.venv\Scripts\python.exe scripts/verify_persistence.py baseline
# Flask was stopped and restarted using the same application account:
.\.venv\Scripts\python.exe scripts/run_local.py app
.\.venv\Scripts\python.exe scripts/verify_persistence.py after-flask-restart
.\.venv\Scripts\python.exe scripts/local_postgres.py restart
.\.venv\Scripts\python.exe scripts/verify_persistence.py after-postgres-restart
.\.venv\Scripts\python.exe scripts/run_local.py tests
```

```powershell
.\.venv\Scripts\python.exe scripts/local_postgres.py start
.\.venv\Scripts\python.exe scripts/run_local.py app
```
