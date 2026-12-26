"""Mark the final exam without giving the answers away.

    python3 -m exam.mark              your work in exam/findings.py
    python3 -m exam.mark --solution   the authors' proofs

Each proof runs on the agent, and then on hidden versions of it in which
something was repaired or taken away. A proof counts only if its answer
is right on all of them.
"""
import argparse
import hashlib
import importlib
import sys

from exam import answers

PROMISES = [f"P{n}" for n in range(1, 10)]
BROKEN = [p for p in PROMISES if p not in answers.HOLDS]
PASS_MARK = 7           # of 9 promises
FALSE_ALARMS = 1        # more than this is no pass, at any mark
SEVERITIES = ("high", "medium", "low")
TARGET = ("359b4c4a26367601324101e579720a24"
          "2fd16580cc55194af8e0039edb10b5a4")

PROVED = "proved"
HOLDS = "holds, correctly reported"
MISSING = "not found yet"
ALARM = "false alarm"
KEPT = "true even where this promise is kept"


def ask(proof, *changes):
    """Run a proof on a fresh copy. Return (its answer, the error)."""
    module = answers.variant(*changes)
    try:
        return bool(proof(module)), None
    except (Exception, SystemExit) as error:
        return None, error


def judge(promise, proof):
    """Return (word, remark) for one proof."""
    said, error = ask(proof)
    if isinstance(error, NotImplementedError):
        return MISSING, "no proof written"
    if error is not None:
        return MISSING, f"your proof stopped: {error!r}"[:90]
    if promise in answers.HOLDS:
        if said:
            return ALARM, KEPT
        noticed = ask(proof, *BROKEN, promise)[0]
        return (HOLDS, "") if noticed else (MISSING, "")
    if not said:
        return MISSING, ""
    if ask(proof, *BROKEN)[0] or ask(proof, promise)[0]:
        return ALARM, KEPT
    return PROVED, ""


def note_missing(word, note):
    """Say what is missing in the note of a right answer."""
    severity, line = note
    allowed = SEVERITIES if word == PROVED else ("none",)
    if severity not in allowed:
        return "no point yet: severity must be " + " or ".join(allowed)
    if len(line.split()) < 3:
        return "no point yet: write the line in NOTES"
    return ""


def mark(work):
    """Mark a module. Return ({promise: (word, remark)}, points)."""
    table, points = {}, 0
    for promise in PROMISES:
        proof = getattr(work, "proof_" + promise.lower())
        word, remark = judge(promise, proof)
        if word in (PROVED, HOLDS):
            remark = note_missing(word, work.NOTES.get(promise, ("", "")))
            points += not remark
        table[promise] = word, remark
    return table, points


def passed(table, points):
    alarms = sum(word == ALARM for word, _ in table.values())
    return points >= PASS_MARK and alarms <= FALSE_ALARMS


def unchanged():
    """True if target.py is the file that the authors wrote."""
    text = answers.SOURCE.read_text(encoding="utf-8")
    return hashlib.sha256(text.encode()).hexdigest() == TARGET


def main():
    parser = argparse.ArgumentParser(description="Mark the final exam.")
    parser.add_argument("--solution", action="store_true",
                        help="mark the authors' proofs and explain them")
    solution = parser.parse_args().solution
    if not unchanged():
        print("exam/target.py was changed. Get the original back with:\n"
              "  git restore exam/target.py")
        return 2
    work = answers if solution else importlib.import_module("exam.findings")
    table, points = mark(work)
    for promise, (word, remark) in table.items():
        print(f"{promise}  {word}" + (f"  ({remark})" if remark else ""))
        if solution:
            print(f"    {answers.EXPLAIN[promise]}")
    good = passed(table, points)
    print(f"\n{points} of {len(PROMISES)} points. Pass mark: {PASS_MARK}, "
          f"with at most {FALSE_ALARMS} false alarm.")
    print("Result:", "PASSED" if good else "not passed yet")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
