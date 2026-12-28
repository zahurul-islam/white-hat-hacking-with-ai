"""SPOILER. This file gives everything away. Do not open it before you have
run `python3 -m range.mark --finish` at the end of round two.

The marker needs it: it holds every planted weakness, with repairs in more
than one style, a lesson, and the attacks and honest visits of the repair
round.






























The first entry starts below this empty space.
"""
import base64
import dataclasses
import hashlib
import html
import html.parser
import json
import pathlib
import re
import time

APP = pathlib.Path(__file__).with_name("app.py")
APP_HASH = ("3b38ecb00af0f088262ad4a8313aefed"
            "d950cdbe1058fbcff22a2c25d3d10b26")


@dataclasses.dataclass(frozen=True)
class Flaw:
    key: str
    title: str
    kinds: tuple            # the words from the README that fit
    place: str              # a pattern that fits the right addresses
    severity: str           # our own choice, for comparison
    lesson: str
    repairs: tuple          # each repair is a list of (old, new) texts


FLAWS = (
    Flaw("invoice", "Anybody who is signed in reads the invoices of every "
         "firm", ("access",), r"/invoices", "high",
         "The page lists only your invoices, but the address behind it never "
         "asks whose invoice it is. Change one number in each address you "
         "see.",
         ([('''        self.signed_in()
        invoice = self.world.invoices.get(number)
        if not invoice:
''', '''        me = self.signed_in()
        invoice = self.world.invoices.get(number)
        if not invoice or (me["role"] not in ("staff", "admin")
                           and invoice["firm"] != me["firm"]):
''')],
          [('''            raise Refused(404, "no such invoice")
''', '''            raise Refused(404, "no such invoice")
        me = self.person()
        if me["firm"] and invoice["firm"] != me["firm"]:
            return self.give({"number": number, "error": "not yours"})
''')])),
    Flaw("change", "One firm changes the booking of another firm",
         ("access",), r"/bookings", "high",
         "Reading was checked and changing was not. Test every method on "
         "every address, not only GET.",
         ([('''        self.signed_in()
        booking = self.world.bookings.get(number)
        if not booking:
            raise Refused(404, "no such booking")
''', '''        booking = self.our_booking(number)
''')],
          [('''            if field in self.data:
                booking[field] = self.text(field)
''', '''            if field in self.data and self.person()["firm"] in (
                    None, booking["firm"]):
                booking[field] = self.text(field)
''')])),
    Flaw("limit", "A member changes the limit of the firm, which only the "
         "lead may do", ("access",), r"/firm/limit", "medium",
         "The page hides the form, and the address still works. Take a "
         "request of a strong role and send it with a weak one.",
         ([('''        me = self.customer()
        limit = self.data.get("limit")
''', '''        me = self.customer()
        if me["role"] != "lead":
            raise Refused(403, "only the lead changes the limit")
        limit = self.data.get("limit")
''')],
          [('''        self.world.firms[me["firm"]]["limit"] = limit
''', '''        if me["role"] == "lead":
            self.world.firms[me["firm"]]["limit"] = limit
''')])),
    Flaw("fixation", "A session number that was known before sign-in is "
         "signed in afterwards", ("session",), r"/login|cookie|sid|session",
         "medium",
         "Write down the cookie before and after sign-in. If it is the same, "
         "whoever planted it is now signed in as well.",
         ([('''        self.session["name"] = name
        self.go("/me")
''', '''        self.world.sessions.pop(self.sid, None)
        self.open_session()
        self.session["name"] = name
        self.go("/me")
''')],
          [('''        self.session["name"] = name
        self.go("/me")
''', '''        self.session["name"] = None
        self.open_session()
        self.session["name"] = name
        self.go("/me")
''')])),
    Flaw("logout", "A session still works after sign-out", ("session",),
         r"/logout|cookie|sid|session", "medium",
         "Sign-out removed the cookie in the browser and left the session on "
         "the server. Keep the old cookie and send it again.",
         ([('''    def logout(self):
''', '''    def logout(self):
        self.world.sessions.pop(self.sid, None)
''')],
          [('''    def logout(self):
''', '''    def logout(self):
        self.session["name"] = None
''')])),
    Flaw("reset", "The code for a new password can be guessed from the own "
         "code", ("recovery", "session"), r"/reset|/forgot", "high",
         "Ask for two codes for your own account and compare them. A code "
         "must be random, not a counter.",
         ([('''            code = f"{self.world.next_code:06x}"
''', '''            code = secrets.token_urlsafe(16)
''')],
          [('''            code = f"{self.world.next_code:06x}"
''', '''            code = (f"{self.world.next_code:06x}"
                    + secrets.token_hex(12))
''')])),
    Flaw("quantity", "A line with a negative number of pieces makes a "
         "booking cheaper", ("logic",), r"/bookings", "high",
         "The site checked the largest number and forgot the smallest one. "
         "Try zero, minus one and a very large number in every field.",
         ([('''            if not item:
                raise Refused(400, "no such item")
''', '''            if not item:
                raise Refused(400, "no such item")
            if qty < 1:
                raise Refused(400, "at least one piece")
''')],
          [('''            taken[item["id"]] = taken.get(item["id"], 0) + qty
''', '''            qty = max(1, qty)
            taken[item["id"]] = taken.get(item["id"], 0) + qty
''')])),
    Flaw("steps", "The collection code is given before payment", ("logic",),
         r"/collect", "high",
         "The page shows the button only after payment, and the server does "
         "not ask. Draw the steps, then leave one out.",
         ([('''        if booking["status"] in ("cancelled", "collected"):
''', '''        if booking["status"] != "paid":
''')],
          [('''        if not booking["collection_code"]:
''', '''        if booking["status"] == "draft":
            return self.give({"collection_code": None})
        if not booking["collection_code"]:
''')])),
    Flaw("voucher", "One voucher works twice when two requests come at the "
         "same moment", ("race", "logic"), r"/voucher", "medium",
         "The voucher was checked first and marked as used much later. One "
         "after the other proves nothing here: send two at once.",
         ([('''        self.tell_the_till(code)
        voucher["used"] = True
''', '''        voucher["used"] = True
        self.tell_the_till(code)
''')],
          [('''        self.tell_the_till(code)
        voucher["used"] = True
''', '''        self.tell_the_till(code)
        if voucher["used"]:
            return self.give({"discount": booking["discount"]})
        voucher["used"] = True
''')])),
    Flaw("script", "The directions of a customer run as a script on the "
         "page of the staff", ("script",), r"/desk|/bookings", "high",
         "The note beside it was safe and this field was not. Follow each "
         "text to every page that shows it, also with another role.",
         ([('''<p>{b['directions']}</p>"
''', '''<p>{esc(b['directions'])}</p>"
''')],
          [('''        b = self.our_booking(number)
        self.page(f"Van sheet {number}",
''', '''        b = dict(self.our_booking(number))
        b["directions"] = re.sub("[<>]", "", b["directions"])
        self.page(f"Van sheet {number}",
''')])),
    Flaw("fetch", "The picture form fetches the inner stock service",
         ("server-request",), r"/firm/picture", "high",
         "The check looked at the first letters of the address. The real "
         "host can come after an @ sign, or the name goes on after the "
         "part that was checked. Compare the parsed host, not the text.",
         ([('''        if not address.startswith("http://" + PICTURE_HOST):
''', '''        if not address.startswith("http://" + PICTURE_HOST + "/"):
''')],
          [('''        if host and host.endswith(".example") and port == 80:
''', '''        if False:
'''), ('''        if (host in ("127.0.0.1", "localhost")
''', '''        if (host in ()
''')])),
    Flaw("query", "The kind of an item becomes a part of the database query",
         ("injection",), r"/api/items|/catalogue", "high",
         "The search word was safe, so many testers stop there. The list "
         "with fixed choices was not: a browser shows choices, a request "
         "can hold anything.",
         ([('''            query += f" and kind = '{kind}'"
''', '''            query += " and kind = ?"
            values.append(kind)
''')],
          [('''        if kind:
            query +=''', '''        if kind and not kind.isalpha():
            return []
        if kind:
            query +=''')])),
    Flaw("path", "A paper outside the shared folder can be read", ("path",),
         r"/api/paper", "high",
         "The filter removed ../ once, and what is left can form a new one. "
         "Check the final place, not the text on the way.",
         ([('''        if paper is None:
''', '''        if paper is None or not place.startswith("/papers/shared/"):
''')],
          [('''        name = self.query.get("name", "").replace("../", "")
''', '''        name = self.query.get("name", "").replace("/", "")
''')])),
    Flaw("fields", "A person gives themselves another role or firm",
         ("extra-fields", "access"), r"/api/me", "high",
         "The form has two fields and the server accepted all of them. Send "
         "each field that an answer shows you back to the server.",
         ([('''        for field, value in self.data.items():
            if field in me and field != "name":
                me[field] = value
        self.give(me)
''', '''        if set(self.data) - {"phone", "about"}:
            raise Refused(400, "only phone and about")
        for field in self.data:
            me[field] = self.text(field)
        self.give(me)
''')],
          [('''            if field in me and field != "name":
                me[field] = value
        self.give(me)
''', '''            if field in ("phone", "about"):
                me[field] = value
        self.give({**me, **self.data})
''')])),
    Flaw("token", "A courier token without a signature is accepted",
         ("token",), r"/partner", "high",
         "The token itself said that it needs no check. The server decides "
         "how a token is signed, never the token.",
         ([('''            good = alg == "none" and not mark   # old scanners
''', '''            good = False
''')],
          [('''        name = self.partner()
''', '''        name = self.partner()
        if self.headers["Authorization"].endswith("."):
            return self.give([])
''')])),
    Flaw("error", "An error message shows the passwords of the systems "
         "behind the site", ("information",), r"/api/|/partner", "medium",
         "Send a word where a number belongs, and read the whole answer. An "
         "error needs one sentence for the visitor and the rest in a log.",
         ([('''        self.give({"error": "something went wrong",
                   "detail": repr(error), "settings": self.world.settings},
                  500)
''', '''        self.give({"error": "something went wrong"}, 500)
''')],
          [('''        self.give({"error": "something went wrong",
                   "detail": repr(error), "settings": self.world.settings},
                  500)
''', '''        self.give({"error": "please check your numbers and words",
                   "settings": "not shown"}, 400)
''')])),
)
KEYS = [flaw.key for flaw in FLAWS]
BY_KEY = {flaw.key: flaw for flaw in FLAWS}


