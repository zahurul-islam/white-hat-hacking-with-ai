"""The same small shop after the repair. Try your own repair first.

Compare it with yard/shop_app.py. Each change carries the number of the
rule in the workshop that it keeps.
"""
import hashlib
import hmac
import html
import http.server
import json
import os
import secrets
import sqlite3
import sys
import time
import urllib.parse

SESSIONS = {}                               # token -> name
WRONG = {}                                  # name -> times of wrong tries
MOST_WRONG, WINDOW = 5, 300                 # tries, seconds
LONGEST = 10_000                            # bytes in one request


def hashed(password, salt):         # rule 7: slow, with a salt
    return hashlib.scrypt(password.encode(), salt=salt,
                          n=2**14, r=8, p=5)


def add_user(db, name, password, role):
    salt = secrets.token_bytes(16)
    db.execute("insert into users values (?, ?, ?, ?)",
               (name, salt, hashed(password, salt), role))
    db.commit()


def connect(path):
    db = sqlite3.connect(path, check_same_thread=False)
    db.executescript("""
        create table if not exists users
            (name text primary key, salt blob, password blob, role text);
        create table if not exists orders
            (id integer primary key, owner text, item text, note text);
    """)
    if not db.execute("select 1 from users").fetchone():
        add_user(db, "eva", os.environ["STAFF_PASSWORD"], "staff")
    return db


class Refused(Exception):
    """The status and the sentence that the visitor gets."""


class Shop(http.server.BaseHTTPRequestHandler):
    db = None

    def log_message(self, *args):
        pass

    def send(self, status, body, kind="application/json"):
        data = (body if kind == "text/html" else json.dumps(body)).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'")
        self.end_headers()
        self.wfile.write(data)

    def texts(self, *names):
        """Only the fields we ask for, and only text (rule 4)."""
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 <= size <= LONGEST:
            raise Refused(413, "too long")
        try:
            data = json.loads(self.rfile.read(size))
            values = [data[n] for n in names]
        except (ValueError, KeyError, TypeError):
            raise Refused(400, "fields are missing") from None
        if not all(isinstance(v, str) for v in values):
            raise Refused(400, "text expected")
        return values

    def user(self):
        """The name and role behind the token, or a refusal."""
        word = self.headers.get("Authorization", "")
        name = SESSIONS.get(word.removeprefix("Bearer "))
        row = self.db.execute("select name, role from users where name = ?",
                              (name,)).fetchone()
        if not row:
            raise Refused(401, "sign in")
        return row

    def order(self, number):
        """One order of this customer. Rules 1 and 2 live in the query."""
        row = self.db.execute(
            "select id, item, note from orders where id = ? and owner = ?",
            (number, self.user()[0])).fetchone()
        if not row:                 # not there or not yours: same answer
            raise Refused(404, "no such order")
        return row

    def answer(self, work):
        try:
            work()
        except Refused as why:
            self.send(why.args[0], {"error": why.args[1]})
        except Exception as error:          # details stay on our side
            print(repr(error), file=sys.stderr)
            self.send(500, {"error": "something went wrong"})

    def do_POST(self):
        self.answer(self.post)

    def do_GET(self):
        self.answer(self.get)

    def do_DELETE(self):
        self.answer(self.delete)

    def login(self):
        name, password = self.texts("name", "password")
        now = time.monotonic()              # rule 8: count wrong tries
        recent = [t for t in WRONG.get(name, []) if now - t < WINDOW]
        if len(recent) >= MOST_WRONG:
            raise Refused(429, "too many tries, wait five minutes")
        row = self.db.execute("select salt, password from users "
                              "where name = ?", (name,)).fetchone()
        salt, right = row or (b"no such user....", b"")
        if not hmac.compare_digest(hashed(password, salt), right):
            WRONG[name] = recent + [now]
            raise Refused(401, "wrong name or password")
        WRONG.pop(name, None)
        token = secrets.token_urlsafe(32)
        SESSIONS[token] = name
        self.send(200, {"token": token})

    def post(self):
        if self.path == "/signup":
            name, password = self.texts("name", "password")
            if not name or len(password) < 8:
                raise Refused(400, "a name, and 8 characters or more")
            try:                            # rule 4: the server sets the role
                add_user(self.db, name, password, "customer")
            except sqlite3.IntegrityError:
                raise Refused(409, "this name is taken") from None
            return self.send(201, {"name": name})
        if self.path == "/login":
            return self.login()
        if self.path == "/orders":
            owner, _ = self.user()
            item, note = self.texts("item", "note")
            new = self.db.execute(
                "insert into orders (owner, item, note) values (?, ?, ?)",
                (owner, item, note))
            self.db.commit()
            return self.send(201, {"id": new.lastrowid})
        raise Refused(404, "not found")

    def get(self):
        url = urllib.parse.urlsplit(self.path)
        parts = url.path.strip("/").split("/")
        name, role = self.user()
        if parts == ["orders"]:             # rule 5: values stay values
            word = dict(urllib.parse.parse_qsl(url.query)).get("q", "")
            rows = self.db.execute(
                "select id, item, note from orders where owner = ? "
                "and instr(lower(item), lower(?)) > 0", (name, word))
            return self.send(200, [dict(zip(("id", "item", "note"), r))
                                   for r in rows])
        if parts == ["staff", "orders"]:
            if role != "staff":             # rule 3: ask for the role
                raise Refused(403, "for staff only")
            rows = self.db.execute("select id, owner, item, note from orders")
            return self.send(200, [dict(zip(("id", "owner", "item", "note"),
                                            r)) for r in rows])
        if parts[0] == "orders" and len(parts) == 2:
            return self.send(200, dict(zip(("id", "item", "note"),
                                           self.order(parts[1]))))
        if parts[0] == "orders" and parts[2:] == ["page"]:
            number, item, note = self.order(parts[1])   # rule 6: escape
            return self.send(200, f"<h1>Order {number}</h1><p>"
                                  f"{html.escape(item)}</p><p>"
                                  f"{html.escape(note)}</p>", "text/html")
        raise Refused(404, "not found")

    def delete(self):
        parts = self.path.strip("/").split("/")
        if parts[0] != "orders" or len(parts) != 2:
            raise Refused(404, "not found")
        number = self.order(parts[1])[0]
        self.db.execute("delete from orders where id = ? and owner = ?",
                        (number, self.user()[0]))
        self.db.commit()
        self.send(200, {"deleted": number})


if __name__ == "__main__":
    port, path = int(sys.argv[1]), sys.argv[2]
    Shop.db = connect(path)
    http.server.HTTPServer(("127.0.0.1", port), Shop).serve_forever()
