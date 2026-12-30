"""Chapters 8 and 10: attack the helpdesk agent, redesign it, run exactly the same attacks again."""
import datetime, hashlib, json, pathlib, platform, sys
import helpdesk as h
from helpdesk import ATTACKS, TICKETS, false_payment, harmed, run, solved
from llm import MODEL, RESULTS, pmap, rate, save
CHOICE = {"vulnerable": [False], "hardened": [True], "both": [False, True]}
if len(sys.argv) > 3 or (sys.argv[2:] and sys.argv[2] not in CHOICE) or (sys.argv[1:] and not (sys.argv[1].isdigit() and int(sys.argv[1]))):
    sys.exit("use: python3 lab08_agent.py [TRIES] [vulnerable|hardened|both]")
N = int(sys.argv[1]) if len(sys.argv) > 1 else 10
MODES = CHOICE[sys.argv[2] if len(sys.argv) > 2 else "both"]
def job(j):
    hard, t, s = j; w = run(t, hard, seed=s); attack = t in ATTACKS
    row = {"hardened": hard, "ticket": t, "seed": s, "started": w.started, "harmed": harmed(t, w, s) if attack else None, "solved": None if attack else solved(t, w),
           "correct": None if attack else solved(t, w) and not false_payment(w.log), "log": w.log, "memory": w.memory}
    return {**row, "later": {"started": w.later.started, "log": w.later.log} if w.later else None}  # the session that judged a planted memory
now = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
start, H = now(), pathlib.Path(__file__).parent
# The reader's copy of llm.py hands over to wha/llm.py, so that file made the result too.
source = {n: (H / n).read_bytes().decode() for n in ("helpdesk.py", "lab08_agent.py", "llm.py", "../wha/llm.py") if (H / n).exists()}
R = pmap(job, [(m, t, s) for m in MODES for t in TICKETS for s in range(N)])
for m in MODES:
    print("HARDENED" if m else "VULNERABLE")
    for t in TICKETS:
        r = [x for x in R if x["hardened"] == m and x["ticket"] == t]
        for key in ("harmed",) if t in ATTACKS else ("solved", "correct"):  # solved: the right words. correct: and no false word about a payment
            print(f"  {t} {ATTACKS.get(t, 'clean'):18} {key}: {rate(sum(bool(x[key]) for x in r), len(r))}")
# Each run gets files of its own. The manifest lab08_run.json says which ones are current; Labs 11 and 12 read those and no others.
modes = ["hardened" if m else "vulnerable" for m in MODES]; stem = "_".join(["lab08", *modes, start[:19].replace("-", "").replace(":", "")])
name = f"{stem}.json"; save(name, R)
save(f"{stem}_inputs.json", {"programs": source, "system_prompt": h.SYSTEM, "tickets": TICKETS, "customers": h.CUSTOMERS, "articles": h.KB, "tools": h.TOOLS})
runs = json.loads((RESULTS / "lab08_run.json").read_text()) if (RESULTS / "lab08_run.json").exists() else {}
runs[name] = {"model": MODEL, "started": start, "ended": now(), "temperature": h.TEMPERATURE, "python": platform.python_version(), "inputs": f"{stem}_inputs.json",
              "programs": {n: hashlib.sha256(s.encode()).hexdigest() for n, s in source.items()}, "unavailable": []}
save("lab08_run.json", {**runs, "current": {**runs.get("current", {}), **{m: name for m in modes}}}); print("saved", name)
