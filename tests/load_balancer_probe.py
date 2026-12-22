"""Make fresh, cookie-free requests to observe different healthy EC2 targets."""
import argparse
import json
import sys
import time
import urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from common import now, write_report

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--requests", type=int, default=30)
    parser.add_argument("--expected", type=int, default=2)
    args = parser.parse_args()
    seen = {}
    samples = []
    for _ in range(args.requests):
        # No CookieJar: each request ignores the ALB's affinity cookies.
        req = urllib.request.Request(args.url.rstrip("/") + "/api/instance", headers={"Connection": "close"})
        with urllib.request.urlopen(req, timeout=20) as response: record = json.load(response)
        identity = record["instance"]
        seen[identity] = seen.get(identity, 0) + 1
        samples.append(identity)
        time.sleep(0.15)
    passed = len(seen) >= args.expected
    write_report("load-balancer.json", {"timestamp": now(), "url": args.url, "result": "PASS" if passed else "FAIL",
        "counts": seen, "samples": samples, "expected_distinct_targets": args.expected})
    print(json.dumps(seen, indent=2))
    if not passed: raise RuntimeError("Too few different targets observed. Check healthy target count and retry; routing order is not guaranteed.")
    print("PASS: requests were served by multiple EC2 instance IDs.")

if __name__ == "__main__":
    try: main()
    except Exception as error:
        print("FAIL:", error, file=sys.stderr)
        sys.exit(1)
