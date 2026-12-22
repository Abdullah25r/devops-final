"""Create local credentials once. Never overwrite existing secrets on a rerun."""
from pathlib import Path
import os
import secrets

ROOT = Path(__file__).resolve().parents[1]

def read_env(path=None):
    result = {}
    path = path or ROOT / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                key, value = line.split("=", 1)
                result[key.strip()] = value.strip().strip("\"'")
    return result

def setup():
    path = ROOT / ".env"
    current = read_env(path)
    defaults = read_env(ROOT / ".env.example")
    for key, value in defaults.items():
        current.setdefault(key, value)
    for key in ("POSTGRES_PASSWORD", "SESSION_SECRET_KEY", "ADMIN_PASSWORD"):
        if not current.get(key) or current[key] == "GENERATE_ME":
            current[key] = secrets.token_hex(32 if key == "SESSION_SECRET_KEY" else 16)
    # Values generated above are shell/Compose-safe and require no quoting.
    path.write_text("\n".join(f"{key}={value}" for key, value in current.items()) + "\n", encoding="utf-8")
    if os.name != "nt": path.chmod(0o600)
    return current

if __name__ == "__main__":
    setup()
    print(".env is ready. Existing credentials were preserved. Use run.py credentials to view your admin login.")
