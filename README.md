# CyberShield | Stage 3 — Kubernetes

[Project overview and all four deployments](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/main) · CET322 Cloud Computing · SUTech

The Stage 2 Docker image runs in Minikube with two application replicas behind a Service. PostgreSQL runs in the cluster and stores data in a PVC.

## Architecture

`Browser → local relay → NodePort Service → app Pods → PostgreSQL Service → PostgreSQL Pod and PVC`

Lab endpoint: `http://192.168.18.130:8081/` (private local network, not a public website).

## Getting started

Follow the [stage-specific setup and operation guide](deploy/kubernetes/README.md). It lists the actual commands, configuration, dependencies and precautions for an existing or new deployment. Keep credentials local and preserve the existing database and storage.

## Verification

50 tests passed; the team demonstrated scaling from two to four replicas, Pod replacement, and persistence through Pod recreation.

![Actual saved quiz result](docs/kubernetes-evidence/saved-result-5-of-5.jpg)

- [Technical handover](docs/KUBERNETES_HANDOVER.md)
- [Recorded evidence](docs/kubernetes-evidence)
- [Kubernetes study and demonstration guide](docs/KUBERNETES_STUDY_GUIDE.md)

These are measured local-lab results, not a claim of production availability. Dated reports retain their original observation context, including status at the time of testing.

## Shared application

The approved HTML/CSS/JavaScript interface, Flask application, grading logic and PostgreSQL schema remain unchanged across the deployment models. See the [main branch](https://github.com/ahmedtalaat1817/CET322-CyberShield/tree/main) for optional local development, API documentation and the application test baseline.
