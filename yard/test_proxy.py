"""Marks your four tools for a recording of a proxy.

    mkdir -p work && cp yard/proxy_lab.py work/proxy_lab.py
    python3 -m yard.test_proxy                      marks your copy
    python3 -m yard.test_proxy another/file.py      marks another file

It needs no proxy and sends nothing. It uses the recording in
yard/results/proxy-flows.txt and small ones with new values in each run.
Every rule is in yard/PROXY.md. Reading this file shows you the tests,
so try the functions first.
"""
import copy
import importlib.util
import json
import pathlib
import re
import secrets
import sys
import urllib.parse

RECORDING = pathlib.Path(__file__).parent / "results" / "proxy-flows.txt"
FORM = "application/x-www-form-urlencoded"
LABEL = re.compile(r"REMOVED-[0-9]+")
HOST = "http://127.0.0.1:8088"


class Fault(Exception):
    """What the marker tells the reader."""


def forms(secret):
    """The ways to write a secret that the guide names."""
    return [secret, urllib.parse.quote(secret, safe=""),
            urllib.parse.quote_plus(secret), json.dumps(secret)[1:-1],
            json.dumps(secret, ensure_ascii=False)[1:-1]]


def strings(thing):
    """Each text in a recording. JSON in a body is opened as well."""
    if isinstance(thing, str):
        yield thing
        if thing[:1] in ("{", "["):
            try:
                yield from strings(json.loads(thing))
            except ValueError:
                pass
    elif isinstance(thing, (list, dict)):
        for part in thing.values() if isinstance(thing, dict) else thing:
            yield from strings(part)


def need(good, message):
    if not good:
        raise Fault(message)


def flow(number=1, path="/orders", ask=(), body="", status=200, answer=(),
         text="", method="GET"):
    """Build one flow."""
    return {"id": number, "method": method, "url": HOST + path,
            "request_headers": [["Host", "127.0.0.1:8088"],
                                *[list(h) for h in ask]],
            "request_body": body, "status": status,
            "response_headers": None if answer is None
            else [list(h) for h in answer],
            "response_body": text}


def cookies(headers):
    """All cookies of a request, in order, as pairs."""
    pairs = []
    for name, value in headers:
        if name.lower() == "cookie":
            for part in value.split(";"):
                if part.strip():
                    key, _, content = part.partition("=")
                    pairs.append((key.strip(), content.strip()))
    return pairs


def others(headers):
    return [list(h) for h in headers if h[0].lower() != "cookie"]


def kind_of(headers):
    return "".join(v for n, v in headers or ()
                   if n.lower() == "content-type").lower()


def body_parts(body, headers):
    """Read a form or JSON, so that only the content is compared."""
    if body and FORM in kind_of(headers):
        return urllib.parse.parse_qsl(body, keep_blank_values=True)
    if body and "json" in kind_of(headers):
        try:
            return json.loads(body)
        except ValueError:
            return "broken JSON: " + body
    return body


def header_parts(headers):
    if headers is None:
        return None
    return [[n, [p.strip() for p in v.split(";")]
             if n.lower() in ("cookie", "set-cookie") else v]
            for n, v in headers]


def content(one):
    """A flow without differences that have no meaning."""
    url = urllib.parse.urlsplit(one["url"])
    return {**one,
            "url": [url.scheme, url.netloc, url.path, url.fragment,
                    urllib.parse.parse_qsl(url.query,
                                           keep_blank_values=True)],
            "request_headers": header_parts(one["request_headers"]),
            "response_headers": header_parts(one["response_headers"]),
            "request_body": body_parts(one["request_body"],
                                       one["request_headers"]),
            "response_body": body_parts(one["response_body"],
                                        one["response_headers"])}


