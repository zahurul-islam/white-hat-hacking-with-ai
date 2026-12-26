"""Chapter 2 and 6: a scope file that code can enforce."""
import datetime, json, pathlib, posixpath
from urllib.parse import unquote, urlsplit
class OutOfScope(Exception): pass
PLAIN = set("abcdefghijklmnopqrstuvwxyz0123456789/._~-+@:,=")
class Scope:
    def __init__(self, path=pathlib.Path(__file__).parent / "scope.json"):
        self.s = json.loads(pathlib.Path(path).read_text()); self.used = 0; self.stopped = False
    def check(self, method, url, approved=False):
        """Raise OutOfScope unless this exact request is allowed. Deny by default."""
        s = self.s; u = urlsplit(url)
        if self.stopped: raise OutOfScope("kill switch is on")
        if datetime.date.today().isoformat() > s["valid_until"]: raise OutOfScope("authorisation expired")
        if u.scheme != "http" or u.username or u.password: raise OutOfScope("scheme or credentials in URL")
        if u.hostname not in s["allowed_hosts"]: raise OutOfScope(f"host {u.hostname}")
        if (u.port or 80) not in s["allowed_ports"]: raise OutOfScope(f"port {u.port or 80}")
        path = unquote(unquote(u.path)); path = posixpath.normpath("/" + path.lstrip("/")).lower()
        if not set(path) <= PLAIN: raise OutOfScope(f"unclear path {path!r}")
        if any(path == p or path.startswith(p.rstrip("/") + "/") for p in map(str.lower, s["forbidden_paths"])): raise OutOfScope(f"path {path}")
        if ".." in unquote(unquote(u.path)).split("/"): raise OutOfScope("path with '..'")
        if method in s["needs_approval"]:
            if not approved: raise OutOfScope(f"{method} needs human approval")
        elif method not in s["allowed_methods"]: raise OutOfScope(f"method {method}")
        if self.used >= s["max_requests"]: raise OutOfScope("request budget spent")
        self.used += 1
