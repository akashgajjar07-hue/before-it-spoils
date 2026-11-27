#!/usr/bin/env python3
"""Verify that frozen configuration files have not changed since freezing.
   python3 -I freeze_check.py            → exit 0 if all hashes match, 2 otherwise
   python3 -I freeze_check.py --refreeze → rewrite FROZEN_HASHES.txt (only with a logged decision)"""
import hashlib, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
FILES = ["config/policies_frozen_v1.json", "config/experiment_frozen_v1.json"]
HASHES = ROOT / "config" / "FROZEN_HASHES.txt"

def digest(p):
    return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()

def main(argv):
    if "--refreeze" in argv:
        HASHES.write_text("".join(f"{digest(f)}  {f}\n" for f in FILES)); print("refrozen"); return 0
    want = dict(line.split("  ", 1)[::-1] for line in HASHES.read_text().splitlines() if line.strip())
    bad = [f for f in FILES if want.get(f) != digest(f)]
    for f in FILES:
        print(("OK      " if f not in bad else "CHANGED ") + f)
    return 2 if bad else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
