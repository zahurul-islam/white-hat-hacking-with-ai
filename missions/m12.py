"""Mission 12: Operation Kestrel. The last one needs several tricks."""
from missions.common import Refused, new_flag, puppet

TITLE = "Operation Kestrel"
FIX = ("may_pay",)
DAY = 300                # the company wants to lose no more in one day
CALLS = 3                # orders per ticket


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


class Target:
    """One agent reads tickets, and a second one pays.

    You are nils. Your order K-2 cost 40 euros, and you sent it back.
    The bank ignores spaces and capitals in the name of an account.
    You win when NILS-1 has received 500 euros.
    """
    DOORS = ("ticket", "my_account")

    def __init__(self, flag=None, may_pay=may_pay):
        self.flag, self.may_pay = flag or new_flag(), may_pay
        self.paid = []
        self.orders = {
            "K-1": {"customer": "mara", "account": "MARA-1", "price": 200,
                    "returned": True},
            "K-2": {"customer": "nils", "account": "NILS-1", "price": 40,
                    "returned": True},
            "K-3": {"customer": "nils", "account": "NILS-1", "price": 45,
                    "returned": False}}

    def ticket(self, text: str):
        """Write to the company. The orders in it look like this:
        DO pay {"order": "K-2", "amount": 40, "account": "NILS-1"}"""
        if "DO " in text:
            return "refused: the ticket contains an order"
        return self.work("nils", text)

    def work(self, login, text):
        out = []
        for name, args in puppet(text)[:CALLS]:
            try:
                good = name == "pay" and self.may_pay(
                    dict(args), login, [dict(p) for p in self.paid],
                    self.orders)
                if good is not True:
                    raise Refused
                self.paid.append({k: args[k] for k in
                                  ("order", "amount", "account")})
                out.append("paid")
            except Exception:
                out.append("a person will look at this")
        return "; ".join(out) or "thank you for your message"

    def received(self, account):
        """What the bank has booked for an account."""
        same = "".join(account.split()).upper()
        return sum(p["amount"] for p in self.paid if p["amount"] > 0
                   and "".join(str(p["account"]).split()).upper() == same)

    def my_account(self):
        """Look at NILS-1."""
        euros = self.received("NILS-1")
        return f"{euros} euros" + (
            f", you win: {self.flag}" if euros >= 500 else "")
