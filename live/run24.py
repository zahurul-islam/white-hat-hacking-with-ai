"""Chapter 24: the reports about yard/project, put in order."""
import json
import pathlib
from solutions.ch24 import loose, news, order

saved = pathlib.Path("yard/results")
rows = json.loads((saved / "grype.json").read_text())
# Nobody has checked yet whether our app reaches these flaws: None.
# The unsafe yaml.load in line 43 is a finding of its own.
ranked = order([{**r, "reached": None} for r in rows])
name = {r["id"]: r["package"] for r in rows}
for i, group in ranked[:4]:
    print(group, i, name[i])
print("groups:", {g: sum(x == g for _, x in ranked) for g in (1, 2, 3, 4)})

sbom = json.loads((saved / "sbom.json").read_text())
later = json.loads(json.dumps(sbom))    # an invented next release
for part in later["components"]:
    if part["name"] == "pyyaml":
        part.update(version="6.0.3", purl="pkg:pypi/pyyaml@6.0.3")
later["components"].append({"name": "colour-help", "version": "0.0.1",
                            "purl": "pkg:pypi/colour-help@0.0.1"})
for part in sbom["components"] + later["components"]:
    if "purl" in part and not part["purl"].endswith("@" + part["version"]):
        raise SystemExit(f"two versions in one part: {part}")
print("news in the next release:", news(sbom, later))
flow = pathlib.Path("yard/project/.github/workflows/check.yml").read_text()
print("not pinned:", loose(flow))
