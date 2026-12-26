"""Chapter 2: a scope file that code can enforce."""
import datetime
import posixpath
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
    path = unquote(unquote(path))
    path = "/" + path.lstrip("/")
    return posixpath.normpath(path).lower()


# === STEP 2: Check the address ===
def check_address(scope, url):
    """Raise OutOfScope unless scheme, host and port are fine."""
    u = urlsplit(url)
    if u.scheme not in scope["allowed_schemes"] or u.username or u.password:
        raise OutOfScope("scheme or credentials in URL")
    if u.hostname not in scope["allowed_hosts"]:
        raise OutOfScope(f"host {u.hostname}")
    port = u.port or (443 if u.scheme == "https" else 80)
    if port not in scope["allowed_ports"]:
        raise OutOfScope(f"port {port}")


# === STEP 3: Check the action ===
PLAIN = set("abcdefghijklmnopqrstuvwxyz0123456789/._~-+@:,=")


def check_action(scope, method, url, approved=False):
    """Raise OutOfScope for a forbidden path or method."""
    path = normalise(urlsplit(url).path)
    if not set(path) <= PLAIN:
        raise OutOfScope(f"unclear path {path!r}")
    for bad in map(normalise, scope["forbidden_paths"]):
        if path == bad or path.startswith(bad.rstrip("/") + "/"):
            raise OutOfScope(f"path {path}")
    if ".." in unquote(unquote(urlsplit(url).path)).split("/"):
        raise OutOfScope("path with '..'")
    if method in scope["needs_approval"]:
        if not approved:
            raise OutOfScope(f"{method} needs human approval")
    elif method not in scope["allowed_methods"]:
        raise OutOfScope(f"method {method}")


# === STEP 4: Put the gate together ===
class Scope:
    """One object that every request must pass through."""

    def __init__(self, scope):
        self.scope = scope
        self.used = 0
        self.stopped = False

    def check(self, method, url, approved=False):
        """Allow the request and count it, or raise OutOfScope."""
        if self.stopped:
            raise OutOfScope("kill switch is on")
        today = datetime.date.today().isoformat()
        if today > self.scope["valid_until"]:
            raise OutOfScope("authorisation expired")
        check_address(self.scope, url)
        check_action(self.scope, method, url, approved)
        if self.used >= self.scope["max_requests"]:
            raise OutOfScope("request budget spent")
        self.used += 1
