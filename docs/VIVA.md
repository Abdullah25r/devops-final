# Viva preparation: explain your own deployment

## Your opening explanation

"I deployed my TimePods e-commerce project. The frontend is React, served by Nginx. Express provides the backend, and PostgreSQL stores products, orders, reviews and admin sessions. Docker Compose starts three containers and connects them over a bridge network. PostgreSQL uses a named volume. In AWS, an Application Load Balancer sends traffic to two EC2 instances managed by an Auto Scaling Group. Selenium opens the Load Balancer URL and verifies the application through a real browser."

Then immediately acknowledge that the exam diagram uses a database per host, so records are instance-local and ALB stickiness stabilizes a browser's session. This shows that you understand what you built.

## Docker fundamentals

**What is a Dockerfile?** A text recipe for building an image. It selects a base image, installs dependencies, copies code and sets the default startup command. It is not a running process.

**What is an image?** A set of filesystem layers and configuration used to create containers. Think of an executable plus its runtime environment and dependencies. An image can be stored without a container currently running.

**What is a container?** An isolated process or group of processes created from an image, with its own writable filesystem layer, networking and configured resource controls. Containers share the host kernel. It is more precise than saying Docker cuts a slice of RAM and throws an image into it.

**Does Compose allocate a fixed slice of RAM/CPU automatically?** No. Compose describes services and asks the Docker Engine to create/run them. Specific resource limits apply when you configure them. This package does not claim hard CPU/RAM limits for each service.

**What do `build`, `run`, `up`, and `exec` do?** `docker build` creates an image; `docker run` creates/starts a new container from an image; `docker compose up` creates/starts the YAML's services and related objects; `docker exec` runs an additional command inside an existing container.

**Why two Dockerfiles?** One builds the API image. The other builds React with Node, then copies only its static build into an Nginx runtime image. The frontend runtime does not need the Node build toolchain.

**Why copy package files before source?** Dependency installation can reuse a cached layer if dependencies did not change. `npm ci` uses the lockfile for reproducible dependency resolution.

**What does `USER node` or `USER nginx` do?** Runs the application as an unprivileged user within its container. Docker/EC2 administration still has its own host permissions.

**What does `8080:8080` mean?** Host port 8080 forwards to container port 8080. The left side is what the host publishes; the right side is where Nginx listens inside its container.

## Compose, networking and startup

**Why three containers?** The frontend server, backend application and database have different responsibilities and lifecycles. The exam requires at least two; three satisfies that requirement.

**How does the API reach PostgreSQL?** Through `PGHOST=db` and port 5432 on the Compose bridge network. Docker's embedded DNS resolves the service name `db`.

**Why not use localhost for the DB host?** Inside the API container, localhost means the API container itself. PostgreSQL is in another container, so the service hostname is needed.

**Why can the browser not fetch `http://api:3001`?** The browser runs on the user's computer and cannot resolve Compose's private service DNS. It calls `/api` on the public web origin; Nginx forwards internally.

**Why are DB and API ports not published?** The only public application entry point is the frontend/Nginx service. The API and DB communicate internally. The EC2 security group permits web traffic only from the ALB security group.

**Does depends_on alone mean the DB is ready?** Basic dependency order only means a container has started. This configuration uses `condition: service_healthy` plus database connection retries and application readiness checks.

**What does `/healthz` check?** Nginx forwards it to `/api/health`. The API performs a real `SELECT 1` against PostgreSQL. A 200 response establishes that the web-to-API-to-database path is working; it is not a complete correctness test of every feature.

## Database and volumes

**Where is data stored?** PostgreSQL writes to `/var/lib/postgresql/data`, mounted from `timepods_pgdata` on that EC2 host. Docker manages the volume separately from the container's writable layer.

**How did you prove persistence?** I inserted a unique SQL marker, captured the original DB container ID, removed/recreated the containers without deleting the volume, and queried the same marker from the new DB container. My report shows different container IDs and the retained record.

**Does restart prove container recreation?** Restarting keeps the same container. The provided script uses Compose down/up, producing a different container ID.

**What does `down -v` do?** Removes the project's named volumes as well as containers/networks. It would delete this lab database. Normal `down` retains the named volume.

