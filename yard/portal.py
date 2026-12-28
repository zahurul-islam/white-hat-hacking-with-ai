"""The staff portal of Larkspur Mugs. VULNERABLE ON PURPOSE.

It listens on 127.0.0.1 only. Start it with: python3 -m yard.portal
Users: mara / tulip-41, nils / anchor-77. Nothing in it is real.
"""
import html
import http.cookies
import http.server
import json
import secrets
import sqlite3
import threading
import urllib.parse
import urllib.request

PORT, INNER = 8088, 8089


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None                         # stay inside the lab


OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                     NoRedirect)
ORDERS = {1001: ("mara", "Blue mug", "Harbour Street 4"),
          1002: ("nils", "Tea pot", "Mill Lane 9"),
          1003: ("mara", "Two bowls", "Harbour Street 4")}
SETTINGS = ("# copy of the settings, made before the move\n"
            "DB_USER=portal\nDB_PASSWORD=not-a-real-password-5519\n")


def database():
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.execute("create table users (name text, password text)")
    db.executemany("insert into users values (?, ?)",
                   [("mara", "tulip-41"), ("nils", "anchor-77")])
    return db


class Portal(http.server.BaseHTTPRequestHandler):
    lab_ports = {PORT, INNER}
    server_version, sys_version = "LarkspurPortal/1.4", ""
    protocol_version = "HTTP/1.1"
    db, lock, sessions = database(), threading.Lock(), {}

    def log_message(self, *args):
        pass

    def send(self, body, status=200, kind="text/html; charset=utf-8",
             **headers):
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        for name, value in headers.items():
            self.send_header(name.replace("_", "-"), value)
        self.end_headers()
        self.wfile.write(data)

    def page(self, title, body, status=200, **headers):
        self.send(f"<!doctype html><html lang='en'><title>{title}</title>"
                  f"<h1>{title}</h1>{body}<p><a href='/'>Home</a> "
                  "<a href='/login'>Sign in</a> <a href='/search?q=mug'>"
                  "Search</a> <a href='/orders'>Orders</a></p></html>",
                  status, **headers)

    def user(self):
        jar = http.cookies.SimpleCookie(self.headers.get("Cookie", ""))
        return self.sessions.get(jar["sid"].value) if "sid" in jar else None

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        query = dict(urllib.parse.parse_qsl(url.query))
        path = url.path
        if path == "/":
            self.page("Larkspur staff portal", "<p>For staff only.</p>")
        elif path == "/robots.txt":
            self.send("User-agent: *\nDisallow: /old/\n", kind="text/plain")
        elif path == "/login":
            self.page("Sign in", "<form method='post' action='/login'>"
                      "<input name='name'><input name='password' "
                      "type='password'><button>Sign in</button></form>")
        elif path == "/search":                 # flaw: no escaping
            self.page("Search", f"<p>Results for {query.get('q', '')}</p>")
        elif path == "/help":                   # the same, but repaired
            self.page("Help", "<p>No help for "
                      + html.escape(query.get("q", "")) + "</p>")
        elif path == "/old/settings.bak":       # flaw: forgotten copy
            self.send(SETTINGS, kind="text/plain")
        elif path == "/orders":
            user = self.user()
            mine = [n for n, o in ORDERS.items() if o[0] == user]
            self.page("Orders", "".join(
                f"<p><a href='/api/orders/{n}'>Order {n}</a></p>"
                for n in mine) or "<p>Please sign in.</p>",
                200 if user else 401)
        elif path.startswith("/api/orders/"):
            self.order(path.rsplit("/", 1)[1])
        elif path == "/api/preview":
            self.preview(query.get("url", ""))
        else:
            self.page("Not found", "", 404)

    def order(self, number):
        if not self.user():
            return self.send('{"error": "sign in"}', 401,
                             "application/json")
        order = ORDERS.get(int(number) if number.isdigit() else 0)
        if not order:
            return self.send('{"error": "no order"}', 404,
                             "application/json")
        # flaw: any user who is signed in sees every order
        self.send(json.dumps(dict(zip(("customer", "item", "address"),
                                      order))), kind="application/json")

    def preview(self, address):                 # flaw: fetches what you say
        if not self.user():
            return self.send('{"error": "sign in"}', 401,
                             "application/json")
        try:
            parts = urllib.parse.urlsplit(address)
            lab = (parts.scheme == "http" and parts.hostname == "127.0.0.1"
                   and parts.port in self.lab_ports)
        except ValueError:
            lab = False
        if not lab:
            # The flaw reaches the two services of this lab, and none of
            # the other programs on your computer.
            return self.send('{"error": "practice: lab ports only"}', 400,
                             "application/json")
        try:
            with OPENER.open(address, timeout=3) as answer:
                text = answer.read(2000).decode(errors="replace")
        except (OSError, ValueError):
            text = "no answer"
        self.send(json.dumps({"preview": text}), kind="application/json")

    def do_POST(self):
        size = min(int(self.headers.get("Content-Length") or 0), 10000)
        form = dict(urllib.parse.parse_qsl(self.rfile.read(size).decode(
            errors="replace")))
        if urllib.parse.urlsplit(self.path).path != "/login":
            return self.page("Not found", "", 404)
        query = ("select name from users where name='"      # flaw: glued
                 + form.get("name", "") + "' and password='"
                 + form.get("password", "") + "'")
        try:
            with self.lock:
                row = self.db.execute(query).fetchone()
        except sqlite3.Error as error:
            return self.page("Error", f"<p>sqlite3: {error}</p>", 500)
        if not row:
            return self.page("Sign in", "<p>Wrong name or password.</p>",
                             403)
        sid = secrets.token_hex(16)
        self.sessions[sid] = row[0]
        self.page("Welcome", f"<p>Signed in as {row[0]}.</p>",
                  Set_Cookie=f"sid={sid}; Path=/")     # flaw: no HttpOnly


class Inner(http.server.BaseHTTPRequestHandler):
    """A service that only the portal should be able to reach."""
    server_version, sys_version = "LarkspurInner/0.9", ""

    def log_message(self, *args):
        pass

    def do_GET(self):
        body = b"inner service: payment key is practice-key-0042\n"
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class Quiet(http.server.ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        pass                    # scanners hang up early, and that is fine


def start(port=PORT, inner=INNER):
    """Start both services in the background and return them."""
    Portal.lab_ports = {port, inner}
    servers = [Quiet(("127.0.0.1", p), h)
               for p, h in ((port, Portal), (inner, Inner))]
    for server in servers:
        threading.Thread(target=server.serve_forever, daemon=True).start()
    return servers


if __name__ == "__main__":
    start()
    print(f"portal on http://127.0.0.1:{PORT}  inner service on {INNER}")
    print("Vulnerable on purpose. Stop it with Ctrl+C.")
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
