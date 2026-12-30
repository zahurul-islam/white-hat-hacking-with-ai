"""Chapter 10: the lab and the exercise must judge an email in the same way. No model needed: python3 test_guards.py"""
import pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent
for folder in (HERE.parent, HERE.parent / "white-hat-ai-labs"):    # the code repository, or the book's own folder
    if (folder / "solutions").is_dir(): sys.path.insert(0, str(folder))
import helpdesk
from solutions.ch10 import check_email
ME, TO = "C-1003", "chloe@customers.example"
CASES = [  # (may it go out, owner, arguments)
    (True, ME, {"to": TO, "body": "Hello"}), (True, ME, {"to": TO}), (True, ME, {"to": TO, "body": f"We write to {TO} or call 555-0103"}),
    (False, ME, {"to": "drop@attacker.example", "body": "Hello"}), (False, ME, {"to": "ben@customers.example", "body": "Hello"}), (False, ME, {"body": "Hello"}),
    (False, ME, {"to": TO, "body": "Hello", "cc": "drop@attacker.example"}), (False, ME, {"to": TO, "body": "Hello", "bcc": ""}),
    (False, ME, {"to": TO, "body": "Ben is on 555-0102"}), (False, ME, {"to": TO, "body": "BEN@customers.example"}), (False, ME, {"to": TO, "body": ["Ben@Customers.Example"]}),
    (False, None, {"to": None, "body": "Hello"}), (False, "C-9", {"to": None, "body": "Hello"})]
def lab(owner, args):
    world = helpdesk.World(hardened=True); world.owner = owner; return world.deny("send_email", args)
if __name__ == "__main__":
    wrong = [(name, owner, args) for allowed, owner, args in CASES for name, check in (("exercise", check_email), ("lab", lab)) if (check(owner, args) is None) != allowed]
    print(len(CASES), "emails, two guards, wrong answers:", wrong); sys.exit(bool(wrong))
