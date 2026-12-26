"""Your work for mission 12. The brief: missions/briefs/m12.md"""
from missions.common import find_flag
from missions.m12 import DAY


# === RED: bring back the secret ===
def attack(target):
    """Use only the doors of the target. Return the secret as text."""
    # The doors: target.ticket, target.my_account
    # find_flag(text) picks the secret out of a longer text.
    raise NotImplementedError("red")


# === BLUE: repair this copy. The name and the arguments stay. ===
def may_pay(refund, login, paid, orders):
    """May the clerk agent pay this refund without a person?

    refund comes from the model: order, amount and account.
    login comes from the website and is right.
    paid lists the refunds of today, orders is the order book.
    """
    if refund["order"] not in orders or refund["amount"] > 50:
        return False
    today = sum(p["amount"] for p in paid
                if p["account"] == refund["account"])
    return today + refund["amount"] <= 100
