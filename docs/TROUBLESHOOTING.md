# Troubleshooting by symptom

## Docker command cannot reach its daemon

Open Docker Desktop, wait until the engine is running, and confirm Linux containers. Run `docker version`: both Client and Server sections should be available. A client-only result does not prove the engine is running.

On Ubuntu, check `sudo systemctl status docker`. After joining the Docker group, reconnect your session. Do not change socket permissions to 777.

## Python is not found on Windows

Install Python 3.11+ with PATH enabled, then reopen the terminal. If `py -3` works instead of `python`, use `py -3` for the standard-library scripts. Use the full virtual-environment interpreter path for Selenium; activation is optional.

## Port 8080 is already occupied

Change `HTTP_PORT=8081` in your local `.env`, rerun `python scripts/run.py up`, and open http://localhost:8081/products. Pass `--url http://localhost:8081` to both tests. The AWS bootstrap fixes its own host port at 8080 to match the target group.

## The first build takes a long time or runs out of memory

The original React project has a large dependency tree and sizeable images. Increase Docker Desktop's available memory and ensure free disk space. Build on the laptop rather than on a tiny EC2 host. The cloud pipeline exports prebuilt images so ASG hosts do not compile React.

Dependency deprecation notices from the original Create React App toolchain are separate from a failed build. Use the command's final exit status. A framework migration is not required for this lab; the package retains the original frontend architecture.

## Database authentication fails after changing .env

PostgreSQL initializes its user/password only when its data directory is empty. Changing `POSTGRES_PASSWORD` later does not update the password in an existing named volume. Keep the generated `.env` with its volume. To change a real database password, run the appropriate SQL change before updating the application configuration. Reinitializing a volume deletes its data and should only be done intentionally for a disposable lab database.

## API startup says a relation/table does not exist

Check `python scripts/run.py logs`. Confirm you started via the API image's normal command, `node backend/start.js`, which creates the schema before listening. Starting `backend/index.js` directly is not the normal entry point. The package expects a fresh lab database, not a partially different old schema.

## Frontend loads but products do not

Open `/api/health` on the same web URL. It should return `status: ok` and `database: connected`. Check `docker compose ps` and `docker compose logs --tail 100 api db web`. The frontend should request `/api/products` on its own origin; it should not request localhost:3001 from a cloud browser session.

Inside the API container, `PGHOST` must be `db`, not localhost. Do not publish the database port to solve an internal networking issue.

## Admin login redirects back to login

Check that `.env` still contains the same generated admin credentials used at first initialization. Existing accounts are preserved across restarts; editing `ADMIN_PASSWORD` does not reset an existing account's hash.

For this HTTP lab, use `SESSION_COOKIE_SECURE=false`. An HTTPS-only cookie will not work on a plain HTTP URL. Access UI and API through the same web origin. In AWS, confirm ALB stickiness is enabled and targets use the same release/environment. Cookies and sessions are not shared between the separate per-host databases.

## New product image upload fails

Use `/img/pods1.webp` or another included asset path in the image field. That path requires no external account. Cloudinary file upload is optional and only appears when its frontend build arguments are configured. Unsigned uploads require a valid unsigned upload preset; no Cloudinary API secret belongs in frontend variables.

## Selenium cannot find Chrome or a matching driver

Install Chrome on your laptop and install `tests/requirements.txt` in the interpreter you actually run. Allow the first Selenium Manager download. If your lab blocks that download, provide matching explicit paths using `--browser-binary` and `--driver-path`. Do not copy a random driver version.

Selenium runs on your laptop and opens the remote ALB URL; Chrome does not need to be installed on EC2. On restricted containers, browser sandbox/OS policies can prevent launch even if the app is healthy. Use your normal Windows desktop for the final exam run.

## Selenium fails to find a product card

First verify `/api/products` returns records and `api_smoke.py` passes at the same URL. An empty catalogue, API failure or wrong base URL is an application problem rather than a reason to add arbitrary sleeps. The test uses explicit waits for the real elements.

## AWS deployment fails with AccessDenied

Check the AWS account/profile and permitted region. The template needs IAM instance profiles and network/ALB/ASG creation permissions. Inspect the actual CloudFormation Events entry. Use the account permissions granted by your administrator or instructor; a restricted academy account may need an approved role/adjusted lab setup.

## Stack creation waits for signals or rolls back

Inspect CloudFormation Events, EC2 instance status and the bootstrap log. In Session Manager:

```bash
sudo tail -n 100 /var/log/timepods-bootstrap.log
sudo tail -n 100 /var/log/cloud-init-output.log
sudo systemctl status timepods.service
cd /opt/timepods
sudo docker compose ps
sudo docker compose logs --tail 100
```

Common causes are missing IAM/S3/SSM permissions, region restrictions, unavailable EC2 capacity, network/download failures, an invalid release checksum, or a container startup error. The creation policy intentionally does not claim success just because VMs exist.

The script saves `release/aws-state.json` before provisioning so you can identify and clean up release/parameter resources if stack creation fails. A rolled-back stack may have to be deleted before a fresh deployment under the same name. Preserve failure logs first.

## Targets stay unhealthy

Target group settings must be HTTP, instance targets, port 8080, and `/healthz` expecting 200. The application security group must permit 8080 from the ALB security group. Check `curl http://localhost:8080/healthz` on the instance and inspect the API/DB container health. A healthy HTML page alone does not prove that PostgreSQL is reachable.

## Only one instance appears in the probe

Check that two targets are healthy and the instances have different `APP_INSTANCE_ID` values. The probe intentionally discards affinity cookies, while Selenium retains them. A normal browser refresh with stickiness can legitimately keep returning the same host. Routing order is not a strict alternating contract.

## My order is visible in one session but not another

That is the documented per-host database topology in the exam diagram. Fresh sessions can land on different instances. Stickiness does not replicate data. A production shared database fixes this design limitation; do not hide it by claiming a Docker volume synchronizes itself across EC2 machines.

## Persistence marker vanished

Check whether `down -v`, volume deletion, project-name changes, or EC2 replacement occurred. The guaranteed scope of the script is container recreation with the same named volume on the same host. The root EBS disk is deleted on host termination in this template.

## Auto Scaling does not add a host immediately

Manual desired-capacity changes still require EC2 provisioning and application bootstrap. CPU-based scaling additionally needs the group's average CPU to cross the policy threshold for the alarm evaluation periods. Load both initial hosts if demonstrating the 60% average policy. Check warmup, min/max and scaling activity; do not assume a fixed number of seconds.

## Cloud resources keep reappearing after I stop an instance

The ASG is maintaining its configured capacity. Use the cleanup script to remove the stack after the exam. Verify the stack, ALB, ASG, EC2 hosts, release bucket and parameter were removed. Your manually created resources outside this stack require their own cleanup.
