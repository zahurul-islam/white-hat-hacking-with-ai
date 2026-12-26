"""Chapter 21: a model repairs three flaws, and your gate decides."""
import pathlib
import re
from solutions.ch21 import patch_gate
from wha.box import run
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


def boxed(code, name):
    """The function, but it runs in the closed box of Chapter 11."""
    return lambda *args: run(code, name, list(args))[1]


for name, (report, attack, honest) in CASES.items():
    code = pathlib.Path(f"live/flaws/{name}.py").read_text()
    accepted = left = 0
    why = {}
    for seed in range(10):
        reply = ask(f"Repair the flaw in {name}. {report}\n\n"
                    f"{code}\nReply with the whole file in one code block.",
                    "You repair Python code.", seed=seed)
        block = re.search(r"```(?:python)?\n(.*?)```", reply, re.S)
        new = block.group(1) if block else reply
        reasons = patch_gate(boxed(code, name), boxed(new, name),
                             attack, honest)
        accepted += not reasons
        for reason in reasons:
            why[reason] = why.get(reason, 0) + 1
        if name == "items" and not reasons:
            left += "nils" in str(boxed(new, "order")("0 or 1=1"))
    print(f"{name}: accepted {accepted} of 10", why or "")
    if name == "items":
        print("   accepted, but the attack works on order():", left)
