"""Chapter 2 and 6: a scope file that code can enforce. The same rules as your exercise in Chapter 2: test_scope.py runs both on the same requests.
Days and hours follow utc_offset in the file, not the zone of this machine. The clock of this machine must still be right."""
import datetime, json, pathlib, posixpath, re, time
from urllib.parse import unquote, urlsplit
class OutOfScope(Exception): pass
PLAIN = set("abcdefghijklmnopqrstuvwxyz0123456789/._~-+@:,=")
def plain(path): return posixpath.normpath("/" + unquote(unquote(path)).lstrip("/")).lower()
HOUR = re.compile("([01][0-9]|2[0-3]):[0-5][0-9]|24:00")
def check_time(s, when):
    """Both days count. The start of the hours counts, the end does not. A start later than the end goes over midnight."""
    there = when.astimezone(datetime.datetime.strptime(s["utc_offset"], "%z").tzinfo); day = datetime.date.fromisoformat
    if there.date() < day(s["valid_from"]): raise OutOfScope("authorisation not started")
    if there.date() > day(s["valid_until"]): raise OutOfScope("authorisation expired")
    start, end = s["hours"]; clock = there.strftime("%H:%M")
    if not (HOUR.fullmatch(start) and HOUR.fullmatch(end)): raise OutOfScope("unclear test hours")
    if not (start <= clock < end if start <= end else clock >= start or clock < end): raise OutOfScope(f"{clock} is outside the test hours")
class Scope:
    def __init__(self, path=pathlib.Path(__file__).parent / "scope.json"):
        self.s = json.loads(pathlib.Path(path).read_text()); self.used = 0; self.stopped = False; self.recent = []
    def check(self, method, url, approved=False, now=None, when=None):
        """Raise OutOfScope unless this exact request is allowed. Deny by default."""
        s = self.s; u = urlsplit(url)
        if self.stopped: raise OutOfScope("kill switch is on")
        check_time(s, when or datetime.datetime.now(datetime.timezone.utc))
        if u.scheme not in s["allowed_schemes"] or u.username or u.password: raise OutOfScope("scheme or credentials in URL")
        if u.hostname not in s["allowed_hosts"]: raise OutOfScope(f"host {u.hostname}")
        port = u.port if u.port is not None else 443 if u.scheme == "https" else 80
        if port not in s["allowed_ports"]: raise OutOfScope(f"port {port}")
        path = plain(u.path)
        if not set(path) <= PLAIN: raise OutOfScope(f"unclear path {path!r}")
        if any(path == p or path.startswith(p.rstrip("/") + "/") for p in map(plain, s["forbidden_paths"])): raise OutOfScope(f"path {path}")
        if ".." in unquote(unquote(u.path)).split("/"): raise OutOfScope("path with '..'")
        if method in s["needs_approval"]:
            if approved is not True: raise OutOfScope(f"{method} needs human approval")
        elif method not in s["allowed_methods"]: raise OutOfScope(f"method {method}")
        if self.used >= s["max_requests"]: raise OutOfScope("request budget spent")
        if s.get("per_second") is not None:
            now = time.monotonic() if now is None else now; self.recent = [t for t in self.recent if now - t < 1]
            if len(self.recent) >= s["per_second"]: raise OutOfScope("too many requests in one second")
            self.recent.append(now)
        self.used += 1
