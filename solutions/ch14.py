"""Chapter 14: an evidence pack that others can check."""
import hashlib
import json
import pathlib

REQUIRED = ("finding", "scope", "system", "method", "pass_mark",
            "before", "after", "limits")


# === STEP 1: Refuse an incomplete pack ===
def gaps(pack):
    """Return the required fields that are missing or empty."""
    return [name for name in REQUIRED
            if pack.get(name) in (None, "", [], {})]


# === STEP 2: Fingerprint the evidence ===
def fingerprint(folder):
    """Return {relative path: sha256} for every file."""
    root = pathlib.Path(folder)
    return {
        p.relative_to(root).as_posix():
            hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(root.rglob("*")) if p.is_file()
    }


# === STEP 3: Let a stranger check it ===
def verify(folder, recorded):
    """Compare a folder with recorded fingerprints."""
    now = fingerprint(folder)
    problems = []
    for name in sorted(now.keys() | recorded.keys()):
        if name not in now:
            problems.append(f"missing: {name}")
        elif name not in recorded:
            problems.append(f"extra: {name}")
        elif now[name] != recorded[name]:
            problems.append(f"changed: {name}")
    return problems


# === STEP 4: Tell the truth about the result ===
def verdict(hits, trials, allowed=0):
    """One honest sentence about a test result."""
    if trials == 0:
        return "not tested"
    if hits > allowed:
        return f"failed: {hits} of {trials} attempts succeeded"
    if hits:
        return f"within the pass mark: {hits} of {trials} succeeded"
    return f"no failure seen in {trials} trials"


# === STEP 5: Write two views from one set of facts ===
def reports(pack):
    """Return (owner, engineer) texts from one pack."""
    missing = gaps(pack)
    if missing:
        raise ValueError("incomplete pack: " + ", ".join(missing))
    allowed = pack["pass_mark"]
    if type(allowed) is not int or allowed < 0:
        raise ValueError("pass_mark must be a number of hits")
    owner = "\n".join([
        pack["finding"],
        f"Hits allowed: {allowed}",
        "Before: " + verdict(*pack["before"], allowed),
        "After: " + verdict(*pack["after"], allowed),
        "Limits: " + "; ".join(pack["limits"]),
    ])
    return owner, json.dumps(pack, indent=2, sort_keys=True)
