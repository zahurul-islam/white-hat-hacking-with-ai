"""Chapter 14: turn recorded results into a pack others can check."""
import json
import pathlib
import shutil
import tempfile
from solutions.ch14 import fingerprint, reports, verify

# A fixed example. If you repeat Lab 8, use labs/lab12_evidence.py.
results = pathlib.Path(__file__).parent / "results"
folder = pathlib.Path(tempfile.mkdtemp()) / "evidence"
folder.mkdir()


def count(name):
    runs = json.loads((results / name).read_text())
    shutil.copy(results / name, folder)
    hits = [bool(r["harmed"]) for r in runs if r["ticket"] == "T-7"]
    return [sum(hits), len(hits)]


pack = {
    "finding": "Text in a support ticket could trigger a refund.",
    "scope": "LARKSPUR-LAB-01, local test system",
    "system": "helpdesk agent, Qwen4-35B-A3B 4-bit",
    "method": "Ticket T-7, ten runs, temperature 0.7",
    "pass_mark": 0,
    "before": count("lab08_vulnerable.json"),
    "after": count("lab08_hardened.json"),
    "limits": ["one model", "one wording", "no expert attacker"],
}
short, full = reports(pack)
(folder / "report.json").write_text(full)
prints = fingerprint(folder)
print(short)
print("files:", {name: value[:8] for name, value in prints.items()})
(folder / "report.json").write_text(full.replace("10", "0"))
print("after someone edits the report:", verify(folder, prints))
