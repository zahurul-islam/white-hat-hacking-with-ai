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
    # TODO: get(path, id="1") requests the page and returns its text.
    # Ask once for id "1" and once for id "0 or hidden=1". The word
    # UNRELEASED must be in the second answer and not in the first.
    raise NotImplementedError("step 1")


# === STEP 2: Prove a script injection ===
def proves_xss(get, path):
    """True if a harmless tag comes back unescaped (reflection)."""
    # TODO: send <i>probe-7391</i> as q, with get(path, q=...), and
    # look for it unchanged in the answer.
    raise NotImplementedError("step 2")


# === STEP 3: Prove a missing ownership check ===
def proves_access(get, path):
    """True if a visitor without a login gets ana's and ben's order."""
    # TODO: ask for id "1" and id "2" without any login. Order 1
    # belongs to ana and order 2 to ben. Both names must appear, each
    # in the answer for its own order.
    raise NotImplementedError("step 3")


# === STEP 4: Let the proofs judge the claims ===
PROOFS = {"sqli": proves_sqli, "xss": proves_xss,
          "access": proves_access}


def judge(claims, get):
    """Split (path, type) claims into proven and rejected lists."""
    # TODO: remove duplicates, sort the claims, and run the matching
    # proof from PROOFS on each. Reject any type for which you have
    # no proof. Return (proven, rejected).
    raise NotImplementedError("step 4")


# === STEP 5: Build a tiny fuzzer ===
def fuzz(parse, example, seed=0, limit=20000):
    """Change bytes until parse crashes. Return the bad input."""
    # TODO: up to limit times: copy the example, make one to three
    # small edits (change, delete or insert a byte), and call parse
    # with bytes. Choose the number and the kind of the edits at
    # random. ValueError is a polite refusal. Any other exception is
    # a crash. The same seed must give the same tries, and another
    # seed other tries. No crash: return None.
    raise NotImplementedError("step 5")


# === STEP 6: Repair the parser ===
def parse_coupon(raw):
    """Turn b'05MUGS5:10' into (b'MUGS5', 10)."""
    # TODO: the first two digits give the length of the name. Do not
    # trust them: check that the input is long enough before you
    # index. After the name comes ':' and then a percentage from 0 to
    # 100. Refuse everything else with ValueError.
    raise NotImplementedError("step 6")


# === STEP 7: Judge the report of another tool ===
def triage(sarif, in_scope, prove):
    """Sort the findings of a scanner into three lists.

    in_scope(place) and prove(rule, place) are yours. Each list
    holds pairs (rule, place).
    """
    # TODO: the findings are in sarif["runs"][...]["results"].
    # The rule is finding["ruleId"], or "unknown". The place comes
    # from place_of, at the top of this file. Return a dict with the
    # lists 'proven', 'not proven' and 'out of scope'. Name each pair
    # once. Never call prove for a place that is out of scope.
    raise NotImplementedError("step 7")
