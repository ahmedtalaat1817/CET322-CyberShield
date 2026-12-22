# Handover Report — 12 December 2026

## Status

**App baseline implemented; PostgreSQL integration is blocked and the stage is
not complete.** Do not advance to Docker or Kubernetes yet.

The working parent folder was not a Git repository. Files were created in the
new local `CET322-CyberShield/` subfolder, without Git initialization, commits,
remote writes, pushes, publishing, visibility changes, or invitations. The existing
private GitHub repository has not been independently inspected in this chat.
Its pending access check remains with the manager/Ahmed; no concurrent interactive
credential helper was triggered.

## Environment findings

- `py -0p`: `No installed Pythons found!`; WindowsApps `python` is an alias.
- Usable bundled Python: `<USERPROFILE>\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe`, version 3.12.16.
- No PostgreSQL command, installation in the standard Program Files location,
  or PostgreSQL Windows service was found. This is not an exhaustive disk search.
- Git is available; no project AGENTS.md or official project sources were found.
- A project-local `.venv` was created. Initial restricted pip access failed with
  WinError 10013. An elevated retry downloaded the app/test dependencies successfully.
- No PostgreSQL/system tool was installed. Permission for a portable PostgreSQL
  test instance was requested and has not yet been received.

## Files and decisions

- `app.py`: Flask factory, Waitress entry point, schema CLI, public questions,
  server-side validation/scoring, insert/retrieve endpoints, liveness/readiness,
  generic database error responses and browser security headers.
- `questions.py`: five synthetic questions; answer keys excluded from public API.
- `schema.sql`: UUID, score, total, database timestamp; constraints; no personal fields.
- `templates/index.html`, `static/style.css`, `static/app.js`: English navy/cyan
  responsive GUI, required answers, progress, score/reference display, lookup,
  retry, and visible failure states. A failed insert never claims a saved score.
- `.gitignore`, `.env.example`, dependency files, `README.md`, and tests.
- `.local/desktop.png`, `.local/mobile.png`: browser evidence, excluded from Git.

Proposed implementation choices: five fixed questions; direct result lookup by
UUID instead of collecting names or exposing a global leaderboard; explicit schema
initialization; shared environment configuration and schema for later deployments.
These choices are not claimed as wording from the official project brief.

## Commands and verified results

Executed from the local project folder unless specified:

```powershell
# From parent folder, using the bundled Python executable above:
# <bundled-python> -m venv CET322-CyberShield/.venv
# Dependencies installed locally (successful network-approved retry):
# .venv/Scripts/python.exe -m pip install Flask 'psycopg[binary]' pytest waitress
.\.venv\Scripts\python.exe -m pytest -q
node --check static/app.js
.\.venv\Scripts\python.exe app.py
$env:PLAYWRIGHT_PATH = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\playwright"
node tests/browser-smoke.cjs
```

`pytest`: **13 passed, 1 skipped**. The skipped test is explicitly the real
PostgreSQL integration test because `TEST_DATABASE_URL` is absent. Passing tests
verify scoring, malformed/incomplete answers, bool/type/range validation,
client-supplied score rejection, public answer-key exclusion, assets, body size,
health distinction, malformed IDs and storage failure behavior.

JavaScript syntax check: exit 0. Waitress started locally at 127.0.0.1:5000.
Headless Microsoft Edge verified actual page/HTTP behavior: five questions,
required choices, storage outage feedback (HTTP 503), no false saved result,
mobile layout without horizontal overflow, and no JavaScript runtime errors.
Additional browser success/retrieval/reset checks use mocked API responses and
are **UI evidence only**, never PostgreSQL evidence. Mobile screenshot inspected.

## Remaining work / next action

1. Await the project owner's approval for a portable PostgreSQL test instance, or a prepared
   dedicated database connection. Keep secrets out of reports and version control.
2. Initialize schema and run `TEST_DATABASE_URL` integration test. Verify save,
   lookup, app restart, and database restart persistence against the real database.
3. Review real-database GUI success flow and update this report with actual evidence.
4. Obtain relayed GitHub access result; reconcile local source with the existing
   repository without overwriting history. A push still needs approval.
5. Request approval before beginning Docker, then a separate Kubernetes stage.

## Rubric and approvals

Proposal approval is user-reported, not independently verified. GUI/backend
baseline is outside a separately scored deployment claim. VM (2), Docker (3),
Kubernetes (4), Hybrid (3), demo (3), report/repo (3), teamwork (1) remain unverified;
no marks are claimed. No deployment, persistence, or final deliverable is marked
complete just because files exist. Official PDF/presentation and next-checkpoint
deadline remain unavailable/unconfirmed.

Needed now: portable database approval or a dedicated PostgreSQL instance.
Later: separate approvals for Docker, Kubernetes, and any push/publication.
