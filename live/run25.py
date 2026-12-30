"""Chapter 25: one night, two logs and one recording of traffic."""
import pathlib
import sys
from live.night import show
from solutions.ch25 import beats, fires, spread, timeline

night = pathlib.Path("yard/evidence")
web, auth = ((night / f"{n}.log").read_text() for n in ("web", "auth"))
lines = timeline(web, auth)
print(len(lines), "lines in all")
show(web, auth, ("203.0.113.50", "sudo", "desk-3"), "--full" in sys.argv)

rule = {"detection": {"hit": {"method": "POST", "path": "/login",
                              "status": 500}, "condition": "hit"}}
fired = unread = 0
for when, source, text in lines:
    parts = text.split()
    if when is None or source == "web" and len(parts) != 5:
        unread += 1             # the rule cannot judge this line
    elif source == "web":
        event = dict(zip(("ip", "method", "path", "http", "status"), parts))
        fired += fires(rule, event)
print("the rule fired", fired, "time(s);", unread, "lines not judged")

calls = [(float(t), a, b) for t, a, b in (
    row.split() for row in pathlib.Path(
        "yard/results/calls.txt").read_text().splitlines())]
print("heartbeats:", beats(calls))
# Seconds after 01:00 UTC. The first call of desk-3 was at 1998.5: rounded.
steps = [(1452, "203.0.113.50", "portal"), (1822, "portal", "desk-3"),
         (2000, "desk-3", "198.51.100.77")]
print("reached:", spread(steps, "203.0.113.50", 1300))
print("an archive that the portal opens at 200, at 1900:", [    # invented
    "archive" in spread(steps + [(when, "portal", "archive")],
                        "203.0.113.50", 1300) for when in (200, 1900)])
