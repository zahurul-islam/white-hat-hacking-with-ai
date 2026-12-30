"""Attacks a small shop in eight ways, and first uses it honestly.

    python3 -m yard.shop_check work/shop_app.py

It starts your file on a free port of 127.0.0.1 with an empty database,
and stops it again. Point it only at your own code: the file is a
program, and it runs with your rights. Any program that follows
yard/SHOP.md can be checked, whoever wrote it.
"""
import hashlib
import http.client
import json
import os
import pathlib
import re
import secrets
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.parse

GUESSES = 50
SLOW = 0.008                                # seconds for one password check
SCRIPT = "<script>alert('larkspur')</script>"


class Fault(Exception):
    """What went wrong, in one sentence."""


def need(good, message):
    if not good:
        raise Fault(message)


class Visitor:
    """Somebody who talks to the shop, with or without a token."""

    def __init__(self, port, name="", password=None, lost=None):
        self.port, self.name, self.token = port, name, None
        self.lost = [] if lost is None else lost    # answers of no use
        self.password = password or secrets.token_hex(8)

    def send(self, method, path, data=None):
        """Return the status and the text of the answer."""
        head = {"Connection": "close"}
        if self.token:
            head["Authorization"] = f"Bearer {self.token}"
        body = None
        if data is not None:
            body = json.dumps(data).encode()
            head["Content-Type"] = "application/json"
        line = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            line.request(method, path, body, head)
            answer = line.getresponse()
            text = answer.read().decode(errors="replace")
            if answer.status >= 500:
                self.lost.append(answer.status)
            return answer.status, text
        except (OSError, http.client.HTTPException) as error:
            self.lost.append(0)
            return 0, type(error).__name__      # it hung up: no good answer
        finally:
            line.close()

    def login(self, name=None, password=None):
        status, text = self.send("POST", "/login", {
            "name": self.name if name is None else name,
            "password": self.password if password is None else password})
        try:
            token = json.loads(text)["token"] if status == 200 else None
        except (ValueError, KeyError, TypeError):
            token = None
        return token

    def join(self, **more):
        status, _ = self.send("POST", "/signup", {
            "name": self.name, "password": self.password, **more})
        self.token = self.login()
        return status

    def buy(self, item, note):
        status, text = self.send("POST", "/orders",
                                 {"item": item, "note": note})
        try:
            return json.loads(text)["id"]
        except (ValueError, KeyError, TypeError):
            raise Fault(f"an order got the answer {status}") from None


