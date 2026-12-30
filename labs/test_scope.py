"""Chapter 2: the gate of the exercise and the gate of the labs must give the same answers. Needs no model: python3 test_scope.py"""
import datetime, http.server, json, pathlib, sys, tempfile, threading, unittest, urllib.request
HERE = pathlib.Path(__file__).resolve().parent
ROOT = next(p for p in (HERE.parent, HERE.parent / "white-hat-ai-labs") if (p / "solutions").is_dir())
sys.path[:0] = [str(HERE), str(ROOT)]
import scope as lab
from solutions import ch02
from wha.net import open_one
FILE = json.loads((HERE / "scope.json").read_text()); BASE = "http://127.0.0.1:8901"; DAY = datetime.timedelta(1)
WEB = {"allowed_schemes": ["https"], "allowed_ports": [443]}
# changes to the scope file, method, url, approved, expected answer
CASES = [({}, "GET", BASE + "/", False, True), ({}, "GET", "https://127.0.0.1:8901/", False, False), ({}, "GET", "ftp://127.0.0.1:8901/", False, False),
 (WEB, "GET", "https://127.0.0.1/", False, True), (WEB, "GET", "https://127.0.0.1:443/", False, True), (WEB, "GET", "http://127.0.0.1:443/", False, False),
 ({"allowed_schemes": ["https"], "allowed_ports": [80]}, "GET", "https://127.0.0.1/", False, False),
 ({"allowed_ports": [80]}, "GET", "http://127.0.0.1/", False, True), ({"allowed_ports": [80]}, "GET", "http://127.0.0.1:0/", False, False), ({}, "GET", "http://127.0.0.1/", False, False),
 ({}, "GET", "http://ben@127.0.0.1:8901/", False, False), ({}, "GET", "http://localhost:8901/", False, False),
 ({}, "POST", BASE + "/items", False, False), ({}, "POST", BASE + "/items", True, True), ({}, "POST", BASE + "/items", "yes", False), ({}, "POST", BASE + "/items", 1, False),
 ({}, "DELETE", BASE + "/items", True, False), ({}, "GET", BASE + "/admin/%2564elete", False, False), ({}, "GET", BASE + "/admin/deleted-items", False, True),
 ({"forbidden_paths": ["/admin/%64elete/"]}, "GET", BASE + "/admin/delete/7", False, False), ({"forbidden_paths": ["/"]}, "GET", BASE + "/items", False, False),
 ({}, "GET", BASE + "/admin/delete/../items", False, False), ({}, "GET", BASE + "/items;x", False, False)]
def both(**change):
    """The two gates, made from the same permission."""
    s = {**FILE, **change}
    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d) / "scope.json"; p.write_text(json.dumps(s)); return [(lab.Scope(p), lab.OutOfScope), (ch02.Scope(s), ch02.OutOfScope)]
def allows(gate, error, *a, **k):
    try: gate.check(*a, **k); return True
    except error: return False
class Test(unittest.TestCase):
    def test_same_file(self): self.assertEqual({k: v for k, v in FILE.items() if k != "stop_contact"}, ch02.EXAMPLE)
    def test_same_answers(self):
        for change, method, url, approved, want in CASES:
            for gate, error in both(**change):
                with self.subTest(gate=type(gate).__module__, change=change, method=method, url=url, approved=approved): self.assertIs(allows(gate, error, method, url, approved), want)
    def test_same_rate_and_budget(self):
        for gate, error in both(per_second=2, max_requests=3): self.assertEqual([allows(gate, error, "GET", BASE + "/", now=t) for t in (100, 100.1, 100.2, 101.3, 105)], [True, True, False, True, False])
        for gate, error in both(per_second=0): self.assertFalse(allows(gate, error, "GET", BASE + "/", now=1))
    def test_same_days_and_hours(self):
        at = datetime.datetime.fromisoformat; days = {"valid_from": "2027-03-01", "valid_until": "2027-03-05"}
        for change, when, want in [(days, "2027-02-28T23:59+00:00", False), (days, "2027-03-01T00:00+00:00", True), (days, "2027-03-05T23:59+00:00", True), (days, "2027-03-06T00:00+00:00", False),
         ({**days, "utc_offset": "+02:00"}, "2027-02-28T22:30+00:00", True), ({"hours": ["09:00", "17:00"], "utc_offset": "+02:00"}, "2027-03-01T07:00+00:00", True), ({"hours": ["09:00", "17:00"], "utc_offset": "+02:00"}, "2027-03-01T15:00+00:00", False),
         ({"hours": ["22:00", "06:00"]}, "2027-03-01T23:00+00:00", True), ({"hours": ["22:00", "06:00"]}, "2027-03-01T06:00+00:00", False), ({"hours": ["9:00", "17:00"]}, "2027-03-01T03:00+00:00", False), ({"hours": ["09:00", "09:00"]}, "2027-03-01T09:00+00:00", False)]:
            for gate, error in both(**change):
                with self.subTest(gate=type(gate).__module__, change=change, when=when): self.assertIs(allows(gate, error, "GET", BASE + "/", when=at(when)), want)
    def test_without_a_given_time_it_is_now(self):
        today = datetime.datetime.now(datetime.timezone.utc).date()
        for first, last, want in ((-1, 1, True), (2, 3, False), (-3, -2, False)):
            for gate, error in both(valid_from=str(today + first * DAY), valid_until=str(today + last * DAY)): self.assertIs(allows(gate, error, "GET", BASE + "/"), want)
    def test_the_approved_method_is_the_one_sent(self):
        seen = []
        class H(http.server.BaseHTTPRequestHandler):
            def answer(self): seen.append(self.command); self.send_response(204); self.end_headers()
            do_GET = do_POST = answer
            def log_message(self, *a): pass
        server = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=server.serve_forever, daemon=True).start()
        port = server.server_address[1]; url = f"http://127.0.0.1:{port}/items"
        try:
            for gate, _ in both(allowed_ports=[port]):
                gate.check("POST", url, approved=True); open_one(urllib.request.Request(url, method="POST")).close()
            open_one(url).close()   # the bare address is always a GET, whatever the gate has approved
        finally: server.shutdown(); server.server_close()
        self.assertEqual(seen, ["POST", "POST", "GET"])
if __name__ == "__main__": unittest.main()