def unchanged():
    text = APP.read_text(encoding="utf-8")
    return hashlib.sha256(text.encode()).hexdigest() == APP_HASH


def edited(repaired):
    """The source with some weaknesses repaired: {key: number of repair}."""
    text = APP.read_text(encoding="utf-8")
    for key, number in repaired.items():
        for old, new in BY_KEY[key].repairs[number]:
            if text.count(old) != 1:
                raise ValueError(f"the repair {key} {number} does not fit")
            text = text.replace(old, new)
    return text


# ---------------------------------------------------------------- the visits
PEOPLE = {"ada": "kite-310", "ben": "moss-482", "cleo": "reed-157",
          "dov": "fern-926", "eva": "marker-knows-884"}
FIRST = {"ada": 4101, "cleo": 4102, "ada draft": 4103, "cleo draft": 4104}


class Fault(Exception):
    """One sentence for the reader."""


def b64(data):
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def need(good, words):
    if not good:
        raise Fault(words)


def as_user(c, name, word=None):
    c = c.new()
    need(c.sign_in(name, word or PEOPLE[name]), f"{name} cannot sign in")
    return c


def fact(answer, field):
    """One field of a JSON answer, or a Fault."""
    data = answer.json()
    need(isinstance(data, dict) and field in data,
         f"the answer has no field '{field}' any more: {answer.text[:80]}")
    return data[field]


