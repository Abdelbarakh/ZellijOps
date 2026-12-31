# ZellijOps V2 — incremental service-resilience lab

V1 remains unchanged. This first V2 increment provides an actual three-service HTTP topology (gateway, catalog, worker), bounded readiness failure, recovery, metrics and a separate interactive static browser exercise. It is not a complete production platform.

## Architecture
```mermaid
flowchart LR
 Browser --> Gateway
 Gateway --> Catalog
 Gateway --> Worker
 Gateway --> Metrics
```
Gateway checks fixed upstreams, aggregating readiness. No arbitrary URL inputs or exposed fault-control API. The browser exercise is explicitly simulated.

## Local execution
```bash
python -m v2.app.services catalog --port 8082
python -m v2.app.services worker --port 8083
python -m v2.app.services gateway --port 8081
```
Run in three terminals. Check http://127.0.0.1:8081/api/status. Stop the worker and observe HTTP 503; restart it to recover. Or use `docker compose -f v2/deploy/compose.yaml up --build` after installing Docker.

```bash
python -m unittest discover -s v2/tests -v
python -m http.server 8080 --directory v2/web
```

## Quality and delivery
Two local HTTP integration tests pass: real dependency readiness failure/recovery, metrics and unknown-route rejection. Browser tests validate the simulated incident lab. CI adds Compose build and smoke; don't claim it passes until Actions confirms.

## Scope / roadmap
React/TypeScript, PostgreSQL/Redis, distributed tracing, Kubernetes multi-service delivery, GitOps, autoscaling, security gates and paid/real cloud deployment are future stages. No cloud account was touched. Existing V1 Docker/Kubernetes/Helm evidence remains applicable only to V1. Apache-2.0.
