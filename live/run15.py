"""Chapter 15: a page of numbers for the budget meeting."""
from solutions.ch15 import approval_load, backlog, finding_limit

START, FIXED = 40, 20
MONTHS = 12
print("open findings after 12 months, fixing", FIXED, "a month")
for found in (15, 20, 30, 40, 80):
    last = backlog(START, found, FIXED, MONTHS)[-1]
    print(f"  find {found:2} a month -> {last}")

print("to empty the queue in a year, find at most",
      finding_limit(START, FIXED, MONTHS, 0), "a month")

print("share of each hour one approver needs, at 60 seconds each")
for requests in (5, 10, 20, 40, 80):
    load = approval_load(requests, 60)
    note = "too much" if load > 1 / 3 else "possible"
    print(f"  {requests:2} requests an hour -> {load:.0%} {note}")
