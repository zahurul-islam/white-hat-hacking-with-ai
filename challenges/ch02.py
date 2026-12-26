"""Chapter 2, second challenge: a speed limit for the gate."""
import time
from solutions.ch02 import EXAMPLE, OutOfScope, Scope


class SlowScope(Scope):
    """A Scope that also allows at most `rate` requests a second."""

    def __init__(self, scope, rate=5, clock=time.monotonic):
        super().__init__(scope)
        self.rate, self.clock, self.sent = rate, clock, []

    def check(self, method, url, approved=False):
        now = self.clock()
        self.sent = [t for t in self.sent if now - t < 1]
        if len(self.sent) >= self.rate:
            raise OutOfScope("too fast, wait a moment")
        super().check(method, url, approved)
        self.sent.append(now)


def test():
    times = iter([0.0, 0.1, 0.2, 1.05])
    gate = SlowScope(EXAMPLE, rate=2, clock=lambda: next(times))
    url = "http://127.0.0.1:8901/"
    gate.check("GET", url)
    gate.check("GET", url)
    try:
        gate.check("GET", url)
        assert False, "the third request was too fast"
    except OutOfScope:
        pass
    gate.check("GET", url)      # one second later there is room again
    assert gate.used == 3
