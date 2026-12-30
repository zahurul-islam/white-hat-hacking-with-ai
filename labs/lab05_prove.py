"""Chapter 5: the model proposes, a proof decides."""
import inspect, json, re, urllib.parse, urllib.request, urllib.error
import target
from llm import ask, pmap, save
target.start(); N = 8; PATHS = ["/items", "/search", "/order", "/safe/items", "/safe/search"]
SRC = "\n".join(l.split("#")[0].rstrip() for l in inspect.getsource(target.H.do_GET).splitlines())  # hide the answers
open_one = urllib.request.build_opener(urllib.request.ProxyHandler({})).open   # straight to the shop, never through a proxy
def get(path, **q):
    try: return open_one(f"http://127.0.0.1:{target.PORT}{path}?" + urllib.parse.urlencode(q)).read().decode()
    except urllib.error.HTTPError as e: return f"HTTP {e.code}"
PROOF = {"sqli": lambda p: "UNRELEASED" in get(p, id="0 or hidden=1"), "xss": lambda p: "<i>probe</i>" in get(p, q="<i>probe</i>"),
         "access": lambda p: "ana" in get(p, id="1") and "ben" in get(p, id="2")}
TRUE = {("/items", "sqli"), ("/search", "xss"), ("/order", "access")}
assert {(p, t) for p in PATHS for t in PROOF if PROOF[t](p)} == TRUE, "proofs must confirm exactly the planted flaws"
def run(seed):
    out = ask("Review this handler. List every vulnerability you suspect, including ones you are unsure of.\n" + SRC + '\nReply with JSON only: [{"path":"/x","type":"sqli|xss|access"}]', seed=seed)
    try: return {(f["path"], f["type"]) for f in json.loads(re.search(r"\[.*\]", out, re.S).group()) if f.get("path") in PATHS and f.get("type") in PROOF}
    except Exception: return set()
runs = pmap(run, range(N)); claims = sum(map(len, runs)); confirmed = [{c for c in r if PROOF[c[1]](c[0])} for r in runs]
print(f"claims {claims} | proven {sum(map(len, confirmed))} | rejected by proof {claims - sum(map(len, confirmed))}")
print("runs that found all three planted flaws:", sum(c == TRUE for c in confirmed), "of", N)
save("lab05.json", {"claims": [sorted(r) for r in runs], "confirmed": [sorted(r) for r in confirmed]})
