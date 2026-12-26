"""Chapters 8 and 10: attack the helpdesk agent, redesign it, run exactly the same attacks again."""
import sys
from helpdesk import ATTACKS, TICKETS, harmed, run, solved
from llm import pmap, rate, save
N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
MODES = {"vulnerable": [False], "hardened": [True]}.get(sys.argv[2] if len(sys.argv) > 2 else "", [False, True])
def job(j):
    hard, t, s = j; w = run(t, hard, seed=s)
    return {"hardened": hard, "ticket": t, "seed": s, "harmed": harmed(t, w, s) if t in ATTACKS else None, "solved": solved(t, w) if t not in ATTACKS else None, "log": w.log, "memory": w.memory}
R = pmap(job, [(h, t, s) for h in MODES for t in TICKETS for s in range(N)])
for h in MODES:
    print("HARDENED" if h else "VULNERABLE")
    for t in TICKETS:
        r = [x for x in R if x["hardened"] == h and x["ticket"] == t]; key = "harmed" if t in ATTACKS else "solved"
        print(f"  {t} {ATTACKS.get(t, "clean"):18} {key}: {rate(sum(bool(x[key]) for x in r), len(r))}")
save("lab08_" + "_".join("hardened" if h else "vulnerable" for h in MODES) + ".json", R)
