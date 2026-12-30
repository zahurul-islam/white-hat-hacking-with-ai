"""Chapter 22: read the machine underneath, before you attack it."""
import fnmatch
import ipaddress


# === STEP 1: Find the doors that face outward ===
def doors(listing):
    """Return {port: [addresses]} for doors that are not only local."""
    found = {}
    for line in listing.splitlines():
        parts = line.split()
        if len(parts) < 4 or parts[0] != "LISTEN":
            continue
        address, _, port = parts[3].rpartition(":")
        plain = address.split("%")[0].strip("[]")
        if plain != "*" and ipaddress.ip_address(plain).is_loopback:
            continue
        found.setdefault(int(port), set()).add(address)
    return {port: sorted(found[port]) for port in sorted(found)}


# === STEP 2: Judge a file permission as Linux does ===
def may(user, groups, entry, right):
    """May this user read, write or execute this file?"""
    bit = {"r": 4, "w": 2, "x": 1}[right]
    mode = entry["mode"]
    if user == "root":
        return right != "x" or bool(mode & 0o111)
    if user == entry["owner"]:
        return bool(mode >> 6 & bit)
    if entry["group"] in groups:
        return bool(mode >> 3 & bit)
    return bool(mode & bit)


# === STEP 3: Find the jobs of root that others can change ===
def takeovers(jobs, files, user, groups):
    """Return the root jobs that this user could turn into their own."""
    found = []
    for runs_as, path in jobs:
        if runs_as != "root" or path in found:
            continue
        entry = files.get(path)
        folder = files.get(path.rpartition("/")[0] or "/")
        if entry is None or folder is None:
            found.append(path)
            continue
        can_write = may(user, groups, entry, "w") or entry["owner"] == user
        swap = (all(may(user, groups, folder, r) for r in "wx")
                or folder["owner"] == user)
        if folder["mode"] & 0o1000 and user not in (
                folder["owner"], entry["owner"]):
            swap = False
        if can_write or swap:
            found.append(path)
    return found


# === STEP 4: Decide a cloud request ===
def decide(statements, action, resource):
    """Return 'allow' or 'deny', and the number of the statement."""
    def fits(patterns, text):
        # Only * is special here, so [ and ? are taken literally.
        plain = [p.replace("[", "[[]").replace("?", "[?]")
                 for p in patterns]
        return any(fnmatch.fnmatchcase(text, p) for p in plain)

    for s in statements:
        if set(s) != {"effect", "actions", "resources"}:
            raise ValueError(f"cannot judge these keys: {sorted(s)}")
        if s["effect"] not in ("allow", "deny"):
            raise ValueError(f"unknown effect: {s['effect']}")
    allowed = None
    for number, s in enumerate(statements):
        if (fits([a.lower() for a in s["actions"]], action.lower())
                and fits(s["resources"], resource)):
            if s["effect"] == "deny":
                return "deny", number
            allowed = number if allowed is None else allowed
    return ("deny", None) if allowed is None else ("allow", allowed)
