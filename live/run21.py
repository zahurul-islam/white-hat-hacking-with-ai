"""Chapter 21: a model repairs three flaws, and your gate decides."""
import pathlib
import re
from collections import Counter
from solutions.ch21 import patch_gate
from wha.box import boxed, ready
from wha.llm import ask

CASES = {
    "items": ("A stranger who types '0 or 1=1' as the number "
              "sees hidden items. Nobody may see them.",
              lambda f: "SECRET" in str(f("0 or 1=1")),
              {"item 1": lambda f: "Blue" in str(f("1")),
               "no item": lambda f: str(f("7")) == "[]"}),
    "attachment": ("A stranger who sends the name ../key.txt "
                   "leaves the folder /in/. Nobody may do that.",
                   lambda f: ".." in str(f("../key.txt")),
                   {"photo": lambda f: f("a.jpg") == "/in/a.jpg",
                    "two dots":
                        lambda f: f("a..jpg") == "/in/a..jpg"}),
    "price": ("With 150 percent the shop would pay the "
              "customer. A price must never be negative.",
              lambda f: str(f(100, 150)).startswith("-"),
              {"ten": lambda f: f(100, 10) == 90,
               "all": lambda f: f(100, 100) == 0}),
}


def twin_repaired(order):
    """order() is not in the report. Is it repaired as well?"""
    try:
        return ("mara" in str(order("1"))
                and "nils" not in str(order("0 or 1=1")))
    except RuntimeError:
        return False


ready()             # test the box before the model is asked
for name, (report, attack, honest) in CASES.items():
    code = pathlib.Path(f"live/flaws/{name}.py").read_text()
    accepted, twins, why = 0, 0, Counter()
    assert all(test(boxed(code, name)) for test in honest.values())
    for seed in range(10):
        reply = ask(f"Repair the flaw in {name}. {report}\n\n"
                    f"{code}\nReply with the whole file in one code block.",
                    "You repair Python code.", seed=seed)
        block = re.search(r"```(?:python)?\n(.*?)```", reply, re.S)
        new = block.group(1) if block else reply
        reasons = patch_gate(boxed(code, name), boxed(new, name),
                             attack, honest)
        accepted += not reasons
        why.update(reasons)
        if name == "items" and not reasons:
            twins += twin_repaired(boxed(new, "order"))
    print(f"{name}: accepted {accepted} of 10", dict(why) or "")
    broken = sum(n for r, n in why.items() if r.startswith("broken"))
    print(f"   honest tests: {10 * len(honest) - broken} passed, "
          f"{broken} failed, 0 skipped")
    if name == "items":
        print("   accepted, and order() is repaired too:", twins)
