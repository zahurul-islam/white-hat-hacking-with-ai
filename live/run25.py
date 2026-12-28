"""Chapter 25: one night, two logs and one recording of traffic."""
import pathlib
import re
from solutions.ch25 import beats, fires, spread, timeline

night = pathlib.Path("yard/evidence")
lines = timeline((night / "web.log").read_text(),
                 (night / "auth.log").read_text())
print(len(lines), "lines in all")
last = None
for when, source, text in lines:
    if "203.0.113.50" not in text and "sudo" not in text \
            and "desk-3" not in text:
        continue
    kind = re.sub(r"(/orders/)\d+.*", r"\1", text)
    if kind != last:                    # one line for each run of a kind
        print(when.strftime("%H:%M:%S"), source, text[:74])
    last = kind

rule = {"detection": {"hit": {"method": "POST", "path": "/login",
                              "status": 500}, "condition": "hit"}}
hits = 0
for when, source, text in lines:
    if source == "web":
        who, method, path, _, status = text.split()
        hits += fires(rule, dict(method=method, path=path, status=status))
print("the rule fired", hits, "time(s)")

calls = [(float(t), a, b) for t, a, b in (
    row.split() for row in pathlib.Path(
        "yard/results/calls.txt").read_text().splitlines())]
print("heartbeats:", beats(calls))
steps = [(1452, "203.0.113.50", "portal"), (1822, "portal", "desk-3"),
         (2000, "desk-3", "198.51.100.77"), (200, "backup", "portal")]
print("reached:", spread(steps, "203.0.113.50", 1300))
