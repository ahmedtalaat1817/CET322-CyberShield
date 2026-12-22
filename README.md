# CyberShield | Stage 1 — Virtual Machine

[Project overview and all four deployments](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/main) · CET322 Cloud Computing · SUTech

The application runs natively on Ubuntu inside VMware. Nginx serves the host browser and forwards requests to Waitress/Flask; the application connects to native PostgreSQL on loopback.

## Architecture

`Browser → Nginx → Flask / Waitress → native PostgreSQL`

Lab endpoint: `http://192.168.18.130/` (private local network, not a public website).

## Getting started

Follow the [stage-specific setup and operation guide](deploy/vm/README.md). It lists the actual commands, configuration, dependencies and precautions for an existing or new deployment. Keep credentials local and preserve the existing database and storage.

## Verification

50 tests passed with the real database. Native data persisted across application and PostgreSQL restarts. The Nginx endpoint was verified from the host browser.

![Actual saved quiz result](docs/vm-evidence/saved-result-5-of-5.jpg)

- [Technical handover](docs/VM_HANDOVER.md)
- [Recorded evidence](docs/vm-evidence)

These are measured local-lab results, not a claim of production availability. Dated reports retain their original observation context, including status at the time of testing.

## Shared application

The approved HTML/CSS/JavaScript interface, Flask application, grading logic and PostgreSQL schema remain unchanged across the deployment models. See the [main branch](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/main) for optional local development, API documentation and the application test baseline.
