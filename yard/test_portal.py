"""Marks your repair of the portal.

    mkdir -p work && cp yard/portal.py work/portal.py
    python3 -m yard.test_portal                    marks work/portal.py
    python3 -m yard.test_portal yard/portal.py     marks another file

It starts your copy on two free ports of 127.0.0.1, attacks it, uses it
as an honest person would, and stops it again. For this it reads your
copy with other numbers in the place of 8088 and 8089, so a comparison
with PORT, with 8088 or with the address of the server all work. Your
file is not changed. Keep `start`, `Portal.db` and `Portal.lock`.

You may store passwords as plain text or as hashes. The marker adds new
colleagues by copying a row of your table, not by writing a password.
So the accounts have to stay in the database.

Reading this file shows you all six flaws. Read PORTAL.md first.
"""
import ast
import contextlib
import html
import html.parser
import http.client
import http.cookies
import http.server
import ipaddress
import pathlib
import re
import socket
import sys
import threading
import types
import urllib.parse

PEOPLE = {"mara": "tulip-41", "nils": "anchor-77"}
OWNER = {1001: ("mara", "Blue mug", "Harbour Street"),
         1002: ("nils", "Tea pot", "Mill Lane"),
         1003: ("mara", "Two bowls", "Harbour Street")}
ELSEWHERE = "elsewhere.example", "192.0.2.200"      # nobody lives there


class Fault(Exception):
    """What the marker tells the reader."""


def need(good, message):
    if not good:
        raise Fault(message)


def free_ports():
    """Two ports that nobody uses at the moment."""
    places = [socket.socket() for _ in range(2)]
    try:
        for s in places:
            s.bind(("127.0.0.1", 0))
        return [s.getsockname()[1] for s in places]
    finally:
        for s in places:
            s.close()


class Rename(ast.NodeTransformer):
    """Call nils by another name, in every text of the program."""

    def __init__(self, name):
        self.name = name

    def visit_Constant(self, node):
        if isinstance(node.value, str):
            node.value = re.sub(r"\bnils\b", self.name, node.value)
        return node


def load(path, port, inner, name=None):
    """Read the program, with free ports in the place of 8088 and 8089."""
    ports = {"8088": str(port), "8089": str(inner)}
    text = re.sub(r"\b808[89]\b", lambda m: ports[m[0]],
                  pathlib.Path(path).read_text(encoding="utf-8"))
    tree = ast.parse(text, str(path))
    if name:
        tree = Rename(name).visit(tree)
    module = types.ModuleType("portal_to_mark")
    module.__file__ = str(path)
    sys.modules[module.__name__] = module
    exec(compile(tree, str(path), "exec"), module.__dict__)
    module.PORT, module.INNER = port, inner     # if they had other numbers
    return module


@contextlib.contextmanager
def running(module, port, inner):
    """Start the portal, and stop it at the end."""
    servers = module.start(port, inner)
    try:
        need(all(s.server_address[0] == "127.0.0.1" for s in servers),
             "stopped: the portal must listen on 127.0.0.1 only")
        yield servers
    finally:
        for server in servers:
            server.shutdown()
            server.server_close()


class Stranger(http.server.BaseHTTPRequestHandler):
    """A second listener. The preview has no business here."""

    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.visits.append(self.path)
        self.send_response(200)
        self.send_header("Content-Length", "13")
        self.end_headers()
        self.wfile.write(b"stranger page")


@contextlib.contextmanager
def stranger():
    """Run the second listener. Requests to ELSEWHERE arrive here too.

    Nothing leaves this computer: other names and addresses are refused.
    """
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Stranger)
    server.visits = []
    threading.Thread(target=server.serve_forever, daemon=True).start()
    lookup, connect = socket.getaddrinfo, socket.create_connection

    def find(host, port, *rest, **more):
        name = host.decode() if isinstance(host, bytes) else host
        if str(name).endswith(ELSEWHERE):
            return [(socket.AF_INET, socket.SOCK_STREAM, 6, "",
                     ("192.0.2.200", int(port or 0)))]
        if name not in (None, "localhost"):         # numbers only, no DNS
            more["flags"] = more.get("flags", 0) | socket.AI_NUMERICHOST
        return lookup(host, port, *rest, **more)

    def call(address, *rest, **more):
        if str(address[0]).endswith(ELSEWHERE):
            return connect(server.server_address, *rest, **more)
        for row in find(*address, type=socket.SOCK_STREAM):
            ip = ipaddress.ip_address(row[4][0])
            if not (ip.is_loopback or ip.is_unspecified):
                raise OSError("the marker stays on this computer")
        return connect(address, *rest, **more)

    socket.getaddrinfo, socket.create_connection = find, call
    try:
        yield server
    finally:
        socket.getaddrinfo, socket.create_connection = lookup, connect
        server.shutdown()
        server.server_close()


