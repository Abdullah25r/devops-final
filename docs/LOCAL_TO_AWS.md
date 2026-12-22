# Complete pipeline: laptop to AWS

## 1. Understand the deployment before running it

Your store has three services. `web` contains the compiled React frontend and Nginx. Nginx serves browser pages and forwards `/api` requests to `api`. `api` runs Express and connects to `db`, a PostgreSQL container. PostgreSQL's data directory is mounted on a named Docker volume.

| Service | Container port | Published to the host? | Responsibility |
|---|---:|---|---|
| web | 8080 | Yes, default host port 8080 | React pages, SPA routing, API reverse proxy |
| api | 3001 | No | Application API, authentication, database access |
| db | 5432 | No | PostgreSQL records and sessions |

Docker Compose provides the service names `api` and `db` through its network DNS. The browser uses your laptop or Load Balancer URL; it never connects to the hostname `db` or directly to port 5432.

In AWS, the Load Balancer sends HTTP traffic to port 8080 on either of two EC2 instances. The Auto Scaling Group creates and manages these hosts from the launch template. Each host runs the same three-container stack.

### The database design is a lab design

This follows the supplied exam diagram literally: a database container and volume on each EC2 application instance. Each host starts with the same sample catalogue, but later reviews, orders, admin edits and sessions belong to that host. ALB cookie stickiness keeps a normal browser on one target. It does not replicate records or preserve a session after the target is replaced.

For a production store, use shared durable database storage and shared sessions, typically a managed PostgreSQL deployment; scale stateless web/API nodes. Changing to that production topology would change the diagram supplied for this lab. Do not describe the present lab as a globally consistent, highly available database.

## 2. Prepare your Windows laptop

Install Docker Desktop, enable the WSL 2 backend, and choose Linux containers. Docker Desktop must remain running while you use the local application. Allocate enough memory for a React build; 4 GB or more available to Docker is a useful starting point.

Install Python 3.11+ and Google Chrome. The Python scripts use only the standard library except for Selenium. The container builds install Node dependencies inside their images, so local Node is optional.

Extract the project to a short path such as `C:\devops\timepods-devops`. Open that folder in VS Code and open a PowerShell terminal there. All commands below start in this project root.

```powershell
python --version
docker version
docker compose version
python scripts/run.py up
```

The run script generates `.env` once, validates Compose, builds the two custom images, starts PostgreSQL, waits for health checks, and then starts the API and frontend. Later runs preserve the same secrets.

Open http://localhost:8080/products, then open a product. Try adding two different products to the cart and completing a cash-on-delivery order with synthetic details. The sample catalogue and local images work without Neon or Cloudinary.

```powershell
python scripts/run.py credentials
```

Use the printed login at http://localhost:8080/admin. Keep the password output and `.env` private. Existing user records are not imported from Neon; this is a new lab database created from the schema matching the application's queries.

### Know the underlying Docker commands

```powershell
docker build -t timepods-api:exam .
docker build -t timepods-web:exam ./frontend
docker compose up -d --wait --wait-timeout 240
docker compose ps
docker image ls
docker run --rm timepods-api:exam node --version
docker compose exec api node --version
docker volume inspect timepods_pgdata
docker compose config --quiet
```

The two `build` commands create custom images. Compose starts application containers from those images and a PostgreSQL image. The standalone `docker run` overrides the API image's normal command with `node --version`, demonstrating an independent container created from your custom image. `exec` runs an additional process in an already running container. `config --quiet` validates YAML and interpolation without printing secret values.

`docker compose up` reuses existing images. Use `up --build` or the run script after changing application code. The frontend is compiled during image creation; changing its environment after building does not recompile it.

## 3. Verify the application

```powershell
python tests/api_smoke.py
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r tests/requirements.txt
.\.venv\Scripts\python.exe tests/selenium_smoke.py --headful
```

