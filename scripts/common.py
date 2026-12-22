from pathlib import Path
from datetime import datetime, timezone
import json
import shutil
import subprocess
import urllib.request
import time
from setup_env import ROOT, read_env, setup

def run(args, capture=False, check=True, **kwargs):
    print("+ " + " ".join(str(arg) for arg in args), flush=True)
    return subprocess.run([str(arg) for arg in args], cwd=ROOT, check=check,
        text=True, capture_output=capture, **kwargs)

def require(name):
    if not shutil.which(name): raise RuntimeError(f"{name} is not installed or not on PATH. See START_HERE.md.")

def compose(*args, capture=False, check=True):
    return run(["docker", "compose", "-f", ROOT / "docker-compose.yml", *args], capture=capture, check=check)

def now(): return datetime.now(timezone.utc).isoformat()

def write_report(name, value):
    folder = ROOT / "reports"
    folder.mkdir(exist_ok=True)
    target = folder / name
    target.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {target.relative_to(ROOT)}")
    return target

def wait_http(url, timeout=180):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                data = json.load(response)
                if data.get("status") == "ok": return data
        except Exception: pass
        time.sleep(2)
    raise RuntimeError(f"Application did not become ready: {url}. Run python scripts/run.py logs")
