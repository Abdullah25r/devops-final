# Exam requirements and your evidence

Based on the uploaded CSC418 DevOps for Cloud Computing lab midterm: practical implementation is 10 marks and the viva is 15 marks. The expected architecture is two Linux EC2 application instances behind a Load Balancer, managed by an Auto Scaling Group, with containerized application/database services and Selenium testing.

| Practical task | Marks | Implementation in this package | Evidence you must capture after running |
|---|---:|---|---|
| AWS Load Balancer and Auto Scaling | 2 | `infra/aws-stack.yaml`, `scripts/aws.py`, `/api/instance`, load balancer probe | ALB URL serving the store; two healthy target IDs; ASG min/desired/max; capacity activity |
| Linux administration | 1 | Linux command walkthrough | `pwd`, `whoami`, `uname`, created directory/file, `chmod 640` and `stat` output on EC2 |
| Docker installation and images | 2 | Ubuntu installer, root/frontend Dockerfiles | Docker/Compose versions on EC2, a build log, custom image names, running containers, standalone `docker run` output |
| Docker volumes | 1 | Named `timepods_pgdata` volume and real record recreation script | `docker volume inspect`, `reports/persistence.json`, different DB container IDs and retained SQL marker |
| Docker Compose | 2 | Three services with a bridge network and readiness checks | Explain YAML, `docker compose ps` showing web/API/db; database table output |
| Selenium | 2 | `tests/selenium_smoke.py` | Successful execution against the **ALB URL**, visible element assertions, JSON report and generated screenshots |
| **Total** | **10** | | |

The ZIP is preparation, not evidence that AWS resources already exist. Your real console screenshots, terminal outputs and public URL establish the final deployment.

## Suggested demonstration order

1. Open the store through the Load Balancer URL and show a seeded product.
2. Show both healthy target IDs and the ASG configuration/activity.
3. Run the cookie-free load-balancer probe and show two EC2 instance IDs.
4. Enter one EC2 instance through Session Manager and demonstrate Linux permissions.
5. Show Dockerfiles, installed versions, custom images and the three running containers.
6. Demonstrate database persistence after container recreation on that host, following the maintenance instructions.
7. Execute Selenium from your laptop against the Load Balancer URL and show its successful assertions.
8. Explain the per-host database limitation and the production shared-database alternative.

## Evidence folder to assemble yourself

Keep local and AWS evidence separate. A practical submission can contain the source ZIP, Load Balancer URL, your successful reports, and screenshots of the relevant AWS resources and commands. Never include `.env`, AWS access keys, SSH private keys or real customer information.

The scripts generate:

- `reports/api-smoke.json`
- `reports/selenium-smoke.json`
- `reports/selenium/01-products.png`
- `reports/selenium/02-admin-dashboard.png`
- `reports/persistence.json`
- `reports/docker-evidence.json`
- `reports/aws-status.json`
- `reports/load-balancer.json`

Some reports are generated on EC2 while others are generated on your laptop; copy the ones needed for your submission. Do not fabricate outputs or edit a failure into a pass. Fix the cause and rerun the check.

## What the viva assesses

| Topic | Marks | Your preparation |
|---|---:|---|
| EC2, load balancing and Auto Scaling | 3 | Target groups, health checks, AZs, launch templates, desired capacity, CPU policy |
| Linux commands and permissions | 2 | Navigation, processes, ownership, 640/600/755 |
| Images, Dockerfile and containers | 3 | Build layers, image vs process, multi-stage frontend build, non-root runtime |
| Volumes and persistence | 2 | Container filesystem vs named volume; host termination limitation |
| Compose and communication | 3 | Service DNS, published ports, bridge network, health-based startup |
| Selenium | 2 | Browser driver, locators, explicit waits, assertions and exit status |
| **Total** | **15** | |

Read `VIVA.md`, and practice explaining each file in your own words. The exam instructions prohibit copying another student's repository, Dockerfile or YAML and require you to understand your work. Review and personalize this configuration to your own project and follow any additional instructor rules for assistance.
