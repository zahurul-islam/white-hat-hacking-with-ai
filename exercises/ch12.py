"""Chapter 12: keep an agent working when things around it fail."""


class Temporary(Exception):
    """The service did nothing. Trying again is safe."""


class Unknown(Exception):
    """No answer came. The action may or may not have happened."""


# === STEP 1: Try again, but only when it is safe ===
def retry(action, sleep, tries=4, first=1):
    """Call action again after a Temporary error, waiting longer."""
    # TODO: wait first, then twice as long each time. Let every
    # other error through at once. After the last try, let
    # Temporary through without waiting. Fewer than one try is a
    # ValueError.
    raise NotImplementedError("step 1")


# === STEP 2: Do it once ===
class Once:
    """Runs each action once, even if the agent asks again."""

    def __init__(self):
        self.book = {}      # in real life: a database table

    def run(self, key, action):
        """Return (status, result) for the action with this key."""
        # TODO: return ('done', result) the first time. A finished
        # key returns ('repeat', old result). A key that was started
        # but has no result returns ('unknown', None). Write the key
        # down BEFORE the action. On Temporary, remove it and let the
        # error through. On any other error, keep it and return
        # ('unknown', None).
        raise NotImplementedError("step 2")


# === STEP 3: Stop knocking on a closed door ===
class Breaker:
    """Stops calls to a service that keeps failing."""

    def __init__(self, clock, limit=3, rest=60):
        self.clock, self.limit, self.rest = clock, limit, rest
        self.failures, self.opened = 0, None
        self.testing = False

    def call(self, action):
        """Run action, or raise Temporary while it is open."""
        # TODO: while open and the rest is not over, raise Temporary
        # without calling. After the rest, let one call through, and
        # keep refusing others until it has worked. Count Temporary
        # and Unknown in a row; at the limit, open. Let every error
        # through. A success closes the breaker and sets the count to
        # zero.
        raise NotImplementedError("step 3")


# === STEP 4: Set a budget for one task ===
class Budget:
    """Limits what one task may use, for example steps and euros."""

    def __init__(self, **limits):
        for name, limit in limits.items():
            if not 0 <= limit < float("inf"):   # nan fails too
                raise ValueError(f"bad limit for {name}")
        self.limits = limits
        self.used = {name: 0 for name in limits}

    def spend(self, **amounts):
        """Count the amounts, or raise and count nothing."""
        # TODO: check all amounts first. Raise PermissionError for an
        # unknown name or a sum over the limit, and ValueError for a
        # negative or infinite amount or nan. An amount of 0 is
        # allowed. Only then add them up.
        raise NotImplementedError("step 4")


# === STEP 5: Clean up after half a job ===
def all_or_nothing(steps):
    """Run (name, do, undo) steps. If one fails, undo the others.

    Return (finished, report). undo is None if it cannot be undone.
    """
    # TODO: report 'NAME: done' for each step that works. Stop at the
    # first error. For Unknown report 'NAME: NEEDS A PERSON, ERROR'
    # and undo nothing. For any other error report 'NAME: failed,
    # ERROR' and undo the finished steps in reverse: 'NAME: undone',
    # or 'NAME: NEEDS A PERSON, ERROR' if the undo fails. For undo
    # None, ERROR is 'cannot be undone'.
    raise NotImplementedError("step 5")