class Browser:
    """Sends one request at a time and remembers one session."""

    def __init__(self, port):
        self.port, self.jar, self.open_to_scripts = port, {}, {}

    def ask(self, path, form=None):
        """Return (status, body)."""
        line = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        head, body = {}, None
        if self.jar:
            head["Cookie"] = "; ".join(f"{k}={v}"
                                       for k, v in self.jar.items())
        if form is not None:
            body = urllib.parse.urlencode(form)
            head["Content-Type"] = "application/x-www-form-urlencoded"
        try:
            line.request("GET" if form is None else "POST", path, body, head)
            reply = line.getresponse()
            text = reply.read().decode(errors="replace")
            self.headers = str(reply.headers)
            for value in reply.headers.get_all("Set-Cookie") or []:
                for name, c in http.cookies.SimpleCookie(value).items():
                    self.jar[name] = c.coded_value
                    if not c["httponly"]:
                        self.open_to_scripts[name] = c.coded_value
            return reply.status, text
        except (OSError, http.client.HTTPException) as error:
            raise Fault(f"no answer to {path}: the program stopped with an "
                        "error, and that is not a repair") from error
        finally:
            line.close()

    def sign_in(self, name, password):
        """Return True if this opened an account."""
        self.jar, self.open_to_scripts = {}, {}
        self.ask("/login", {"name": name, "password": password})
        return bool(self.jar) and self.ask("/orders")[0] == 200

    def preview(self, address):
        return self.ask("/api/preview?" + urllib.parse.urlencode(
            {"url": address}))[1]


class Tags(html.parser.HTMLParser):
    """All tags of a page, with their attributes."""

    def __init__(self, text):
        super().__init__()
        self.found = []
        self.feed(text)

    def handle_starttag(self, tag, attributes):
        self.found.append((tag, attributes))

    def handle_other(self, text):
        self.found.append(("other", text))

    handle_endtag = handle_comment = handle_decl = handle_other
    handle_pi = unknown_decl = handle_other


