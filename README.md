# CyberShield | Stage 2 — Docker

[Project overview and all four deployments](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/main) · CET322 Cloud Computing · SUTech

The same application is packaged as a Docker image. The app and PostgreSQL run in separate containers on a dedicated bridge network, with data retained in a named volume.

## Architecture

`Browser → app container → Docker network → PostgreSQL container → named volume`

Lab endpoint: `http://192.168.18.130:8080/` (private local network, not a public website).

## Getting started

Follow the [stage-specific setup and operation guide](deploy/docker/README.md). It lists the actual commands, configuration, dependencies and precautions for an existing or new deployment. Keep credentials local and preserve the existing database and storage.

## Verification

50 tests passed, both containers were healthy, and persisted records were verified after container restarts.

![Actual saved quiz result](docs/docker-evidence/saved-result-5-of-5.jpg)

- [Technical handover](docs/DOCKER_HANDOVER.md)
- [Recorded evidence](docs/docker-evidence)

These are measured local-lab results, not a claim of production availability. Dated reports retain their original observation context, including status at the time of testing.

## Shared application

The approved HTML/CSS/JavaScript interface, Flask application, grading logic and PostgreSQL schema remain unchanged across the deployment models. See the [main branch](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/main) for optional local development, API documentation and the application test baseline.
