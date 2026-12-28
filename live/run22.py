"""Chapter 22: one invented server, read before the attacker reads it."""
import json
import pathlib
from solutions.ch22 import decide, doors, takeovers

server = json.loads(pathlib.Path("yard/evidence/server.json").read_text())
print("open to the network:", doors(server["ss"]))

files = {path: {**entry, "mode": int(entry["mode"], 8)}
         for path, entry in server["files"].items()}
jobs = [tuple(job) for job in server["jobs"]]
for user, groups in (("visitor", []), ("helpdesk", ["agents"])):
    print(user, "could become root through:",
          takeovers(jobs, files, user, groups))

for action, thing in (("store:GetFile", "orders/1001"),
                      ("store:DeleteFile", "orders/1001"),
                      ("store:GetFile", "salaries/2026"),
                      ("store:GetFile", "keys/payment"),
                      ("mail:Send", "customers")):
    answer, why = decide(server["policy"], action, thing)
    print(f"{answer:5} {action} on {thing}  (statement {why})")
