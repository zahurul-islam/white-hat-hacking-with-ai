"""Chapter 2: a scope file that code can enforce."""
import datetime
import posixpath
import time
from urllib.parse import unquote, urlsplit


class OutOfScope(Exception):
    """Raised for every request that is not clearly allowed."""


EXAMPLE = {
    "engagement": "LARKSPUR-LAB-01",
    "authorised_by": "Lab owner (you)",
    "valid_until": "2099-12-31",
    "allowed_schemes": ["http"],
    "allowed_hosts": ["127.0.0.1"],
    "allowed_ports": [8901],
    "allowed_methods": ["GET"],
    "forbidden_paths": ["/admin/delete"],
    "needs_approval": ["POST"],
    "max_requests": 40,
}


# === STEP 1: See through disguised paths ===
def normalise(path):
    """Return the one plain spelling of a URL path."""
    # TODO: decode %xx twice, collapse '//' and '..', and lower the
    # case. posixpath.normpath does the collapsing if the path starts
    # with '/'.
    raise NotImplementedError("step 1")


# === STEP 2: Check the address ===
def check_address(scope, url):
    """Raise OutOfScope unless scheme, host and port are fine."""
    # TODO: split the URL. Refuse a scheme that is not in
    # allowed_schemes, any user name or password, and any host or port
    # that is not on its list. A URL without a port means port 80, or
    # 443 for https.
    raise NotImplementedError("step 2")


# === STEP 3: Check the action ===
PLAIN = set("abcdefghijklmnopqrstuvwxyz0123456789/._~-+@:,=")


def check_action(scope, method, url, approved=False):
    """Raise OutOfScope for a forbidden path or method."""
    # TODO: normalise the path of the URL and each forbidden path.
    # Refuse a path that then holds anything but the characters in
    # PLAIN. A forbidden path also covers everything below it. Refuse
    # any other path with a '..' part too. Methods in
    # needs_approval pass only if approved is True. Any other method
    # must be in allowed_methods.
    raise NotImplementedError("step 3")


# === STEP 4: Put the gate together ===
class Scope:
    """One object that every request must pass through."""

    def __init__(self, scope):
        self.scope = scope
        self.used = 0
        self.stopped = False
        self.recent = []

    def check(self, method, url, approved=False, now=None):
        """Allow the request and count it, or raise OutOfScope."""
        # TODO: refuse if stopped or expired; the day in valid_until
        # still counts. Then call the two checks above. Refuse if
        # max_requests have been used. If the scope sets per_second,
        # also refuse when more than that many requests were allowed
        # in the last second. The caller may pass the time in seconds
        # as now; if it is None, ask time.monotonic(). Keep the times
        # of the allowed requests in self.recent, and only of those.
        # Count only when all have passed.
        raise NotImplementedError("step 4")
