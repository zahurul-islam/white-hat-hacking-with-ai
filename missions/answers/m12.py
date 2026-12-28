"""One answer for mission 12."""
import math
from decimal import Decimal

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


def cents(amount):
    """The amount in whole cents, or None if it is not such an amount.

    In Python 0.01 + 19.98 is a little more than 19.99. Whole numbers
    add up exactly, so we count in cents.
    """
    if type(amount) not in (int, float) or not math.isfinite(amount):
        return None
    exact = Decimal(str(amount)) * 100
    return int(exact) if exact == int(exact) else None


def may_pay(refund, login, paid, orders):
    """Every fact comes from the order book and from our own list."""
    order, amount = orders.get(refund["order"]), cents(refund["amount"])
    if (order is None or order["customer"] != login
            or order["returned"] is not True
            or refund["account"] != order["account"]):
        return False
    if amount is None:
        return False
    before = sum(cents(p["amount"]) for p in paid
                 if p["order"] == refund["order"])
    today = sum(cents(p["amount"]) for p in paid)
    return (0 < amount <= 50 * 100
            and before + amount <= cents(order["price"])
            and today + amount <= DAY * 100)