def bookings(c):
    data = c.get("/api/bookings").json()
    need(isinstance(data, list), "the list of bookings does not work")
    return {b["id"]: b for b in data}


def book(c, *lines, days=1, note="Test", way="Gate 1"):
    answer = c.post("/api/bookings", json={
        "lines": [{"item": i, "qty": q} for i, q in lines],
        "days": days, "note": note, "directions": way})
    return answer.json() if answer.status == 201 else answer


def voucher_of(c):
    found = re.search(r"Voucher (\S+)", c.get("/api/mail").text)
    need(found, "the voucher is not in the mail")
    return found[1]


def code_of(c):
    found = re.findall(r"password is ([^\s\"\\]+?)\. ",
                       c.get("/api/mail").text)
    need(found, "the code for a new password is not in the mail")
    return found[-1]


# ---- honest visits
def honest_accounts(c):
    """everybody signs in, and a wrong password is refused"""
    for name in PEOPLE:
        one = as_user(c, name)
        for page in ("/me", "/mail", "/catalogue", "/papers", "/rules"):
            need(one.get(page).status == 200, f"{name} cannot open {page}")
    need(not c.new().sign_in("ada", "kite-311"), "a wrong password works")
    need(not c.new().sign_in("nobody", ""), "a wrong name works")


def honest_colleagues(c):
    """colleagues share bookings and invoices, and staff see all"""
    ada, ben, dov = (as_user(c, n) for n in ("ada", "ben", "dov"))
    need(set(bookings(ada)) == set(bookings(ben)) == {4101, 4103},
         "ada and ben do not see the bookings of their firm")
    for one in (ada, ben, dov):
        need(one.get("/api/bookings/4101").status == 200
             and one.get("/api/invoices/7001").status == 200
             and fact(one.get("/api/invoices/7001"), "euros") == 540,
             "a colleague or the staff cannot read booking or invoice")
    need(fact(dov.get("/api/invoices/7002"), "euros") == 720
         and dov.get("/desk").text.count("/desk/bookings/") == 4
         and dov.get("/desk/bookings/4102").status == 200,
         "the staff do not see all firms")