On Linux, use `.venv/bin/python` instead of `.\.venv\Scripts\python.exe`. The API test checks real database reads/writes, protected routes, session login/logout, product CRUD, invalid inputs and checkout totals. The Selenium test controls Chrome, finds visible elements, submits a review, reloads it, checks different cart products, places an order and logs into/out of the admin dashboard.

Selenium Manager normally resolves a compatible browser driver. The first run may need to download it. `--headful` shows the browser; omit that flag for a headless run. You can provide `--browser-binary` and `--driver-path` if your environment requires explicit paths.

Reports go to `reports/api-smoke.json`, `reports/selenium-smoke.json`, and `reports/selenium/`. Preserve your own successful output as evidence. The browser test is the Selenium evidence; the HTTP-only script is a separate supporting test.

## 4. Prove the named volume works

```powershell
python scripts/run.py persist
python scripts/run.py evidence
```

The persistence script inserts a unique database record, captures the original DB container ID, runs Compose down **without deleting volumes**, starts new containers, and reads the same database record. It fails if the container ID did not change or the record disappeared. `reports/persistence.json` records the evidence.

The normal stopping command also retains the volume:

```powershell
python scripts/run.py down
python scripts/run.py up
```

Do not add `-v` to `docker compose down` during this demonstration. That option deletes the named volume. Browser localStorage and Cloudinary images do not prove PostgreSQL volume persistence.

## 5. Prepare AWS access

Install AWS CLI v2 using the official instructions linked in `SOURCES.md`. Authenticate using your existing IAM Identity Center profile or the credentials provided for your own lab account. Credentials stay on your computer; the project does not contain access keys.

```powershell
aws --version
aws sts get-caller-identity
aws configure get region
```

If you use a named profile, set `$env:AWS_PROFILE="your-profile"` in this PowerShell session before running the scripts. An Identity Center profile can be configured with `aws configure sso` and authenticated using `aws sso login --profile your-profile`. Use the profile your instructor/account administrator provides.

The identity must be allowed to create CloudFormation, EC2/VPC, ELBv2, Auto Scaling, IAM roles/instance profiles, CloudWatch scaling alarms, S3 and SSM resources, and pass the EC2 role. Some academy accounts restrict IAM, networking or regions; an AccessDenied requires an allowed account configuration, not a code change that bypasses the restriction.

Choose one region with at least two supported availability zones. The guide uses `us-east-1` as a concrete example. Substitute your region consistently. Do not reuse an unrelated VPC or security group: the template creates an isolated network for this project.

## 6. Create an immutable application release

Run locally after the tests pass:

```powershell
python scripts/aws.py plan --region us-east-1
python scripts/run.py release
```

`plan` explains what will be created without contacting AWS. `release` builds custom Linux amd64 images, pulls the PostgreSQL image, exports these exact image versions, and packages the source and image archive. It excludes `.env`, dependencies, credentials, reports and generated release directories.

The results are `release/timepods-release.tar.gz` and `release/manifest.json`. The manifest includes a SHA-256 checksum and image IDs. The artifact can be much larger than this source ZIP because it carries all three images. This avoids registry credentials and avoids building React on every EC2 launch.

## 7. Deploy the complete two-instance stack

This command creates billable resources in your account. Keep them for your demonstration and clean them up afterward.

```powershell
python scripts/aws.py deploy --region us-east-1
python scripts/aws.py status --region us-east-1
```

Deployment performs these steps:

1. Checks the selected account and validates the CloudFormation template.
2. Creates a private S3 bucket and uploads the release under its content checksum.
3. Stores the generated environment as an SSM SecureString, separate from source and images.
4. Creates the network, Load Balancer, target group, launch template and Auto Scaling Group.
5. Each EC2 host retrieves the release using an IAM role, verifies its checksum, installs Docker, loads the images, retrieves its runtime environment, and starts Compose through systemd.
6. Each host signals CloudFormation only after startup succeeds. Stack creation waits for two successful hosts.

