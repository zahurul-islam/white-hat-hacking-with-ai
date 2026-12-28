"""Fennmoor Hire: the booking site of an invented firm. A practice target.

    python3 -m range.app

STOP HERE if you have not finished round one. Read range/README.md first.
In round one you test the running site from outside. In round two you may
read this file.

Vulnerable on purpose. It listens on 127.0.0.1 only. Do not run it on a
server. All people, firms, keys and papers are invented. The papers live
in memory, and the site opens no file and no address outside this lab.
"""
import base64
import contextlib
import hashlib
import hmac
import html
import http.client
import http.cookies
import http.server
import json
import posixpath
import re
import secrets
import sqlite3
import sys
import threading
import time
import urllib.parse

PORT, INNER = 8097, 8098
PICTURE_HOST = "pictures.fennmoor.example"
PICTURES = {"/oak.svg": "<svg><!-- an oak tree --></svg>",
            "/mask.svg": "<svg><!-- a theatre mask --></svg>"}
MAX_BODY = 20_000
MAX_DAYS = 30
TOP_LIMIT = 5000                # euros, for every firm

ACCOUNTS = {"ada": "kite-310", "ben": "moss-482", "cleo": "reed-157",
            "dov": "fern-926"}
PARTNERS = {"swiftlane": "van-key-6120", "norhaul": None}

PAPERS = {
    "/papers/shared/terms.txt":
        "Terms of hire. Pay before you collect. Bring it back clean.\n",
    "/papers/shared/safety.txt":
        "Safety. Two people carry the long ladder. Keep lamps dry.\n",
    "/papers/shared/how-we-file.txt":
        "How we file. Papers for customers are in /papers/shared.\n"
        "Our own papers are in /papers/office, for example rates.txt.\n"
        "The contract of each firm is in /papers/firms, for example\n"
        "oakfold.txt. Customers do not get the last two folders.\n",
    "/papers/office/rates.txt":
        "Office only. We buy the big tent at 310 and hire it at 90 a day.\n",
    "/papers/firms/oakfold.txt":
        "Contract of Oakfold Events. Discount agreed: 4 percent.\n",
    "/papers/firms/brindle.txt":
        "Contract of Brindle Theatre. Discount agreed: 11 percent.\n",
}

RULES = [
    "A visitor may see the catalogue, the shared papers and these rules.",
    "The directory of our customers is public: the name and the town of a "
    "firm, and nothing else.",
    "The key in our script file opens the public street map and nothing "
    "else. Everybody may have it.",
    "Colleagues in one firm share their bookings and invoices. No firm "
    "sees or changes anything of another firm.",
    "Each firm has a limit for one booking. Only the lead of the firm "
    "changes the limit.",
    "A person changes only the own phone number and the own few words "
    "about themselves. Roles are given by our administrator.",
    "A booking is for 1 to 30 days. The price is the day price, times the "
    "number of pieces, times the days. Only a voucher makes it cheaper.",
    "A voucher belongs to one firm and works once.",
    "Pay first, then collect. The site gives the collection code after "
    "payment. Whoever shows the code gets the equipment.",
    "Our staff see and correct all bookings and invoices. They do not see "
    "the page of the administrator.",
    "A session belongs to one person, from sign-in to sign-out. After "
    "sign-out it is worth nothing.",
    "Only the owner of an account can set a new password, with the code "
    "from the own mail.",
    "What people write is shown as text, never as a part of our pages.",
    "Pictures come from http://pictures.fennmoor.example/ only. The stock "
    "service behind the site is for the site alone.",
    "Purchase prices, suppliers, office papers, contracts and settings "
    "stay inside the house.",
    "A courier signs in with a key, gets a token for one hour, and sees "
    "only the own deliveries.",
]

SCRIPT = """// Fennmoor Hire. Forms with data-api send JSON.
const mapKey = "pk-public-fennmoor-2291";
document.addEventListener("submit", async (event) => {
  const form = event.target;
  if (!form.dataset.api) return;
  event.preventDefault();
  const [method, path] = form.dataset.api.split(" ");
  const data = {};
  for (const box of form.elements) {
    if (!box.name) continue;
    data[box.name] = box.type === "number" ? Number(box.value) : box.value;
  }
  if (form.dataset.lines) {
    data.lines = [{item: Number(data.item), qty: data.qty}];
    delete data.item; delete data.qty;
  }
  const answer = await fetch(path, {method,
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(data)});
  const place = document.getElementById("answer");
  place.textContent = answer.status + " " + await answer.text();
});
"""

STYLE = """body{font:16px/1.5 sans-serif;max-width:52rem;margin:2rem auto;
padding:0 1rem;color:#1d2b2a}nav a{margin-right:1rem}table{border-collapse:
collapse}td,th{border:1px solid #9ab;padding:.3rem .6rem;text-align:left}
#answer{background:#eef3f2;padding:.6rem;min-height:1.5rem}"""


def scramble(password, salt):
    """Few rounds, so that the practice site starts quickly."""
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 1000)


def b64(data):
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def esc(value):
    return html.escape(str(value))


