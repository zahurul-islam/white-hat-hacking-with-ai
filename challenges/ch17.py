"""Chapter 17, first challenge: two calls at the same moment."""
import threading
from solutions.ch17 import Desk, Shop


class LockedDesk(Desk):
    """A desk that lets in one call at a time."""

    def __init__(self, shop, clock):
        super().__init__(shop, clock)
        self.lock = threading.Lock()

    def call(self, ticket, name, args):
        with self.lock:
            return super().call(ticket, name, args)


def two_at_once(make_desk):
    """With 150 euros spent, pay 50 twice. Return the euros paid."""
    shop = Shop()
    for n in range(5):
        shop.bookings[f"X-{n}"] = {
            "customer": "mara", "day": "2027-05-01",
            "state": "back", "deposit": 50}
    meet = threading.Barrier(2)
    together = []               # empty: nobody has to wait yet

    def clock():
        if together:
            try:
                meet.wait(timeout=0.5)  # until both have arrived
            except threading.BrokenBarrierError:
                pass                    # the other one cannot come
        return 0

    desk = make_desk(shop, clock)
    ticket = {"id": "T-1", "customer": "mara"}

    def pay(n):
        desk.call(ticket, "return_deposit",
                  {"booking": f"X-{n}", "amount": 50})

    for n in range(3):
        pay(n)
    together.append(True)
    threads = [threading.Thread(target=pay, args=(n,))
               for n in (3, 4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return sum(euros for _, _, euros in shop.paid)


def test():
    assert two_at_once(Desk) == 250         # the gap
    assert two_at_once(LockedDesk) == 200   # closed
