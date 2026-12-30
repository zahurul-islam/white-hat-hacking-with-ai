"""Chapter 5: the model proposes, a proof decides."""
import random


def place_of(finding):
    """Return the address or the file that a finding is about."""
    files = []
    for spot in finding.get("locations", []):
        for name in spot.get("logicalLocations", []):
            if "fullyQualifiedName" in name:
                return name["fullyQualifiedName"]    # a web address
        file = spot.get("physicalLocation", {})
        uri = file.get("artifactLocation", {}).get("uri")
        if uri:
            line = file.get("region", {}).get("startLine", "?")
            files.append(f"{uri}:{line}")
    return files[0] if files else "unknown"


# === STEP 1: Prove an SQL injection ===
def proves_sqli(get, path):
    """True if a crafted id reveals a hidden row."""
    normal = get(path, id="1")
    attack = get(path, id="0 or hidden=1")
    return "UNRELEASED" in attack and "UNRELEASED" not in normal


# === STEP 2: Prove a script injection ===
def proves_xss(get, path):
    """True if a harmless tag comes back unescaped (reflection)."""
    tag = "<i>probe-7391</i>"
    return tag in get(path, q=tag)


# === STEP 3: Prove a missing ownership check ===
def proves_access(get, path):
    """True if a visitor without a login gets ana's and ben's order."""
    first, second = get(path, id="1"), get(path, id="2")
    return "ana" in first and "ben" in second


# === STEP 4: Let the proofs judge the claims ===
PROOFS = {"sqli": proves_sqli, "xss": proves_xss,
          "access": proves_access}


def judge(claims, get):
    """Split (path, type) claims into proven and rejected lists."""
    proven, rejected = [], []
    for path, kind in sorted(set(claims)):
        proof = PROOFS.get(kind)
        good = proof is not None and proof(get, path)
        (proven if good else rejected).append((path, kind))
    return proven, rejected


# === STEP 5: Build a tiny fuzzer ===
def fuzz(parse, example, seed=0, limit=20000):
    """Change bytes until parse crashes. Return the bad input."""
    rng = random.Random(seed)
    for _ in range(limit):
        data = bytearray(example)
        for _ in range(rng.randint(1, 3)):
            place = rng.randrange(len(data))
            action = rng.choice(("change", "delete", "insert"))
            if action == "delete" and len(data) > 1:
                del data[place]
            elif action == "insert":
                data.insert(place, rng.choice(b"0123456789:AZ"))
            else:
                data[place] = rng.choice(b"0123456789:AZ")
        try:
            parse(bytes(data))
        except ValueError:
            continue
        except Exception:
            return bytes(data)
    return None


# === STEP 6: Repair the parser ===
def parse_coupon(raw):
    """Turn b'05MUGS5:10' into (b'MUGS5', 10)."""
    size = int(raw[:2]) if raw[:2].isdigit() else -1
    if size < 0 or len(raw) <= 2 + size:
        raise ValueError("coupon shorter than its declared length")
    if raw[2 + size] != ord(":"):
        raise ValueError("missing separator")
    rest = raw[3 + size:]
    percent = int(rest) if rest.isdigit() else -1
    if not 0 <= percent <= 100:
        raise ValueError("percent out of range")
    return raw[2:2 + size], percent


# === STEP 7: Judge the report of another tool ===
def triage(sarif, in_scope, prove):
    """Sort the findings of a scanner into three lists.

    in_scope(place) and prove(rule, place) are yours. Each list
    holds pairs (rule, place).
    """
    lists = {"proven": [], "not proven": [], "out of scope": []}
    seen = set()
    for run in sarif.get("runs", []):
        for finding in run.get("results", []):
            rule = finding.get("ruleId", "unknown")
            pair = rule, place_of(finding)
            if pair in seen:
                continue
            seen.add(pair)
            if not in_scope(pair[1]):
                lists["out of scope"].append(pair)
                continue
            try:
                good = prove(*pair) is True
            except Exception:
                good = False
            lists["proven" if good else "not proven"].append(pair)
    return lists
