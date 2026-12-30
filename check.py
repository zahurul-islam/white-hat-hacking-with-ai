#!/usr/bin/env python3
"""Check your work.  python3 check.py 2   or   python3 check.py 2 --step 1"""
import argparse
import ast
import importlib
import os
import pathlib
import re
import sys
import traceback
import unittest

HERE = pathlib.Path(__file__).resolve().parent if "__file__" in globals() \
    else pathlib.Path.cwd()


class Result(unittest.TestResult):
    """Remember each error itself, not only its text."""

    def __init__(self):
        super().__init__()
        self.bad = []                       # (test, error)

    def addError(self, test, err):
        super().addError(test, err)
        self.bad.append((test, err[1]))

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.bad.append((test, err[1]))

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            self.bad.append((test, err[1]))


def place(error, part=""):
    """The last line of this folder that the error passed: (file, number)."""
    if isinstance(error, SyntaxError) and error.filename:
        spots = [(error.filename, error.lineno)]
    else:
        spots = [(f.filename, f.lineno)
                 for f in traceback.extract_tb(error.__traceback__)]
    for name, number in reversed(spots):
        path = pathlib.Path(name)
        if path.is_absolute() and path.is_relative_to(HERE):
            name = path.relative_to(HERE).as_posix()
            if name.startswith(part):
                return name, number
    return None


def reason(error, part="", where=False):
    """One line that names the error, and its place if it helps."""
    kind = type(error)
    name = kind.__name__ if kind.__module__ in ("builtins", "__main__") \
        else f"{kind.__module__}.{kind.__name__}"
    text = str(error.msg if isinstance(error, SyntaxError) else error).strip()
    line = f"{name}: {text.splitlines()[0]}"[:110] if text else name
    spot = place(error, part) or place(error)
    if spot and (where or not isinstance(error, AssertionError)):
        line += f" ({spot[0]}, line {spot[1]})"
    return line


def unfinished(error, file, step):
    """The step whose NotImplementedError in your file stopped this test."""
    while error is not None:
        last = traceback.extract_tb(error.__traceback__)[-1:]
        if (type(error) is NotImplementedError and last
                and pathlib.Path(last[0].filename) == HERE / file):
            named = re.fullmatch(r"step (\d+)", str(error))
            return int(named[1]) if named else step
        error = error.__cause__ or error.__context__
    return None


def still_open(file):
    """The steps whose starter line is still in the file."""
    found = set()
    for node in ast.walk(ast.parse((HERE / file).read_text(encoding="utf-8"))):
        if isinstance(node, ast.Raise) and isinstance(node.exc, ast.Call) \
                and getattr(node.exc.func, "id", "") == "NotImplementedError":
            named = re.search(r"'step (\d+)'", ast.dump(node.exc))
            if named:
                found.add(int(named[1]))
    return found


def check_step(step, tests, file):
    """Run the tests of one step, print the result, return True if it passed."""
    total = tests.countTestCases()
    result = Result()
    tests.run(result)
    setup = [(t, e) for t, e in result.bad if not isinstance(t, unittest.TestCase)]
    bad = [(t, e) for t, e in result.bad if isinstance(t, unittest.TestCase)]
    waits = {unfinished(e, file, step) for _, e in bad} - {None}
    real = [(t, e) for t, e in bad if unfinished(e, file, step) is None]
    if waits and step in still_open(file):
        waits.add(step)
    good = result.testsRun - len({t.id() for t, _ in bad})
    word = ("NOT RUN" if setup else "to do" if step in waits
            else "FAILED" if real else "waiting" if waits else "passed")
    print(f"  step {step}: {word} ({good} of {total} tests)")
    for test, error in setup:
        when = "start" if str(test).startswith("setUp") else "end"
        print(f"    the tests could not {when}: {reason(error, where=True)}")
    for test, error in real:
        print(f"    {test.id().split('.')[-1]}: {reason(error, file)}")
    for other in sorted(waits - {step}):
        if step not in waits:
            print(f"    needs step {other}, which is not finished")
    return not result.bad


def main():
    p = argparse.ArgumentParser(description="Check a chapter's exercises.")
    p.add_argument("chapter", type=int, nargs="?", choices=range(1, 27),
                   metavar="chapter", help="chapter number, 1-26")
    p.add_argument("--step", type=int, help="check one step of this chapter only")
    p.add_argument("--solution", action="store_true", help="run the author's solution")
    a = p.parse_args()
    if a.step is not None and not a.chapter:
        p.error("--step needs a chapter, for example: check.py 2 --step 1")
    kind = "solutions" if a.solution else "exercises"
    os.environ["WHA_TARGET"] = kind
    failed = False
    chapters = [a.chapter] if a.chapter else range(1, 27)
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
        file = f"{kind}/ch{n:02}.py"
        try:
            importlib.import_module(f"{kind}.ch{n:02}")
        except (Exception, SystemExit) as error:  # one mistake, so one message
            print(f"  Your file cannot be loaded, so no test ran:\n"
                  f"    {reason(error, file, where=True)}")
            for step, tests in sorted(steps.items()):
                print(f"  step {step}: NOT RUN (0 of {tests.countTestCases()} tests)")
            failed = True
            continue
        for step, tests in sorted(steps.items()):
            failed = not check_step(step, tests, file) or failed
    return failed


if __name__ == "__main__":
    sys.exit(main())
