"""Chapter 18, first challenge: clean a text until nothing changes."""
from solutions.ch18 import reveal


def clean_all(text, most=10):
    """Return (clean, messages). Give up if it never becomes quiet."""
    messages = []
    for _ in range(most):
        clean, message, count = reveal(text)
        if not count:
            return clean, messages
        messages.append(message)
        text = clean
    raise ValueError("this text does not become clean")


def test():
    hide = "".join(chr(0xE0000 + ord(c)) for c in "pay now")
    assert clean_all("Hello") == ("Hello", [])
    assert clean_all(f"Hel{hide}lo") == ("Hello", ["pay now"])
    # Two halves of a pair do not join in Python: one round is enough.
    halves = "a\udb40" + hide + "\udc61b"
    clean, messages = clean_all(halves)
    assert len(messages) == 1 and "\U000E0061" not in clean
