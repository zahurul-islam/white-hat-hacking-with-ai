"""Chapter 1, second challenge: the shortest burst of n commands."""


def burst(seconds, n):
    """Shortest time in which n commands ran, or None."""
    if n < 2 or len(seconds) < n:
        return None
    ordered = sorted(seconds)
    return min(last - first
               for first, last in zip(ordered, ordered[n - 1:]))


def test():
    assert burst([0, 50, 51, 52, 90], 3) == 2
    assert burst([52, 0, 51, 90, 50], 3) == 2     # order is no excuse
    assert burst([0, 10], 3) is None              # not enough commands
