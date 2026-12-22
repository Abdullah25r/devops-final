# TimePods: start here

This is your original React + Express + PostgreSQL store, prepared for the DevOps lab exam. Start locally, prove the database volume works, then deploy the two-instance AWS architecture. Read `docs/VERIFICATION.md` for the checks actually completed while preparing this ZIP.

## 1. Install the local prerequisites

On your Windows 10 laptop you need Docker Desktop with Linux containers and its WSL 2 backend enabled, Python 3.11 or newer, Google Chrome, and an internet connection for the first builds. Start Docker Desktop and wait until its engine is running. Node.js is only needed if you develop outside Docker.

Extract the ZIP. Open PowerShell **inside the `timepods-devops` folder**, where `docker-compose.yml` is located.

```powershell
python --version
docker version
docker compose version
python scripts/run.py up
```

Open http://localhost:8080/products. The first startup creates the database tables, eight sample products, and an admin account.

```powershell
python scripts/run.py credentials
```

Use that generated login at http://localhost:8080/admin. Your private `.env` is created on your computer; no original database or Cloudinary secrets are included in this ZIP.

## 2. Verify locally

```powershell
python tests/api_smoke.py
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r tests/requirements.txt
.\.venv\Scripts\python.exe tests/selenium_smoke.py --headful
python scripts/run.py persist
python scripts/run.py evidence
```

Expected: ten API checks pass, eight Selenium checks pass, and the persistence script reports a **different database container ID with the same saved database marker**. Reports are written under `reports/` on your computer. The tests create clearly labelled synthetic reviews and orders.

## 3. Deploy the complete AWS architecture

Install and authenticate AWS CLI v2 using your own account/profile. Check the selected account before deployment:

```powershell
aws sts get-caller-identity
python scripts/aws.py plan --region us-east-1
python scripts/run.py release
python scripts/aws.py deploy --region us-east-1
python scripts/aws.py status --region us-east-1
```

`us-east-1` is an example. Use your chosen supported region consistently. Deployment creates billable resources: two EC2 instances, a Load Balancer and supporting resources. The script prints the actual Load Balancer URL.

**Read `docs/LOCAL_TO_AWS.md` before this stage.** It explains credentials, every AWS resource, testing the public URL, Linux evidence, scaling, cleanup and the optional existing-EC2 practice route.

## 4. Prepare the viva and evidence

- `docs/REQUIREMENTS_AND_EVIDENCE.md`: exact exam mapping and what to demonstrate.
- `docs/VIVA.md`: explanations, likely questions, and architecture limits.
- `docs/TROUBLESHOOTING.md`: fixes for common setup and deployment failures.
- `docs/CHANGES.md`: what changed in your original application.
- `docs/VERIFICATION.md`: completed checks and remaining environment-dependent checks.

The exam's diagram gives each EC2 host its own database. This package follows that layout. Records and sessions are **not replicated between EC2 hosts**. ALB stickiness keeps a browser session on one target. A named volume survives container recreation on that host; it does not provide protection against EC2 termination. Explain this accurately in the viva.
