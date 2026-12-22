# Backend integration report — December 13, 2026

## Verified outcome
Flask grades the five-question quiz on the server and returns the actual score and percentage. Unanswered questions count as incorrect. At this historical checkpoint storage was explicitly disabled, and no database or table initialization was performed.

## Changes
- app.py validates JSON and request size, serves questions without answer keys, grades submissions and reports storage status independently.
- questions.py accepts partial answers while retaining the five question texts, choices and answer keys.
- static/app.js submits available answers on timeout, uses server-provided scores, removes mock scores and shows an error without a substitute score. Navigation, timer and design were preserved.
- tests/test_app.py and tests/backend-browser.cjs cover grading, validation, failure behavior and real browser integration. .env.example and README.md document the configuration. Original files were backed up under .local/backend-before-20261213-015102/.

## Data flow
GET /api/questions returns questions without answers. The name stays in the page. Finish Exam or timeout posts an answers object to POST /api/results. Flask rejects unknown IDs, invalid choices and extra fields. The response in disabled mode is HTTP 200 with score, total, percentage, saved=false and storage=disabled. A 4/5 score produces 80%. The result screen uses the response; network failure never substitutes a fabricated score.

## Verification
- 43 pytest tests passed, one PostgreSQL test skipped. JavaScript syntax and Edge browser suite exited 0.
- Browser scores 5/5, 0/5, 3/5 and 4/5 produced 100%, 0%, 60% and 80%. Timeout with two correct answers produced 2/5 (40%); empty timeout produced 0/5. Browser clock advancement simulated the two-minute period.
- Duplicate Finish Exam event produced one POST. Malformed types/IDs/choices and extra score/name/percentage fields returned 400, non-JSON 415, malformed JSON 400 and bodies above 4096 bytes 413. A valid subsequent request succeeded.
- HTML-like synthetic name rendered as literal text and was absent from POST. Simulated network failure showed an error and Try Again. Width 390px had no horizontal overflow or JavaScript errors.
- Test adapter checks for future storage were isolated and did not prove database persistence. Screenshots remained local (.local/backend-real-4-of-5.png and .local/backend-real-mobile.png).

## Configuration and boundaries
DATABASE_URL configures storage, RESULT_STORAGE defaults to disabled. PostgreSQL mode returns HTTP 201 and saved=true only after commit; storage errors return real grade with saved=false/storage=unavailable. Browser handles timing; no server-side session or timing enforcement was added. HTML, CSS and schema checksums were unchanged. At this historical point PostgreSQL provisioning, persistence testing and deployment stages remained pending. Preview was http://127.0.0.1:5000/?phase=backend-review.

## Recorded commands, outputs and diagrams

```powershell
.\.venv\Scripts\python.exe -m pytest -q --tb=short
node --check static/app.js
$env:PLAYWRIGHT_PATH = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\playwright"
node tests/backend-browser.cjs
```

```text
index.html 4CAF301D3C406278E4774837E7F579BD82735A962F79165BBD9BC3527C7819B4
style.css  F7FEA30A5DCB3704CABA15A9F0C5E2331BCF8B1380C6C392AE9AA80D73BFBEF0
schema.sql FEDEEA1E12813A0444D360E167A75056A09A37EDF1F8BB320CFD48220ADE5798
```
