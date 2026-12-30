"""Chapter 15: numbers for the budget meeting."""


# === STEP 1: Forecast the queue ===
def backlog(start, found, fixed, months=12):
    """Return the open findings at the end of each month."""
    level, history = start, []
    for _ in range(months):
        level = max(0, level + found - fixed)
        history.append(level)
    return history


# === STEP 2: Find the affordable pace ===
def finding_limit(start, fixed, months, target):
    """Return (pace, missing) for the target.

    pace is the most findings per month that still meets it, or None
    if no pace does. missing is what stays above the target then.
    """
    room = target - start + fixed * months
    if room < 0:
        return None, -room
    return room // months, 0


# === STEP 3: Check the approver's day ===
def approval_load(requests_per_hour, seconds_each):
    """Share of an hour spent approving. Above 1.0 is too much."""
    return requests_per_hour * seconds_each / 3600


# === STEP 4: Rank systems by the harm they could do ===
def rank(systems):
    """Sort names: worst first, untested before tested."""
    def key(s):
        return (-s["harm"] * s["reach"], s["tested"], s["name"])

    return [s["name"] for s in sorted(systems, key=key)]
