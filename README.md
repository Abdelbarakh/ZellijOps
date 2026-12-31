<div align="center">
  <img src="assets/logo.svg" width="100" alt="ZellijOps logo">
  <h1>ZellijOps</h1>
  <p><strong>A small observable service, built to teach the complete delivery lifecycle.</strong></p>
  <p>Independent DevSecOps portfolio lab · Zellij Studio · Abdelbarakh</p>
  <a href="https://github.com/Abdelbarakh/ZellijOps/actions/workflows/ci.yml"><img alt="Engineering quality" src="https://github.com/Abdelbarakh/ZellijOps/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Python" src="https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white">
  <img alt="Docker" src="https://img.shields.io/badge/Docker-Container-2496ED?logo=docker&logoColor=white">
  <img alt="Kubernetes" src="https://img.shields.io/badge/Kubernetes-Helm-326CE5?logo=kubernetes&logoColor=white">
  <img alt="Apache 2.0" src="https://img.shields.io/badge/License-Apache%202.0-blue">
</div>

**[Engineering quality](#engineering-quality) · [Architecture](#architecture) · [CI/CD flow](#delivery-flow) · [Quick install](#quick-install) · [Incident runbook](docs/RUNBOOK.md) · [Security](SECURITY.md) · [Learning checklist](docs/LEARNING.md)**

## Public interactive workbench

[Open ZellijOps](https://abdelbarakh.github.io/ZellijOps/) · [Engineering case study](https://abdelbarakh.github.io/case-studies/zellijops/)

The Pages edition measures real browser HTTP probes to a static health resource, and includes a clearly labeled simulated rollback exercise and links to recorded CI evidence. The actual Python service, Docker and Kubernetes lab remain runnable locally. The static files in `demo/` are mirrored to the Zellij Studio Pages repository; test them with `python tests/pages_smoke.py` after installing Playwright and Chromium.

## V2 development — first increment

[Resilience lab source and instructions](v2/README.md) · [Interactive incident exercise](https://abdelbarakh.github.io/ZellijOps/v2/)

Three actual loopback HTTP services with aggregated readiness, failure/recovery tests and a separate simulated browser incident exercise. V1 is preserved. The broader V2 roadmap remains explicitly unfinished.

## Problem and scope

A deployment pipeline is only convincing when it tests a real workload and shows how to recover from failure. ZellijOps provides a dependency-free Python HTTP service, a responsive live operations dashboard, Prometheus instrumentation and a learning-oriented delivery pipeline. It is not a production platform or commercial SLA.

## Interface — actual local probe observations

![Desktop dashboard](assets/dashboard-desktop.png)

[Dark mode](assets/dashboard-dark.png) · [Mobile screenshot](assets/dashboard-mobile.png). Captured from a running service after generating local HTTP probe requests; not production telemetry.

## Architecture

```mermaid
flowchart LR
    B[Browser dashboard] --> S[Python HTTP service]
    P[Prometheus] -->|Scrape metrics| S
    G[Grafana] -->|PromQL queries| P
    P --> A[Local alert rules]
    H[Health and readiness probes] --> S
    S --> T[Bounded in-process counters and latency histogram]
    T --> P
    T --> B
```

Runtime is portable: Python locally, Docker Compose for service + monitoring, or a Helm deployment on disposable kind. Metrics use a fixed set of path labels, with no email, tokens or private records. The dashboard reads real HTTP observations, not synthetic figures.

## Delivery flow

```mermaid
flowchart TD
    C[Commit or pull request] --> U[Unit tests and JS syntax]
    C --> D[Docker build + live smoke]
    D --> S[Trivy vulnerability gate]
    S --> B[SBOM + tested image artifact]
    C --> K[Helm lint, kind deployment and rollback]
    C --> I[Terraform validate + Ansible check]
    U --> G{All gates pass?}
    B --> G
    K --> G
    I --> G
    G -->|No| F[Stop delivery and inspect logs]
    G -->|Yes, main push| R[GHCR commit-tagged tested image]
    R -.-> A[Optional lab Argo CD sync]
```

The delivery job publishes the same image saved by the successful container job, not a rebuilt image. Cloud infrastructure is never applied by CI. The GitOps example requires an existing lab Argo CD installation and a verified GHCR tag.

## Engineering quality

| Check | Evidence or gate |
|---|---|
| Python | Eight local unit/integration tests cover health, HTTP headers, actual counters, bounded labels, and rejected methods |
| Browser | Optional Chromium smoke exercises a real probe and checks viewport overflow and JS errors |
| Docker | Non-root, read-only runtime smoke in CI |
| Supply chain | Trivy high/critical fixed-vulnerability gate; CycloneDX SBOM artifact |
| Kubernetes | Helm lint; deploy to kind, check health, deliberately fail an upgrade and roll back |
| IaC | Azure Terraform format/init/validate only; Ansible local configuration playbook |
| Delivery | GHCR only on a successful main-branch push |
| Hosted/cloud test results | See [actual workflow runs](https://github.com/Abdelbarakh/ZellijOps/actions); do not infer success from configuration |

Container, Kubernetes, cloud and monitoring runtime validation depend on external tools and runners. The Python, YAML and desktop/light, desktop/dark and mobile Chromium checks were performed locally; other workflows are **not claimed successful until the Actions results confirm them**.

## Technology stack

Python 3.12 · HTML/CSS/JavaScript · Docker · Docker Compose · GitHub Actions · Trivy · CycloneDX · Kubernetes/kind · Helm · Terraform/AzureRM · Ansible · Prometheus · Grafana · optional Argo CD.

## Quick install

**Windows, Linux and macOS:** run from source with Python 3.12+; no native installers or mobile apps are published. All ports default to loopback.

```bash
git clone https://github.com/Abdelbarakh/ZellijOps.git
cd ZellijOps
python -m app.server
```

Open http://127.0.0.1:8080 and click **Run service probe**. The counters and latency ledger update from the real service.

```bash
python -m unittest discover -s tests -v
python ops/smoke.py
```

### Container & monitoring

Set a strong local-only Grafana password in your shell first (`export GRAFANA_ADMIN_PASSWORD=...` on Bash, or `$env:GRAFANA_ADMIN_PASSWORD = "..." ` in PowerShell; do not commit it). Then:

```bash
docker compose up --build -d
python ops/smoke.py
```

- Dashboard: http://127.0.0.1:8080
- Prometheus: http://127.0.0.1:9090 (Targets and Alerts)
- Grafana: http://127.0.0.1:3000 (admin + your local password)
- Stop with `docker compose down`. Follow the [incident runbook](docs/RUNBOOK.md) for a controlled outage.

### Kubernetes local lab

Requires Docker, kind, kubectl and Helm. Use a disposable cluster, not a production kube context.

```bash
kind create cluster --name zellijops
docker build -t zellijops:local .
kind load docker-image zellijops:local --name zellijops
helm upgrade --install zellijops deploy/helm/zellijops --wait
kubectl port-forward svc/zellijops 8080:8080
```

Run `python ops/smoke.py` in another terminal. Then stop port forwarding and use `bash ops/rollback-lab.sh` for the controlled failure exercise. Remove the lab using `kind delete cluster --name zellijops`.

### Infrastructure as code

- [Terraform Azure networking lab](infra/terraform/azure/README.md): validate configuration, then review cost before any optional authenticated apply. No cloud resource is created by default.
- Ansible: `ansible-playbook infra/ansible/site.yml -i localhost,` writes a local configuration file to `~/.zellijops/service.env`. Run twice to observe idempotence.
- [Argo CD example](deploy/gitops-application.yaml): update the placeholder image tag only after successful delivery; no automatic sync or cloud deploy is configured.

## Security and limits

Loopback-only by default; no real user data, credentials or cloud spend. Kubernetes uses non-root UID, dropped capabilities, read-only root filesystem, seccomp and no mounted service account token. The educational HTTP server has no production authentication, rate limiting, TLS or persistence. Prometheus and Grafana are local, not internet-facing. Scan results are time-dependent and do not guarantee security. See [SECURITY.md](SECURITY.md).

## Code organization

```text
app/               Observable HTTP service and dashboard
tests/             Unit/integration and optional UI smoke
ops/               Live smoke and rollback lab
deploy/helm/       Deployment, probes, service and resource bounds
deploy/            Optional GitOps application
infra/             Terraform Azure and Ansible
monitoring/        Prometheus rules and Grafana provisioning
.github/workflows/ Quality gates and delivery
docs/              Runbook and learning checklist
```

## Next steps

- Run every local lab, preserve evidence and write incident report.
- Review workflow results and published image digest; pin dependencies and actions.
- Practice a real Azure plan in a user-owned subscription; no cloud deployment claim.
- Learn GitOps reconciliation, secret management and production-grade SLOs.

Licensed under [Apache-2.0](LICENSE).
