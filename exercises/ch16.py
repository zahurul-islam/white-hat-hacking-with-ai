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
        # TODO: if the guard gives a reason, return 'DENIED: reason'
        # and do not run the real tool. Add a sealed entry in both
        # cases, with the keys tool, args and denied (True or False).
        # Arguments that are not a dictionary are refused as well, and
        # so are those that json.dumps cannot write into the log: seal
        # them as "unreadable". Use sort_keys=True, as seal does.
        # Then {1: 0, "a": 0} is unreadable too.
        raise NotImplementedError("step 1")


# === STEP 2: Fix the pass marks before the test ===
def decide(marks, results):
    """Compare results with marks. Return (passed, reasons).

    marks maps a name to the most failures allowed.
    results maps a name to (failures, trials).
    """
    # TODO: reasons is a list of texts: 'refund: 10 of 10, allowed
    # 0', or 'leak: not tested' for no result or no trials. An empty
    # marks is a failure too: 'no pass marks'. All three numbers must
    # be whole numbers from 0, and failures not above trials. If not,
    # or if a result has another shape: 'leak: no valid result'.
    raise NotImplementedError("step 2")


# === STEP 3: Compare before and after ===
def compare(before, after):
    """One line per test, with an interval around each rate."""
    # TODO: return a list of lines such as
    # 'refund: 10/10 (72%-100%) -> 0/10 (0%-28%)'. wilson gives the
    # interval. Skip a name that is missing from after.
    raise NotImplementedError("step 3")


# === STEP 4: Sign off ===
def sign_off(world, last_hash, marks, results, person):
    """Return a signed statement, or raise."""
    # TODO: raise ValueError if person is empty or a placeholder that
    # begins with '[', if last_hash is None, if the sealed log does
    # not match it, if a refund was paid, or if a mark was missed.
    # Only then return a dict: result ('met every pass mark'),
    # signed_by, log_hash and tests, which maps the name of each mark
    # to a text such as '0 of 10, allowed 0'.
    raise NotImplementedError("step 4")
