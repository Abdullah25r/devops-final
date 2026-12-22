"""Optional, bounded CPU load for demonstrating the ASG's CPU policy on lab EC2 hosts."""
import argparse
import multiprocessing
import time
import os

def work(seconds):
    deadline = time.monotonic() + seconds
    value = 1
    while time.monotonic() < deadline: value = (value * 1664525 + 1013904223) % 4294967296

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seconds", type=int, default=420)
    args = parser.parse_args()
    if not 1 <= args.seconds <= 600: parser.error("Use 1-600 seconds.")
    count = min(os.cpu_count() or 1, 4)
    print(f"Loading {count} CPU cores for {args.seconds} seconds; the processes exit automatically.")
    workers = [multiprocessing.Process(target=work, args=(args.seconds,)) for _ in range(count)]
    try:
        for worker in workers: worker.start()
        for worker in workers: worker.join()
    finally:
        for worker in workers:
            if worker.is_alive(): worker.terminate()
