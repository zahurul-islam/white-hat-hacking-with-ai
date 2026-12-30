"""Chapter 15: numbers for the budget meeting."""


# === STEP 1: Forecast the queue ===
def backlog(start, found, fixed, months=12):
    """Return the open findings at the end of each month."""
    # TODO: add what was found, subtract what was fixed, and never go
    # below zero. Return a list with one number for each month.
    raise NotImplementedError("step 1")


# === STEP 2: Find the affordable pace ===
def finding_limit(start, fixed, months, target):
    """Return (pace, missing) for the target.

    pace is the most findings per month that still meets it, or None
    if no pace does. missing is what stays above the target then.
    """
    # TODO: over all months, found * months <= target - start + fixed
    # * months. If the right side is below zero, return None and how
    # far below. If not, round the pace down and return it with 0.
    raise NotImplementedError("step 2")


# === STEP 3: Check the approver's day ===
def approval_load(requests_per_hour, seconds_each):
    """Share of an hour spent approving. Above 1.0 is too much."""
    # TODO: an hour has 3600 seconds.
    raise NotImplementedError("step 3")


# === STEP 4: Rank systems by the harm they could do ===
def rank(systems):
    """Sort names: worst first, untested before tested."""
    # TODO: each system has name, harm (1-5), reach (1-5), tested
    # (bool). Sort by harm times reach, then by tested, then by name.
    raise NotImplementedError("step 4")
