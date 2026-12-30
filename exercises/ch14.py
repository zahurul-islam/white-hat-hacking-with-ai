"""Chapter 14: an evidence pack that others can check."""
import hashlib
import json
import pathlib

REQUIRED = ("finding", "scope", "system", "method", "pass_mark",
            "before", "after", "limits")


# === STEP 1: Refuse an incomplete pack ===
def gaps(pack):
    """Return the required fields that are missing or empty."""
    # TODO: keep the order of REQUIRED. 0 is a value, not a gap.
    raise NotImplementedError("step 1")


# === STEP 2: Fingerprint the evidence ===
def fingerprint(folder):
    """Return {relative path: sha256} for every file."""
    # TODO: use Path.rglob, skip directories, and read bytes, not
    # text.
    raise NotImplementedError("step 2")


# === STEP 3: Let a stranger check it ===
def verify(folder, recorded):
    """Compare a folder with recorded fingerprints."""
    # TODO: return a list, sorted by file name, with 'changed: x',
    # 'missing: x' (recorded, now gone) and 'extra: x' (new).
    raise NotImplementedError("step 3")


# === STEP 4: Tell the truth about the result ===
def verdict(hits, trials, allowed=0):
    """One honest sentence about a test result."""
    # TODO: no trials: 'not tested'. More hits than allowed:
    # 'failed: H of N attempts succeeded'. Some hits, but allowed:
    # 'within the pass mark: H of N succeeded'. No hits:
    # 'no failure seen in N trials'.
    raise NotImplementedError("step 4")


# === STEP 5: Write two views from one set of facts ===
def reports(pack):
    """Return (owner, engineer) texts from one pack."""
    # TODO: raise ValueError if the pack has gaps, or if pass_mark is
    # not a whole number from 0. It is the number of hits allowed.
    # before and after are [hits, trials] lists: put them through
    # verdict with that number. The owner gets the finding, the
    # number, both verdicts and every limit. The engineer gets the
    # whole pack as JSON.
    raise NotImplementedError("step 5")