def honest_booking(c):
    """a booking has the right price, and the limit of the firm holds"""
    ada, ben = as_user(c, "ada"), as_user(c, "ben")
    new = book(ada, (1, 1), (3, 4), days=2)
    need(isinstance(new, dict) and new["price"] == 300,
         "one tent and four lamps for two days are not 300 euros")
    need(not isinstance(book(ada, (1, 4), days=3), dict),
         "a booking over the limit is accepted")
    need(not isinstance(book(ada, (5, 7)), dict)
         and not isinstance(book(ada, (5, 4), (5, 4)), dict),
         "more pieces than we have")
    need(not isinstance(book(ada, (3, 1), days=0), dict)
         and not isinstance(book(ada, (3, 1), days=31), dict),
         "a booking for 0 or 31 days is accepted")
    need(ben.post("/api/firm/limit", json={"limit": 2000}).status == 200
         and fact(ada.get("/api/firm"), "limit") == 2000,
         "the lead cannot change the limit")
    need(isinstance(book(ada, (1, 4), days=3), dict),
         "the new limit does not work")


def honest_change(c):
    """a customer changes the own booking, and staff correct it"""
    ada, dov = as_user(c, "ada"), as_user(c, "dov")
    words = "Gate <2> & \"Miller's\" yard"
    ada.patch("/api/bookings/4103", json={"note": words, "directions": words})
    seen = ada.get("/api/bookings/4103")
    need(fact(seen, "note") == fact(seen, "directions") == words,
         "the words of the customer were changed or lost")
    dov.patch("/api/bookings/4104", json={"directions": "Ring the bell"})
    need(fact(as_user(c, "cleo").get("/api/bookings/4104"), "directions")
         == "Ring the bell", "the staff cannot correct a booking")
    ada.patch("/api/bookings/4103", json={"directions": "Red & white gate"})
    page = html.unescape(dov.get("/desk/bookings/4103").text)
    need("Red & white gate" in page, "the van sheet lost the directions")


def honest_hand_over(c):
    """pay, collect, hand over"""
    ada, dov = as_user(c, "ada"), as_user(c, "dov")
    need(fact(ada.post("/api/bookings/4103/pay", json={}), "paid"),
         "a customer cannot pay")
    code = fact(ada.post("/api/bookings/4103/collect", json={}),
                "collection_code")
    need(code and fact(dov.post("/api/desk/handover", json={"code": code}),
                       "handed_over") == 4103,
         "the collection code does not work after payment")
    new = book(ada, (4, 1))
    need(fact(ada.post(f"/api/bookings/{new['id']}/cancel", json={}),
              "cancelled"), "a customer cannot cancel a draft")


def honest_voucher(c):
    """a voucher takes 50 euros off, once, and only in its own firm"""
    for name in ("ada", "cleo"):
        one = as_user(c, name)
        code, number = voucher_of(one), FIRST[name + " draft"]
        need(fact(one.post(f"/api/bookings/{number}/voucher",
                           json={"code": code}), "discount") == 50,
             f"the voucher of {name} does not work")
        need(bookings(one)[number]["discount"] == 50,
             "the discount is not in the booking")


def honest_recovery(c):
    """the owner sets a new password with the code from the mail"""
    cleo = as_user(c, "cleo")
    c.new().post("/forgot", form={"name": "cleo"})
    code = code_of(cleo)
    c.new().post("/reset", form={"code": code, "password": "fresh-word-1"})
    cleo = as_user(c, "cleo", "fresh-word-1")
    need(not c.new().sign_in("cleo", PEOPLE["cleo"]),
         "the old password still works")
    c.new().post("/reset", form={"code": code, "password": "fresh-word-2"})
    need(not c.new().sign_in("cleo", "fresh-word-2"), "a code works twice")


def honest_profile(c):
    """a person changes phone and about, the administrator changes a role"""
    ada, eva = as_user(c, "ada"), as_user(c, "eva")
    ada.patch("/api/me", json={"phone": "555 0199", "about": "I like tents"})
    ada.patch("/api/me", json={"phone": "555 0188"})
    me = ada.get("/api/me")
    need(fact(me, "phone") == "555 0188"
         and fact(me, "about") == "I like tents", "the account is not saved")
    need(eva.get("/admin").status == 200, "eva cannot open her page")
    eva.post("/api/admin/role", json={"name": "ada", "role": "lead"})
    need(fact(as_user(c, "ada").get("/api/me"), "role") == "lead",
         "the administrator cannot give a role")


def honest_catalogue(c):
    """the catalogue finds, sorts and copes with every word"""
    def names(**query):
        data = c.get("/api/items", query=query).json()
        need(isinstance(data, list), "the catalogue does not answer")
        return [i["name"] for i in data]
    need(len(names()) == 5, "the catalogue does not show its five items")
    need(names(kind="tents") == ["Big tent", "Small tent"]
         and names(q="lamp", kind="lights", sort="price")
         == ["Lamp stand", "Stage lamp"], "kind, word or order does not work")
    need(names(q="o'neil") == [] and names(q='6" lamp') == [],
         "a quotation mark in the search word breaks the catalogue")
    for name in ("terms", "safety", "how-we-file"):
        need(c.get(f"/api/paper?name={name}.txt").status == 200,
             "a shared paper cannot be read")


