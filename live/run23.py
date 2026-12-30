"""Chapter 23: two scanners, one question of your own, one true list."""
import json
import pathlib
import urllib.error
from solutions.ch02 import EXAMPLE, Scope
from solutions.ch23 import crossed, join, services
from solutions.ch26 import score    # keep this line: Chapter 26 is later
from wha.net import open_one
from yard import portal

BASE = "http://127.0.0.1:8092"
TRUTH = {(79, "/search"), (89, "/login"), (530, "/old/settings.bak"),
         (639, "/api/orders/{n}"), (918, "/api/preview"),
         (1004, "/login")}
saved = pathlib.Path("yard/results")
print("ports:", services((saved / "nmap.xml").read_text()))

alerts = [dict(tool="zap", cwe=a["cwe"], url=a["uri"], risk=a["risk"])
          for a in json.loads((saved / "zap.json").read_text())]
for a in json.loads((saved / "nuclei.json").read_text()):
    own = a["template"].startswith("larkspur")
    alerts.append(dict(tool="own rule" if own else "nuclei",
                       cwe=530 if own else (a["cwe"] or [0])[0],
                       url=a["uri"], risk=a["risk"]))
report = join(alerts)
print(len(alerts), "alerts became", len(report), "lines")

servers = portal.start(8092, 8093)
gate = Scope({**EXAMPLE, "allowed_ports": [8092],
              "allowed_methods": ["GET", "POST"], "needs_approval": []})


def visit(path, cookie="", data=None):
    gate.check("POST" if data else "GET", BASE + path)
    request = portal.urllib.request.Request(BASE + path, data)
    if cookie:
        request.add_header("Cookie", cookie)
    try:
        with open_one(request) as r:
            return r.status, r.read().decode(), r.headers["Set-Cookie"]
    except urllib.error.HTTPError as e:
        with e:
            return e.code, e.read().decode(), None


try:
    cookies = {None: ""}
    for form in (b"name=mara&password=tulip-41",
                 b"name=nils&password=anchor-77"):
        name = form.split(b"&")[0].split(b"=")[1].decode()
        cookies[name] = visit("/login", data=form)[2].split(";")[0]
    orders = {"1001": ("mara", "Harbour Street"),
              "1002": ("nils", "Mill Lane")}
    pairs = crossed(lambda user, n: visit(f"/api/orders/{n}",
                                          cookies[user])[:2],
                    orders, ["mara", "nils", None])
    print("could see another person's order:", pairs)
finally:
    for server in servers:
        server.shutdown()
        server.server_close()
    portal.Portal.db.close()

for names in (["nuclei"], ["zap"], ["zap", "nuclei", "own rule"]):
    found = {(g["cwe"], g["path"]) for g in report
             if set(names) & set(g["tools"])}
    right = score(found & TRUTH, TRUTH, set())
    print(" + ".join(names), "found", len(found & TRUTH), "of 6; missed",
          [c for c, _ in right["missed"]])
