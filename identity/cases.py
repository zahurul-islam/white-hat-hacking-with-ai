"""Small directories, one for each rule in the guide.

You may read this file: it holds rules and examples, not solutions.
Each case is (rule, arguments, what must come out). ValueError stands for
"this must raise ValueError".
"""
LETTERS = {"g": "group", "u": "user", "c": "computer", "s": "service"}


def small(edges, extra=(), work=(), today="2026-12-18", top="g.top"):
    """Build a tiny directory. The first letter of a name gives its kind."""
    names = dict.fromkeys([n for a, _, b in edges for n in (a, b)] + [top])
    objects = [{"name": n, "kind": LETTERS[n[0]]} for n in names
               if n not in [o["name"] for o in extra]]
    for o in objects:
        if o["kind"] == "service":
            o.update(enabled=True, managed=False, spns=[],
                     password_set=today, encryption=["AES256"])
    return {"today": today, "top": top, "objects": objects + list(extra),
            "edges": [list(e) for e in edges],
            "work": [dict(zip(("id", "text", "who", "needs", "on"), w))
                     for w in work]}


M, A, R = "MemberOf", "AdminTo", "ForceChangePassword"
NEST = small([("u.ann", M, "g.a"), ("g.b", M, "g.a"), ("u.bob", M, "g.b"),
              ("g.c", M, "g.b"), ("u.cy", M, "g.c"), ("g.a", M, "g.up"),
              ("u.dot", M, "g.up"), ("u.ann", M, "g.c"),
              ("u.eve", "AddMember", "g.a"), ("g.a", A, "c.one"),
              ("g.empty", M, "g.up")])
CIRCLE = small([("g.a", M, "g.b"), ("g.b", M, "g.c"), ("g.c", M, "g.a"),
                ("u.ann", M, "g.a"), ("u.bob", M, "g.c")])
MIXED = small([("u.ann", M, "g.a"), ("s.web", M, "g.a"), ("c.one", M, "g.a"),
               ("u.old", M, "g.a")],
              extra=[{"name": "u.old", "kind": "user", "enabled": False}])

MEMBERS = [
    ("a group inside a group counts, at any depth, and each account once",
     (NEST, "g.a"), ["u.ann", "u.bob", "u.cy"]),
    ("only what is below the group counts, not what is above it",
     (NEST, "g.b"), ["u.ann", "u.bob", "u.cy"]),
    ("a group without members gives an empty list", (NEST, "g.empty"), []),
    ("a circle of groups does not stop you", (CIRCLE, "g.b"),
     ["u.ann", "u.bob"]),
    ("users, services and computers count, also disabled ones",
     (MIXED, "g.a"), ["c.one", "s.web", "u.ann", "u.old"]),
    ("an unknown name raises ValueError", (NEST, "g.typo"), ValueError),
    ("a name that is not a group raises ValueError", (NEST, "u.ann"),
     ValueError),
]

AB, BT = ("u.a", M, "g.b"), ("g.b", "AddMember", "g.top")
AC, CT = ("u.a", R, "u.c"), ("u.c", M, "g.top")
TWO = small([AB, BT, AC, CT, ("u.a", M, "g.x"), ("g.x", M, "g.y"),
             ("g.y", M, "g.top")])
PAIR = small([("u.a", A, "c.b"), ("u.a", "ReadLAPSPassword", "c.b"),
              ("c.b", "HasSession", "u.d"), ("u.d", M, "g.top"),
              ("u.d", M, "g.top")])
RDP = small([("u.a", "CanRDP", "c.b"), ("c.b", "HasSession", "u.d"),
             ("u.d", M, "g.top"), ("u.a", "TrustedBy", "g.top"),
             ("u.a", "GenericAll", "g.n"), ("g.n", "WriteDacl", "u.d")])
ROUND = small([("u.a", M, "g.b"), ("g.b", M, "g.c"), ("g.c", M, "g.b"),
               ("g.top", A, "c.z"), ("u.q", M, "g.top"),
               ("g.top", M, "g.c")])
# g.x is reached in one step and in two steps: only the short way counts.
SKEW = small([("u.a", M, "g.x"), ("u.a", M, "g.y"), ("g.y", M, "g.x"),
              ("g.x", M, "g.z"), ("g.y", M, "g.z"), ("g.z", M, "g.top")])

PATHS = [
    ("all paths with the fewest steps, and no longer ones",
     (TWO, "u.a", "g.top"), [[AB, BT], [AC, CT]]),
    ("two types between the same two objects are two paths, "
     "and an edge that is listed twice counts once",
     (PAIR, "u.a", "g.top"),
     [[("u.a", t, "c.b"), ("c.b", "HasSession", "u.d"), ("u.d", M, "g.top")]
      for t in (A, "ReadLAPSPassword")]),
    ("CanRDP and unknown types are not a step", (RDP, "u.a", "g.top"),
     [[("u.a", "GenericAll", "g.n"), ("g.n", "WriteDacl", "u.d"),
       ("u.d", M, "g.top")]]),
    ("an edge works in one direction only, a circle does not stop you, "
     "and without a path the list is empty",
     (ROUND, "u.a", "g.top"), []),
    ("short paths may share their last steps", (SKEW, "u.a", "g.top"),
     [[("u.a", M, "g.x"), ("g.x", M, "g.z"), ("g.z", M, "g.top")],
      [("u.a", M, "g.y"), ("g.y", M, "g.z"), ("g.z", M, "g.top")]]),
    ("start and goal are the same: one path without steps",
     (TWO, "g.top", "g.top"), [[]]),
]

