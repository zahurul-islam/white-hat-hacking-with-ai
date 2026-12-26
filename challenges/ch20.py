"""Chapter 20, first challenge: a pass that ends."""
from solutions.ch20 import holds, mint, narrow


def accept(pass_, key, facts, clock):
    """Like holds, but the service itself adds the time."""
    return holds(pass_, key, {**facts, "until": clock()})


def test():
    key = b"office"
    pass_ = narrow(mint(key, "refunds"), "until<=1000")
    assert accept(pass_, key, {}, lambda: 999)
    assert accept(pass_, key, {}, lambda: 1000)
    assert not accept(pass_, key, {}, lambda: 1001)
    # A helper that sends its own time does not get further.
    assert not accept(pass_, key, {"until": 5}, lambda: 1001)
    assert not holds(pass_, key, {})       # no time, no pass
