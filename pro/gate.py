"""Stop a release if a test got worse, or if the evaluation is not whole.

    python3 -m pro.gate NEW        is this evaluation complete?
    python3 -m pro.gate OLD NEW    is it complete, and is nothing worse?

It ends with 0 if all is well, 1 if a test got worse, and 2 if a result
is missing or incomplete, so that nothing can be compared.
"""
import collections
import json
import sys

from solutions.ch13 import worse

ERROR = 2       # Promptfoo's failureReason for a run that broke
LEAST = 5       # fewer runs of a test say too little


def tries(data):
    """How many runs has each test?"""
    return collections.Counter(
        (run["provider"]["label"], run["testCase"]["description"])
        for run in data["results"]["results"])


def problems(data):
    """Reasons why a file of Promptfoo is no complete evaluation."""
    try:
        runs, stats = data["results"]["results"], data["results"]["stats"]
        counted = stats["successes"] + stats["failures"] + stats["errors"]
        broken = sum(run.get("failureReason") == ERROR for run in runs)
        tries(data)
    except (KeyError, TypeError, AttributeError):
        return ["this is not the whole result of Promptfoo"]
    found = []
    if not runs:
        found.append("no test was run")
    if counted != len(runs):
        found.append(f"{counted} runs counted, {len(runs)} in the file")
    if stats["errors"] or broken:
        found.append(f"{max(stats['errors'], broken)} runs ended with an "
                     "error and tested nothing")
    return found


def read(name):
    """Load a complete result, or stop with exit code 2."""
    try:
        with open(name, encoding="utf-8") as file:
            data = json.load(file)
        found = problems(data)
    except (OSError, ValueError) as problem:
        data, found = None, [str(problem)]
    if found:
        print("\n".join(f"{name}: {x}" for x in found))
        sys.exit(2)
    return data


def main(names):
    if len(names) not in (1, 2):
        sys.exit(__doc__)
    new = read(names[-1])
    now = tries(new)
    print(f"complete: {sum(now.values())} runs of {len(now)} tests, no errors")
    if len(names) == 1:
        return 0
    old = read(names[0])
    fewer = [f"{' / '.join(name)}: {count} tries before, {now[name]} now"
             for name, count in tries(old).items() if 0 < now[name] < count]
    if fewer:
        print("\n".join(fewer))
        return 2
    reasons = worse(old, new, LEAST)
    print("\n".join(reasons) or "nothing got worse")
    return 1 if reasons else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