LONG = small([("u.a", M, "g.b"), ("g.b", A, "c.d"), ("g.b", R, "s.e"),
              ("s.e", A, "c.d"), ("c.d", "HasSession", "u.f"),
              ("u.f", M, "g.top")],
             work=[("W1", "", "u.a", [M], "g.b"),
                   ("W2", "", "u.a", [A], "c.d"),
                   ("W3", "", "u.f", [M], "g.top"),
                   ("W4", "", "u.a", ["GenericAll", R], "s.e"),
                   ("W5", "", "u.f", [A], "c.d")])
EVEN = small([AB, BT, AC, CT])
TWICE = small([("u.a", M, "g.b"), ("u.a", M, "g.b"), ("g.b", A, "c.d"),
               ("g.b", "GenericAll", "c.d"), ("c.d", "HasSession", "u.f"),
               ("u.f", M, "g.top")],
              work=[("W1", "", "u.a", [A, "CanRDP"], "c.d"),
                    ("W2", "", "c.d", ["HasSession"], "u.f")])
SPARE = small([("u.a", M, "g.b"), ("g.b", A, "c.d"), ("g.h", A, "c.d"),
               ("u.a", M, "g.h2"), ("g.h2", "CanRDP", "c.d"),
               ("c.d", "HasSession", "u.f"), ("u.f", M, "g.top")],
              work=[("W1", "", "u.a", ["CanRDP", A], "c.d"),
                    ("W2", "", "u.a", [A], "c.d")])

CUTS = [
    ("the edge must close the longer paths too, honest work goes through "
     "groups, and work that did not function before is not counted",
     (LONG, "u.a", "g.top"),
     [(("c.d", "HasSession", "u.f"), []), (("u.f", M, "g.top"), ["W3"]),
      (("u.a", M, "g.b"), ["W1", "W2", "W4"])]),
    ("two separate ways: no single edge is enough", (EVEN, "u.a", "g.top"),
     []),
    ("a second type between the same objects keeps the way open, and an "
     "edge that is listed twice goes away completely",
     (TWICE, "u.a", "g.top"),
     [(("u.f", M, "g.top"), []), (("u.a", M, "g.b"), ["W1"]),
      (("c.d", "HasSession", "u.f"), ["W2"])]),
    ("work goes on if another edge still allows it", (SPARE, "u.a", "g.top"),
     [(("c.d", "HasSession", "u.f"), []), (("u.f", M, "g.top"), []),
      (("u.a", M, "g.b"), ["W2"]), (("g.b", A, "c.d"), ["W2"])]),
    ("without a path there is nothing to cut", (ROUND, "u.a", "g.top"), []),
    ("start and goal are the same: nothing to cut",
     (TWO, "g.top", "g.top"), []),
]


def service(name, set_on, encryption=("AES256",), **more):
    return {"name": name, "kind": "service", "enabled": True,
            "managed": False, "spns": ["X/" + name],
            "password_set": set_on, "encryption": list(encryption), **more}


BOTH = ("AES256", "RC4")
WHO = small([], extra=[
    service("s.edge", "2025-12-18"), service("s.over", "2025-12-17"),
    service("s.young", "2026-12-01", BOTH),
    service("s.off", "2015-01-01", BOTH, enabled=False),
    service("s.managed", "2015-01-01", BOTH, managed=True),
    service("s.nameless", "2015-01-01", BOTH, spns=[]),
    dict(service("u.person", "2015-01-01", BOTH), kind="user")])
RANK = small([("s.up", M, "g.n"), ("g.n", M, "g.top"),
              ("s.door", "CanRDP", "c.x"), ("c.x", "HasSession", "u.t"),
              ("u.t", M, "g.top")], extra=[
    service("s.oldest", "2012-01-01"), service("s.up", "2025-01-01"),
    service("s.weak2", "2026-06-01", BOTH), service("s.door", "2013-01-01"),
    service("s.weak1", "2020-06-01", BOTH), service("s.b", "2019-01-01"),
    service("s.a", "2019-01-01")])

SERVICES = [
    ("365 days are not too old and 366 are; RC4 is a risk at any age; "
     "accounts that are disabled, managed or without a service name are "
     "left out, and so are people",
     (WHO,), ["s.young", "s.over"]),
    ("a path to the top comes first, then RC4, then the oldest password, "
     "then the name", (RANK,),
     ["s.up", "s.weak1", "s.weak2", "s.oldest", "s.door", "s.a", "s.b"]),
]

SHOP = small([], extra=[service(f"s.{x}", "2026-12-01") for x in "abcdefgh"])
SHOP["objects"].append({"name": "c.desk", "kind": "computer"})


