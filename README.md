# TimePods DevOps lab project

Start with **[START_HERE.md](START_HERE.md)**, then follow **[docs/LOCAL_TO_AWS.md](docs/LOCAL_TO_AWS.md)**.

Your existing React/Express store now has a complete PostgreSQL schema, deterministic sample catalogue, protected admin routes, persistent sessions, working cart identifiers, reliable checkout records, Docker builds, Compose, Selenium and an AWS deployment pipeline.

## Architecture

```mermaid
flowchart TD
  Browser["Browser / Selenium"] --> ALB["AWS Application Load Balancer"]
  subgraph ASG["Auto Scaling Group: 2 to 3 EC2 hosts"]
    WebA["EC2 A: React / Nginx"] --> ApiA["Express API A"]
    ApiA --> DbA["PostgreSQL A + named volume"]
    WebB["EC2 B: React / Nginx"] --> ApiB["Express API B"]
    ApiB --> DbB["PostgreSQL B + named volume"]
  end
  ALB --> WebA
  ALB --> WebB
```

Databases and sessions are separate per host in this exam topology. ALB stickiness stabilizes an individual browser session; it does not replicate data. Local development runs one copy of the three-container stack.

## Files to understand

| File | Purpose |
|---|---|
| `Dockerfile` | Custom non-root Express API image |
| `frontend/Dockerfile` | React build stage and non-root Nginx runtime |
| `frontend/nginx.conf` | SPA routing and `/api` proxy |
| `db/Dockerfile` | PostgreSQL 17 image with the schema built in |
| `docker-compose.yml` | Three services, private network, health checks and named volume |
| `db/schema.sql` | Application, session and evidence tables |
| `backend/scripts/bootstrap.js` | Database readiness, schema setup, seeds and admin initialization |
| `scripts/run.py` | Local lifecycle, persistence proof, evidence and image release export |
| `scripts/aws.py` | AWS plan, deploy, status, capacity and cleanup |
| `infra/aws-stack.yaml` | Network, EC2 launch template, ALB, ASG, IAM and scaling policy |
| `tests/selenium_smoke.py` | Actual Selenium WebDriver browser checks |
| `tests/api_smoke.py` | Supporting API/database integration checks |
| `.github/workflows/ci-cd.yml` | Build, test, Docker Hub push and Kubernetes deployment |
| `k8s/` | Kubernetes manifests for the three tiers |
| `scripts/k8s.py` | Creates the Secret, deploys the manifests and shows the pods and services |

## Quick local start

```bash
python scripts/run.py up
python scripts/run.py credentials
```

Open http://localhost:8080/products. The generated `.env` is private and is never committed or included in a release.

## Scope

This package supplies the required implementation and scripts. Your Docker execution, AWS resources, live Load Balancer URL and exam evidence must be produced by running it in your own environment. See `docs/VERIFICATION.md` for the precise pre-delivery validation scope.
