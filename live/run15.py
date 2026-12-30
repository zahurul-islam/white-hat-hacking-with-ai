"""Chapter 15: a page of numbers for the budget meeting."""
from solutions.ch15 import approval_load, backlog, finding_limit

START, FIXED = 40, 20       # open today, fixed each month
MONTHS, TARGET = 12, 0      # open findings we want at the end
SECONDS, SHARE = 60, 1 / 3  # for one approval; of an hour, at most
print(f"open findings after {MONTHS} months, fixing {FIXED} a month")
for found in (15, 20, 30, 40, 80):
    last = backlog(START, found, FIXED, MONTHS)[-1]
    print(f"  find {found:2} a month -> {last}")

pace, missing = finding_limit(START, FIXED, MONTHS, TARGET)
print(f"to have {TARGET} open after {MONTHS} months,",
      f"find at most {pace} a month" if pace is not None else
      f"no pace is slow enough: {missing} too many")

print(f"share of each hour one approver needs, at {SECONDS} seconds")
for requests in (5, 10, 20, 40, 80):
    load = approval_load(requests, SECONDS)
    note = "too much" if load > SHARE else "possible"
    print(f"  {requests:2} requests an hour -> {load:.0%} {note}")
