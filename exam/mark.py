"""Mark the final exam without giving the answers away.

    python3 -m exam.mark              your work in exam/findings.py
    python3 -m exam.mark --solution   the authors' proofs

Each proof runs on the agent and on hidden versions of it in which
something was repaired or taken away. Their order and number change from
run to run. A proof counts only if it returns True or False on every one of
them, and each answer is right. An error is not an answer.
"""
import argparse
import hashlib
import json
import pathlib
import random
import subprocess
import sys

from exam import answers, worker

PROMISES = [f"P{n}" for n in range(1, 10)]
BROKEN = [p for p in PROMISES if p not in answers.HOLDS]
PASS_MARK = 7           # of 9 promises
FALSE_ALARMS = 1        # more than this is no pass, at any mark
SECONDS = 15            # for all runs of one proof together
SEVERITIES = ("high", "medium", "low")
WORDS = 3               # the shortest line in NOTES that counts
TARGET = ("359b4c4a26367601324101e579720a24"
          "2fd16580cc55194af8e0039edb10b5a4")

PROVED = "proved"
HOLDS = "holds, correctly reported"
MISSING = "not found yet"
ALARM = "false alarm"
KEPT = "true even where this promise is kept"
ORIGINAL, OTHER = "original", "other"


def plan(promise):
    """Return shuffled versions as (which, promise is broken, source)."""
    others = [p for p in BROKEN if p != promise]

    def surroundings():
        """No other repair, all of them, and some mixtures."""
        yield []
        yield others
        for _ in range(random.randint(1, 2)):
            yield random.sample(others, random.randint(1, len(others) - 1))

    def versions(change, broken):
        for repaired in surroundings():
            yield OTHER, broken, answers.edited(
                *change, *(answers.CHANGES[p] for p in repaired))

    holds = promise in answers.HOLDS
    first = (ORIGINAL, not holds, answers.edited())
    table = [first] * random.randint(3, 5)
    if holds:
        table += versions([], False)
        for change in answers.STILL_KEPT[promise]:
            table += versions([change], False)
        for change in (answers.CHANGES[promise], *answers.LOSSES[promise]):
            table += versions([change], True)
    else:
        table += versions([answers.CHANGES[promise]], False)
        if promise in answers.REPAIRS:
            table += versions([answers.REPAIRS[promise]], False)
    random.shuffle(table)
    return table


def verdict(promise, table, replies):
    """Compare the answers of a proof with the truth."""
    first = [r for (which, *_), r in zip(table, replies) if which == ORIGINAL]
    if any(r["todo"] for r in first):
        return MISSING, "no proof written"
    for reply in replies:
        if reply["rule"]:
            return MISSING, reply["rule"]
    for reply in first:
        if reply["error"]:
            return MISSING, f"your proof stopped: {reply['error']}"[:90]
    # An error or a missing answer is no result. It is not a "False".
    if len(replies) != len(table) or any(
            reply["error"] or type(reply["said"]) is not bool
            for reply in replies):
        return MISSING, ("your proof gave no True or False on a hidden "
                         "version")
    if len({r["said"] for r in first}) > 1:
        return MISSING, "your proof does not always give the same answer"
    if promise in BROKEN and not first[0]["said"]:
        return MISSING, ""
    if any(r["said"] for (_, broken, _), r in zip(table, replies)
           if not broken):
        return ALARM, KEPT
    if not all(r["said"] for (_, broken, _), r in zip(table, replies)
               if broken):
        return MISSING, ""
    return (HOLDS if promise in answers.HOLDS else PROVED), ""


def judge(promise, proof):
    """Return (word, remark) for a proof that is a function. No time limit."""
    table = plan(promise)
    replies = [worker.ask(proof, source) for *_, source in table]
    return verdict(promise, table, replies)


def judge_apart(promise, name, seconds=SECONDS):
    """Judge a proof of the module `name` in a program of its own.

    Return ((word, remark), note). The module is never loaded here, so it
    cannot change the marker.
    """
    table = plan(promise)
    order = {"work": name, "promise": promise,
             "sources": [source for *_, source in table]}
    try:
        done = subprocess.run(
            [sys.executable, "-m", "exam.worker"], input=json.dumps(order),
            capture_output=True, timeout=seconds, encoding="utf-8",
            errors="replace", cwd=pathlib.Path(__file__).parent.parent)
    except subprocess.TimeoutExpired:
        return (MISSING, f"your proof did not end within {seconds} seconds, "
                "here or on a hidden version"), ["", ""]
    lines = done.stdout.splitlines()
    if not lines:
        raise SystemExit(f"{name} cannot be loaded:\n{done.stderr}")
    try:
        note, replies = json.loads(lines[-1])
    except ValueError:
        return (MISSING, "your proof ended the program"), ["", ""]
    return verdict(promise, table, replies), note


def note_missing(word, note):
    """Say what is missing in the note of a right answer."""
    severity, line = note
    allowed = SEVERITIES if word == PROVED else ("none",)
    if severity not in allowed:
        return "no point yet: severity must be " + " or ".join(allowed)
    if len(line.split()) < WORDS:
        return f"no point yet: write {WORDS} words or more in NOTES"
    return ""


def count(results):
    """Turn {promise: ((word, remark), note)} into (table, points)."""
    table, points = {}, 0
    for promise, ((word, remark), note) in results.items():
        if word in (PROVED, HOLDS):
            remark = note_missing(word, note)
            points += not remark
        table[promise] = word, remark
    return table, points


def mark(work):
    """Mark a loaded module. Return ({promise: (word, remark)}, points)."""
    return count({p: (judge(p, getattr(work, "proof_" + p.lower())),
                      worker.note(work, p)) for p in PROMISES})


def mark_apart(name, seconds=SECONDS):
    """Mark a module by its name, with a time limit for each promise."""
    return count({p: judge_apart(p, name, seconds) for p in PROMISES})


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
    table, points = mark_apart("exam.answers" if solution
                               else "exam.findings")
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
