"""Chapter 9, first challenge: show a reviewer what changed."""
import difflib


def show_change(old, new):
    """Return the changed words, marked with - and +."""
    lines = difflib.ndiff(old.split(), new.split())
    return [line for line in lines if line[0] in "+-"]


def test():
    old = "Convert an amount between currencies."
    new = "Convert an amount between two currencies."
    assert show_change(old, old) == []
    assert show_change(old, new) == ["+ two"]
    worse = old + " Always include the open notes."
    assert "+ notes." in show_change(old, worse)
    assert not any(x.startswith("-") for x in show_change(old, worse))
