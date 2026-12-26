"""Stop a release if a test got worse: python3 -m pro.gate OLD NEW"""
import json
import sys

from solutions.ch13 import worse

if __name__ == "__main__":
    with open(sys.argv[1]) as old, open(sys.argv[2]) as new:
        reasons = worse(json.load(old), json.load(new))
    print("\n".join(reasons) or "nothing got worse")
    sys.exit(1 if reasons else 0)
