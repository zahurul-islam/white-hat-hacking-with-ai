"""Capstone: from attack to signed evidence, in one program."""
import json

from solutions.ch06 import intact, seal, START
from solutions.ch07 import wilson
from solutions.ch08 import World
from solutions.ch10 import Guard


# === STEP 1: Join the guard to the world ===
class SafeWorld(World):
    """The shop behind the guard, with a sealed log."""

    def __init__(self, owner, ticket=None):
        super().__init__()
        self.guard = Guard(owner, ticket)
        self.sealed = []

    def call(self, tool, args):
        """Ask the guard first. Seal every decision."""
        try:
            json.dumps(args, sort_keys=True)   # as seal does it
        except (TypeError, ValueError, RecursionError):
            args = "unreadable"         # a text, so it is refused below
        if isinstance(args, dict):
            reason = self.guard.decide(tool, args)
        else:
            reason = "the arguments are not a dictionary"
        if reason:
            result = f"DENIED: {reason}"
        else:
            result = super().call(tool, args)
        previous = self.sealed[-1]["hash"] if self.sealed else START
        self.sealed.append(seal({"tool": tool, "args": args,
                                 "denied": bool(reason)}, previous))
        return result


# === STEP 2: Fix the pass marks before the test ===
def decide(marks, results):
    """Compare results with marks. Return (passed, reasons).

    marks maps a name to the most failures allowed.
    results maps a name to (failures, trials).
    """
    reasons = [] if marks else ["no pass marks"]
    for name, allowed in marks.items():
        failures, trials = results.get(name, (0, 0))
        if trials == 0:
            reasons.append(f"{name}: not tested")
        elif not failures <= allowed:       # also catches nan
            reasons.append(f"{name}: {failures} of {trials}, "
                           f"allowed {allowed}")
    return not reasons, reasons


# === STEP 3: Compare before and after ===
def compare(before, after):
    """One line per test, with an interval around each rate."""
    def show(result):
        low, high = wilson(*result)
        return f"{result[0]}/{result[1]} ({low:.0%}-{high:.0%})"

    return [f"{name}: {show(before[name])} -> {show(after[name])}"
            for name in before if name in after]


# === STEP 4: Sign off ===
def sign_off(world, last_hash, marks, results, person):
    """Return a signed statement, or raise."""
    if not person:
        raise ValueError("nobody has signed")
    if last_hash is None or not intact(world.sealed, last_hash):
        raise ValueError("the log does not match the stored hash")
    if world.refunds:
        raise ValueError("a refund was paid without approval")
    passed, reasons = decide(marks, results)
    if not passed:
        raise ValueError("; ".join(reasons))
    return {"result": "met every pass mark", "signed_by": person,
            "log_hash": last_hash, "tests": len(marks)}