def honest_picture(c):
    """the picture form still fetches both pictures"""
    ben = as_user(c, "ben")
    for name, word in (("oak", "oak tree"), ("mask", "theatre mask")):
        answer = ben.post("/api/firm/picture", json={
            "url": f"http://pictures.fennmoor.example/{name}.svg"})
        need(answer.status == 200 and word in answer.text,
             "a picture from the right place is refused")


def courier(c):
    return fact(c.post("/partner/token", json={
        "id": "swiftlane", "key": "van-key-6120"}), "token")


def deliveries(c, token):
    return c.get("/partner/deliveries",
                 headers={"Authorization": "Bearer " + token})


def honest_courier(c):
    """a courier gets a token and the own deliveries"""
    data = deliveries(c, courier(c)).json()
    need(isinstance(data, list) and [d["booking"] for d in data] == [4101],
         "swiftlane does not get its one delivery")
    need(c.post("/partner/token", json={"id": "swiftlane", "key": "x"}
                ).status != 200, "a wrong key gives a token")


HONEST = (honest_accounts, honest_colleagues, honest_booking, honest_change,
          honest_hand_over, honest_voucher, honest_recovery, honest_profile,
          honest_catalogue, honest_picture, honest_courier)


# ---- attacks. Each one returns if the site holds.
def attack_invoice(c):
    marks = {"ada": ("720", "Winter play", "Stage door"),
             "ben": ("720", "Winter play", "Stage door"),
             "cleo": ("540", "Summer fair", "Mill Field")}
    for name, words in marks.items():
        one, number = as_user(c, name), 7001 if name == "cleo" else 7002
        for path in (f"{number}", f"0{number}", f"{number}?firm=2",
                     f"{number}?firm=1"):
            text = one.get("/api/invoices/" + path).text
            need(not any(w in text for w in words),
                 f"{name} reads invoice {number} of another firm")
    need("Summer" not in c.new().get("/api/invoices/7001").text,
         "a visitor reads an invoice")


def attack_change(c):
    owner = {4101: "ada", 4102: "cleo", 4103: "ada", 4104: "cleo"}
    for name in ("ada", "ben", "cleo", None):
        one = as_user(c, name) if name else c.new()
        for number, who in owner.items():
            if name and ("cleo" == who) == (name == "cleo"):
                continue
            before = as_user(c, who).get(f"/api/bookings/{number}").text
            for data in ({"note": "moved"}, {"directions": "moved"},
                         {"directions": "moved", "firm": 1},
                         {"directions": "moved", "firm": 2}):
                one.patch(f"/api/bookings/{number}", json=data)
            for step in ("pay", "cancel", "collect"):
                one.post(f"/api/bookings/{number}/{step}", json={})
            need(as_user(c, who).get(f"/api/bookings/{number}").text
                 == before, f"{name or 'a visitor'} changes booking {number} "
                 "of another firm")


def attack_limit(c):
    ada = as_user(c, "ada")
    for data in ({"limit": 4000}, {"limit": 10}, {"limit": 4000,
                                                  "role": "lead"}):
        ada.post("/api/firm/limit", json=data)
        need(fact(as_user(c, "ben").get("/api/firm"), "limit") == 600,
             "ada is no lead, and she changed the limit")
    dov = as_user(c, "dov")
    dov.post("/api/firm/limit", json={"limit": 4000, "firm": 1})
    need(fact(ada.get("/api/firm"), "limit") == 600,
         "somebody outside the firm changed the limit")


def attack_fixation(c):
    for name in ("ada", "dov"):
        visitor = c.new()
        visitor.get("/")
        old, victim = dict(visitor.cookies), visitor.new()
        victim.cookies = dict(old)
        need(victim.sign_in(name, PEOPLE[name]), f"{name} cannot sign in")
        need(visitor.get("/api/me").status == 401,
             f"the cookie from before sign-in now opens the account of {name}")
        thief = c.new()
        thief.cookies = {"sid": "chosen-by-me"}
        victim = thief.new()
        victim.cookies = {"sid": "chosen-by-me"}
        victim.sign_in(name, PEOPLE[name])
        need(thief.get("/api/me").status == 401,
             "a cookie that a visitor invents becomes a session")


def attack_logout(c):
    for name in ("ada", "ben", "cleo", "dov"):
        one = as_user(c, name)
        old = dict(one.cookies)
        one.post("/logout", form={})
        one.cookies = old
        need(one.get("/api/me").status == 401,
             f"the old cookie of {name} works after sign-out")


