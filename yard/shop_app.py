"""A small shop, as an assistant might write it. VULNERABLE ON PURPOSE.

It works, it is tidy, and it has eight holes. Make a copy and repair it:

    mkdir -p work && cp yard/shop_app.py work/shop_app.py
    python3 -m yard.shop_check work/shop_app.py

It listens on 127.0.0.1 only. Do not put it on a server.
"""
import http.server
import json
import os
import secrets
import sqlite3
import sys
import urllib.parse

SESSIONS = {}                               # token -> name


def connect(path):
    db = sqlite3.connect(path, check_same_thread=False)
    db.executescript("""
        create table if not exists users
            (name text primary key, password text, role text);
        create table if not exists orders
            (id integer primary key, owner text, item text, note text);
    """)
    if not db.execute("select 1 from users").fetchone():
        db.execute("insert into users values ('eva', ?, 'staff')",
                   (os.environ["STAFF_PASSWORD"],))
        db.commit()
    return db


class Shop(http.server.BaseHTTPRequestHandler):
    db = None

    def log_message(self, *args):
        pass

    def send(self, status, body, kind="application/json"):
        data = (body if kind == "text/html" else json.dumps(body)).encode()
        self.send_response(status)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def body(self):
        size = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(size) or b"{}")

    def user(self):
        word = self.headers.get("Authorization", "")
        return SESSIONS.get(word.removeprefix("Bearer "))

    def order(self, number):
        return self.db.execute("select id, item, note from orders "
                               "where id = ?", (number,)).fetchone()

    def do_POST(self):
        data = self.body()
        if self.path == "/signup":
            user = {"role": "customer", **data}
            self.db.execute("insert into users values (?, ?, ?)", (
                user["name"], user["password"], user["role"]))
            self.db.commit()
            return self.send(201, {"name": user["name"]})
        if self.path == "/login":
            row = self.db.execute(
                "select name from users where name = ? and password = ?",
                (data["name"], data["password"])).fetchone()
            if not row:
                return self.send(401, {"error": "wrong name or password"})
            token = secrets.token_urlsafe(32)
            SESSIONS[token] = row[0]
            return self.send(200, {"token": token})
        if self.path == "/orders":
            if not self.user():
                return self.send(401, {"error": "sign in"})
            new = self.db.execute(
                "insert into orders (owner, item, note) values (?, ?, ?)",
                (self.user(), data["item"], data["note"]))
            self.db.commit()
            return self.send(201, {"id": new.lastrowid})
        self.send(404, {"error": "not found"})

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        parts = url.path.strip("/").split("/")
        if not self.user():
            return self.send(401, {"error": "sign in"})
        if parts == ["orders"]:
            word = dict(urllib.parse.parse_qsl(url.query)).get("q", "")
            rows = self.db.execute(
                f"select id, item, note from orders where owner = "
                f"'{self.user()}' and item like '%{word}%'").fetchall()
            return self.send(200, [dict(zip(("id", "item", "note"), r))
                                   for r in rows])
        if parts == ["staff", "orders"]:
            rows = self.db.execute("select * from orders").fetchall()
            return self.send(200, [dict(zip(("id", "owner", "item", "note"),
                                            r)) for r in rows])
        if parts[0] == "orders" and len(parts) in (2, 3):
            row = self.order(parts[1])
            if not row:
                return self.send(404, {"error": "no such order"})
            if len(parts) == 3:
                return self.send(200, f"<h1>Order {row[0]}</h1><p>{row[1]}"
                                      f"</p><p>{row[2]}</p>", "text/html")
            return self.send(200, dict(zip(("id", "item", "note"), row)))
        self.send(404, {"error": "not found"})

    def do_DELETE(self):
        parts = self.path.strip("/").split("/")
        if not self.user():
            return self.send(401, {"error": "sign in"})
        self.db.execute("delete from orders where id = ?", (parts[-1],))
        self.db.commit()
        self.send(200, {"deleted": parts[-1]})


if __name__ == "__main__":
    port, path = int(sys.argv[1]), sys.argv[2]
    Shop.db = connect(path)
    http.server.HTTPServer(("127.0.0.1", port), Shop).serve_forever()