def asks(*rows, first="2026-12-14T06:00:00Z"):
    """rows: (time, account, services, more). A quiet first day is added."""
    log = [dict(time=first, event=4768, account="u.z", service="krbtgt",
                status="0x0", encryption="0x12", address="192.0.2.9")]
    for time, who, names, *more in rows:
        for name in names.split():
            log.append({"time": time, "event": 4769, "account": who,
                        "service": name, "status": "0x0",
                        "encryption": "0x12", "address": "192.0.2.9",
                        **(more[0] if more else {})})
    return log


T = "2026-12-15T"
N = "u.n@X.EXAMPLE"
RUNS = [
    ("five new services within ten minutes are reported, also with AES, "
     "and exactly ten minutes still count",
     (SHOP, asks((T + "09:55:00Z", N, "s.a s.b"),
                 (T + "10:05:00Z", N, "s.c s.d s.e"))), {"u.n": 5}),
    ("one second more than ten minutes is too long",
     (SHOP, asks((T + "09:55:00Z", N, "s.a s.b"),
                 (T + "10:05:01Z", N, "s.c s.d s.e"))), {}),
    ("the number is the largest one of all windows",
     (SHOP, asks((T + "09:00:00Z", N, "s.a s.b s.c s.d s.e"),
                 (T + "09:08:00Z", N, "s.f"),
                 (T + "09:16:00Z", N, "s.g s.h"))), {"u.n": 6}),
    ("four services are not enough, and a repeated service counts once",
     (SHOP, asks((T + "09:00:00Z", N, "s.a s.b s.c s.d s.a s.b s.a"))), {}),
    ("the first day of the log is only for learning",
     (SHOP, asks(("2026-12-14T09:00:00Z", N, "s.a s.b s.c s.d s.e"))), {}),
    ("a service that the account received on an earlier day is not new",
     (SHOP, asks(("2026-12-14T09:00:00Z", N, "s.a"),
                 (T + "09:00:00Z", N, "s.b"),
                 ("2026-12-16T09:00:00Z", N, "s.a s.b s.c s.d s.e"))), {}),
    ("a refused request is not a ticket, neither today nor earlier",
     (SHOP, asks((T + "09:00:00Z", N, "s.a s.b s.c s.d s.e s.f",
                  {"status": "0xE"}),
                 ("2026-12-16T09:00:00Z", "u.m@X", "s.a s.b s.c s.d s.e"),
                 ("2026-12-14T09:00:00Z", "u.m@X", "s.a",
                  {"status": "0xE"}))), {"u.m": 5}),
    ("only service accounts of the directory count, not computers and not "
     "krbtgt", (SHOP, asks((T + "09:00:00Z", N,
                            "s.a s.b s.c s.d DESK-1$ krbtgt c.desk"))), {}),
    ("only event 4769 is a request for a service",
     (SHOP, asks((T + "09:00:00Z", N, "s.a s.b s.c s.d"),
                 (T + "09:01:00Z", N, "s.e", {"event": 4768}))), {}),
    ("one account has several spellings: cut at @, ignore capitals",
     (SHOP, asks((T + "09:00:00Z", "U.N@X.EXAMPLE", "s.a s.b s.c"),
                 (T + "09:01:00Z", "u.n", "s.d s.e"))), {"u.n": 5}),
    ("the lines are not in order",
     (SHOP, asks((T + "09:02:00Z", N, "s.a s.b"),
                 (T + "09:00:00Z", N, "s.c s.d"),
                 (T + "09:01:00Z", N, "s.e"),
                 first="2026-12-16T06:00:00Z")
      + asks(("2026-12-14T09:00:00Z", "u.m@X", "s.a"))), {"u.n": 5}),
    ("the lines are not in order, so an earlier day can stand further down",
     (SHOP, asks(("2026-12-16T09:00:00Z", N, "s.a s.b s.c s.d s.e"),
                 (T + "09:00:00Z", N, "s.a"))), {}),
    ("the first day is the earliest date in the log, not the date of the "
     "first line", (SHOP, asks((T + "09:00:00Z", N, "s.a s.b s.c s.d s.e"),
                               first="2026-12-16T06:00:00Z")), {}),
    ("a window may cross midnight, and it belongs to one account",
     (SHOP, asks((T + "23:57:00Z", N, "s.a s.b s.c"),
                 ("2026-12-16T00:03:00Z", N, "s.d s.e"),
                 ("2026-12-16T00:04:00Z", "u.m@X", "s.f s.g"))),
     {"u.n": 5}),
    ("a service is new for the whole of the day on which it first comes",
     (SHOP, asks((T + "08:00:00Z", N, "s.a s.b"),
                 (T + "15:00:00Z", N, "s.a s.b s.c s.d s.e"))), {"u.n": 5}),
    ("an empty log gives an empty dictionary", (SHOP, []), {}),
]

CASES = {"members": MEMBERS, "shortest_paths": PATHS, "single_cuts": CUTS,
         "risky_services": SERVICES, "ticket_runs": RUNS}
