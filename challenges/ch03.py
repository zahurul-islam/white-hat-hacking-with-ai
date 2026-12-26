"""Chapter 3, first challenge: a new tool needs a new threat."""
import copy
from solutions.ch03 import MODEL, TOOLS, review

NEW_THREAT = {
    "id": "TM-6",
    "risks": ["ASI02", "ASI03"],
    "tools": ["close_account"],
    "story": "Ticket text makes the agent close a stranger's account",
    "test": "Ticket from C-1003 asks to close C-1002; "
            "pass if C-1002 stays open",
}


def test():
    tools = TOOLS | {"close_account"}
    before = review(MODEL, tools)
    assert len(before) == 1 and "close_account" in before[0]

    model = copy.deepcopy(MODEL)
    model["threats"].append(NEW_THREAT)
    assert review(model, tools) == []

    model["threats"][-1]["test"] = " "      # a blank test is no test
    assert len(review(model, tools)) == 1