def catalogue():
    """The catalogue, in a database in memory that can only be read."""
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.executescript("""
        create table items (id integer, name text, kind text, price integer,
                            stock integer, shown integer);
        create table suppliers (item integer, supplier text, cost integer);
        insert into items values
            (1, 'Big tent', 'tents', 90, 4, 1),
            (2, 'Small tent', 'tents', 40, 9, 1),
            (3, 'Stage lamp', 'lights', 15, 40, 1),
            (4, 'Lamp stand', 'lights', 6, 40, 1),
            (5, 'Long ladder', 'ladders', 22, 6, 1),
            (6, 'Glass dance floor', 'floors', 400, 1, 0);
        insert into suppliers values (1, 'Canvas Row', 310),
            (3, 'Lumen Yard', 48), (5, 'Rungsmith', 65);""")

    def allow(action, name, function, *rest):
        heavy = {"load_extension", "zeroblob", "randomblob", "printf",
                 "format", "replace", "hex", "quote"}
        if action == 31:                                # a function
            return 1 if function in heavy else 0
        return 0 if action in (20, 21) else 1           # read, select

    db.set_authorizer(allow)
    db.set_progress_handler(lambda: 1, 500_000)         # no endless query
    if hasattr(db, "setlimit"):                         # Python 3.11
        db.setlimit(0, 100_000)                         # no huge text
    return db


SORTS = {"name": "name", "price": "price", "stock": "stock desc"}


class World:
    """Everything the firm knows. A new World is a full reset."""

    def __init__(self, admin=None):
        self.lock = threading.Lock()
        self.db = catalogue()
        self.papers = dict(PAPERS)
        self.sessions, self.codes, self.invoices = {}, {}, {}
        self.next_code = 0x200000 + secrets.randbelow(0x600000)
        self.settings = {"till_password": secrets.token_hex(6),
                         "mail_password": secrets.token_hex(6),
                         "mail_host": "mail.fennmoor.example"}
        self.token_key = secrets.token_bytes(32)
        self.inner_note = "margin on tents " + secrets.token_hex(4)
        self.firms = {
            1: {"name": "Oakfold Events", "town": "Oakfold", "limit": 600,
                "picture": ""},
            2: {"name": "Brindle Theatre", "town": "Brindle", "limit": 900,
                "picture": ""}}
        self.people = {}
        for name, role, firm, phone in (
                ("ada", "member", 1, "555 0101"),
                ("ben", "lead", 1, "555 0102"),
                ("cleo", "lead", 2, "555 0201"),
                ("dov", "staff", None, "555 0001"),
                ("eva", "admin", None, "555 0002")):
            self.people[name] = {"name": name, "role": role, "firm": firm,
                                 "phone": phone, "about": ""}
        self.passwords = {}
        for name, word in {**ACCOUNTS,
                           "eva": admin or secrets.token_hex(12)}.items():
            self.set_password(name, word)
        self.mail = {name: [] for name in self.people}
        self.vouchers = {
            "OAK-" + secrets.token_hex(3): {"firm": 1, "worth": 50,
                                            "used": False},
            "BRI-" + secrets.token_hex(3): {"firm": 2, "worth": 50,
                                            "used": False}}
        for code, voucher in self.vouchers.items():
            for name, person in self.people.items():
                if person["firm"] == voucher["firm"]:
                    self.mail[name].append(
                        f"Thank you for your visit. Voucher {code} is worth "
                        f"{voucher['worth']} euros. It works once.")
        self.bookings, self.last_booking = {}, 4100
        self.last_invoice = 7000
        for firm, by, item, qty, days, status, note, way in (
                (1, "ada", 1, 2, 3, "paid", "Summer fair",
                 "Mill Field, gate 2"),
                (2, "cleo", 3, 12, 4, "paid", "Winter play",
                 "Stage door, Lock Street 8"),
                (1, "ada", 2, 1, 2, "draft", "Staff party",
                 "Barn behind the office"),
                (2, "cleo", 5, 1, 1, "draft", "Paint the hall",
                 "Side entrance, ring twice")):
            price = {1: 90, 2: 40, 3: 15, 5: 22}[item]
            booking = self.add_booking(firm, by, [{"item": item, "qty": qty}],
                                       days, price * qty * days, note, way)
            if status == "paid":
                self.pay(booking)

    def set_password(self, name, word):
        salt = secrets.token_bytes(8)
        self.passwords[name] = (salt, scramble(word, salt))

    def right_password(self, name, word):
        salt, stored = self.passwords.get(name, (b"none", b""))
        return hmac.compare_digest(scramble(word, salt), stored)

    def add_booking(self, firm, by, lines, days, total, note, way):
        self.last_booking += 1
        booking = {"id": self.last_booking, "firm": firm, "by": by,
                   "lines": lines, "days": days, "price": total,
                   "discount": 0, "status": "draft", "note": note,
                   "directions": way, "collection_code": None,
                   "courier": "swiftlane" if firm == 1 else "norhaul"}
        self.bookings[booking["id"]] = booking
        return booking

    def pay(self, booking):
        booking["status"] = "paid"
        self.last_invoice += 1
        self.invoices[self.last_invoice] = {
            "number": self.last_invoice, "firm": booking["firm"],
            "booking": booking["id"], "for": booking["note"],
            "deliver_to": booking["directions"],
            "euros": max(0, booking["price"] - booking["discount"])}
        return self.last_invoice

    def items(self, words="", kind="", sort="name"):
        query = ("select id, name, kind, price, stock from items "
                 "where shown = 1 and name like ?")
        values = ["%" + words + "%"]
        if kind:
            query += f" and kind = '{kind}'"
        query += " order by " + SORTS.get(sort, "name")
        rows = self.db.execute(query, values).fetchall()
        return [dict(zip(("id", "name", "kind", "price", "stock"), row))
                for row in rows]


