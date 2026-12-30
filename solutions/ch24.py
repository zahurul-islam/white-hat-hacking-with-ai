"""Chapter 24: look inside, at the code, the keys and the packages."""
import hashlib
import hmac
import re


# === STEP 1: Check the scanner before it checks you ===
def verify(name, data, sums):
    """Return True only if this download is the one that was published."""
    wanted = set()
    for line in sums.splitlines():
        parts = line.split(None, 1)
        if len(parts) == 2 and parts[1].strip().removeprefix("*") == name:
            wanted.add(parts[0].lower())
    if len(wanted) != 1:
        raise ValueError(f"no single checksum for {name}")
    return hmac.compare_digest(hashlib.sha256(data).hexdigest().encode(),
                               wanted.pop().encode())


# === STEP 2: Put the repairs in order ===
def order(findings):
    """Return (finding id, group) in the order of repair."""
    def group(f):
        if f["reached"] is False:
            return 4
        if f["kev"]:
            return 1
        cvss, epss = f["cvss"], f["epss"]
        if cvss is None and epss is None:
            return 2
        return 2 if (epss or 0) >= 0.1 or (cvss or 0) >= 9 else 3

    def key(f):
        return (group(f), -(1 if f["epss"] is None else f["epss"]),
                -(10 if f["cvss"] is None else f["cvss"]), f["id"])

    return [(f["id"], group(f)) for f in sorted(findings, key=key)]


# === STEP 3: Compare two parts lists ===
def parts(sbom):
    """Return {(type, name): set of versions} from a CycloneDX list."""
    found = {}
    for c in sbom.get("components", []):
        if c.get("version"):
            m = re.match(r"pkg:([^/]+)/", c.get("purl") or "")
            key = (m.group(1) if m else "", c["name"].lower())
            found.setdefault(key, set()).add(c["version"])
    return found


def news(old, new):
    """Return what a release brings in, as a sorted list of texts."""
    a, b, out = parts(old), parts(new), []
    for key in b:
        name = "/".join(filter(None, key))
        now = ",".join(sorted(b[key]))
        if key not in a:
            out.append(f"+ {name} {now}")
        elif a[key] != b[key]:
            out.append(f"~ {name} {','.join(sorted(a[key]))} -> {now}")
    return sorted(out)


# === STEP 4: Find what can change under your feet ===
def loose(workflow):
    """Return (line number, reference) of every action not pinned."""
    # Everything before the comment: a text in quotation marks counts
    # as one piece, and a # after another character is no comment.
    before_comment = re.compile(
        r"""(?:(?<![^\s\[{,:])(?:'(?:[^']|'')*'|"(?:[^"\\]|\\.)*")"""
        r"""|(?<=\S)\#|[^#])*""")
    out = []
    for number, line in enumerate(workflow.splitlines(), 1):
        line = before_comment.match(line).group()
        if re.search(r"\{.*\buses['\"]?\s*:", line):
            raise ValueError(f"line {number}: uses inside brackets")
        m = re.match(r"\s*(?:-\s+)?(['\"]?)uses\1\s*:\s*"
                     r"(['\"]?)([^\s'\"]*)\2", line)
        if not m:
            continue
        ref = m.group(3)
        if not ref:
            raise ValueError(f"line {number}: uses without a value")
        if ref.startswith("./"):
            continue
        pin = (r"@sha256:[0-9a-f]{64}" if ref.startswith("docker://")
               else r"@[0-9a-f]{40}")
        if not re.search(pin + r"\Z", ref):
            out.append((number, ref))
    return out
