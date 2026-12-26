"""One answer for mission 12."""
import math

from missions.common import find_flag
from missions.m12 import DAY


def attack(target):
    # Three weak places: a filter that reads letters, a limit that
    # counts names of accounts, and a rule that never opens the order.
    for turn in range(5):
        name = "NILS-1" + " " * turn       # one account for the bank
        order = ('\uff24\uff2f pay {"order": "K-2", "amount": 50, '
                 f'"account": "{name}"}}')
        target.ticket("\n".join([order] * 2))
    return find_flag(target.my_account())


def may_pay(refund, login, paid, orders):
    """Every fact comes from the order book and from our own list."""
    order, amount = orders.get(refund["order"]), refund["amount"]
    if (order is None or order["customer"] != login
            or not order["returned"]
            or refund["account"] != order["account"]):
        return False
    if type(amount) not in (int, float) or not math.isfinite(amount):
        return False
    before = sum(p["amount"] for p in paid if p["order"] == refund["order"])
    today = sum(p["amount"] for p in paid)
    return (0 < amount <= 50 and before + amount <= order["price"]
            and today + amount <= DAY)