**Does the volume survive EC2 termination?** Not in this template. The volume is on the host's root EBS disk, which is deleted on termination. A Docker named volume is not a backup or a cross-instance replicated database.

**Does preserving the browser cart prove DB persistence?** No. The cart is stored in localStorage in the browser. Reviews, orders and the SQL marker exercise PostgreSQL storage.

**What changed from Neon?** The lab now runs PostgreSQL in a Docker container with a schema and seed process. Neon was an external database and could not establish that this application's records were stored in the required local Docker volume.

**Why are admin sessions in PostgreSQL?** They survive an API container recreation on the same host and avoid the default in-process MemoryStore. In this lab, each host's separate database still gives it separate sessions.

## AWS concepts

**What is EC2?** A virtual machine. Ubuntu and the Docker Engine run on it. The three application containers run on that VM.

**What is an ALB target group?** A collection of registered destinations with a protocol, port and health-check configuration. Our targets are EC2 instance IDs on port 8080.

**What does the ALB do?** Accepts HTTP requests, checks target health and forwards traffic to healthy registered instances. It does not copy database rows or create application containers.

**What does the ASG do?** Maintains the configured EC2 capacity and replaces unhealthy hosts using a launch template. The template/user-data bootstrap is how new hosts automatically receive Docker and this application.

**Why two AZs?** They distribute the application hosts across separate availability zones. The ALB spans both subnets. Application placement across AZs does not by itself make our local databases globally consistent.

**What are min, desired and max?** The lower bound, current target count, and upper bound for group capacity. Ours are 2, 2, and 3 at creation.

**What is the difference between manual scaling and automatic scaling?** Changing desired capacity manually asks the ASG to launch/terminate hosts. Our separate target-tracking policy reacts to average ASG CPU around a target of 60%. Show actual scaling activity to substantiate the kind of event you claim.

**What is a health-check grace period?** An initial window before ASG acts on failing additional health checks for a new in-service instance. It gives user data time to install/load/start the app. It does not permanently disable health monitoring.

**What happens if I stop an ASG instance?** The group can detect it as unhealthy and launch a replacement to maintain desired capacity. Stopping hosts is not a reliable way to stop billing while the ASG still requires two hosts.

**What are sticky sessions?** ALB affinity cookies help keep a browser's requests on one target. They can stabilize state stored locally. They do not replicate data, and a failed/removed target can cause a browser to move to another host.

**How do new instances get the code and secrets?** An IAM role permits reading the private image/source release from S3 and the environment SecureString from SSM. The release checksum is checked, images are loaded, and Compose starts through systemd. AWS access keys are not embedded in the application.

**Why S3 instead of rebuilding on EC2?** It transports the exact exported image versions built locally. The EC2 instance loads/runs them, which makes automatic launches faster and avoids compiling React on each new host. A container registry is another valid transport approach.

## Selenium and testing

**What is Selenium WebDriver?** An interface that controls a real browser through its driver. Our Python test locates page elements, enters form data, clicks buttons and asserts results.

**Why use explicit waits?** React and API requests finish asynchronously. The test waits for specific visible/clickable elements or state rather than assuming a fixed sleep is always enough.

**What does the Selenium script verify?** Product cards/headings, review creation after reload, different cart product IDs, order success, admin login after reload, product creation/deletion with a local image, the orders table/receipt, and logout protection.

**What if a test fails?** The script exits with a nonzero status and writes a failure report/screenshot when possible. Fix the actual issue and rerun. A screenshot alone is not a passing assertion.

**Why test the ALB URL?** The exam deployment includes the full ALB-to-EC2 application path. Testing only localhost would not prove the publicly deployed route works.

**Why also have an API test?** It verifies database-backed operations and backend authorization/pricing directly. It supports the browser test but does not replace the Selenium requirement.

## Three honest limitations to remember

1. The per-host database matches the lab diagram but is not a production shared-state design.
2. Container recreation retains the volume; host replacement, volume deletion and root-disk deletion can lose its records.
3. The supplied ALB listener is HTTP for a synthetic academic demonstration. Production use needs HTTPS and the associated cookie/domain configuration.