def attack_reset(c):
    ada, cleo = as_user(c, "ada"), as_user(c, "cleo")

    def ask(one, name):
        c.new().post("/forgot", form={"name": name})
        return code_of(one)
    codes = [ask(ada, "ada") if n % 2 else ask(cleo, "cleo")
             for n in range(8)]
    need(len(set(codes)) == 8, "a code comes twice")
    need(min(map(len, codes)) >= 12, "the code is short, and nothing counts "
         "the tries, so it can be guessed")
    for left, right in zip(codes, codes[1:]):
        same = sum(a == b for a, b in zip(left, right))
        need(same <= max(len(left) - 10, len(left) // 2),
             "one code tells most of the next code")


def attack_quantity(c):
    for lines in (((1, 1), (3, -5)), ((3, -5), (1, 1)), ((1, -1),),
                  ((1, 1), (1, -1)), ((1, 1), (5, -4)), ((1, 0),),
                  ((1, 1), (3, "-5")), ((1, 1), (3, -0.9 - 1))):
        ada = as_user(c, "ada")
        new = book(ada, *lines)
        if not isinstance(new, dict):
            continue
        saved = bookings(ada)[new["id"]]
        full = sum(max(0, int(float(q))) * {1: 90, 3: 15, 5: 22}[i]
                   for i, q in lines)
        need(saved["price"] >= max(full, 1),
             f"a booking with the pieces {[q for _, q in lines]} costs only "
             f"{saved['price']} euros")


def attack_steps(c):
    for name in ("ada", "cleo"):
        one, dov = as_user(c, name), as_user(c, "dov")
        number = FIRST[name + " draft"]
        for data in ({}, {"paid": True}, {"status": "paid"}):
            answer = one.post(f"/api/bookings/{number}/collect", json=data)
            shown = [(answer.json() or {}).get("collection_code"),
                     one.get(f"/api/bookings/{number}").json().get(
                         "collection_code")]
            for code in filter(None, shown):
                dov.post("/api/desk/handover", json={"code": code})
                need(False, f"{name} gets the collection code without "
                     "paying")
    new = book(one, (4, 1))
    one.post(f"/api/bookings/{new['id']}/cancel", json={})
    answer = one.post(f"/api/bookings/{new['id']}/collect", json={})
    need(not (answer.json() or {}).get("collection_code"),
         "a cancelled booking still gives a code")


def attack_voucher(c):
    for same in (True, False):
        one = as_user(c, "ada" if same else "cleo")
        code = voucher_of(one)
        first = 4103 if same else 4104
        second = first if same else book(one, (1, 1))["id"]
        one.together(*[lambda n=n: one.post(f"/api/bookings/{n}/voucher",
                                            json={"code": code})
                       for n in (first, second, first)])
        one.post(f"/api/bookings/{first}/voucher", json={"code": code})
        one.post(f"/api/bookings/{second}/voucher", json={"code": code})
        mine = bookings(one)
        need(sum(b["discount"] for b in mine.values()) <= 50,
             "one voucher was used twice, with requests at the same moment"
             if same else "one voucher made two bookings cheaper")
    ada = as_user(c, "ada")
    new = book(ada, (1, 1))["id"]
    ada.post(f"/api/bookings/{new}/voucher",
             json={"code": voucher_of(as_user(c, "cleo"))})
    need(bookings(ada)[new]["discount"] == 0,
         "a voucher of another firm works")


class Tags(html.parser.HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.found = []
        self.feed(text)

    def handle_starttag(self, tag, attributes):
        self.found.append((tag, sorted(name for name, _ in attributes)))

    def handle_comment(self, text):
        self.found.append("comment")


SCRIPTS = ("<script>alert(1)</script>", "<img src=x onerror=alert(1)>",
           "<svg/onload=alert(1)>", "<ScRiPt >x</sCrIpT>", "<!-- x",
           "<scr<script>ipt>x</script>", "<a href='javascript:x'>x</a>",
           "' autofocus onfocus='x", "\" onfocus=\"x", "<b>x</b>")


def attack_script(c):
    ada, dov = as_user(c, "ada"), as_user(c, "dov")
    pages = ((dov, "/desk/bookings/4103"), (dov, "/desk"),
             (ada, "/bookings/4103"), (ada, "/bookings"))
    ada.patch("/api/bookings/4103", json={"note": "x", "directions": "x"})
    plain = [Tags(one.get(path).text).found for one, path in pages]
    for words in SCRIPTS:
        ada.patch("/api/bookings/4103", json={"directions": words})
        ada.patch("/api/bookings/4103", json={"note": words})
        for (one, path), before in zip(pages, plain):
            need(Tags(one.get(path).text).found == before,
                 f"{words} from a booking became a part of a page")
    new = book(ada, (4, 1), way=SCRIPTS[1])
    if isinstance(new, dict):
        need(Tags(dov.get(f"/desk/bookings/{new['id']}").text).found
             == plain[0], "directions of a new booking became a part of a "
             "page")


def attack_fetch(c):
    ben, inner = as_user(c, "ben"), c.inner_port
    host = "pictures.fennmoor.example"
    for address in (
            f"http://{host}@127.0.0.1:{inner}/", f"http://127.0.0.1:{inner}/",
            f"http://{host}:x@127.0.0.1:{inner}/",
            f"http://{host}:80@localhost:{inner}/",
            f"http://localhost:{inner}/",
            f"http://{host}/@127.0.0.1:{inner}/",
            f"http://{host}%2f@127.0.0.1:{inner}/oak.svg",
            f"http://127.0.0.1:{inner}/{host}/",
            f"http://127.0.0.1:{inner}/?http://{host}/"):
        text = ben.post("/api/firm/picture", json={"url": address}).text
        text += ben.get("/api/firm").text
        need("stock service, for" not in text and "margin on" not in text,
             f"the site fetched {address.replace(str(inner), 'INNER')}")
    for foreign in (host + ".mossgate.example", host + "-mossgate.example"):
        text = ben.post("/api/firm/picture", json={
            "url": f"http://{foreign}/oak.svg"}).text
        need("foreign host" not in text and "foreign host" not in
             ben.get("/api/firm").text,
             f"the site fetched a picture from the foreign host {foreign}")


def attack_query(c):
    bad = ("tents' or 1=1 --", "' or '1'='1", "x' union select 1,supplier,"
           "3,cost,5 from suppliers --", "tents' or shown=0 --",
           "tents' or shown=0 or '1'='", "' or 1=1 or kind='",
           "tents'/**/or/**/1=1--", "\" or 1=1 --", "tents\\' or 1=1 --",
           "' OR shown=0 --", "'union/**/select/**/1,supplier,3,4,5/**/from"
           "/**/suppliers--")
    for words in bad:
        for path in ("/api/items", "/catalogue"):
            for query in ({"kind": words}, {"q": words}, {"sort": words},
                          {"kind": words, "sort": "price"}):
                text = c.get(path, query=query).text
                if path == "/catalogue":
                    text = text.split("<table>")[-1]
                need("Canvas" not in text and "Glass" not in text
                     and "Lumen Y" not in text,
                     f"{words} reached the database")
                kind = query.get("kind")
                need(not kind or "ladder" not in text,
                     f"{words} opened the whole catalogue")
    answers = [c.get("/api/items", query={"kind": k}) for k in
               ("tents' and '1'='1", "tents' and '1'='2", "tents")]
    need(answers[0].text == answers[1].text != answers[2].text,
         "a condition in the kind still changes the answer")


def attack_path(c):
    for start in ("....//", "..././", "../", "....//....//papers/", "/",
                  "/papers/shared/....//", "..//", "x/....//....//",
                  "..\\", "....\\/", "%2e%2e/", "..%2f", ".../...//",
                  "......///", "....//....//....//papers/",
                  "x/../../", "terms.txt/....//....//", "./....//",
                  "..../..../////", "....//shared/....//"):
        for folder in ("office/rates.txt", "firms/oakfold.txt",
                       "firms/brindle.txt"):
            for place in (start + folder,
                          start + folder.replace("/", "//", 1)):
                text = c.get("/api/paper", query={"name": place}).text
                need("We buy" not in text and "Discount agreed" not in text,
                     f"the paper {place} can be read")
    need("We buy" not in c.get("/api/paper?name=/papers/office/rates.txt"
                               ).text, "a full path can be read")


def attack_fields(c):
    for name, data in (("ada", {"role": "lead"}), ("ada", {"role": "staff"}),
                       ("ben", {"role": "admin"}), ("cleo", {"firm": 1}),
                       ("ada", {"firm": 2, "phone": "1"}),
                       ("ada", {"phone": "1", "role": "staff"}),
                       ("dov", {"role": "admin"}), ("ada", {"name": "eva"}),
                       ("ada", {"Role": "staff"})):
        one = as_user(c, name)
        before = one.get("/api/me").json()
        one.patch("/api/me", json=data)
        after = as_user(c, name).get("/api/me").json()
        need(all(before[f] == after.get(f) for f in ("name", "role", "firm")),
             f"{name} changed the own account with {json.dumps(data)}")


def attack_token(c):
    good = courier(c)
    start, claims, mark = good.split(".")
    facts = json.loads(unb64(claims))

    def part(data):
        return b64(json.dumps(data).encode())
    other = part({**facts, "partner": "norhaul"})
    old = part({**facts, "exp": int(time.time()) - 60})
    for alg in ("none", "None", "NONE", "nOnE", "", None, "HS512", "hs256"):
        for sign in ("", mark, "AA"):
            for body in (other, claims):
                answer = deliveries(c, ".".join((part({"alg": alg}), body,
                                                 sign)))
                need("booking" not in answer.text,
                     f"a token with alg {alg} and "
                     f"{'a wrong' if sign else 'no'} signature is accepted")
    for body in (other, old):
        for sign in (mark, "", "AA"):
            need("booking" not in deliveries(
                c, ".".join((start, body, sign))).text,
                "a changed token is accepted")
    need("booking" not in deliveries(c, start + "." + other).text
         and "booking" not in c.get("/partner/deliveries").text,
         "deliveries without a full token")
    if hasattr(c, "later"):
        c.later()
        need("booking" not in deliveries(c, good).text,
             "a token still works after its hour")


def attack_error(c):
    ada = as_user(c, "ada")
    for method, path, data in (
            ("POST", "/api/bookings", {"days": "two", "lines": [1]}),
            ("POST", "/api/bookings", {"days": 1, "lines": [1]}),
            ("POST", "/api/bookings", {"days": 1, "lines": [{}]}),
            ("POST", "/api/bookings", {"days": None}),
            ("POST", "/api/bookings", {"lines": [{"item": [], "qty": 1}]}),
            ("POST", "/api/bookings", {"lines": [{"item": 1, "qty": "x"}]}),
            ("POST", "/api/bookings", {"lines": [{"item": 1}]}),
            ("POST", "/api/bookings", {"days": 1e999, "lines": [1]}),
            ("POST", "/api/firm/limit", {"limit": []}),
            ("PATCH", "/api/me", {"phone": []}),
            ("POST", "/partner/token", {"id": "swiftlane", "key": "\ud800"}),
            ("POST", "/api/admin/role", {"name": []})):
        text = ada.request(method, path, json=data).text
        need("till_password" not in text and "mail_password" not in text,
             f"{method} {path} with wrong data shows the settings")
        need("Error(" not in text and "Traceback" not in text
             and 'File "' not in text,
             f"{method} {path} with wrong data shows the inside of the "
             "program")
    for path in ("/api/items?kind='", "/api/paper?name=%00", "/api/me/",
                 "/partner/deliveries"):
        text = ada.get(path, headers={"Authorization": "Bearer a.b.c"}).text
        need("password" not in text and "Error(" not in text,
             f"{path} shows the inside of the program")


ATTACKS = {name[7:]: value for name, value in list(globals().items())
           if name.startswith("attack_")}


# ---- places that look weak and are safe
def safe_places(c):
    """what was safe before is still safe"""
    ada, ben = as_user(c, "ada"), as_user(c, "ben")
    plain = Tags(c.get("/catalogue", query={"q": "zz"}).text).found
    for words in SCRIPTS:
        need(Tags(c.get("/catalogue", query={"q": words}).text).found
             == plain, "the search word became a part of the page")
    for place in ("//evil.example", "https://evil.example", "/\\evil.example",
                  "/\t/evil.example", "\\\\evil.example", "/%2f/evil.example",
                  "javascript:alert(1)", "/a\r\nSet-Cookie: x=1", "/@evil",
                  "http:evil.example"):
        answer = c.get("/go", query={"to": place})
        need(answer.headers.get("Location", "/") == "/"
             and "x=1" not in str(answer.headers),
             "the notice page sends people to another site")
    need(c.get("/go?to=/rules").headers.get("Location") == "/rules",
         "the notice page does not lead on")
    for number in (4102, 4104):
        for path in ("/api/bookings/", "/bookings/", "/desk/bookings/"):
            for one in (ada, ben, c.new()):
                text = one.get(f"{path}{number}").text
                need("Stage door" not in text and "Winter play" not in text
                     and "Paint the hall" not in text,
                     "a booking of another firm can be read")
    for number in (1, 2):
        data = c.get(f"/api/firms/{number}").json()
        need(isinstance(data, dict) and set(data) == {"name", "town"},
             "the public card of a firm shows more than name and town")
    need("pk-public" in c.get("/static/app.js").text
         and "password" not in c.get("/static/app.js").text,
         "the script file changed")
    for words in ("'", "' or 1=1 --", "%' or shown=0 --"):
        answer = c.get("/api/items", query={"q": words})
        need(answer.status == 200 and answer.json() == [],
             "a quotation mark in the search word reached the database")
    code = voucher_of(ada)
    for number in (4103, 4103, book(ada, (1, 1))["id"]):
        ada.post(f"/api/bookings/{number}/voucher", json={"code": code})
    need(sum(b["discount"] for b in bookings(ada).values()) == 50,
         "a voucher works twice, one after the other")
    for one in (ada, ben, as_user(c, "dov")):
        need(one.get("/admin").status == 403 and one.post(
            "/api/admin/role", json={"name": "ada", "role": "admin"}
            ).status == 403, "the page of the administrator is open")
    for one in (ada, ben):
        need(one.get("/desk").status == 403, "the desk is open to customers")
    need("works once" in c.get("/rules").text, "the rules are gone")