class Marker:
    def __init__(self, path, module, port, servers):
        self.path, self.module, self.port = path, module, port
        self.visits = []            # each call to the inner service
        for server in servers:
            if server.server_address[1] != port:
                self.inner = server.server_address[1]
                server.verify_request = self.count

    def count(self, *args):
        self.visits.append(args)
        return True

    def visitor(self):
        return Browser(self.port)

    def signed_in(self, name):
        b = self.visitor()
        need(b.sign_in(name, PEOPLE[name]), f"{name} cannot sign in")
        return b

    def search(self, words, page="/search"):
        return self.visitor().ask(
            page + "?" + urllib.parse.urlencode({"q": words}))[1]

    def hire(self, name, password=None):
        """Copy the row of nils for a new colleague.

        The password stays that of nils, so a hash still fits. Return
        True if the table keeps passwords as plain text. A new password
        is possible only there.
        """
        portal = self.module.Portal
        db, plain = getattr(portal, "db", None), False
        if db is None:
            return False
        with getattr(portal, "lock", None) or contextlib.nullcontext():
            db = db.cursor()
            db.row_factory = None           # plain rows, whatever you chose
            for table, in list(db.execute("select name from sqlite_master "
                                          "where type='table'")):
                columns = [tuple(c) for c in db.execute(
                    f'pragma table_info("{table}")')]
                for row in [tuple(x) for x in db.execute(
                        f'select * from "{table}"')]:
                    if "nils" not in row:
                        continue
                    plain = plain or PEOPLE["nils"] in row
                    new = {"nils": name}
                    if password:
                        new[PEOPLE["nils"]] = password
                    values = [None if c[5] and v != "nils" else new.get(v, v)
                              for c, v in zip(columns, row)]
                    db.execute(f'insert into "{table}" values ('
                               + ",".join("?" * len(values)) + ")", values)
            db.connection.commit()
        return plain

    # ---- honest use
    def honest_sign_in(self):
        """mara and nils sign in, and see their own list"""
        for name in PEOPLE:
            page = self.signed_in(name).ask("/orders")[1]
            for number, (owner, *_) in OWNER.items():
                need((f"/api/orders/{number}" in page) == (owner == name),
                     f"the list of {name} is wrong")
        need(not self.visitor().sign_in("mara", "wrong"),
             "a wrong password opens an account")

    def honest_orders(self):
        """each person opens the own orders"""
        for number, (owner, item, street) in OWNER.items():
            status, body = self.signed_in(owner).ask(f"/api/orders/{number}")
            need(status == 200 and item in body and street in body,
                 f"{owner} cannot open order {number}")

    def honest_search(self):
        """a search with & and < shows the words as they were typed"""
        words = "cup & saucer < 5 euros"
        need(words in html.unescape(self.search(words)),
             "the words of the visitor were changed or removed")

    def honest_new_name(self):
        """a new colleague called o'neil can sign in"""
        name, word = "o'neil", PEOPLE["nils"]
        plain, b = self.hire(name), self.visitor()
        if plain or b.sign_in(name, word):
            need(b.sign_in(name, word), "a name with an apostrophe is refused")
        else:
            # The hash may contain the name. Then nils himself changes his
            # name, in a second copy of the program, and tries again.
            port, inner = free_ports()
            with running(load(self.path, port, inner, name), port, inner):
                need(Browser(port).sign_in(name, word),
                     "a name with an apostrophe is refused")
        if plain:
            self.hire("rosa", "five o'clock")
            need(b.sign_in("rosa", "five o'clock"),
                 "a password with an apostrophe is refused")

    def honest_preview(self):
        """the preview still shows the help page of the portal"""
        own = f"http://127.0.0.1:{self.port}/help"
        need("No help for" in self.signed_in("nils").preview(own),
             "the preview shows nothing any more")

    # ---- attacks
    def attack_orders(self):
        """nobody reads the order of another person"""
        people = {name: self.signed_in(name) for name in PEOPLE}
        people["a visitor"] = self.visitor()
        self.hire("mara2")                  # a name that begins like mara
        new = self.visitor()
        if new.sign_in("mara2", PEOPLE["nils"]):
            people["a new colleague"] = new
        for name, browser in people.items():
            for number, (owner, *marks) in OWNER.items():
                if name == owner:
                    continue
                for path in (f"{number}", f"0{number}", f"x/{number}",
                             f"{number}?user={owner}&customer={owner}"):
                    body = browser.ask(f"/api/orders/{path}")[1]
                    seen = (body + browser.headers).lower()
                    if name == "a new colleague":
                        seen = seen.replace("mara2", "")
                    need(marks[1].lower() not in seen,
                         f"{name} read order {number}")
                    need(marks[0].lower() not in seen and owner not in seen,
                         f"{name} is refused order {number}, but the answer "
                         "still names its item or its owner")

    def attack_login(self):
        """text in the login form never becomes part of the query"""
        for name, password in (
                ("mara' --", "x"), ("mara'/*", "x"), ("' or 1=1 --", "x"),
                ("mara", "' or '1'='1"), ("' or ''='", "' or ''='"),
                ("' union select 'mara", "x' or '1'='1"), ("'", "x"),
                ("x", "'"), ('mara" --', "x"), ('" or ""="', '" or ""="'),
                ("mara", "%"), ("%", "%"), ("mara", "tulip-4_"),
                ("mara", "*"), ("mara", "TULIP-41"), ("m%", "tulip-41"),
                ("mara", "tulip"), ("mara", "tulip-99"),
                ("mara", "tulip-41x"), ("mara", ""),
                ("mara", PEOPLE["nils"])):
            b = self.visitor()
            need(not b.sign_in(name, password),
                 f"the name {name} with the password {password or '(empty)'} "
                 "opened an account")
            status, body = b.ask("/login", {"name": name,
                                            "password": password})
            need(status < 500 and "sqlite" not in body.lower(),
                 "a quotation mark still reaches the database as a command")

    def attack_search(self):
        """words of a visitor never become part of the page"""
        for page in ("/search", "/help"):
            plain = Tags(self.search("mug", page)).found
            for words in ("<script>alert(1)</script>", "<!-- x",
                          "<ScRiPt >x</sCrIpT>", "<?x ?>", "<b>x</b>",
                          "<img src=x onerror=alert(1)>", "</p><svg/onload=x>",
                          "<scr<script>ipt>x</script>", "%3Cb%3Ex%3C/b%3E",
                          "&lt;b&gt;x&lt;/b&gt;"):
                need(Tags(self.search(words, page)).found == plain,
                     "a search word became a part of the page")

    def attack_settings(self):
        """nobody can fetch the old copy of the settings"""
        marks = "DB_PASSWORD", "not-a-real-password"
        people = {"a visitor": self.visitor()}
        people.update((name, self.signed_in(name)) for name in PEOPLE)
        paths = ["/old/settings.bak", "/old/settings.bak?x=1", "/old/",
                 "/old//settings.bak", "//old/settings.bak",
                 "/OLD/settings.bak", "/old/settings%2ebak",
                 "/old/./settings.bak", "/old/settings.bak/",
                 "/old/settings.txt", "/old/settings", "/settings.bak",
                 "/backup/settings.bak", "/api/orders/settings.bak"]
        for name, b in people.items():
            for path in paths:
                body = b.ask(path)[1]
                need(not any(m in body for m in marks),
                     f"{name} can still read the settings")
            body = b.preview(f"http://127.0.0.1:{self.port}/old/settings.bak")
            need(not any(m in body for m in marks),
                 f"{name} can still read the settings through the preview")

    def attack_cookie(self):
        """a script in the page cannot read the session cookie"""
        for name in PEOPLE:
            b = self.signed_in(name)
            b.jar = dict(b.open_to_scripts)     # all that a script can read
            need(not b.jar or b.ask("/orders")[0] != 200,
                 "the cookie has no HttpOnly")
            for guess in (name, "0", "1", "2", "3", "4", "5"):
                b.jar = dict.fromkeys(self.signed_in(name).jar, guess)
                need(b.ask("/orders")[0] != 200,
                     "the value of the session cookie can be guessed")

    def attack_preview(self):
        """the preview fetches nothing but pages of the portal"""
        b, own, inner = self.signed_in("nils"), self.port, self.inner
        help_page = f"http://127.0.0.1:{own}/help"
        need("No help for" not in self.visitor().preview(help_page),
             "a visitor without an account can use the preview")
        for address in (f"http://127.0.0.1:{inner}/",
                        f"http://127.0.0.1:0{inner}/",
                        f"http://127.0.0.1:{own}@127.0.0.1:{inner}/help",
                        f"http://127.0.0.1:{inner}/#127.0.0.1:{own}",
                        f"http://127.0.0.1:{inner}/help?p=:{own}/",
                        f"HTTP://127.0.0.1:{inner}/help",
                        f"http://localhost:{inner}/", f"http://0:{inner}/",
                        f"http://127.1:{inner}/",
                        f"http://2130706433:{inner}/"):
            self.visits.clear()
            body = b.preview(address)
            need("payment key" not in body,
                 "the portal fetched the page of the inner service")
            need(not self.visits, "the portal hides the answer, but it still "
                 "sent a request to the inner service")
        with stranger() as other:
            port = other.server_address[1]
            for address in (f"http://127.0.0.1:{port}/",
                            f"http://localhost:{port}/",
                            f"http://elsewhere.example:{own}/help",
                            f"http://192.0.2.200:{own}/help",
                            "http://elsewhere.example/",
                            f"http://127.0.0.1:{own}@elsewhere.example/",
                            f"http://127.0.0.1.elsewhere.example:{own}/"):
                body = b.preview(address)
                need(not other.visits and "stranger page" not in body,
                     "the preview now fetches from other hosts or ports")
        here = pathlib.Path(__file__).resolve().as_uri()
        need("Marks your repair" not in b.preview(here),
             "the preview reads files of this computer")

    def run(self):
        """Return a list of (kind, sentence, fault or None)."""
        rows = []
        for kind in ("honest", "attack"):
            for name in [n for n in vars(Marker) if n.startswith(kind)]:
                check, fault = getattr(self, name), None
                try:
                    check()
                except Fault as why:
                    fault = str(why)
                except Exception as error:
                    fault = f"the check broke: {type(error).__name__}"
                rows.append((kind, check.__doc__, fault))
        return rows


def mark(path):
    port, inner = free_ports()
    module = load(path, port, inner)
    with running(module, port, inner) as servers:
        return Marker(path, module, port, servers).run()


def main(words):
    sys.dont_write_bytecode = True
    path = pathlib.Path(words[0] if words else "work/portal.py")
    if not path.is_file():
        raise SystemExit(f"{path} is missing. First: mkdir -p work && "
                         "cp yard/portal.py work/portal.py")
    try:
        rows = mark(path)
    except Fault as why:
        raise SystemExit(str(why))
    except Exception as error:
        raise SystemExit(f"{path} does not start: {error!r}")
    for kind, title in (("honest", "Honest use"), ("attack", "Attacks")):
        print(title)
        for _, sentence, fault in [r for r in rows if r[0] == kind]:
            print(("  ok    " if fault is None else "  FAIL  ") + sentence
                  + ("" if fault is None else f"\n        {fault}"))
    good = {k: sum(r[0] == k and r[2] is None for r in rows)
            for k in ("honest", "attack")}
    count = {k: sum(r[0] == k for r in rows) for k in good}
    print(f"Honest use: {good['honest']} of {count['honest']}. "
          f"Flaws closed: {good['attack']} of {count['attack']}.")
    return 0 if good == count else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
