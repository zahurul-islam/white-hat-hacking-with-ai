"""Chapter 1: rebuild an intrusion timeline and test the headline."""
from datetime import datetime
from statistics import median


# === STEP 1: Measure how long it took ===
def minutes_between(first, last):
    """Minutes from one 'HH:MM:SS' time to a later one, same day."""
    # TODO: turn both strings into datetime objects, subtract them,
    # and convert the difference from seconds to minutes. If last is
    # earlier than first, raise ValueError.
    raise NotImplementedError("step 1")


# === STEP 2: Test the headline ===
def headline_holds(first, last, claimed_minutes):
    """True only if the timeline supports 'in under N minutes'."""
    # TODO: use minutes_between. "Under" means strictly less than.
    raise NotImplementedError("step 2")


# === STEP 3: Find the gaps between commands ===
def gaps(seconds):
    """Turn command times [0, 1.5, 3] into the waits between them."""
    # TODO: pair each time with the next one and subtract.
    # Sort first: log lines do not always arrive in order.
    # Two equal times give a wait of 0.
    raise NotImplementedError("step 3")


# === STEP 4: Ask who is typing ===
def pace(seconds, fast=3.0):
    """Return 'too few', 'machine-like' or 'human-like'."""
    # TODO: fewer than five gaps is not enough to judge.
    # Otherwise compare the median gap with the limit `fast`.
    # Only a median below the limit is machine-like.
    raise NotImplementedError("step 4")