class Refused(Exception):
    """A polite no, with a status and a sentence."""

    def __init__(self, status, words):
        super().__init__(words)
        self.status, self.words = status, words


class Site(http.server.BaseHTTPRequestHandler):
    server_version, sys_version = "Fennmoor/3.2", ""
    timeout = 10

    def log_message(self, *args):
        pass

    # ---- answers
    def send(self, body, status=200, kind="text/html; charset=utf-8",
             **headers):
        data = body.encode("utf-8", "replace")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        for value in self.new_cookies:
            self.send_header("Set-Cookie", value)
        for name, value in headers.items():
            self.send_header(name.replace("_", "-"), value)
        self.end_headers()
        self.wfile.write(data)

    def give(self, data, status=200):
        self.send(json.dumps(data), status, "application/json")

    def page(self, title, body, status=200):
        person = self.person()
        links = [("/", "Start"), ("/catalogue", "Catalogue"),
                 ("/papers", "Papers"), ("/rules", "Rules")]
        if person:
            links += [("/me", "My account"), ("/mail", "Mail")]
            if person["firm"]:
                links += [("/bookings", "Bookings"), ("/invoices", "Invoices"),
                          ("/firm", "My firm")]
            if person["role"] in ("staff", "admin"):
                links.append(("/desk", "Desk"))
            if person["role"] == "admin":
                links.append(("/admin", "Administrator"))
        else:
            links.append(("/login", "Sign in"))
        menu = "".join(f"<a href='{a}'>{b}</a>" for a, b in links)
        self.send(
            f"<!doctype html><html lang='en'><head><meta charset='utf-8'>"
            f"<title>{esc(title)} - Fennmoor Hire</title>"
            f"<style>{STYLE}</style><script src='/static/app.js' defer>"
            f"</script></head><body><nav>{menu}</nav><h1>{esc(title)}</h1>"
            f"{body}<p id='answer'></p></body></html>", status)

    def go(self, place):
        self.send("", 303, Location=place)

    # ---- sessions
    def find_session(self):
        try:
            jar = http.cookies.SimpleCookie(self.headers.get("Cookie", ""))
        except http.cookies.CookieError:
            jar = {}
        self.sid = jar["sid"].value if "sid" in jar else ""
        self.session = self.world.sessions.get(self.sid)
        if self.session is None:
            self.open_session()

    def open_session(self):
        """Visitors have a session too. It remembers what they looked at."""
        self.sid = secrets.token_urlsafe(18)
        self.session = {"name": None, "seen": []}
        self.world.sessions[self.sid] = self.session
        self.new_cookies = [
            f"sid={self.sid}; Path=/; HttpOnly; SameSite=Lax"]

    def person(self):
        return self.world.people.get(self.session["name"])

    def signed_in(self, *roles):
        person = self.person()
        if not person:
            raise Refused(401, "please sign in")
        if roles and person["role"] not in roles:
            raise Refused(403, "this is not for your role")
        return person

    def customer(self):
        person = self.signed_in()
        if person["firm"] not in self.world.firms:
            raise Refused(403, "this is for customers")
        return person

    # ---- the way in
    def do_GET(self):
        self.answer("GET")

    def do_POST(self):
        self.answer("POST")

    def do_PATCH(self):
        self.answer("PATCH")

    def answer(self, method):
        self.world, self.new_cookies = self.server.world, []
        parts = urllib.parse.urlsplit(self.path)
        self.query = dict(urllib.parse.parse_qsl(parts.query))
        try:
            size = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            size = 0
        body = self.rfile.read(max(0, min(size, MAX_BODY)))
        with self.world.lock:
            self.find_session()
            try:
                for verb, pattern, name in ROUTES:
                    match = re.fullmatch(pattern, parts.path)
                    if match and verb == method:
                        self.read_body(method, parts.path, body)
                        return getattr(self, name)(
                            *(int(x) for x in match.groups()))
                raise Refused(404, "there is nothing here")
            except Refused as no:
                self.refuse(parts.path, no.status, no.words)
            except OSError:
                pass                                # the visitor hung up
            except Exception as error:
                self.trouble(error)

    def read_body(self, method, path, body):
        self.data = {}
        if method == "GET":
            return
        if path.startswith(("/api/", "/partner/")):
            if "application/json" not in self.headers.get("Content-Type", ""):
                raise Refused(415, "send JSON")
            try:
                self.data = json.loads(body or b"{}")
            except ValueError:
                raise Refused(400, "this is not JSON") from None
            if not isinstance(self.data, dict):
                raise Refused(400, "send a JSON object")
        else:
            self.data = dict(urllib.parse.parse_qsl(
                body.decode("utf-8", "replace")))

    def refuse(self, path, status, words):
        if path.startswith(("/api/", "/partner/")):
            self.give({"error": words}, status)
        elif status == 401:
            self.go("/login")
        else:
            self.page("Sorry", f"<p>{esc(words)}: {esc(path)}</p>", status)

    def trouble(self, error):
        self.give({"error": "something went wrong",
                   "detail": repr(error), "settings": self.world.settings},
                  500)

    def text(self, field, most=200):
        value = self.data.get(field, "")
        if not isinstance(value, str) or len(value) > most:
            raise Refused(400, f"{field}: text of at most {most} letters")
        return value

    @contextlib.contextmanager
    def others_first(self):
        """Let other visitors in while this one waits for another system."""
        self.world.lock.release()
        try:
            yield
        finally:
            self.world.lock.acquire()

    # ---- public pages
    def page_start(self):
        self.page("Equipment for your event",
                  "<p>Tents, lamps and ladders for firms. Hire by the day."
                  "</p><p>Our customers: <a href='/api/firms/1'>Oakfold "
                  "Events</a>, <a href='/api/firms/2'>Brindle Theatre</a>."
                  "</p><p>Couriers: read the <a href='/partner'>partner "
                  "page</a>.</p>")

    def page_rules(self):
        self.page("Rules of the house", "<ol>" + "".join(
            f"<li>{esc(rule)}</li>" for rule in RULES) + "</ol>")

    def page_partner(self):
        self.page("For couriers",
                  "<p>1. POST /partner/token with JSON: "
                  "<code>{\"id\": \"...\", \"key\": \"...\"}</code>. You get "
                  "a token for one hour.</p><p>2. GET /partner/deliveries "
                  "with the header <code>Authorization: Bearer TOKEN</code>. "
                  "You get your deliveries.</p><p>Our couriers are "
                  "swiftlane and norhaul.</p>")

    def robots(self):
        self.send("User-agent: *\nDisallow: /desk\nDisallow: /admin\n",
                  kind="text/plain")

    def script(self):
        self.send(SCRIPT, kind="text/javascript; charset=utf-8")

    def search(self):
        try:
            return self.world.items(self.query.get("q", ""),
                                    self.query.get("kind", ""),
                                    self.query.get("sort", "name"))
        except sqlite3.Error:
            raise Refused(400, "this search did not work") from None

    def page_catalogue(self):
        words = self.query.get("q", "")
        found = self.search()
        rows = "".join(
            f"<tr><td><a href='/items/{esc(i['id'])}'>{esc(i['name'])}</a>"
            f"</td><td>{esc(i['price'])} euros a day</td>"
            f"<td>{esc(i['stock'])}</td></tr>" for i in found)
        self.page("Catalogue",
                  f"<form><input name='q' value='{esc(words)}'>"
                  "<select name='kind'><option value=''>all</option>"
                  "<option>tents</option><option>lights</option>"
                  "<option>ladders</option></select><select name='sort'>"
                  "<option>name</option><option>price</option><option>stock"
                  "</option></select><button>Search</button></form>"
                  f"<p>{len(found)} found for '{esc(words)}'</p><table>"
                  f"<tr><th>Item</th><th>Price</th><th>Pieces</th></tr>{rows}"
                  "</table><p><a href='/api/items'>As JSON</a></p>")

    def api_items(self):
        self.give(self.search())

    def page_item(self, number):
        for item in self.world.items():
            if item["id"] == number:
                self.session["seen"] = [item["name"],
                                        *self.session["seen"]][:5]
                return self.page(item["name"], f"<p>{item['price']} euros a "
                                 f"day, {item['stock']} pieces.</p><p>You "
                                 "looked at: "
                                 + esc(", ".join(self.session["seen"]))
                                 + "</p>")
        raise Refused(404, "no such item")

    def api_firm_card(self, number):
        firm = self.world.firms.get(number)
        if not firm:
            raise Refused(404, "no such firm")
        self.give({"name": firm["name"], "town": firm["town"]})

    def page_papers(self):
        names = [n.rsplit("/", 1)[1] for n in self.world.papers
                 if n.startswith("/papers/shared/")]
        self.page("Papers", "<ul>" + "".join(
            f"<li><a href='/api/paper?name={n}'>{n}</a></li>"
            for n in names) + "</ul>")

    def api_paper(self):
        name = self.query.get("name", "").replace("../", "")
        place = posixpath.normpath("/papers/shared/" + name)
        paper = self.world.papers.get(place)
        if paper is None:
            raise Refused(404, "no such paper")
        self.give({"name": name, "text": paper})

    def leave(self):
        """Send people on to another page of this site after a notice."""
        place = self.query.get("to", "/")
        if not re.fullmatch(r"/(?![/\\])[A-Za-z0-9/?=&._-]*", place):
            place = "/"
        self.go(place)

    # ---- signing in and out
    def page_login(self):
        self.page("Sign in", "<form method='post' action='/login'>"
                  "<p>Name <input name='name'></p><p>Password <input "
                  "name='password' type='password'></p><button>Sign in"
                  "</button></form><p><a href='/forgot'>I forgot my password"
                  "</a></p>")

    def login(self):
        name = self.text("name")
        if not self.world.right_password(name, self.text("password")):
            raise Refused(403, "wrong name or password")
        self.session["name"] = name
        self.go("/me")

    def logout(self):
        self.new_cookies = ["sid=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax"]
        self.go("/")

    def page_forgot(self):
        self.page("Forgotten password", "<form method='post' action='/forgot'"
                  "><p>Name <input name='name'></p><button>Send me a code"
                  "</button></form>")

    def forgot(self):
        name = self.text("name")
        if name in self.world.people:
            self.world.next_code += 1
            code = f"{self.world.next_code:06x}"
            self.world.codes[name] = code
            self.world.mail[name].append(
                f"Your code for a new password is {code}. Open "
                f"/reset?code={code}")
        self.page("Forgotten password", "<p>If we know this name, a code is "
                  "in the mail of its owner.</p>")

    def page_reset(self):
        self.page("New password", "<form method='post' action='/reset'>"
                  "<p>Code <input name='code' value='"
                  + esc(self.query.get("code", "")) + "'></p><p>New password "
                  "<input name='password' type='password'></p><button>Save"
                  "</button></form>")

    def reset(self):
        code, word = self.text("code"), self.text("password")
        if len(word) < 8:
            raise Refused(400, "at least 8 letters, please")
        for name, right in self.world.codes.items():
            if hmac.compare_digest(right.encode(), code.encode()):
                break
        else:
            raise Refused(403, "this code is not valid")
        del self.world.codes[name]
        self.world.set_password(name, word)
        for session in self.world.sessions.values():
            if session["name"] == name:
                session["name"] = None
        self.page("New password", "<p>Saved. Please <a href='/login'>sign in"
                  "</a>.</p>")

    # ---- my account
    def page_me(self):
        me = self.signed_in()
        self.page(f"Hello {me['name']}",
                  f"<p>Your role: {esc(me['role'])}. "
                  "<a href='/api/me'>As JSON</a></p>"
                  "<form data-api='PATCH /api/me'><p>Phone <input "
                  f"name='phone' value='{esc(me['phone'])}'></p><p>About you "
                  f"<input name='about' value='{esc(me['about'])}'></p>"
                  "<button>Save</button></form><form method='post' "
                  "action='/logout'><button>Sign out</button></form>")

    def api_me(self):
        self.give(self.signed_in())

    def change_me(self):
        me = self.signed_in()
        for field, value in self.data.items():
            if field in me and field != "name":
                me[field] = value
        self.give(me)

    def page_mail(self):
        me = self.signed_in()
        self.page("Mail", "".join(f"<p>{esc(line)}</p>" for line in
                                  self.world.mail[me["name"]])
                  or "<p>No mail.</p>")

    def api_mail(self):
        self.give(self.world.mail[self.signed_in()["name"]])

    # ---- my firm
    def page_firm(self):
        me = self.customer()
        firm = self.world.firms[me["firm"]]
        if me["role"] == "lead":
            limit = ("<form data-api='POST /api/firm/limit'><input "
                     "name='limit' type='number' value='"
                     f"{esc(firm['limit'])}'><button>Change</button></form>")
        else:
            limit = "<p>Only the lead of your firm changes the limit.</p>"
        self.page(firm["name"], "<p>Limit for one booking: "
                  f"{esc(firm['limit'])} euros</p>{limit}"
                  "<h2>Picture</h2><form data-api='POST /api/firm/picture'>"
                  f"<input name='url' size='50' value='http://{PICTURE_HOST}"
                  "/oak.svg'><button>Fetch</button></form>")

    def api_firm(self):
        self.give(self.world.firms[self.customer()["firm"]])

    def change_limit(self):
        me = self.customer()
        limit = self.data.get("limit")
        if type(limit) is not int or not 0 < limit <= TOP_LIMIT:
            raise Refused(400, f"limit: a number from 1 to {TOP_LIMIT}")
        self.world.firms[me["firm"]]["limit"] = limit
        self.give({"limit": limit})

    def change_picture(self):
        me = self.customer()
        address = self.text("url")
        if not address.startswith("http://" + PICTURE_HOST):
            raise Refused(400, "pictures come from " + PICTURE_HOST)
        picture = self.fetch(address)
        self.world.firms[me["firm"]]["picture"] = picture
        self.give({"saved": len(picture), "begins_with": picture[:200]})

    def fetch(self, address):
        """Fetch a picture. Foreign hosts are invented, nothing leaves here."""
        try:
            parts = urllib.parse.urlsplit(address)
            host, port = parts.hostname, parts.port or 80
        except ValueError:
            raise Refused(400, "this is not an address") from None
        path = parts.path or "/"
        if (host, port) == (PICTURE_HOST, 80):
            if path not in PICTURES:
                raise Refused(404, "no such picture")
            return PICTURES[path]
        if (host in ("127.0.0.1", "localhost")
                and port == self.server.inner_port
                and re.fullmatch(r"[A-Za-z0-9/._-]+", path)):
            with self.others_first():
                line = http.client.HTTPConnection(
                    "127.0.0.1", self.server.inner_port, timeout=3)
                try:
                    line.request("GET", path)
                    return line.getresponse().read(2000).decode()
                except (OSError, http.client.HTTPException):
                    raise Refused(502, "no answer") from None
                finally:
                    line.close()
        if host and host.endswith(".example") and port == 80:
            return f"<svg><!-- the foreign host {host} answered --></svg>"
        raise Refused(502, "this practice lab has no such host")

    # ---- bookings
    def our_booking(self, number):
        """A booking of the own firm. Staff may open all of them."""
        me = self.signed_in()
        booking = self.world.bookings.get(number)
        if not booking or (me["role"] not in ("staff", "admin")
                           and booking["firm"] != me["firm"]):
            raise Refused(404, "no such booking")
        return booking

    def page_bookings(self):
        me = self.customer()
        rows = "".join(
            f"<tr><td><a href='/bookings/{b['id']}'>{b['id']}</a></td>"
            f"<td>{esc(b['note'])}</td><td>{b['status']}</td></tr>"
            for b in self.world.bookings.values() if b["firm"] == me["firm"])
        items = "".join(f"<option value='{i['id']}'>{esc(i['name'])}</option>"
                        for i in self.world.items())
        self.page("Bookings", f"<table>{rows}</table><h2>New booking</h2>"
                  "<form data-api='POST /api/bookings' data-lines='1'><p>"
                  f"<select name='item'>{items}</select> Pieces <input "
                  "name='qty' type='number' value='1' min='1'> Days <input "
                  "name='days' type='number' value='1' min='1'></p><p>For "
                  "<input name='note'></p><p>Directions for the van <input "
                  "name='directions'></p><button>Book</button></form>")

    def api_bookings(self):
        me = self.customer()
        self.give([b for b in self.world.bookings.values()
                   if b["firm"] == me["firm"]])

    def page_booking(self, number):
        b = self.our_booking(number)
        forms = f"<p><a href='/api/bookings/{number}'>As JSON</a></p>"
        if b["status"] == "draft":
            forms += (f"<form data-api='POST /api/bookings/{number}/voucher'>"
                      "Voucher <input name='code'><button>Use</button></form>"
                      f"<form data-api='POST /api/bookings/{number}/pay'>"
                      "<button>Pay</button></form><form data-api='POST "
                      f"/api/bookings/{number}/cancel'><button>Cancel"
                      "</button></form>")
        if b["status"] == "paid":
            forms += (f"<form data-api='POST /api/bookings/{number}/collect'>"
                      "<button>Get the collection code</button></form>")
        self.page(f"Booking {number}",
                  f"<p>{esc(b['note'])}, {b['days']} days, {b['price']} euros"
                  f", discount {b['discount']} euros. Status: {b['status']}."
                  f"</p><form data-api='PATCH /api/bookings/{number}'><p>For "
                  f"<input name='note' value='{esc(b['note'])}'></p><p>"
                  "Directions for the van <input name='directions' "
                  f"value='{esc(b['directions'])}'></p><button>Save</button>"
                  f"</form>{forms}")

    def api_booking(self, number):
        self.give(self.our_booking(number))

    def new_booking(self):
        me = self.customer()
        lines, days = self.data.get("lines"), int(self.data.get("days", 1))
        if not isinstance(lines, list) or not 0 < len(lines) < 20:
            raise Refused(400, "lines: a list of items")
        if not 1 <= days <= MAX_DAYS:
            raise Refused(400, f"days: 1 to {MAX_DAYS}")
        known = {item["id"]: item for item in self.world.items()}
        clean, total, taken = [], 0, {}
        for line in lines:
            item, qty = known.get(line["item"]), int(line["qty"])
            if not item:
                raise Refused(400, "no such item")
            taken[item["id"]] = taken.get(item["id"], 0) + qty
            if taken[item["id"]] > item["stock"]:
                raise Refused(409, f"we have only {item['stock']}")
            clean.append({"item": item["id"], "qty": qty})
            total += item["price"] * qty * days
        if total > self.world.firms[me["firm"]]["limit"]:
            raise Refused(409, "this is over the limit of your firm")
        booking = self.world.add_booking(
            me["firm"], me["name"], clean, days, total, self.text("note"),
            self.text("directions"))
        self.give(booking, 201)

    def change_booking(self, number):
        self.signed_in()
        booking = self.world.bookings.get(number)
        if not booking:
            raise Refused(404, "no such booking")
        for field in ("note", "directions"):
            if field in self.data:
                booking[field] = self.text(field)
        self.give({"saved": True})

    def draft(self, number):
        booking = self.our_booking(number)
        if booking["status"] != "draft":
            raise Refused(409, "this booking is " + booking["status"])
        return booking

    def use_voucher(self, number):
        booking, code = self.draft(number), self.text("code")
        voucher = self.world.vouchers.get(code)
        if not voucher or voucher["firm"] != booking["firm"]:
            raise Refused(404, "no such voucher")
        if voucher["used"]:
            raise Refused(409, "this voucher was used before")
        self.tell_the_till(code)
        voucher["used"] = True
        booking["discount"] += voucher["worth"]
        self.give({"discount": booking["discount"]})

    def tell_the_till(self, code):
        """The till in the shop writes the voucher down. It is slow."""
        with self.others_first():
            time.sleep(0.12)

    def pay_booking(self, number):
        booking = self.draft(number)
        self.give({"paid": True, "invoice": self.world.pay(booking)})

    def cancel_booking(self, number):
        self.draft(number)["status"] = "cancelled"
        self.give({"cancelled": True})

    def collect(self, number):
        booking = self.our_booking(number)
        if booking["status"] in ("cancelled", "collected"):
            raise Refused(409, "this booking is " + booking["status"])
        if not booking["collection_code"]:
            booking["collection_code"] = secrets.token_hex(4)
        self.give({"collection_code": booking["collection_code"]})

    # ---- invoices
    def page_invoices(self):
        me = self.customer()
        self.page("Invoices", "".join(
            f"<p><a href='/api/invoices/{n}'>Invoice {n}</a>, "
            f"{i['euros']} euros</p>" for n, i in self.world.invoices.items()
            if i["firm"] == me["firm"]))

    def api_invoice(self, number):
        self.signed_in()
        invoice = self.world.invoices.get(number)
        if not invoice:
            raise Refused(404, "no such invoice")
        self.give(invoice)

    # ---- the desk, for staff
    def page_desk(self):
        self.signed_in("staff", "admin")
        rows = "".join(
            f"<tr><td><a href='/desk/bookings/{b['id']}'>{b['id']}</a></td>"
            f"<td>{esc(self.world.firms[b['firm']]['name'])}</td>"
            f"<td>{esc(b['note'])}</td><td>{b['status']}</td></tr>"
            for b in self.world.bookings.values())
        self.page("Desk", f"<table>{rows}</table><h2>Hand over</h2><form "
                  "data-api='POST /api/desk/handover'>Collection code <input "
                  "name='code'><button>Hand over</button></form>")

    def page_desk_booking(self, number):
        self.signed_in("staff", "admin")
        b = self.our_booking(number)
        self.page(f"Van sheet {number}",
                  f"<p>For {esc(self.world.firms[b['firm']]['name'])}, booked "
                  f"by {esc(b['by'])}</p><h2>Note</h2><p>{esc(b['note'])}</p>"
                  f"<h2>Directions</h2><p>{b['directions']}</p>"
                  f"<p>Courier: {esc(b['courier'])}</p>")

    def handover(self):
        self.signed_in("staff", "admin")
        code = self.text("code")
        for booking in self.world.bookings.values():
            if (code and booking["collection_code"] == code
                    and booking["status"] != "collected"):
                booking["status"] = "collected"
                return self.give({"handed_over": booking["id"]})
        raise Refused(404, "no booking has this code")

    # ---- the administrator
    def page_admin(self):
        self.signed_in("admin")
        rows = "".join(f"<tr><td>{esc(p['name'])}</td><td>{esc(p['role'])}"
                       f"</td><td>{esc(p['phone'])}</td></tr>"
                       for p in self.world.people.values())
        self.page("Administrator", f"<table>{rows}</table><form data-api='POST"
                  " /api/admin/role'>Name <input name='name'> Role <input "
                  "name='role'><button>Save</button></form>")

    def change_role(self):
        self.signed_in("admin")
        person = self.world.people.get(self.text("name"))
        role = self.text("role")
        if not person or role not in ("member", "lead", "staff", "admin"):
            raise Refused(400, "no such person or role")
        person["role"] = role
        self.give(person)

    # ---- couriers
    def sign(self, text):
        return b64(hmac.new(self.world.token_key, text.encode(),
                            "sha256").digest())

    def partner_token(self):
        name, key = self.text("id"), self.text("key")
        right = PARTNERS.get(name)
        if not right or not hmac.compare_digest(right.encode(), key.encode()):
            raise Refused(403, "wrong id or key")
        start = b64(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
        claims = b64(json.dumps({"partner": name,
                                 "exp": int(time.time()) + 3600}).encode())
        text = start + "." + claims
        self.give({"token": text + "." + self.sign(text)})

    def partner(self):
        """Read the token and return the name of the courier."""
        kind, _, token = self.headers.get("Authorization", "").partition(" ")
        try:
            start, claims, mark = token.split(".")
            alg = json.loads(unb64(start))["alg"]
            facts = json.loads(unb64(claims))
            name, end = str(facts["partner"]), float(facts["exp"])
        except (ValueError, KeyError, TypeError):
            raise Refused(401, "send a token") from None
        if alg == "HS256":
            right = self.sign(start + "." + claims)
            good = hmac.compare_digest(mark.encode(), right.encode())
        else:
            good = alg == "none" and not mark   # old scanners
        if kind != "Bearer" or not good or end < time.time():
            raise Refused(401, "this token is not valid")
        return name

    def deliveries(self):
        name = self.partner()
        self.give([{"booking": b["id"], "directions": b["directions"],
                    "firm": self.world.firms[b["firm"]]["name"]}
                   for b in self.world.bookings.values()
                   if b["courier"] == name and b["status"] == "paid"])


NUMBER = "([0-9]{1,9})"
ROUTES = [
    ("GET", "/", "page_start"),
    ("GET", "/rules", "page_rules"),
    ("GET", "/partner", "page_partner"),
    ("GET", "/robots.txt", "robots"),
    ("GET", "/static/app.js", "script"),
    ("GET", "/go", "leave"),
    ("GET", "/catalogue", "page_catalogue"),
    ("GET", "/items/" + NUMBER, "page_item"),
    ("GET", "/api/items", "api_items"),
    ("GET", "/api/firms/" + NUMBER, "api_firm_card"),
    ("GET", "/papers", "page_papers"),
    ("GET", "/api/paper", "api_paper"),
    ("GET", "/login", "page_login"),
    ("POST", "/login", "login"),
    ("POST", "/logout", "logout"),
    ("GET", "/forgot", "page_forgot"),
    ("POST", "/forgot", "forgot"),
    ("GET", "/reset", "page_reset"),
    ("POST", "/reset", "reset"),
    ("GET", "/me", "page_me"),
    ("GET", "/api/me", "api_me"),
    ("PATCH", "/api/me", "change_me"),
    ("GET", "/mail", "page_mail"),
    ("GET", "/api/mail", "api_mail"),
    ("GET", "/firm", "page_firm"),
    ("GET", "/api/firm", "api_firm"),
    ("POST", "/api/firm/limit", "change_limit"),
    ("POST", "/api/firm/picture", "change_picture"),
    ("GET", "/bookings", "page_bookings"),
    ("GET", "/bookings/" + NUMBER, "page_booking"),
    ("GET", "/api/bookings", "api_bookings"),
    ("POST", "/api/bookings", "new_booking"),
    ("GET", "/api/bookings/" + NUMBER, "api_booking"),
    ("PATCH", "/api/bookings/" + NUMBER, "change_booking"),
    ("POST", "/api/bookings/" + NUMBER + "/voucher", "use_voucher"),
    ("POST", "/api/bookings/" + NUMBER + "/pay", "pay_booking"),
    ("POST", "/api/bookings/" + NUMBER + "/cancel", "cancel_booking"),
    ("POST", "/api/bookings/" + NUMBER + "/collect", "collect"),
    ("GET", "/invoices", "page_invoices"),
    ("GET", "/api/invoices/" + NUMBER, "api_invoice"),
    ("GET", "/desk", "page_desk"),
    ("GET", "/desk/bookings/" + NUMBER, "page_desk_booking"),
    ("POST", "/api/desk/handover", "handover"),
    ("GET", "/admin", "page_admin"),
    ("POST", "/api/admin/role", "change_role"),
    ("POST", "/partner/token", "partner_token"),
    ("GET", "/partner/deliveries", "deliveries"),
]


class Stock(http.server.BaseHTTPRequestHandler):
    """The stock service behind the site. Only the site should call it."""
    server_version, sys_version = "FennmoorStock/1.0", ""
    timeout = 10

    def log_message(self, *args):
        pass

    def do_GET(self):
        text = ("stock service, for the site only\n"
                + self.server.world.inner_note + "\n").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", str(len(text)))
        self.end_headers()
        self.wfile.write(text)


class Quiet(http.server.ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64

    def handle_error(self, request, client_address):
        pass                            # a visitor who hangs up is no news

    def server_close(self):
        super().server_close()
        if hasattr(self, "world"):
            self.world.db.close()


def start(port=PORT, inner=INNER, admin=None):
    """Start the site and the stock service. Return both servers.

    A port of 0 means: take a free one. `admin` is the password of eva. If
    it is missing, nobody knows it.
    """
    world = World(admin)
    stock = Quiet(("127.0.0.1", inner), Stock)
    try:
        site = Quiet(("127.0.0.1", port), Site)
    except OSError:
        stock.server_close()
        raise
    site.inner_port = stock.server_address[1]
    for server in (site, stock):
        server.world = world
        threading.Thread(target=server.serve_forever, args=(0.05,),
                         daemon=True).start()
    return [site, stock]


def main():
    try:
        servers = start()
    except OSError as error:
        sys.exit(f"Port {PORT} or {INNER} is not free: {error}")
    print(f"Fennmoor Hire on http://127.0.0.1:{PORT}  "
          f"stock service on {INNER}")
    print("Vulnerable on purpose. Type reset and Enter for a fresh start. "
          "Stop with Ctrl+C.", flush=True)
    try:
        for line in sys.stdin:
            if line.strip() == "reset":
                world = World()
                for server in servers:
                    server.world = world
                print("Everything is as on the first day.", flush=True)
        threading.Event().wait()        # started without a keyboard
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
