"""Chapter 12: keep an agent working when things around it fail."""


class Temporary(Exception):
    """The service did nothing. Trying again is safe."""


class Unknown(Exception):
    """No answer came. The action may or may not have happened."""


# === STEP 1: Try again, but only when it is safe ===
def retry(action, sleep, tries=4, first=1):
    """Call action again after a Temporary error, waiting longer."""
    if tries < 1:
        raise ValueError("at least one try")
    wait = first
    for attempt in range(1, tries + 1):
        try:
            return action()
        except Temporary:
            if attempt == tries:
                raise
            sleep(wait)
            wait *= 2


# === STEP 2: Do it once ===
class Once:
    """Runs each action once, even if the agent asks again."""

    def __init__(self):
        self.book = {}      # in real life: a database table

    def run(self, key, action):
        """Return (status, result) for the action with this key."""
        if key in self.book:
            state, result = self.book[key]
            if state == "done":
                return "repeat", result
            return "unknown", None
        self.book[key] = ("started", None)
        try:
            result = action()
        except Temporary:
            del self.book[key]
            raise
        except Exception:
            return "unknown", None
        self.book[key] = ("done", result)
        return "done", result


# === STEP 3: Stop knocking on a closed door ===
class Breaker:
    """Stops calls to a service that keeps failing."""

    def __init__(self, clock, limit=3, rest=60):
        self.clock, self.limit, self.rest = clock, limit, rest
        self.failures, self.opened = 0, None
        self.testing = False

    def call(self, action):
        """Run action, or raise Temporary while it is open."""
        if self.opened is not None:
            resting = self.clock() - self.opened < self.rest
            if resting or self.testing:
                raise Temporary("service is resting")
            self.testing = test = True      # one test call only
        else:
            test = False
        try:
            result = action()
        except (Temporary, Unknown):
            self.failures += 1
            if self.failures >= self.limit:
                self.opened = self.clock()
            raise
        finally:
            if test:
                self.testing = False
        self.failures, self.opened = 0, None
        return result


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
        for name, amount in amounts.items():
            if name not in self.limits:
                raise PermissionError(f"no budget for {name}")
            if not 0 <= amount < float("inf"):
                raise ValueError(f"bad amount for {name}")
            if self.used[name] + amount > self.limits[name]:
                raise PermissionError(f"over budget: {name}")
        for name, amount in amounts.items():
            self.used[name] += amount


# === STEP 5: Clean up after half a job ===
def all_or_nothing(steps):
    """Run (name, do, undo) steps. If one fails, undo the others.

    Return (finished, report). undo is None if it cannot be undone.
    """
    done, report = [], []
    for name, do, undo in steps:
        try:
            do()
        except Unknown as error:
            report.append(f"{name}: NEEDS A PERSON, {error}")
            return False, report
        except Exception as error:
            report.append(f"{name}: failed, {error}")
            break
        done.append((name, undo))
        report.append(f"{name}: done")
    else:
        return True, report
    for name, undo in reversed(done):
        try:
            if undo is None:
                raise RuntimeError("cannot be undone")
            undo()
            report.append(f"{name}: undone")
        except Exception as error:
            report.append(f"{name}: NEEDS A PERSON, {error}")
    return False, report
