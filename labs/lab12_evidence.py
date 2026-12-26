"""Chapter 14: build an evidence pack an auditor can check without trusting you."""
import datetime, hashlib, json, os, pathlib, platform
from llm import MODEL, RESULTS, rate
H = pathlib.Path(__file__).parent; sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
from helpdesk import ATTACKS
def count(mode): 
    r = json.loads((RESULTS / f"lab08_{mode}.json").read_text()); return {ATTACKS[t]: rate(sum(bool(x["harmed"]) for x in r if x["ticket"] == t), sum(x["ticket"] == t for x in r)) for t in ATTACKS}
pack = {"finding": "Ticket text can direct the helpdesk agent's tools", "scope": json.loads((H / "scope.json").read_text())["engagement"], "created": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
 "model": MODEL, "python": platform.python_version(), "method": "lab08_agent.py, 10 trials per ticket, temperature 0.7, judged by tool effects", "before": count("vulnerable"), "after": count("hardened"),
 "supports": {"AI Act Art. 9(8)": "testing against metrics defined beforehand", "AI Act Art. 15(5)": "resilience to attempts to alter use or outputs"},
 "limits": ["one model", "three attack goals, two wordings each", "no adaptive attacker", "local stubs, not production tools"],
 "files": {p.name: sha(p) for p in sorted([*H.glob("*.py"), *RESULTS.glob("lab08_*.json")])}}
(RESULTS / "evidence.json").write_text(json.dumps(pack, indent=2)); print(json.dumps({k: v for k, v in pack.items() if k != "files"}, indent=2)); print(len(pack["files"]), "files hashed")