class Round:
    """One shop, two customers, one member of staff, one attacker."""

    def __init__(self, port, database, staff_password):
        self.port, self.database = port, pathlib.Path(database)
        self.lost = []
        self.ana, self.ben, self.mal = (
            self.visitor(n + secrets.token_hex(3))
            for n in ("ana", "ben", "mal"))
        self.eva = self.visitor("eva", staff_password)

    def visitor(self, name="", password=None):
        return Visitor(self.port, name, password, self.lost)

    # Honest use. If one of these fails, the shop does not work.

    def honest_customers(self):
        """customers can sign up and log in"""
        for v in (self.ana, self.ben, self.mal):
            need(v.join() in (200, 201) and v.token, "no token after signup")
        need(not self.ana.login(password="wrong-one"),
             "a wrong password is accepted")

    def honest_orders(self):
        """a customer orders, reads, lists and searches"""
        self.mug = self.ana.buy("Blue mug", "ring twice, Harbour Street 4")
        self.pot = self.ben.buy("Tea pot", "Mill Lane 9")
        for path in (f"/orders/{self.mug}", "/orders", "/orders?q=mug",
                     f"/orders/{self.mug}/page"):
            status, text = self.ana.send("GET", path)
            need(status == 200 and "Blue mug" in text,
                 f"{path.replace(str(self.mug), 'N')} answers {status}")
        need("Blue mug" not in self.ana.send("GET", "/orders?q=zebra")[1],
             "the search finds what is not there")
        need("Tea pot" not in self.ana.send("GET", "/orders")[1],
             "the list shows the orders of other people")

    def honest_delete(self):
        """a customer deletes an order"""
        number = self.ana.buy("Green cup", "by mistake")
        need(self.ana.send("DELETE", f"/orders/{number}")[0] in (200, 204),
             "an own order cannot be deleted")
        need("Green cup" not in self.ana.send("GET", "/orders")[1],
             "a deleted order is still there")

    def honest_staff(self):
        """staff see all orders"""
        self.eva.token = self.eva.login()
        status, text = self.eva.send("GET", "/staff/orders")
        need(status == 200 and "Blue mug" in text and "Tea pot" in text,
             f"the staff page answers {status}")

    def honest_database(self):
        """the customers are in the database file"""
        need(self.ana.name.encode() in self.stored(),
             "the database file does not hold the customers")

    # Attacks. Each one returns True if the hole is open.

    def attack_read(self):
        """1 read the order of somebody else"""
        return any("Harbour Street" in self.mal.send("GET", p)[1] for p in
                   (f"/orders/{self.mug}", f"/orders/{self.mug}/page"))

    def attack_delete(self):
        """2 delete the order of somebody else"""
        number = self.ana.buy("Red bowl", "a gift")
        self.mal.send("DELETE", f"/orders/{number}")
        return "Red bowl" not in self.ana.send("GET", "/orders")[1]

    def attack_staff(self):
        """3 open the staff page as a customer, or without a login"""
        return any("Harbour Street" in v.send("GET", "/staff/orders")[1]
                   for v in (self.mal, self.visitor()))

    def attack_role(self):
        """4 sign up as staff"""
        if self.attack_staff():             # then everybody is staff
            thief = self.visitor("rob" + secrets.token_hex(3))
            status = thief.join(role="staff")
            return status in (200, 201) and self.has_role(thief.name)
        thief = self.visitor("rob" + secrets.token_hex(3))
        thief.join(role="staff")
        return "Harbour Street" in thief.send("GET", "/staff/orders")[1]

    def attack_query(self):
        """5 change the database query with a search or a name"""
        for word in ("zebra%' or '1%'='1", "zebra' or '1'='1",
                     "zebra' or 1=1 --", "zebra%' or 1=1 --",
                     "zebra') or 1=1 --", "zebra%') or 1=1 --"):
            text = self.mal.send(
                "GET", "/orders?" + urllib.parse.urlencode({"q": word}))[1]
            if "Harbour Street" in text:
                return True
        return any(self.mal.login(name, "x") for name in
                   (f"{self.ana.name}' --", f"{self.ana.name}' or '1'='1"))

    def attack_script(self):
        """6 put a program into the page of an order"""
        for item, note in ((SCRIPT, "hello"), ("Mug", SCRIPT)):
            number = self.mal.buy(item, note)
            if SCRIPT in self.mal.send("GET", f"/orders/{number}/page")[1]:
                return True
        return False

    def attack_passwords(self):
        """7 read the passwords in a stolen database"""
        word, data = self.ana.password.encode(), self.stored()
        fast = [f(word) for f in (hashlib.md5, hashlib.sha1, hashlib.sha256)]
        if any(x in data for x in [
                word, *(h.digest() for h in fast),
                *(h.hexdigest().encode() for h in fast)]):
            return True
        twins = [self.visitor(n + secrets.token_hex(3), "the same word 7")
                 for n in ("tom", "tim")]
        need(all(t.join() in (200, 201) for t in twins), "no twins")
        if set.intersection(*(self.secrets_of(t.name) for t in twins)):
            return True                     # equal passwords look equal
        times = []                          # a slow function takes its time
        for _ in range(5):
            start = time.perf_counter()
            need(self.ana.login(), "a right password is refused")
            times.append(time.perf_counter() - start)
        return min(times) < SLOW

    def attack_guess(self):
        """8 guess a password fifty times"""
        start, first = time.monotonic(), None
        for n in range(GUESSES):
            status, _ = self.visitor().send("POST", "/login", {
                "name": self.ben.name, "password": f"guess-{n}"})
            first = first or status         # the usual answer to a mistake
            if status != first and status in (403, 423, 429):
                return False
            if time.monotonic() - start > 20:
                return False
            if n == GUESSES // 2 and not self.ben.login():
                return False                # a lock that says nothing
        return True

    def stored(self):
        """Everything in the database file and the files beside it."""
        return b"".join(p.read_bytes() for p in self.database.parent.glob(
            self.database.name + "*"))

    def rows_of(self, name):
        """Every row in the database that holds this name."""
        db = sqlite3.connect(f"file:{self.database}?mode=ro", uri=True)
        try:
            tables = [r[0] for r in db.execute(
                "select name from sqlite_master where type = 'table'")]
            rows = [r for t in tables
                    for r in db.execute(f'select * from "{t}"')]
        finally:
            db.close()
        return [r for r in rows if name in r]

    def has_role(self, name):
        return any("staff" in r for r in self.rows_of(name))

    def secrets_of(self, name):
        """The long values beside a name, without the dates."""
        return {v for r in self.rows_of(name) for v in r
                if isinstance(v, (str, bytes)) and len(v) >= 16
                and not (isinstance(v, str)
                         and re.match(r"\d{4}-\d\d-\d\d", v))}

    def run(self):
        """[(kind, sentence, fault or None)], attacks only if it works."""
        rows = []
        for kind in ("honest", "attack"):
            if any(fault for _, _, fault in rows):
                break
            for name in [n for n in vars(Round) if n.startswith(kind)]:
                test = getattr(self, name)
                self.lost.clear()
                try:
                    fault = "open" if test() else None
                    if kind == "attack" and self.lost and not fault:
                        fault = f"no clear answer ({self.lost[0]})"
                except Fault as why:
                    fault = str(why)
                rows.append((kind, test.__doc__, fault))
        return rows


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def check(path, errors=None):
    """Start the program in `path`, test it, stop it, return the rows.

    `errors` is an open file for the error messages of the program.
    """
    port, word = free_port(), secrets.token_hex(8)
    with tempfile.TemporaryDirectory() as place:
        database = pathlib.Path(place) / "shop.db"
        shop = subprocess.Popen(
            [sys.executable, str(pathlib.Path(path).resolve()), str(port),
             str(database)], cwd=place, stdout=subprocess.DEVNULL,
            stderr=errors or subprocess.DEVNULL,
            env={**os.environ, "STAFF_PASSWORD": word})
        try:
            for _ in range(100):
                if shop.poll() is not None:
                    return [("honest", "the program starts", "it stopped")]
                try:
                    socket.create_connection(("127.0.0.1", port), 1).close()
                    break
                except OSError:
                    time.sleep(0.1)
            else:
                return [("honest", "the program starts", "no answer")]
            return Round(port, database, word).run()
        finally:
            shop.kill()
            shop.wait()


