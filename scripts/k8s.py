"""Deploy TimePods to the current Kubernetes context and show its state."""
import argparse
import json
import subprocess
import sys
from common import ROOT, require, run, setup

NS = "timepods"

def secret(env):
    """Send the Secret through stdin so passwords never appear in a command line."""
    manifest = {"apiVersion": "v1", "kind": "Secret", "type": "Opaque",
        "metadata": {"name": "timepods-secret", "namespace": NS},
        "stringData": {key: env[key] for key in ("POSTGRES_PASSWORD", "SESSION_SECRET_KEY", "ADMIN_PASSWORD")}}
    run(["kubectl", "apply", "-f", "-"], input=json.dumps(manifest))

def deploy():
    env = setup()
    run(["kubectl", "apply", "-f", ROOT / "k8s/namespace.yaml"])
    secret(env)
    run(["kubectl", "apply", "-k", ROOT / "k8s"])
    for target in ("statefulset/db", "deployment/api", "deployment/web"):
        run(["kubectl", "-n", NS, "rollout", "status", target, "--timeout=240s"])
    status()

def status():
    run(["kubectl", "get", "nodes"])
    run(["kubectl", "-n", NS, "get", "pods", "-o", "wide"])
    run(["kubectl", "-n", NS, "get", "svc"])

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["deploy", "status"])
    args = parser.parse_args()
    require("kubectl")
    deploy() if args.command == "deploy" else status()

if __name__ == "__main__":
    try: main()
    except (RuntimeError, subprocess.CalledProcessError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        sys.exit(1)