class Marker:
    def __init__(self, module):
        self.module = module
        self.recording = json.loads(RECORDING.read_text("utf-8"))

    # ---- calls
    def call(self, name, *values):
        """Call a function of the learner, and check its input after it."""
        before = copy.deepcopy(values)
        try:
            return getattr(self.module, name)(*values)
        except NotImplementedError:
            raise Fault("not written yet") from None
        finally:
            need(values == before, "the function changed its input")

    def refuses(self, why, name, *values):
        try:
            self.call(name, *values)
        except ValueError:
            return
        raise Fault(f"no ValueError, although {why}")

    def ids(self, flows, right, why, name="sid"):
        found = self.call("with_session", flows, name)
        need(isinstance(found, list), "the result is not a list")
        need(found == right, f"{why}: {found}, and not {right}")

    def swap(self, one, name="sid", value=None):
        value = value or secrets.token_hex(8)
        new = self.call("swap_session", one, name, value)
        need(isinstance(new, dict), "the result is not a flow")
        need(set(new) == set(one), "the keys of the flow changed")
        return new, value

    def says(self, right, why, own, other, marks, name="sid"):
        found = self.call("crossed", own, other, name, marks)
        need(found is right, f"{why}: {found!r}, and not {right}")

    def cleaned(self, flows, names):
        new = self.call("clean", flows, names)
        need(isinstance(new, list) and len(new) == len(flows),
             "the number of flows changed")
        try:
            return json.loads(json.dumps(new))
        except (TypeError, ValueError):
            raise Fault("the result cannot be written as JSON") from None

    def gone(self, flows, names, *values):
        """Clean, and check that these values are in no form in it."""
        new = self.cleaned(flows, names)
        for value in values:
            for form in forms(value):
                need(not any(form in text for text in strings(new)),
                     f"{form!r} is still in the copy")
        return new

    def same_but(self, flows, new, labels):
        """Compare all the rest. `labels` maps each secret to its label."""
        table = {form: label for secret, label in labels.items()
                 for form in forms(secret)}
        rule = re.compile("|".join(map(re.escape, sorted(
            table, key=len, reverse=True))) or "(?!)")

        def swap(text):                 # one round, so labels stay whole
            return rule.sub(lambda m: table[m[0]], text)

        def walk(thing):
            if isinstance(thing, str):
                return swap(thing)
            if isinstance(thing, list):
                return [walk(x) for x in thing]
            return thing
        for old, one in zip(flows, new):
            need(isinstance(one, dict) and set(one) == set(old),
                 "the keys of a flow changed")
            right = {k: walk(v) for k, v in old.items()}
            need([n for n, _ in one["request_headers"]]
                 == [n for n, _ in right["request_headers"]],
                 "a request header is missing, new or in another place")
            a, b = content(right), content(one)
            for key in right:
                need(a[key] == b[key], f"{key} of flow {old['id']} should be "
                     f"{a[key]!r}, and is {b[key]!r}")

    def label(self, new, number, place, pattern):
        """Read the label that stands in one place of a clean copy."""
        text = new[number][place]
        if isinstance(text, list):
            text = "\n".join(f"{n}: {v}" for n, v in text)
        found = re.search(pattern, text or "")
        need(found, f"no label in {place}: {text!r}")
        need(LABEL.fullmatch(found[1]),
             f"{found[1]!r} is not a label such as REMOVED-1")
        return found[1]

    # ---- with_session
    def session_recording(self):
        """finds the requests with a session in the real recording"""
        right = [f["id"] for f in self.recording
                 if "sid" in dict(cookies(f["request_headers"]))]
        self.ids(self.recording, right, "the recording")
        self.ids([], [], "an empty recording")

    def session_order(self):
        """keeps the order of the recording, and uses the ids in it"""
        flows = [flow(n, ask=[("Cookie", "sid=a1b2")]) for n in (7, 3, 12)]
        self.ids(flows, [7, 3, 12], "ids 7, 3 and 12")

    def session_letters(self):
        """header name in any letters, cookie name in exact letters"""
        self.ids([flow(1, ask=[("cookie", "sid=a1")]),
                  flow(2, ask=[("COOKIE", "sid=a1")]),
                  flow(3, ask=[("Cookie", "SID=a1")])], [1, 2],
                 "cookie, COOKIE and a cookie called SID")

    def session_names(self):
        """the whole name counts: not mysid, sid2 or a value with sid="""
        self.ids([flow(1, ask=[("Cookie", "mysid=a1")]),
                  flow(2, ask=[("Cookie", "sid2=a1; sid_old=b2")]),
                  flow(3, ask=[("Cookie", "last=sid=a1")]),
                  flow(4, ask=[("Cookie", "theme=blue; sid=a1; x=1")]),
                  flow(5, ask=[("Cookie", "theme=blue;sid=a1")])], [4, 5],
                 "names that look like sid")
        self.ids([flow(1, ask=[("Cookie", "sid=a1")]),
                  flow(2, ask=[("Cookie", "token=a1")])], [2],
                 "a cookie called token", "token")

    def session_twice(self):
        """a second Cookie header counts too, and an id comes once"""
        self.ids([flow(1, ask=[("Cookie", "theme=blue"),
                               ("Cookie", "sid=a1")]),
                  flow(2, ask=[("Cookie", "sid=a1"),
                               ("Cookie", "theme=blue")]),
                  flow(3, ask=[("Cookie", "sid=a1"),
                               ("Cookie", "sid=a1")])], [1, 2, 3],
                 "two Cookie headers")

    def session_empty(self):
        """a cookie without a value is no session"""
        self.ids([flow(1, ask=[("Cookie", "sid=")]),
                  flow(2, ask=[("Cookie", "sid=; theme=blue")]),
                  flow(3, ask=[("Cookie", "sid")]),
                  flow(4, ask=[("Cookie", "sid=a1==")])], [4],
                 "empty cookies")

    def session_elsewhere(self):
        """only the Cookie header counts, no other place"""
        self.ids([flow(1, answer=[("Set-Cookie", "sid=a1; Path=/")]),
                  flow(2, "/orders?sid=a1"), flow(3, body="sid=a1"),
                  flow(4, ask=[("Referer", HOST + "/?sid=a1")]),
                  flow(5, ask=[("X-Cookie", "sid=a1")]),
                  flow(6, ask=[("Cookie", "sid=a1")], status=None,
                       answer=None, text=None)], [6],
                 "sid in other places")

    # ---- swap_session
    def swap_value(self):
        """puts the new session in, in the real recording too"""
        for one in self.recording:
            old = dict(cookies(one["request_headers"])).get("sid")
            if old:
                new, value = self.swap(one)
                need(cookies(new["request_headers"]) == [("sid", value)],
                     "the new session is not in the request")
        new, value = self.swap(flow(ask=[("cookie", "SID=x1; token=a1==")]),
                               "token")
        need(cookies(new["request_headers"])
             == [("SID", "x1"), ("token", value)],
             "the cookie token with the value a1== was not swapped well")

    def swap_rest(self):
        """changes nothing else in the request"""
        one = flow(5, "/pay?sid=old1&n=2", [
            ("Accept", "*/*"), ("Cookie", "theme=blue; sid=old1; mysid=old1"),
            ("Referer", HOST + "/?sid=old1"), ("Cookie", "lang=en")],
            "sid=old1", method="POST")
        new, value = self.swap(one)
        need(cookies(new["request_headers"])
             == [("theme", "blue"), ("sid", value), ("mysid", "old1"),
                 ("lang", "en")], "the other cookies changed: "
             f"{cookies(new['request_headers'])}")
        need(others(new["request_headers"]) == others(one["request_headers"]),
             "another header changed")
        for key in ("id", "method", "url", "request_body"):
            need(new[key] == one[key], f"{key} changed")

    def swap_twice(self):
        """changes each cookie of this name, if there are several"""
        new, value = self.swap(flow(ask=[("Cookie", "sid=old1; sid=old2"),
                                         ("Cookie", "sid=old3")]))
        need([v for _, v in cookies(new["request_headers"])] == [value] * 3,
             "an old session is still in the request")

    def swap_answer(self):
        """removes the old answer: status, headers and body are None"""
        new, _ = self.swap(flow(ask=[("Cookie", "sid=old1")], text="x",
                                answer=[("Server", "x")]))
        need(new["status"] is None and new["response_headers"] is None
             and new["response_body"] is None,
             "the answer to the old request is still there")

    def swap_visitor(self):
        """ValueError if the request has no session"""
        for ask in ((), [("Cookie", "theme=blue; mysid=a1")],
                    [("Cookie", "sid=")]):
            self.refuses(f"the headers are {list(ask)}", "swap_session",
                         flow(ask=ask), "sid", "new1")

    def swap_same(self):
        """ValueError if the new session is the old one"""
        self.refuses("both sessions are old1", "swap_session",
                     flow(ask=[("Cookie", "sid=old1")]), "sid", "old1")

    def swap_bad_value(self):
        """ValueError if the value is empty or has space, tab, ; or new line"""
        for bad in ("", "a b", "a\tb", "a;role=admin",
                    "a\r\nX-Role: admin", "a\nb", "a\rb"):
            self.refuses(f"the new session is {bad!r}", "swap_session",
                         flow(ask=[("Cookie", "sid=old1")]), "sid", bad)

    # ---- crossed
    def pair(self, own_text, other_text, status=200, answer=(), **more):
        """The same request from the owner and from another person."""
        return [flow(1, "/api/orders/1001", [("Cookie", "sid=" + a)],
                     status=s, answer=h, text=t, **more)
                for a, s, h, t in (("own1", 200, (), own_text),
                                   ("oth2", status, answer, other_text))]

    def crossed_recording(self):
        """finds the crossing in the real recording, with status 200"""
        asked = [f for f in self.recording
                 if f["url"].endswith("/api/orders/1001")]
        marks = ["Blue mug", "Harbour Street 4"]
        self.says(True, "nils reads order 1001", asked[0], asked[1], marks)
        self.says(False, "a visitor asks for 1001", asked[0], asked[2],
                  marks)

    def crossed_status(self):
        """the status does not decide: 403 can leak, and 200 can refuse"""
        street = "Mill Lane " + secrets.token_hex(3)
        for status in (302, 403, 404, 500):
            self.says(True, f"status {status} with the data",
                      *self.pair(f"to {street}", f"no! {street}", status),
                      [street])
        self.says(False, "status 200 without the data",
                  *self.pair(f"to {street}", "Not allowed."), [street])
        self.says(False, "an empty body", *self.pair(street, ""), [street])

    def crossed_one_mark(self):
        """one mark in the wrong answer is enough"""
        own = "Ada Berg, Mill Lane 3"
        for text in ("for Ada Berg", "to Mill Lane 3"):
            self.says(True, f"the answer {text!r}", *self.pair(own, text),
                      ["Ada Berg", "Mill Lane 3"])

    def crossed_header(self):
        """the value of a header counts, for both people, not its name"""
        self.says(True, "the mark in Location",
                  *self.pair("for ada.berg", "", 302,
                             [("Location", "/people/ada.berg")]),
                  ["ada.berg"])
        self.says(False, "the mark is only the name of a header",
                  *self.pair("for ada.berg", "", 200,
                             [("X-ada.berg", "no")]), ["ada.berg"])
        own, other = self.pair("", "to Mill Lane 3")
        own["response_headers"] = [["X-Street", "Mill Lane 3"]]
        self.says(True, "the owner has the mark in a header", own, other,
                  ["Mill Lane 3"])

    def crossed_name(self):
        """the session is the cookie `name`, and not always sid"""
        own, other = self.pair("Mill Lane 3", "Mill Lane 3")
        own["request_headers"][1][1] = "sid=x1; token=own1"
        other["request_headers"][1][1] = "sid=x1; token=oth2"
        self.says(True, "different token, same sid", own, other,
                  ["Mill Lane 3"], "token")
        other["request_headers"][1][1] = "sid=x2; token=own1"
        self.refuses("both carry the same token", "crossed", own, other,
                     "token", ["Mill Lane 3"])

    def crossed_json(self):
        """finds a mark that JSON wrote with \\u signs"""
        name = "Zo\u00eb Stra\u00dfe " + secrets.token_hex(2)
        text = json.dumps({"order": [{"to": name}]})
        big = text.replace("00eb", "00EB").replace("00df", "00DF")
        for answer in (text, big):
            self.says(True, f"the answer {answer}",
                      *self.pair(name, answer), [name])
        self.says(True, f"the owner has {text}", *self.pair(text, name),
                  [name])

    def crossed_html(self):
        """finds a mark that HTML wrote with & signs"""
        self.says(True, "the answer <p>Tom &amp; Ada</p>",
                  *self.pair("Tom & Ada", "<p>Tom &amp; Ada</p>", 403),
                  ["Tom & Ada"])
        for text in ("<p>Ada O&#x27;Neil</p>", "<p>Ada O&#39;Neil</p>"):
            self.says(True, f"the answer {text}",
                      *self.pair("Ada O'Neil", text), ["Ada O'Neil"])

    def crossed_visitor(self):
        """the second request may come from a visitor with no session"""
        own, other = self.pair("Mill Lane 3", "Mill Lane 3")
        other["request_headers"] = [["Host", "127.0.0.1:8088"]]
        self.says(True, "a visitor reads it", own, other, ["Mill Lane 3"])

    def crossed_owner(self):
        """ValueError if a mark is missing in the answer to the owner"""
        self.refuses("the owner does not see the data", "crossed",
                     *self.pair("Please sign in", "Not allowed"), "sid",
                     ["Mill Lane 3"])
        self.refuses("the owner sees only one of two marks", "crossed",
                     *self.pair("Ada Berg", "Ada Berg"), "sid",
                     ["Ada Berg", "Mill Lane 3"])

    def crossed_sessions(self):
        """ValueError if both have one session, or the owner has none"""
        own, other = self.pair("Mill Lane 3", "Mill Lane 3")
        other["request_headers"][1][1] = "theme=blue; sid=own1"
        self.refuses("both requests carry one session", "crossed", own,
                     other, "sid", ["Mill Lane 3"])
        own["request_headers"] = own["request_headers"][:1]
        other["request_headers"][1][1] = "sid=oth2"
        self.refuses("the owner has no session", "crossed", own, other,
                     "sid", ["Mill Lane 3"])

    def crossed_requests(self):
        """ValueError if method, address or body of the requests differ"""
        for key, new in (("method", "POST"), ("request_body", "n=1003"),
                         ("url", HOST + "/api/orders/1003")):
            own, other = self.pair("Mill Lane 3", "Mill Lane 3")
            other[key] = new
            self.refuses(f"the requests differ in {key}", "crossed", own,
                         other, "sid", ["Mill Lane 3"])

    def crossed_marks(self):
        """ValueError for no marks, an empty mark, or one in the request"""
        both = self.pair("order 1001, Mill Lane 3", "no order 1001")
        self.refuses("there are no marks", "crossed", *both, "sid", [])
        self.refuses("one mark is empty", "crossed", *both, "sid",
                     ["Mill Lane 3", ""])
        self.refuses("the mark 1001 stands in the address", "crossed",
                     *both, "sid", ["1001"])
        both = self.pair("cup for Ada", "nothing for Ada", method="POST",
                         body="who=Ada")
        self.refuses("the mark Ada stands in the body of the request",
                     "crossed", *both, "sid", ["Ada"])
        both = self.pair("Mill Lane 3", "nothing for Mill Lane 3")
        for one in both:
            one["url"] = HOST + "/find?to=Mill%20Lane%203"
        self.refuses("the address has the mark as Mill%20Lane%203",
                     "crossed", *both, "sid", ["Mill Lane 3"])
        both = self.pair("Ada Berg", "nothing for Ada Berg", method="POST",
                         body="who=Ada+Berg")
        self.refuses("the body has the mark as Ada+Berg", "crossed", *both,
                     "sid", ["Ada Berg"])

    def crossed_missing(self):
        """ValueError if one of the two answers is missing"""
        for n in (0, 1):
            both = self.pair("Mill Lane 3", "Mill Lane 3")
            both[n].update(status=None, response_headers=None,
                           response_body=None)
            self.refuses("an answer is missing", "crossed", *both, "sid",
                         ["Mill Lane 3"])
            both = self.pair("Mill Lane 3", "Mill Lane 3")
            both[n]["status"] = None
            self.refuses("only the status is None", "crossed", *both, "sid",
                         ["Mill Lane 3"])
            both = self.pair("Mill Lane 3", "Mill Lane 3")
            both[n]["response_body"] = None
            self.refuses("nobody could read a body", "crossed", *both, "sid",
                         ["Mill Lane 3"])

    # ---- clean
    def clean_recording(self):
        """cleans the real recording and keeps the proof in it"""
        old = self.recording
        found = {v for f in old for k, v in cookies(f["request_headers"])
                 if k == "sid"}
        new = self.gone(old, {"sid", "password"}, *found, "tulip-41",
                        "anchor-77")
        labels = {}
        for n, one in enumerate(old):
            for _, value in cookies(one["request_headers"]):
                labels[value] = self.label(new, n, "request_headers",
                                           r"(?i)cookie: sid=([^;\n]*)")
            if one["request_body"]:
                word = dict(urllib.parse.parse_qsl(one["request_body"]))
                labels[word["password"]] = self.label(
                    new, n, "request_body", r"password=([^&]*)")
        need(len(set(labels.values())) == len(labels),
             "two different secrets have the same label")
        self.same_but(old, new, labels)

    def clean_cookies(self):
        """removes cookies from Cookie and Set-Cookie, and keeps the rest"""
        a, b = secrets.token_hex(8), secrets.token_urlsafe(9) + "=="
        flows = [flow(1, answer=[
            ("set-cookie", f"sid={a}; Path=/; HttpOnly"),
            ("Set-Cookie", "theme=blue; Path=/")]),
            flow(2, ask=[("cookie", f"theme=blue; SID={b}; mysid=keep")])]
        new = self.gone(flows, {"sid"}, a, b)
        labels = {a: self.label(new, 0, "response_headers",
                                r"sid=([^;\n]*)"),
                  b: self.label(new, 1, "request_headers", r"SID=([^;\n]*)")}
        self.same_but(flows, new, labels)

    def clean_two_headers(self):
        """reads each Cookie and each Set-Cookie header, not only one"""
        a, b, c, d = (secrets.token_hex(8) for _ in range(4))
        flows = [flow(1, ask=[("Cookie", f"sid={a}"),
                              ("Cookie", f"x=1; token={b}")],
                      answer=[("Set-Cookie", f"sid={c}; Path=/"),
                              ("Set-Cookie", f"token={d}; Secure")])]
        new = self.gone(flows, {"sid", "token"}, a, b, c, d)
        self.same_but(flows, new, {
            v: self.label(new, 0, place, name + r"=([^;\n]*)")
            for v, place, name in ((a, "request_headers", "sid"),
                                   (b, "request_headers", "token"),
                                   (c, "response_headers", "sid"),
                                   (d, "response_headers", "token"))})

    def clean_names(self):
        """the letters of `names` do not matter: SID finds sid"""
        a, b, c, d = (secrets.token_hex(8) for _ in range(4))
        flows = [flow(1, f"/x?token={c}", ask=[
            ("Cookie", f"sid={a}"), ("X-Api-Key", d),
            ("Content-Type", FORM)], body=f"password={b}", method="POST")]
        new = self.gone(flows, {"SID", "PassWord", "TOKEN", "X-API-KEY"},
                        a, b, c, d)
        self.same_but(flows, new, {
            a: self.label(new, 0, "request_headers", r"sid=([^;\n]*)"),
            b: self.label(new, 0, "request_body", r"password=([^&]*)"),
            c: self.label(new, 0, "url", r"token=([^&]*)"),
            d: self.label(new, 0, "request_headers", r"X-Api-Key: (.*)")})

    def clean_headers(self):
        """removes a secret header; after Authorization a word may stay"""
        key, api = secrets.token_hex(8), secrets.token_hex(8)
        flows = [flow(1, ask=[("Authorization", f"Bearer {key}"),
                              ("X-Api-Key", api)]),
                 flow(2, text=f"your key is {key}")]
        names = {"authorization", "x-api-key"}
        new = self.gone(flows, names, key, api)
        value = dict(new[0]["request_headers"]).get("Authorization", "")
        if LABEL.fullmatch(value):          # the word went too: also right
            new[0]["request_headers"][1][1] = "Bearer " + value
        labels = {key: self.label(new, 0, "request_headers",
                                  r"Bearer (\S*)"),
                  api: self.label(new, 0, "request_headers",
                                  r"X-Api-Key: (.*)")}
        self.same_but(flows, new, labels)

    def clean_no_space(self):
        """Authorization without a space: the whole value is secret"""
        a = secrets.token_hex(8)
        flows = [flow(1, ask=[("authorization", a)], text=f"key {a}")]
        new = self.gone(flows, {"authorization"}, a)
        self.same_but(flows, new, {a: self.label(
            new, 0, "request_headers", r"authorization: (.*)")})

    def clean_answer_headers(self):
        """removes a secret header of an answer too"""
        a = secrets.token_hex(8)
        flows = [flow(1, answer=[("X-Api-Key", a)], text=f"key {a}")]
        new = self.gone(flows, {"x-api-key"}, a)
        self.same_but(flows, new, {a: self.label(
            new, 0, "response_headers", r"X-Api-Key: (.*)")})

    def clean_forms(self):
        """removes fields of a form and of an address, and keeps others"""
        a, b = "Sun" + secrets.token_hex(4), "Key" + secrets.token_hex(4)
        flows = [flow(1, f"/in?token={b}&page=2&empty=",
                      [("Content-Type", FORM)],
                      f"name=mara&note=&password={a}", method="POST")]
        new = self.gone(flows, {"password", "token"}, a, b)
        self.same_but(flows, new, {
            a: self.label(new, 0, "request_body", r"password=([^&]*)"),
            b: self.label(new, 0, "url", r"token=([^&]*)")})

    def clean_json(self):
        """removes values in JSON at each depth, in both directions"""
        a, b = secrets.token_hex(6), secrets.token_hex(6)
        kind = [("Content-Type", "application/json")]
        flows = [flow(1, ask=kind, body=json.dumps(
                     {"user": {"name": "mara", "password": a}}),
                     answer=kind, method="POST", text=json.dumps(
                     {"ok": True, "list": [{"Token": b, "count": 3,
                                            "none": None}]}))]
        new = self.gone(flows, {"password", "token"}, a, b)
        self.same_but(flows, new, {
            a: self.label(new, 0, "request_body",
                          r'"password": ?"([^"]*)"'),
            b: self.label(new, 0, "response_body", r'"Token": ?"([^"]*)"')})

    def clean_repeated(self):
        """reads each field, if one name comes twice"""
        a, b, c, d = (secrets.token_hex(8) for _ in range(4))
        flows = [flow(1, f"/x?token={a}&token={b}",
                      [("Content-Type", FORM)], f"pin={c}&n=1&pin={d}",
                      method="POST")]
        new = self.gone(flows, {"token", "pin"}, a, b, c, d)
        self.same_but(flows, new, {
            a: self.label(new, 0, "url", r"\?token=([^&]*)"),
            b: self.label(new, 0, "url", r"&token=([^&]*)"),
            c: self.label(new, 0, "request_body", r"^pin=([^&]*)"),
            d: self.label(new, 0, "request_body", r"&pin=([^&]*)")})

    def clean_types(self):
        """reads Content-Type in any letters, and with a charset after it"""
        for name, tail in (("content-type", ""), ("CONTENT-TYPE", ""),
                           ("Content-Type", "; charset=utf-8")):
            for form, js in ((FORM, "application/json"),
                             (FORM.title(), "Application/JSON")):
                a, b = secrets.token_hex(8), secrets.token_hex(8)
                flows = [flow(1, ask=[(name, form + tail)],
                              body=f"password={a}", method="POST",
                              answer=[(name, js + tail)],
                              text=json.dumps({"token": b}))]
                new = self.gone(flows, {"password", "token"}, a, b)
                self.same_but(flows, new, {
                    a: self.label(new, 0, "request_body",
                                  r"password=([^&]*)"),
                    b: self.label(new, 0, "response_body",
                                  r'"token": ?"([^"]*)"')})

    def clean_other_bodies(self):
        """finds no new secrets in a body that is no form and no JSON"""
        text = "how to: name=mara&password=choose-one&x=1"
        flows = [flow(1, ask=[("Content-Type", "text/plain")], body=text,
                      method="POST", text=text),
                 flow(2, body=text, method="POST")]
        self.same_but(flows, self.cleaned(flows, {"password"}), {})

    def clean_broken_json(self):
        """goes on if a body says JSON and is none, is empty or is None"""
        a = secrets.token_hex(8)
        kind = [("Content-Type", "application/json")]
        flows = [flow(1, ask=kind + [("Cookie", f"sid={a}")], body=None,
                      answer=kind, text=None),
                 flow(2, ask=kind, answer=kind, text=f"{{oops {a}"),
                 flow(3, ask=[("Content-Type", FORM)], body=None)]
        new = self.gone(flows, {"sid"}, a)
        self.same_but(flows, new, {a: self.label(
            new, 0, "request_headers", r"sid=([^;\n]*)")})

    def clean_json_signs(self):
        """removes a secret that JSON wrote with \\ signs"""
        a = 'Zo\u00eb"' + secrets.token_hex(3)
        kind = [("Content-Type", "application/json")]
        flows = [flow(1, answer=kind, text=json.dumps({"echo": f"<{a}>"})),
                 flow(2, ask=kind, method="POST",
                      body=json.dumps({"password": a}), answer=kind,
                      text=json.dumps({"echo": a}, ensure_ascii=False))]
        new = self.gone(flows, {"password"}, a)
        self.same_but(flows, new, {a: self.label(
            new, 1, "request_body", r'"password": ?"([^"]*)"')})

    def clean_as_it_stood(self):
        """removes the exact form in which a field had the secret"""
        end = secrets.token_hex(3)
        for raw in (f"sun%7E{end}", f"sun%2f{end}"):
            plain = urllib.parse.unquote(raw)
            for path, body in (("/in", f"password={raw}"),
                               (f"/in?password={raw}", "")):
                flows = [flow(1, ask=[("Referer", f"{HOST}/?s={raw}")]),
                         flow(2, path, [("Content-Type", FORM)], body,
                              method="POST", text=f"wrong: {plain}")]
                new = self.gone(flows, {"password"}, plain)
                need(not any(raw in s for s in strings(new)),
                     f"{raw!r} is still in the copy")
                label = self.label(new, 1, "request_body" if body else "url",
                                   r"password=([^&]*)")
                self.same_but(flows, new, {plain: label, raw: label})

    def clean_short(self):
        """does not damage a label with a short secret such as 1"""
        a = "k" + secrets.token_hex(8)
        flows = [flow(n, ask=[("Cookie", f"sid={v}")], text=f"[{v}]")
                 for n, v in enumerate((a, "1", "MOVE", "D-"), 5)]
        for one in flows:
            one["url"] = "http://portal.example/x"
            one["request_headers"][0][1] = "portal.example"
        new = self.cleaned(flows, {"sid"})
        self.same_but(flows, new, {
            v: self.label(new, n, "request_headers", r"sid=([^;\n]*)")
            for n, v in enumerate((a, "1", "MOVE", "D-"))})

    def clean_fragment(self):
        """keeps the part after # in the address, without known secrets"""
        a = secrets.token_hex(8)
        flows = [flow(1, f"/x?token={a}&n=2#part-{a}")]
        new = self.gone(flows, {"token"}, a)
        self.same_but(flows, new, {a: self.label(
            new, 0, "url", r"token=([^&#]*)")})

    def clean_everywhere(self):
        """removes a known secret from every place, also in earlier flows"""
        a = secrets.token_hex(8)
        flows = [flow(1, f"/share/{a}/list", text=f"<p>debug {a}</p>"),
                 flow(2, ask=[("Referer", f"{HOST}/?s={a}")],
                      answer=[("Location", f"/next/{a}")]),
                 flow(3, ask=[("Cookie", f"sid={a}")], body=f"raw {a} end")]
        new = self.gone(flows, {"sid"}, a)
        self.same_but(flows, new, {a: self.label(
            new, 2, "request_headers", r"sid=([^;\n]*)")})

    def clean_percent(self):
        """removes the plain form and the forms with percent signs"""
        a = f"sun & sea/{secrets.token_hex(3)}+1"
        flows = [flow(1, ask=[("Content-Type", FORM)], method="POST",
                      body=urllib.parse.urlencode({"name": "mara",
                                                   "password": a}),
                      text=f"<p>wrong: {a}</p>"),
                 flow(2, "/find?q=" + urllib.parse.quote(a, safe=""))]
        new = self.gone(flows, {"password"}, a)
        self.same_but(flows, new, {a: self.label(
            new, 0, "request_body", r"password=([^&]*)")})

    def clean_longest(self):
        """leaves no tail when one secret is the start of another"""
        a = secrets.token_hex(4)
        tail = "zz" + secrets.token_hex(4)
        for first, second in ((a, a + tail), (a + tail, a)):
            flows = [flow(1, ask=[("Cookie", f"sid={first}")]),
                     flow(2, ask=[("Cookie", f"sid={second}")],
                          text=f"{first} {second}")]
            new = self.gone(flows, {"sid"}, a, tail)
            self.same_but(flows, new, {
                v: self.label(new, n, "request_headers", r"sid=([^;\n]*)")
                for n, v in enumerate((first, second))})

    def clean_labels(self):
        """one secret has one label, and two secrets have two labels"""
        a, b = secrets.token_hex(8), secrets.token_hex(8)
        flows = [flow(n, ask=[("Cookie", f"sid={v}")])
                 for n, v in enumerate((a, b, a, b))]
        new = self.cleaned(flows, {"sid"})
        got = [self.label(new, n, "request_headers", r"sid=([^;\n]*)")
               for n in range(4)]
        need(got[0] == got[2] and got[1] == got[3],
             f"one session has two labels: {got}")
        need(got[0] != got[1], f"two sessions have one label: {got}")

    def clean_empty(self):
        """an empty value is no secret, and None stays None"""
        flows = [flow(1, "/x?token=", ask=[("Cookie", "sid=")],
                      answer=[("Set-Cookie", "sid=; Max-Age=0")],
                      text="Goodbye"),
                 flow(2, status=None, answer=None, text=None),
                 flow(3, body=None)]
        self.same_but(flows, self.cleaned(flows, {"sid", "token"}), {})
        a = secrets.token_hex(8)
        flows.append(flow(4, ask=[("Cookie", f"sid={a}")]))
        new = self.gone(flows, {"sid", "token"}, a)
        self.same_but(flows, new, {a: self.label(
            new, 3, "request_headers", r"sid=([^;\n]*)")})

    def run(self):
        rows = []
        for name in vars(Marker):
            part = name.split("_")[0]
            if part not in PARTS or "_" not in name:
                continue
            check, fault = getattr(self, name), None
            try:
                check()
            except Fault as why:
                fault = str(why)
            except Exception as error:
                fault = f"your code stopped: {type(error).__name__}: {error}"
            rows.append((part, check.__doc__, fault))
        return rows


PARTS = {"session": "with_session", "swap": "swap_session",
         "crossed": "crossed", "clean": "clean"}


def load(path):
    spec = importlib.util.spec_from_file_location("proxy_lab_to_mark", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(words):
    sys.dont_write_bytecode = True
    path = pathlib.Path(words[0] if words else "work/proxy_lab.py")
    if not path.is_file():
        raise SystemExit(f"{path} is missing. First: mkdir -p work && "
                         "cp yard/proxy_lab.py work/proxy_lab.py")
    try:
        module = load(path)
    except Exception as error:
        raise SystemExit(f"{path} does not start: {error!r}")
    rows = Marker(module).run()
    for part, title in PARTS.items():
        print(title)
        for _, sentence, fault in [r for r in rows if r[0] == part]:
            print(("  ok    " if fault is None else "  FAIL  ") + sentence
                  + ("" if fault is None else f"\n        {fault}"))
    good = sum(r[2] is None for r in rows)
    print(f"Rules kept: {good} of {len(rows)}.")
    return 0 if good == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
