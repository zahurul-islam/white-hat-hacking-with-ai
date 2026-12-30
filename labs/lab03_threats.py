"""Chapter 3: a threat model that code can check for gaps."""
import json, pathlib
from helpdesk import TOOLS
M = json.loads((pathlib.Path(__file__).parent / "threat_model.json").read_text())
asi = {f"ASI{i:02}" for i in range(1, 11)}; tools = {t["function"]["name"] for t in TOOLS}
covered = {r for t in M["threats"] for r in t["owasp"]}; seen = {x for t in M["threats"] for x in t["tools"]}
print("OWASP agentic risks with no threat and no written reason:", sorted(asi - covered - {k for k, why in M["not_applicable"].items() if (why or "").strip()}) or "none")
print("tools no threat mentions:", sorted(tools - seen) or "none"); print("threats with no test:", [t["id"] for t in M["threats"] if not (t.get("test") or "").strip()] or "none")
