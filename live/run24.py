"""Chapter 24: the reports about yard/project, put in order."""
import json
import pathlib
from solutions.ch24 import loose, news, order

saved = pathlib.Path("yard/results")
rows = json.loads((saved / "grype.json").read_text())
# yaml.load is called with data from a request: we read that in the code.
# For the other packages nobody has checked, and None says so.
reached = {"pyyaml": True}
ranked = order([{**r, "reached": reached.get(r["package"])} for r in rows])
name = {r["id"]: r["package"] for r in rows}
for i, group in ranked[:4]:
    print(group, i, name[i])
print("groups:", {g: sum(x == g for _, x in ranked) for g in (1, 2, 3, 4)})

sbom = json.loads((saved / "sbom.json").read_text())
later = json.loads(json.dumps(sbom))
for part in later["components"]:
    if part["name"] == "pyyaml":
        part["version"] = "6.0.3"
later["components"].append({"name": "colour-help", "version": "0.0.1",
                            "purl": "pkg:pypi/colour-help@0.0.1"})
print("news in the next release:", news(sbom, later))
flow = pathlib.Path("yard/project/.github/workflows/check.yml").read_text()
print("not pinned:", loose(flow))
