# Verification record

Prepared on 24 October 2026. This distinguishes the source/application checks completed during preparation from the Docker/AWS evidence you must produce in your own environment.

## Completed checks

| Check | Result | Scope |
|---|---|---|
| Dependency manifests vs lockfiles | PASS | Both root and frontend direct dependency maps match their lockfiles |
| Backend JavaScript syntax | PASS | Backend modules checked with Node |
| Python script syntax | PASS | Lifecycle, AWS and test scripts compile |
| React production build | PASS | `npm run build` completed successfully, with no application ESLint warnings |
| Compose configuration | PASS | Standalone Docker Compose v2.39.4 parsed/interpolated `compose.yaml` successfully |
| CloudFormation static validation | PASS | `cfn-lint` accepted the network, IAM, ALB, launch template, ASG and scaling resources |
| AWS user-data and installer shell syntax | PASS | Bash syntax validation of the Ubuntu installer and rendered user-data script |
| API/database integration | PASS | All 10 grouped API checks passed against the actual Express code and embedded PostgreSQL test runtime |
| Selenium WebDriver | PASS | All 8 grouped browser checks passed against the compiled React frontend and actual API |
| Release/source exclusions | PASS | Private `.env`, dependencies, generated builds/releases and reports excluded from the source selection |
| Final source ZIP | PASS | Required files, archive integrity and exclusion of original/generated secret values checked before delivery |

The preparation API and Selenium JSON records are included under `docs/validation/`. They describe the local preparation environment, not an AWS deployment. The tests create synthetic records; no original Neon database connection was used.

### Test runtime details

- Native application/build runtime: Node v24.22.1; the Dockerfiles select the supported Node 22 image line.
- Python 3.12.14; Selenium 4.51.0.
- Chrome for Testing headless shell 156.0.8078.47 with the matching ChromeDriver.
- PGlite 0.5.11 with pglite-socket 0.2.14, exposing PostgreSQL's wire protocol to the application's normal `pg` driver. Test connection concurrency was limited to one for this embedded runtime.
- The compiled frontend was served through a local validation proxy that mirrored the same-origin `/api` contract. The Docker Nginx runtime itself was not executed in this workspace.

The embedded PostgreSQL runtime exercises the SQL schema, transactions, queries and session store, but does not substitute for the official PostgreSQL container, Docker networking, container lifecycle or EC2 storage behavior. The restricted preparation workspace could not run a Docker daemon.

The original Create React App dependency tree still emits dependency/deprecation or browser-data maintenance notices. The final application build succeeded. A frontend-framework migration was deliberately outside this exam deployment task.

## Required checks on your computer/account

Run these in order; the full instructions are in `LOCAL_TO_AWS.md`:

1. `python scripts/run.py up`: build the actual images and start all three Docker services.
2. `python tests/api_smoke.py` and the Selenium script: validate the actual local Docker deployment.
3. `python scripts/run.py persist`: prove a named volume retains a real SQL record after container recreation.
4. `python scripts/run.py evidence`: capture Docker versions, images, containers, volume and database tables.
5. `python scripts/run.py release`: build/export the exact images for the cloud release.
6. `python scripts/aws.py deploy --region YOUR_REGION`: create the actual AWS resources.
7. Confirm two healthy ALB targets, run both test scripts against the ALB URL, and run the load-balancer probe.
8. Demonstrate Linux commands and permissions on EC2, then collect the ASG scaling activity and complete the viva preparation.

No AWS account was accessed, no billable resources were created, and no live ALB URL is claimed in this preparation record. CloudFormation linting does not establish that your account has the required permissions, quotas, network access or EC2 capacity. Successful deployment/test output from your own account is the final evidence for those requirements.
