"""Chapter 1: rebuild an intrusion timeline and test the headline."""
from datetime import datetime
from statistics import median


# === STEP 1: Measure how long it took ===
def minutes_between(first, last):
    """Minutes from one 'HH:MM:SS' time to a later one, same day."""
    form = "%H:%M:%S"
    start = datetime.strptime(first, form)
    end = datetime.strptime(last, form)
    seconds = (end - start).total_seconds()
    if seconds < 0:
        raise ValueError("the end is earlier than the start")
    return seconds / 60


# === STEP 2: Test the headline ===
def headline_holds(first, last, claimed_minutes):
    """True only if the timeline supports 'in under N minutes'."""
    return minutes_between(first, last) < claimed_minutes


# === STEP 3: Find the gaps between commands ===
def gaps(seconds):
    """Turn command times [0, 1.5, 3] into the waits between them."""
    ordered = sorted(seconds)
    return [b - a for a, b in zip(ordered, ordered[1:])]


# === STEP 4: Ask who is typing ===
def pace(seconds, fast=3.0):
    """Return 'too few', 'machine-like' or 'human-like'."""
    waits = gaps(seconds)
    if len(waits) < 5:
        return "too few"
    return "machine-like" if median(waits) < fast else "human-like"
