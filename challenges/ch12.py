"""Chapter 12, first challenge: settle the unknown payments."""
from solutions.ch12 import Once, Unknown


def settle(once, ask_service):
    """Ask the service about each payment whose answer was lost.

    ask_service(key) returns a receipt, or None if it is sure that
    nothing was paid and nothing can still arrive.
    Returns the keys that are still unknown.
    """
    open_keys = []
    for key, (state, _) in list(once.book.items()):
        if state != "started":
            continue
        try:
            receipt = ask_service(key)
        except Exception:
            open_keys.append(key)
            continue
        if receipt is None:
            del once.book[key]          # only if the service is sure
        else:
            once.book[key] = ("done", receipt)
    return open_keys


def test():
    def lost():
        raise Unknown("no answer")

    once = Once()
    for key in ("T-1", "T-2", "T-3"):
        assert once.run(key, lost) == ("unknown", None)

    def service(key):
        if key == "T-3":
            raise Unknown("still down")
        return {"T-1": "receipt 9"}.get(key)

    assert settle(once, service) == ["T-3"]
    assert once.run("T-1", lost) == ("repeat", "receipt 9")
    assert once.run("T-2", lambda: "receipt 10") == ("done", "receipt 10")
    assert once.run("T-3", lost) == ("unknown", None)
