"""Chapter 25: watch, and find out what happened last night."""
import re
import statistics
from datetime import datetime, timezone


# === STEP 1: Put two clocks on one line ===
WEB = re.compile(r'(\S+) \S+ \S+ \[([^\]]+)\] "([^"]*)" (\d{3}) ')


def timeline(web, auth):
    """Join two logs. Return a list of (time in UTC, source, text)."""
    rows, unread = [], []
    for line in filter(str.strip, web.splitlines()):
        m = WEB.match(line)
        try:
            when = datetime.strptime(m.group(2), "%d/%b/%Y:%H:%M:%S %z")
            when = when.astimezone(timezone.utc)
        except (AttributeError, ValueError, OverflowError):
            unread.append((None, "web", line))
            continue
        rows.append((when, "web", " ".join(m.group(1, 3, 4))))
    for line in filter(str.strip, auth.splitlines()):
        stamp, _, rest = line.partition(" ")
        host, _, text = rest.partition(" ")
        try:
            when = datetime.fromisoformat(stamp)
            if when.tzinfo is None or not host or not text.strip():
                raise ValueError("no time zone, no host or no text")
            when = when.astimezone(timezone.utc)
        except (ValueError, OverflowError):
            unread.append((None, "auth", line))
            continue
        rows.append((when, "auth", text))
    return sorted(rows, key=lambda r: r[0]) + unread


# === STEP 2: Hear the heartbeat ===
def beats(calls, least=10, wobble=0.1):
    """Return {(from, to): seconds} for calls that come like a clock."""
    pairs = {}
    for when, source, target in calls:
        pairs.setdefault((source, target), []).append(when)
    found = {}
    for pair, times in pairs.items():
        if len(times) < max(least, 2):
            continue
        times.sort()
        gaps = [b - a for a, b in zip(times, times[1:])]
        middle = statistics.median(gaps)
        near = sum(abs(g - middle) <= wobble * middle for g in gaps)
        if middle > 0 and near >= 0.8 * len(gaps):
            found[pair] = round(middle)
    return found


# === STEP 3: Read a rule in the language of Sigma ===
def fires(rule, event):
    """Does this small Sigma rule match the event?"""
    def field(name, wanted):
        name, _, how = name.partition("|")
        if how not in ("", "contains", "startswith", "endswith"):
            raise ValueError(f"unknown modifier: {how}")
        values = [str(w).lower() for w in
                  (wanted if isinstance(wanted, list) else [wanted])]
        # Look at all values first, before anything can fit or not.
        for w in values:
            if "*" in w or "?" in w:
                raise ValueError(f"this reader has no wildcards: {w}")
        if name not in event:
            return False
        have = str(event[name]).lower()
        return any(have == w if not how else w in have
                   if how == "contains" else getattr(have, how)(w)
                   for w in values)

    # Read every selection, also one that the condition does not name.
    # A list, not a generator: a bad modifier is always noticed.
    fits = {}
    for title, part in rule["detection"].items():
        if title != "condition":
            fits[title] = all([field(k, v) for k, v in part.items()])

    def selection(name):
        if name not in fits:
            raise ValueError(f"unknown selection: {name}")
        return fits[name]

    words = rule["detection"]["condition"].split()
    if len(words) == 1:
        return selection(words[0])
    if len(words) == 4 and words[1:3] == ["and", "not"]:
        yes, no = selection(words[0]), selection(words[3])
        return yes and not no
    raise ValueError("this condition is too hard for me")


# === STEP 4: Follow the stranger ===
def spread(links, start, since):
    """Return {thing: time} for everything the attacker may have reached."""
    reached, todo = {start: since}, sorted(links)
    grew = True
    while grew:                 # again, for links at the same moment
        grew = False
        for when, source, target in todo:
            if reached.get(source, when + 1) <= when < reached.get(
                    target, when + 1):
                reached[target] = when
                grew = True
    return reached
