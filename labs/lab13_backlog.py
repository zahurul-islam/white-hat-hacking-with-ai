"""Chapter 15: what happens when you find faster than you fix."""
def backlog(found, fixed, months=12, start=40):
    n = start
    for _ in range(months): n = max(0, n + found - fixed)
    return n
for label, found, fixed in (("today", 10, 10), ("add AI finding only", 40, 10), ("add AI finding, double fixing", 40, 20), ("finding capped to fixing", 20, 20)):
    print(f"{label:32} finds {found}/month, fixes {fixed}/month -> open after a year: {backlog(found, fixed)}")
