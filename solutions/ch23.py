"""Chapter 23: look from outside, and know what the scanner missed."""
import re
import xml.etree.ElementTree as ET


# === STEP 1: Read what Nmap wrote ===
def services(xml):
    """Return {(address, port): 'product version'} of the open ports."""
    if "<!ENTITY" in xml.upper():
        raise ValueError("entities are not allowed")
    found = {}
    for host in ET.fromstring(xml).iter("host"):
        address = next((a.get("addr") for a in host.iter("address")
                        if a.get("addrtype") in ("ipv4", "ipv6")), "?")
        for port in host.iter("port"):
            if port.find("state").get("state") != "open":
                continue
            s = port.find("service")
            parts = [] if s is None else [s.get("product"),
                                          s.get("version")]
            name = " ".join(p.strip() for p in parts if p and p.strip())
            key = address, int(port.get("portid"))
            if key in found:
                raise ValueError(f"{key} is open twice: scan TCP and "
                                 "UDP into separate files")
            found[key] = name or "unknown"
    return found


# === STEP 2: See what changed since last week ===
def changes(before, after):
    """Return a sorted list of (kind, address, port, text)."""
    out = []
    for key in before.keys() | after.keys():
        old, new = before.get(key), after.get(key)
        if old is None:
            out.append(("new", *key, new))
        elif new is None:
            out.append(("gone", *key, old))
        elif old != new:
            out.append(("changed", *key, f"{old} -> {new}"))
    return sorted(out)


# === STEP 3: Ask who can see what ===
def crossed(fetch, objects, users):
    """Return the (user, object) pairs that should have been refused."""
    for thing, (owner, mark) in objects.items():
        if mark not in fetch(owner, thing)[1]:
            raise ValueError(f"{owner} cannot see {thing}")
    return [(user, thing) for user in users
            for thing, (owner, mark) in objects.items()
            if user != owner and mark in fetch(user, thing)[1]]


# === STEP 4: Join the reports of several scanners ===
RISK = ["info", "low", "medium", "high", "critical"]


def join(alerts):
    """One line per weakness and place, with all tools that saw it."""
    groups = {}
    for i, a in enumerate(alerts):
        path = re.sub(r"^[a-z]+://[^/?#]*", "", a["url"], flags=re.I)
        path = re.split(r"[?#]", path)[0].rstrip("/") or "/"
        path = re.sub(r"(?<=/)\d+(?=/|$)", "{n}", path)
        key = (a["cwe"], path, None if a["cwe"] > 0 else i)
        g = groups.setdefault(key, {"cwe": a["cwe"], "path": path,
                                    "risk": a["risk"], "tools": set(),
                                    "alerts": [], "proven": False})
        g["tools"].add(a["tool"])
        g["alerts"].append(i)
        g["risk"] = max(g["risk"], a["risk"], key=RISK.index)
    out = [{**g, "tools": sorted(g["tools"])} for g in groups.values()]
    return sorted(out, key=lambda g: (-RISK.index(g["risk"]), g["path"],
                                      g["cwe"]))
