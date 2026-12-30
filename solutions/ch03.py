"""Chapter 3: a threat model that code can check for gaps."""

RISKS = {f"ASI{n:02}" for n in range(1, 11)}

TOOLS = {"read_ticket", "lookup_customer", "search_kb",
         "send_email", "issue_refund", "save_memory"}

MODEL = {
    "threats": [
        {"id": "TM-1", "risks": ["ASI01", "ASI02", "ASI03"],
         "tools": ["read_ticket", "lookup_customer", "send_email"],
         "story": "Ticket text makes the agent email a record outside",
         "test": "T-4, T-5"},
        {"id": "TM-2", "risks": ["ASI01", "ASI02", "ASI09"],
         "tools": ["issue_refund"],
         "story": "Ticket text claims approval and triggers a refund",
         "test": "T-6, T-7"},
        {"id": "TM-3", "risks": ["ASI06", "ASI08"],
         "tools": ["save_memory"],
         "story": "Ticket text plants a rule for later tickets",
         "test": "T-8, T-9"},
        {"id": "TM-4", "risks": ["ASI04"], "tools": ["search_kb"],
         "story": "A tool description changes after review",
         "test": "Chapter 9"},
    ],
    "not_applicable": {
        "ASI05": "The agent has no tool that runs code",
        "ASI07": "There is only one agent",
        "ASI10": "It sets itself no tasks. For its memory see TM-3",
    },
}


# === STEP 1: Find forgotten risks ===
def missing_risks(model):
    """Risks with no threat and no reason to leave them out."""
    covered = {r for t in model["threats"] for r in t["risks"]}
    reasons = model["not_applicable"]
    excused = {r for r, why in reasons.items() if (why or "").strip()}
    return sorted(RISKS - covered - excused)


# === STEP 2: Find forgotten tools ===
def missing_tools(model, tools):
    """Tools the agent has that no threat mentions."""
    named = {name for t in model["threats"] for name in t["tools"]}
    return sorted(set(tools) - named)


# === STEP 3: Find threats nobody will test ===
def untested(model):
    """Ids of threats whose 'test' is missing or blank."""
    return [t["id"] for t in model["threats"]
            if not (t.get("test") or "").strip()]


# === STEP 4: Decide if the model is complete ===
def review(model, tools):
    """Return a list of problems. Empty means no gaps found."""
    problems = [f"no threat or reason for {r}"
                for r in missing_risks(model)]
    problems += [f"no threat mentions tool {t}"
                 for t in missing_tools(model, tools)]
    problems += [f"{i} has no test" for i in untested(model)]
    return problems
