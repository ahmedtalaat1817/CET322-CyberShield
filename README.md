# CyberShield | Stage 4 — Hybrid

[Project overview and all four deployments](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/main) · CET322 Cloud Computing · SUTech

The Stage 2 Docker image runs as a Deployment in a separate Minikube namespace and connects to the native PostgreSQL database from Stage 1 through a restricted bridge relay. No additional database or PVC is created for this model.

## Architecture

`Browser → local relay → NodePort Service → app Pods → restricted VM bridge relay → native PostgreSQL`

Lab endpoint: `http://192.168.18.130:8082/` (private local network, not a public website).

## Getting started

Follow the [stage-specific setup and operation guide](deploy/hybrid/README.md). It lists the actual commands, configuration, dependencies and precautions for an existing or new deployment. Keep credentials local and preserve the existing database and storage.

## Verification

The application saved a real score in the original VM database and retained records through Pod replacement. Self-healing took 3.640 s (19 HTTP samples, all successful); scaling from two to four replicas took 3.678 s.

![Actual saved quiz result](docs/hybrid-evidence/saved-result.jpg)

- [Technical handover](docs/MASTER_HANDOVER.md)
- [Recorded evidence](docs/hybrid-evidence)
- [Live demonstration guide](docs/DEMO_GUIDE.md)

These are measured local-lab results, not a claim of production availability. Dated reports retain their original observation context, including status at the time of testing.

## Shared application

The approved HTML/CSS/JavaScript interface, Flask application, grading logic and PostgreSQL schema remain unchanged across the deployment models. See the [main branch](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/main) for optional local development, API documentation and the application test baseline.
