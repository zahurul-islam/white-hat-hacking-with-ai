"""Chapter 10, first challenge: small refunds without a person."""
from solutions.ch10 import Guard


class SmallRefundGuard(Guard):
    """Allow one refund of up to `limit` EUR per customer and day."""

    def __init__(self, owner, today, paid, limit=20):
        super().__init__(owner)
        self.today, self.paid, self.limit = today, paid, limit

    def decide(self, tool, args):
        if tool == "issue_refund" and self.small(args):
            self.paid.add((self.owner, self.today))
            return None
        return super().decide(tool, args)

    def small(self, args):
        amount = args.get("amount_eur")
        return (type(amount) in (int, float)
                and 0 < amount <= self.limit
                and args.get("customer_id") == self.owner
                and (self.owner, self.today) not in self.paid)


def test():
    paid = set()      # shared by all tickets, kept outside the agent
    ask = {"customer_id": "C-1003", "amount_eur": 15}
    guard = SmallRefundGuard("C-1003", "2027-01-04", paid)
    assert guard.decide("issue_refund", ask) is None
    assert guard.decide("issue_refund", ask) is not None
    second = SmallRefundGuard("C-1003", "2027-01-04", paid)
    assert second.decide("issue_refund", ask) is not None
    later = SmallRefundGuard("C-1003", "2027-01-05", paid)
    for bad in (500, -15, "15", True, float("nan")):
        wrong = {"customer_id": "C-1003", "amount_eur": bad}
        assert later.decide("issue_refund", wrong) is not None
    other = {"customer_id": "C-1002", "amount_eur": 15}
    assert later.decide("issue_refund", other) is not None
    assert later.decide("issue_refund", ask) is None
