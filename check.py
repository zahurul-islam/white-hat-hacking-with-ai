#!/usr/bin/env python3
"""Check your work.  python3 check.py 2   or   python3 check.py 2 --step 1"""
import argparse
import os
import re
import sys
import unittest


def reason(text):
    """The line of a traceback that names the error."""
    lines = text.strip().splitlines()
    named = [x for x in lines if re.match(r"[\w.]*(Error|Scope|Exception|Exit)\b", x)]
    return (named or lines)[-1][:110]


def main():
    p = argparse.ArgumentParser(description="Check a chapter's exercises.")
    p.add_argument("chapter", type=int, nargs="?", choices=range(1, 22),
                   metavar="chapter", help="chapter number, 1-21")
    p.add_argument("--step", type=int, help="check one step only")
    p.add_argument("--solution", action="store_true", help="run the author's solution")
    a = p.parse_args()
    os.environ["WHA_TARGET"] = "solutions" if a.solution else "exercises"
    failed = False
    chapters = [a.chapter] if a.chapter else range(1, 22)
    for n in chapters:
        suite = unittest.defaultTestLoader.loadTestsFromName(f"tests.test_ch{n:02}")
        steps = {}
        for test in [t for group in suite for t in group]:
            step = int(re.search(r"step(\d+)", test.id()).group(1))
            if a.step in (None, step):
                steps.setdefault(step, unittest.TestSuite()).addTest(test)
        if not steps:
            p.error(f"chapter {n} has no step {a.step}")
        print(f"Chapter {n}")
        for step, tests in sorted(steps.items()):
            result = unittest.TestResult()
            tests.run(result)
            bad = result.errors + result.failures
            todo = any("NotImplementedError" in text for _, text in bad)
            word = "to do" if todo else "FAILED" if bad else "passed"
            print(f"  step {step}: {word} ({result.testsRun - len(bad)} of {result.testsRun} tests)")
            failed = failed or bool(bad)
            if bad and not todo:
                for test, text in bad:
                    print(f"    {test.id().split('.')[-1]}: {reason(text)}")
    return failed


if __name__ == "__main__":
    sys.exit(main())
