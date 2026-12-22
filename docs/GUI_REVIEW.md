# CyberShield GUI review — 12 December 2026

## Changes ready for design approval

Updated the existing project, not a new project. A single HTML page now shows
one of the existing five questions at a time. JavaScript retains selections when
using Next/Previous, displays `Question N of 5`, highlights the selected answer,
and fills an explicitly labeled progress bar by the number of answered questions.
Next requires an answer; Previous is disabled on the first question. Submit Quiz
appears only on the final question. All five answers are sent to the existing
Flask endpoint; the interface displays only the score returned by the backend.

Each question now has four choices. A fourth incorrect option was appended;
the original five question texts, IDs, topics, first three choices, and correct
answer indices are preserved. The `grade()` function was verified unchanged by
AST comparison. `app.py` and `schema.sql` hashes match the pre-change baseline:

```text
app.py     313BD58727B0B636B2835461C09F0EC51DF5F54B8EF45AA5455B3FBD8CF8ADD7
schema.sql FEDEEA1E12813A0444D360E167A75056A09A37EDF1F8BB320CFD48220ADE5798
```

Design uses English text, navy/cyan/blue, a responsive desktop split layout,
local SVG shield/lock icons, subtle grid/glow treatments, and short transitions.
Keyboard focus, radio controls, live status messages, and reduced-motion support
are included. Existing result lookup and retry behavior remain available.
No new product feature or frontend framework was added.

Requested requirements: sequential questions, four options, navigation, answer
retention, progress, backend score display, responsive design, and palette.
Implementation choices: progress counts answered questions rather than page
position; layout, typography, copy, SVG artwork, and appended incorrect options.
The approved presentation was not available, so exact slide/logo matching is not
claimed. HTML/CSS/JavaScript and Flask remain the existing technologies;
PostgreSQL configuration and schema were not changed.

## Files and preservation

Modified: `templates/index.html`, `static/style.css`, `static/app.js`,
`questions.py`, `tests/test_app.py`, `tests/browser-smoke.cjs`.
Added: this report. Existing documentation is preserved.
Pre-edit copies are under `.local/gui-before-20261212-185729/` (ignored by Git).
Browser evidence: `.local/gui-v2-desktop.png`, `.local/gui-v2-mobile.png`, and
`.local/gui-v2-result-mocked.png` (the last is explicitly simulated success).

## Actual checks and results

```powershell
.\.venv\Scripts\python.exe -m pytest -q
node --check static/app.js
$env:PLAYWRIGHT_PATH = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\playwright"
node tests/browser-smoke.cjs
```

- Pytest: **15 passed, 1 skipped**. The skipped test is the real PostgreSQL test.
  New checks confirm four choices per question and actual Flask submission/scoring
  for all correct answers (5/5) and all appended fourth options (0/5), using a
  test storage adapter. These checks do not prove PostgreSQL persistence.
- JavaScript syntax: exit 0.
- Headless Edge browser suite: exit 0. Verified one visible question, four choices,
  question numbering, progress, disabled Next before answering, first/last button
  boundaries, retained/changed selections, and navigation without a page reload.
- Verified actual HTTP 503 when storage is unavailable, no false success display,
  and answers preserved for retry. With explicitly mocked successful API responses,
  verified all five answers in the request, single submission, controls locked
  during submission, final score/reference, existing lookup, and reset.
- Responsive checks at 320, 390, and 768 CSS pixels: no horizontal overflow;
  navigation and answer retention passed. Reduced-motion navigation passed.
  No JavaScript runtime errors. Desktop/mobile screenshots visually inspected.
- Initial browser attempt encountered an older running server instance; it was
  stopped, the current app was served, and the final browser suite passed.

## Preview, blockers, and next action

Current Flask/Waitress preview: http://127.0.0.1:5000/?gui=v2 . No mock responses
are injected into the user's preview. Without PostgreSQL it will show the real
storage-unavailable message on submission. Full saved-score/persistence testing
remains blocked on a database and separate user approval; no database was installed.

Await the project owner's design approval. Docker, Kubernetes, VM/hybrid implementation,
GitHub push, publication, and invitations were not performed. Deployment rubric
status is unchanged; this GUI update does not establish deployment completion.