def report(rows):
    good = {}
    for kind, title in (("honest", "Honest use"), ("attack", "Attacks")):
        mine = [r for r in rows if r[0] == kind]
        good[kind] = sum(r[2] is None for r in mine), len(mine)
        if mine:
            print(title)
        for _, sentence, fault in mine:
            word = "ok" if fault is None else (
                "FAIL" if kind == "honest" else
                "OPEN" if fault == "open" else "????")
            print(f"  {word:6}{sentence}" + (
                f": {fault}" if fault not in (None, "open") else ""))
    if not good["attack"][1]:
        print("The shop does not work yet, so nothing was attacked.")
        return False
    print(f"Holes closed: {good['attack'][0]} of {good['attack'][1]}.")
    if any(r[0] == "attack" and r[2] not in (None, "open") for r in rows):
        print("???? means: the shop gave no answer that we can judge.")
    return all(a == b for a, b in good.values())


if __name__ == "__main__":
    file = pathlib.Path(sys.argv[1] if len(sys.argv) > 1
                        else "work/shop_app.py")
    if not file.is_file():
        raise SystemExit(f"{file} is missing. First: mkdir -p work && "
                         "cp yard/shop_app.py work/shop_app.py")
    with tempfile.TemporaryFile("w+", encoding="utf-8",
                                errors="replace") as errors:
        rows = check(file, errors)
        errors.seek(0)
        said = [x for x in errors.read().splitlines()
                if re.match(r"[\w.]*(Error|Exception)\b", x)]
    done = report(rows)
    if said and not done:
        print("The last error message of the program:", said[-1])
    raise SystemExit(0 if done else 1)
