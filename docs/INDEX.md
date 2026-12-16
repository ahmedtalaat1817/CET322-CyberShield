# CyberShield documentation index

This index keeps the existing reports and evidence at their original paths so
historical references remain valid. Earlier reports describe their own stage;
they are not the current operating status.

## Start here

- [Project README and current run commands](../README.md)
- [Cleanup and organization report (Arabic)](CLEANUP_REPORT_AR.md)
- [Database integration report and teaching notes (Arabic)](DATABASE_HANDOVER_AR.md)
- [Database provisioning SQL, without secrets](database_setup.sql)

## Previous stage reports — preserved

- [Initial application handover](HANDOVER.md)
- [Sequential-question GUI review](GUI_REVIEW.md)
- [Backend handover (Arabic)](BACKEND_HANDOVER_AR.md)

## Genuine database evidence — preserved

- [Saved result in the approved GUI](database-evidence/gui-saved-result.png)
- [SQL before process restarts](database-evidence/before-restarts.png)
- [SQL after PostgreSQL restart](database-evidence/after-postgres-restart.png)
- [Final SQL transcript screenshot](database-evidence/final-select.png)
- [Original psql transcript](database-evidence/final-select.txt)
- [Flask restart persistence comparison](database-evidence/after-flask-restart.json)
- [PostgreSQL restart persistence comparison](database-evidence/after-postgres-restart.json)

The SQL screenshots show actual psql output rendered as a labeled transcript,
not pgAdmin screenshots or mock data.

## Local technical files

VS Code hides `.venv/`, `.local/` and cache folders for clarity; it does not remove
them. The hidden local folders retain the portable database, saved records,
private connection settings, historical backups and test captures. Do not edit
PostgreSQL numbered data files manually or treat them as disposable cache.

The pre-cleanup full backup and new cleanup test evidence are under
`.local/postgresql/cleanup-backups/cleanup-20261213-v1/`. That private local folder
is excluded from Git. The backup includes local secrets and must stay private.

## Kubernetes

- [Study guide and manual demo](KUBERNETES_STUDY_GUIDE_AR.md)
- [Handover](KUBERNETES_HANDOVER_AR.md)
- [Deployment instructions](../deploy/kubernetes/README.md)
- [Original verification](kubernetes-evidence/verification.json)
- [Post-reboot verification](kubernetes-evidence/resume-20261216.json)
- [Browser result](kubernetes-evidence/saved-result-5-of-5.jpg)
