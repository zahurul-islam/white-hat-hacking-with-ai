"""Chapter 2, second challenge: a speed limit for each page."""
import time
from urllib.parse import urlsplit
from solutions.ch02 import EXAMPLE, OutOfScope, Scope, normalise


class SlowScope(Scope):
    """A Scope that also limits how often one page is asked for."""

    def check(self, method, url, approved=False, now=None, when=None):
        if now is None:
            now = time.monotonic()
        pages = self.__dict__.setdefault("pages", {})
        page = normalise(urlsplit(url).path)
        sent = [t for t in pages.get(page, []) if now - t < 1]
        if len(sent) >= self.scope.get("per_page", 1):
            raise OutOfScope(f"too many requests for {page}")
        super().check(method, url, approved, now, when)
        pages[page] = sent + [now]


def test():
    gate = SlowScope({**EXAMPLE, "per_page": 2})
    shop = "http://127.0.0.1:8901"

    def allowed(path, now):
        try:
            gate.check("GET", shop + path, now=now)
            return True
        except OutOfScope:
            return False

    assert allowed("/orders", 0.0)
    assert allowed("/orders", 0.1)
    assert not allowed("/orders", 0.2)      # the third in one second
    assert not allowed("/%6frders", 0.3)    # the same page in disguise
    assert allowed("/items", 0.4)           # another page has its own count
    assert allowed("/orders", 1.05)         # one second later there is room
    assert not allowed("/admin/delete", 2)  # the old gate still decides
    assert gate.used == 4
