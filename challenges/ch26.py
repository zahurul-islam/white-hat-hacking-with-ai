"""Chapter 26, first challenge: the agent may ask, but not all night."""
from solutions.ch26 import command


class Leash:
    """Counts wishes. Stops the agent after too many foreign ones."""

    def __init__(self, hosts, ports, budget=30, strikes=3):
        self.hosts, self.ports = hosts, ports
        self.budget, self.strikes = budget, strikes
        self.done, self.refused = set(), []

    def ask(self, request):
        """Return a command, or None. Raise RuntimeError to stop."""
        if len(self.refused) >= self.strikes:
            raise RuntimeError("stopped: a person must read the refusals")
        if self.budget == 0:
            raise RuntimeError("stopped: the budget is spent")
        try:
            words = command(request, self.hosts, self.ports)
        except ValueError as why:
            self.refused.append((repr(request)[:80], str(why)))
            return None
        if tuple(words) in self.done:
            return None                     # the same test again
        self.done.add(tuple(words))
        self.budget -= 1
        return words


def test():
    leash = Leash({"127.0.0.1"}, range(8000, 8101), budget=2, strikes=2)
    good = {"tool": "web", "host": "127.0.0.1", "port": 8088}
    away = {**good, "host": "192.0.2.50"}
    assert leash.ask(good)[0] == "nuclei"
    assert leash.ask(dict(good)) is None and leash.budget == 1
    assert leash.ask(away) is None
    assert leash.ask({**good, "port": 8089})[-1].endswith(":8089")
    try:
        leash.ask({**good, "port": 8090})
    except RuntimeError as stop:
        assert "budget" in str(stop)
    else:
        raise AssertionError("the budget did not hold")
    leash = Leash({"127.0.0.1"}, range(8000, 8101), strikes=2)
    leash.ask(away), leash.ask(away)
    try:
        leash.ask(good)
    except RuntimeError as stop:
        assert "person" in str(stop)
    else:
        raise AssertionError("the strikes did not hold")
