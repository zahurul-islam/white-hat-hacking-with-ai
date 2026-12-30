"""Chapter 21: let AI help the defender, and check its work."""
import ast
import random
import unicodedata


# === STEP 1: Test a patch from both sides ===
def patch_gate(old, new, attack, honest):
    """Return the reasons to refuse a patch. [] means accept."""
    def works(test, function):
        try:
            return test(function) is True
        except Exception:
            return False

    reasons = []
    try:
        if attack(old) is not True:
            reasons.append("the attack does not work on the old code")
        if attack(new) is not False:
            reasons.append("the attack still works")
    except Exception:
        reasons.append("the attack test failed")
    if not honest:
        reasons.append("no honest test")
    useful = [name for name in honest if works(honest[name], old)]
    if honest and not useful:
        reasons.append("no honest test works on the old code")
    reasons += [f"broken: {name}" for name in useful
                if not works(honest[name], new)]
    return reasons


# === STEP 2: Look for the twins of a flaw ===
def twins(source, names=("execute", "executescript", "executemany")):
    """Return the lines where a query is glued together."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        raise ValueError("this code cannot be read") from None
    lines = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        name = getattr(node.func, "attr", getattr(node.func, "id", ""))
        if name not in names:
            continue
        first = node.args[0] if node.args else None
        if not (isinstance(first, ast.Constant)
                and isinstance(first.value, str)):
            lines.add(node.lineno)
    return sorted(lines)


# === STEP 3: Write a log line that cannot lie ===
def log_line(time, event, **fields):
    """One event, one line. Foreign text cannot leave its field."""
    def quote(value):
        text = str(value)
        shown = "".join(
            f"\\u{{{ord(c):04X}}}" if c in '\\"' or (
                c != " " and unicodedata.category(c)[0] in "CZ") else c
            for c in text[:80])
        return shown + ("..." if len(text) > 80 else "")

    parts = [f'{name}="{quote(fields[name])}"' for name in sorted(fields)]
    return " ".join([time, event, *parts])


# === STEP 4: Decide which alarms a person sees ===
LEVELS = ["low", "medium", "high"]


def queue(alarms, share=0.1, seed=0):
    """Return (for a person, closed) as two lists of alarm ids."""
    def rank(word):
        return LEVELS.index(word) if word in LEVELS else 2

    level = {}
    for a in alarms:            # the same id twice: the higher one
        level[a["id"]] = max(level.get(a["id"], 0),
                             rank(a["rule"]), rank(a["model"]))
    seen = sorted((i for i in level if level[i]), key=lambda i: -level[i])
    low = [i for i in level if not level[i]]
    count = max(1, round(share * len(low))) if low else 0
    check = set(random.Random(seed).sample(low, count))
    return (seen + [i for i in low if i in check],
            [i for i in low if i not in check])