| AWS resource | Configuration and purpose |
|---|---|
| VPC/subnets | One isolated VPC, two public subnets in different AZs, internet gateway; no NAT gateway |
| ALB security group | HTTP port 80 from `AllowedWebCIDR` |
| EC2 security group | Port 8080 only from the ALB security group; no public DB/API ports or SSH |
| Launch template | Ubuntu 24.04 amd64, default t3.small, 30 GB encrypted root disk, required IMDSv2 |
| IAM instance profile | Access to this release object, this environment parameter, SSM management and stack signalling |
| ASG | Minimum 2, desired 2, maximum 3; ELB health checks and 900-second startup grace |
| CPU scaling | Target tracking at average ASG CPU 60%; detailed EC2 monitoring |
| Target group | Instance targets on port 8080; `/healthz`; 200 response required |
| Stickiness | ALB duration cookie, 3600 seconds, to stabilize the per-host lab state |
| Startup service | `timepods.service` runs Compose on reboot; containers also use restart policies |

The script prints the real application URL, and writes `reports/aws-status.json`. Wait until both targets show `healthy`. An initial `initial` state shortly after startup can require another health-check interval.

For restricted access you may pass `--allowed-web-cidr YOUR_PUBLIC_IP/32`; use the address of the computer that will run Selenium. The default is public HTTP for the academic demonstration. It is not a production HTTPS checkout. Use only lab credentials and synthetic customer details. A real deployment needs a domain, an ACM certificate/HTTPS listener, secure cookies and shared durable state.

## 8. Test the Load Balancer URL from your laptop

Copy the exact URL printed by the deployment script:

```powershell
$AppUrl="http://YOUR-ACTUAL-ALB-DNS-NAME"
python tests/api_smoke.py --url $AppUrl
.\.venv\Scripts\python.exe tests/selenium_smoke.py --url $AppUrl --headful
python tests/load_balancer_probe.py --url $AppUrl
```

The browser retains ALB affinity cookies so its write/read/login sequence stays on one instance. The separate probe deliberately ignores these cookies and records the distinct instance IDs answering `/api/instance`. With two healthy targets it should observe both; the exact order/distribution is not guaranteed.

Keep local and cloud test reports separately before rerunning the tests, since filenames are reused. For example, copy `reports` to `evidence-local` before testing AWS, then copy it to `evidence-aws` afterward. Exclude any credentials and real customer data from your submission.

## 9. Demonstrate Linux and Docker on an EC2 host

In the AWS console select one instance belonging to this stack, then **Connect > Session Manager**. The template gives the host the needed role and starts the agent. No SSH key is included or required. Your logged-in AWS identity also needs Session Manager permissions.

```bash
sudo -i
cd /opt/timepods
whoami
pwd
uname -a
ls -la
mkdir -p devops-evidence
printf 'TimePods DevOps lab\n' > devops-evidence/linux-proof.txt
chmod 640 devops-evidence/linux-proof.txt
stat -c '%a %n' devops-evidence/linux-proof.txt
stat -c '%a %n' .env
docker --version
docker compose version
docker compose ps
docker image ls
docker volume inspect timepods_pgdata
curl http://localhost:8080/healthz
python3 scripts/run.py evidence
```

Explain `640`: owner read/write, group read, others no access. `.env` should be `600`. Avoid showing its contents while recording evidence.

You may repeat `python3 scripts/run.py persist` here to show the EC2-local database volume. It briefly restarts containers on that host. During a deliberate outage long enough to fail several ALB checks, suspend the ASG's `ReplaceUnhealthy` process from your laptop first, then resume it as soon as the host is healthy:

```powershell
$AsgName=(Get-Content reports/aws-status.json | ConvertFrom-Json).outputs.AutoScalingGroupName
aws autoscaling suspend-processes --auto-scaling-group-name $AsgName --scaling-processes ReplaceUnhealthy --region us-east-1
```

Run the persistence script in the EC2 session, check local health and the AWS target health, then:

