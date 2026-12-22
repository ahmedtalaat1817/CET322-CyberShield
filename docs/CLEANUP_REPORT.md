# Project cleanup and organization report

## Scope and counts
Only the twelve approved files were removed; application code, GUI, grading, schema, original evidence and backups were preserved. Before cleanup: 6,057 files, 626,237,777 bytes. Removed: 12 files, 467,276 bytes. Added .vscode/settings.json, docs/INDEX.md and this report. Final counts: 6,048 excluding the cleanup backup and evidence, 6,054 including them. These counts include the portable database and virtual environment.

## Backup
A clean PostgreSQL shutdown preceded the full 6,057-file ZIP. CRC and filenames were checked, as was SHA-256; no independent restoration was attempted. All 19 original records remained unchanged. The archive and its connection settings remain private under .local/postgresql/cleanup-backups/cleanup-20261213-v1/.

## Removed items
- .pytest_cache/.gitignore, CACHEDIR.TAG, README.md, v/cache/lastfailed and v/cache/nodeids: generated pytest cache.
- __pycache__/app.cpython-312.pyc, __pycache__/questions.cpython-312.pyc, scripts/__pycache__/local_postgres.cpython-312.pyc, scripts/__pycache__/verify_persistence.cpython-312.pyc, tests/__pycache__/test_app.cpython-312-pytest-9.2.0.pyc, tests/__pycache__/test_postgresql.cpython-312-pytest-9.2.0.pyc: reproducible Python bytecode.
- .local/gui-v2-diagnostic.png: obsolete diagnostic screenshot that was unrelated to current evidence.
Deletion matched the approved explicit list and recorded fingerprints; no whole folder was deleted.

## Organization
The documentation index records earlier reports and evidence. VS Code files.exclude hides local runtime/cache without removing it. Git ignore rules protect environments, PostgreSQL data, passwords, temporary files and backups while retaining .env.example. A separate test repository verified 15 ignored paths and 10 retained paths. The project had not been initialized as a Git repository at this checkpoint.
Core files: app.py (Flask API), questions.py (questions and grading), schema.sql (result table), requirements*.txt (dependencies), templates/index.html and static/*.css/js (GUI), scripts/ (provisioning, inspection and persistence tools), tests/ (backend, PostgreSQL and browser checks), docs/ (reports and evidence). .venv and .local are required local runtime assets. Binary executables, DLLs, pyc, ZIP and PostgreSQL data pages are not editable source. Old pytest cache access was temporarily granted for backup.

## Verification
50 tests passed with real PostgreSQL, without warnings or skips. Browser results 5/5, 0/5, 3/5 and 4/5, plus timeout 2/5 and 0/5, were saved and retrieved. Duplicate submission, local-only name, literal text rendering, error handling and mobile layout passed. Original 19 records survived and tests added 12, giving 31 at inspection. Protected code, schema, tests, reports, evidence and backups retained fingerprints. The approved .gitignore and naturally changing server.log were exceptions. New evidence was kept in the private cleanup backup; prior images and references were restored byte-for-byte. The temporary maintenance wrapper preserved prior evidence. The local cleanup report does not establish deployment success.

## Recorded commands, outputs and diagrams

```text
.local/postgresql/cleanup-backups/cleanup-20261213-v1/project-before-cleanup.zip
Size: 466,394,425 bytes
SHA-256: 3bb0f0fb0ea09a6d599e1476a4b2c91c03553517a4c61954e022002cdf6d9bc3
```

```text
CET322-CyberShield/
├── app.py                         Flask:  Flask API: questions, grading, persistence and retrieval
├── questions.py  Question bank, answer key, validation and grading
├── schema.sql  Results table schema and constraints
├── requirements.txt  Application dependencies
├── requirements-dev.txt  Test and application dependencies
├── .env.example  Example configuration with placeholder secrets
├── .gitignore  Local and private file exclusions
├── README.md  Project overview, setup and tests
├── .vscode/
│   └── settings.json  Hide technical directories in VS Code
├── templates/
│   └── index.html  Start, exam and results screen structure
├── static/
│   ├── style.css  Approved design and mobile layout
│   └── app.js  Navigation, timer, submission and results
├── scripts/
│   ├── local_postgres.py  Portable PostgreSQL setup and lifecycle
│   ├── run_local.py  Run app and tests with connection settings
│   ├── inspect_database.sql  Read-only table, result and privilege queries
│   ├── verify_persistence.py  Compare data before and after restarting
│   └── capture_database_evidence.cjs  Screenshots of actual SQL output
├── tests/
│   ├── test_app.py  Flask, grading and validation tests
│   ├── test_postgresql.py  Real PostgreSQL, privilege and constraint tests
│   ├── backend-browser.cjs  Browser test with Flask and PostgreSQL
│   └── browser-smoke.cjs  Historical GUI smoke test
├── docs/
│   ├── INDEX.md  Report and evidence index
│   ├── CLEANUP_REPORT.md  Cleanup report
│   ├── DATABASE_HANDOVER.md  Database handover
│   ├── BACKEND_HANDOVER.md  Backend handover
│   ├── GUI_REVIEW.md  Earlier GUI review
│   ├── HANDOVER.md  Initial handover
│   ├── database_setup.sql  SQL documentation without secrets
│   └── database-evidence/  Execution screenshots, SQL output and persistence evidence
├── .venv/  Local Python environment; hidden in VS Code
└── .local/  Local files; hidden and excluded from Git
    ├── postgresql/  Runtime, data and private connection settings
    │   └── cleanup-backups/  Full cleanup backup and new test evidence
    ├── postgres-download/  Original PostgreSQL archive for recovery
    ├── *-before-*/  Previous phase recovery snapshots
    └──  Earlier screenshots and tests retained privately
```

```powershell
# Run with PYTHONDONTWRITEBYTECODE=1 to avoid regenerating caches:
.\.venv\Scripts\python.exe -B scripts/run_local.py tests
# The browser test ran through the existing test runner:
.\.venv\Scripts\python.exe -B scripts/run_local.py browser
```
