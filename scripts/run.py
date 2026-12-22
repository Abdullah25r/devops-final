"""Local lifecycle and release packaging. Works in PowerShell, cmd and Linux."""
import argparse
import gzip
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path
from common import ROOT, compose, now, read_env, require, run, setup, wait_http, write_report

EXCLUDED_DIRS = {"node_modules", ".git", ".aws", ".venv", "venv", "__pycache__", "build", "release", "reports", "backups", "evidence", "evidence-local", "evidence-aws"}

def source_files():
    for base, directories, files in os.walk(ROOT):
        directories[:] = sorted(d for d in directories if d not in EXCLUDED_DIRS)
        for name in sorted(files):
            if (name in (".env", "credentials.txt") or (name.startswith(".env.") and name != ".env.example") or
                name.endswith((".pem", ".key", ".zip", ".pyc", ".log"))): continue
            yield Path(base) / name

def psql(sql):
    result = compose("exec", "-T", "db", "sh", "-c",
        'exec psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" "$@"',
        "sh", "-Atc", sql, capture=True)
    return result.stdout.strip()

def persist():
    env = read_env()
    marker = "exam-" + secrets.token_hex(10)
    before = compose("ps", "-q", "db", capture=True).stdout.strip()
    if not before: raise RuntimeError("Start the app before the persistence demonstration.")
    psql(f"INSERT INTO persistence_evidence(marker) VALUES ('{marker}');")
    volume = env.get("COMPOSE_PROJECT_NAME", "timepods") + "_pgdata"
    print("Recreating all three containers; retaining the named volume.")
    compose("down")
    compose("up", "-d", "--no-build", "--wait", "--wait-timeout", "180")
    after = compose("ps", "-q", "db", capture=True).stdout.strip()
    retained = psql(f"SELECT marker FROM persistence_evidence WHERE marker='{marker}';")
    if before == after or retained != marker: raise RuntimeError("Persistence demonstration failed.")
    report = {"timestamp": now(), "result": "PASS", "volume": volume,
        "old_db_container": before, "new_db_container": after, "retained_marker": retained,
        "scope": "Container recreation on the same host; no volume deletion or instance replacement."}
    write_report("persistence.json", report)
    print("PASS: the DB container ID changed and its database record survived.")

def evidence():
    env = read_env()
    records = {"timestamp": now(), "scope": "Evidence captured on this host."}
    commands = {
        "docker_version": ["docker", "--version"],
        "compose_version": ["docker", "compose", "version"],
        "containers": ["docker", "compose", "ps"],
        "custom_images": ["docker", "image", "ls", "--filter", "reference=timepods-*"],
        "volume": ["docker", "volume", "inspect", env.get("COMPOSE_PROJECT_NAME", "timepods") + "_pgdata"],
    }
    for key, command in commands.items(): records[key] = run(command, capture=True).stdout
    records["database_tables"] = psql("SELECT tablename FROM pg_tables WHERE schemaname='public' ORDER BY tablename;")
    write_report("docker-evidence.json", records)

def release():
    env = setup()
    compose("build", "--pull")
    images = [f"timepods-api:{env['APP_IMAGE_TAG']}", f"timepods-web:{env['APP_IMAGE_TAG']}", f"timepods-db:{env['APP_IMAGE_TAG']}"]
    image_info = []
    for image in images:
        item = json.loads(run(["docker", "image", "inspect", image], capture=True).stdout)[0]
        if item["Architecture"] != "amd64": raise RuntimeError(f"{image} is not amd64; rebuild for the template's x86 EC2 instances.")
        image_info.append({"image": image, "id": item["Id"], "architecture": item["Architecture"]})
    target = ROOT / "release"
    target.mkdir(exist_ok=True)
    image_archive = target / "images.tar.gz"
    print("Exporting the three exact image versions used by this release...")
    process = subprocess.Popen(["docker", "image", "save", *images], cwd=ROOT, stdout=subprocess.PIPE)
    try:
        with gzip.open(image_archive, "wb", compresslevel=1) as output:
            shutil.copyfileobj(process.stdout, output)
    finally:
        process.stdout.close()
    if process.wait() != 0: raise RuntimeError("Docker image export failed.")
    archive = target / "timepods-release.tar.gz"
    with tarfile.open(archive, "w:gz", compresslevel=1) as output:
        for path in source_files(): output.add(path, arcname=path.relative_to(ROOT), recursive=False)
        output.add(image_archive, arcname="images.tar.gz", recursive=False)
    with archive.open("rb") as handle: digest = hashlib.file_digest(handle, "sha256").hexdigest()
    manifest = {"created": now(), "archive": archive.name, "sha256": digest, "images": image_info,
        "secrets_included": False}
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Release ready: {archive.relative_to(ROOT)} ({archive.stat().st_size // 1048576} MiB)")
    return manifest

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["setup", "up", "down", "status", "logs", "health", "credentials", "persist", "evidence", "release"])
    args = parser.parse_args()
    if args.command == "setup":
        setup(); print(".env is ready; existing credentials were preserved."); return
    if args.command == "credentials":
        env = read_env()
        if not env: raise RuntimeError("Run setup first.")
        print("Admin name:", env["ADMIN_NAME"])
        print("Admin password:", env["ADMIN_PASSWORD"])
        print("Keep this output private."); return
    require("docker")
    run(["docker", "info"], capture=True)
    run(["docker", "compose", "version"])
    if args.command == "up":
        env = setup()
        compose("config", "--quiet")
        compose("up", "-d", "--build", "--wait", "--wait-timeout", "240")
        health = wait_http(f"http://localhost:{env['HTTP_PORT']}/healthz")
        print(json.dumps(health)); print(f"Open http://localhost:{env['HTTP_PORT']}/products")
    elif args.command == "down": compose("down")
    elif args.command == "status": compose("ps")
    elif args.command == "logs": compose("logs", "--tail", "100")
    elif args.command == "health":
        print(json.dumps(wait_http(f"http://localhost:{read_env().get('HTTP_PORT', '8080')}/healthz", timeout=10), indent=2))
    elif args.command == "persist": persist()
    elif args.command == "evidence": evidence()
    elif args.command == "release": release()

if __name__ == "__main__":
    try: main()
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        if isinstance(error, subprocess.CalledProcessError) and error.stderr: print(error.stderr, file=sys.stderr)
        sys.exit(1)