```powershell
aws autoscaling resume-processes --auto-scaling-group-name $AsgName --scaling-processes ReplaceUnhealthy --region us-east-1
python scripts/aws.py status --region us-east-1
```

Resuming health replacement is part of completing this demonstration. Do not terminate an EC2 instance to prove container persistence: that tests a different failure and destroys this lab's host-local database disk.

## 10. Demonstrate the Auto Scaling Group

For a controlled capacity demonstration:

```powershell
python scripts/aws.py scale --region us-east-1 --count 3
python scripts/aws.py status --region us-east-1
```

In the console inspect **Auto Scaling Groups > Activity** and the target group's healthy targets. Wait for the third instance to complete bootstrap. Then return to the normal capacity:

```powershell
python scripts/aws.py scale --region us-east-1 --count 2
```

This manually changes desired capacity; it proves the ASG launches/registers hosts. It is different from a metric-triggered scaling event. The template also creates a genuine CPU target-tracking policy.

To demonstrate that policy if needed, open Session Manager on **both** original EC2 hosts, enter `/opt/timepods`, and run `python3 scripts/cpu_load.py --seconds 420` on each. The bounded test loads their CPU cores and exits automatically. Watch the ASG's average CPU, CloudWatch alarms and scaling activity. Loading just one of two hosts may leave the group average below 60%. Scaling depends on monitoring periods, warmup and alarm evaluation; allow several minutes. After load ends, the policy can scale back toward its minimum of two. Save the actual activity; do not claim automatic scaling based solely on a manual capacity change.

Do this after collecting persistence evidence, because scale-in can terminate a host holding your demo records.

## 11. Update and clean up

Code changes require a new release. The explicit update command can replace instances and lose their local records:

```powershell
python scripts/run.py release
python scripts/aws.py deploy --region us-east-1 --update
```

Export anything you need before updating or deleting. For a simple database export inside an EC2 session:

```bash
cd /opt/timepods
mkdir -p backups
docker compose exec -T db sh -c 'exec pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB"' > backups/timepods.sql
chmod 600 backups/timepods.sql
```

A backup left on that same host is also lost when the host terminates; copy it to a separate durable destination if you need it.

After the exam, delete the resources created by this pipeline:

```powershell
python scripts/aws.py delete --region us-east-1 --confirm-delete
```

The script uses `release/aws-state.json`, deletes the stack, removes this task's release objects/bucket, and deletes its SSM environment parameter. Check the AWS console afterward. Your earlier manually created EC2 instance, if any, is outside this stack and is not deleted by this command. Scaling to zero or stopping a host while the ASG minimum is two is not cleanup; the ASG can launch replacements.

If the automated deletion cannot run, delete the named CloudFormation stack in the console, wait for deletion to complete, then delete the specific release bucket and `/<stack-name>/environment` parameter listed in `release/aws-state.json`. Resolve any `DELETE_FAILED` events before assuming billing has stopped.

## Optional: practice on your existing Ubuntu EC2 first

This is useful rehearsal; a single instance does not fulfill the final Load Balancer/ASG requirement.

Transfer this source ZIP with your chosen SSH/SCP or upload method. Use your own key privately; never put it in the project. On Ubuntu:

If Docker and Compose already work on that host, verify their versions and skip the Docker installer. The main automated ASG route uses fresh Ubuntu hosts.

```bash
sudo apt-get update
sudo apt-get install -y unzip python3
unzip TimePods_DevOps_Complete.zip
cd timepods-devops
sudo bash scripts/install-docker-ubuntu.sh
```

Reconnect after the installer adds your user to the Docker group. On a small host building React can require more memory; use a sufficiently sized practice instance or build/export on your laptop as the main pipeline does.

```bash
cd timepods-devops
python3 scripts/run.py up
python3 scripts/run.py credentials
curl http://localhost:8080/healthz
```

For this single-host practice only, allow inbound TCP 8080 from your laptop's public IP in that instance's security group and browse its public IP on port 8080. The final template instead permits EC2 port 8080 only from its ALB security group.
