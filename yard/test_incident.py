"""Author's test: every case can be solved from its files alone.

It contains a way to solve them. Do not read it before you have finished.
"""
import re
import unittest
from datetime import timezone
from solutions.ch25 import beats, timeline
from yard import incident

RULES = {
    "leaked password": {"path|endswith": ".bak", "status": 200},
    "sql injection": {"path": "/login", "status": 500},
    "guessed password": {"path": "/login", "status": 403,
                         "agent|contains": "python-requests"},
}


def solve(files):
    """Work as a reader would: from the logs, without the answers."""
    rows = timeline(files["web.log"], files["auth.log"])
    outside = {r[2].split()[0] for r in rows if r[1] == "web"
               and not r[2].startswith("192.0.2.")}
    suspects = []
    for who in outside:
        mine = [r for r in rows if r[2].startswith(who + " ")]
        enter = next((r for r in mine
                      if r[2].endswith("POST /login HTTP/1.1 200")), None)
        ssh = next((r for r in rows if "Accepted password" in r[2]
                    and f"from {who} " in r[2]), None)
        if not enter or not ssh:
            continue
        before = [r[2] for r in mine if r[0] < enter[0]]
        way = ("leaked password" if any(
                   x.endswith(".bak HTTP/1.1 200") for x in before)
               else "sql injection" if any(
                   x.endswith("/login HTTP/1.1 500") for x in before)
               else "guessed password" if sum(
                   x.endswith("/login HTTP/1.1 403") for x in before) > 10
               else None)              # a person who works from home
        if way:
            suspects.append((who, mine, enter, ssh, way))
    (who, mine, enter, ssh, way), = suspects
    user = re.search(r"password for (\S+) from", ssh[2])[1]
    root = next(r for r in rows if r[0] > ssh[0]
                and f"sudo: {user} :" in r[2])[2]
    stay = ("timetable" if "crontab" in root else
            "ssh key" if "authorized_keys" in root else "service")
    desk = re.search(r"on (desk-\d+)$", next(
        r for r in rows if r[0] > ssh[0]
        and "from 192.0.2.10 " in r[2])[2])[1]
    calls = [(float(t), a, b) for t, a, b in (
        x.split() for x in files["calls.txt"].splitlines())]
    (pair, pause), = [(k, v) for k, v in beats(calls).items()
                      if not k[1].startswith("192.0.2.")]
    assert pair[0] == desk
    return dict(
        stranger=who, entered=f"{enter[0]:%H:%M:%S}", way_in=way,
        orders_read=len({x[2] for x in mine if "/api/orders/" in x[2]
                         and x[2].endswith(" 200")}),
        server=f"{ssh[0].astimezone(timezone.utc):%H:%M:%S}", stays_by=stay,
        next_machine=desk, calls=pair[1], pause=pause)


def rule(hit, less=None):
    """A rule with one selection, or with one selection and an exception."""
    if less is None:
        return {"detection": {"hit": hit, "condition": "hit"}}
    return {"detection": {"hit": hit, "less": less,
                          "condition": "hit and not less"}}


OFFICE = {"address|startswith": "192.0.2."}
SCAN = {"agent|contains": "larkscan"}
LAZY = {
    "everything": rule({}),
    "every sign-in": rule({"path": "/login"}),
    "every 404": rule({"status": 404}),
    "404 outside the scan": rule({"status": 404}, {"address": "192.0.2.9"}),
    "404 on known words": rule({"status": 404, "path|contains": list(
        incident.PROBES)}, SCAN),
    "404 from outside": rule({"status": 404}, OFFICE),
    "404 on orders": rule({"path|startswith": "/api/orders/",
                           "status": 404}),
    "404 on orders from outside": rule(
        {"path|startswith": "/api/orders/", "status": 404}, OFFICE),
    "sign-in from outside": rule({"path": "/login"}, OFFICE),
    "wrong password from outside": rule({"path": "/login", "status": 403},
                                        OFFICE),
    "every request from outside": rule({}, OFFICE),
    "two networks": rule({"address|startswith": ["203.", "198."],
                          "path": "/login"}),
    "every error 500": rule({"status": 500}),
    "every script": rule({"agent|contains": "python-requests"}),
    "a sign-in by a script": rule({"agent|contains": "python-requests",
                                   "path": "/login"}),
    "no browser": rule({}, {"agent|contains": ["Mozilla", "larkscan"]}),
    "every bak": rule({"path|contains": ".bak"}),
    "every wrong password": rule({"path": "/login", "status": 403}),
}


class Cases(unittest.TestCase):
    def test_every_case_can_be_solved(self):
        ways = set()
        for seed in range(1, 201):
            files, truth, _ = incident.build(seed)
            got = solve(files)
            self.assertLessEqual(abs(got.pop("pause") - truth["pause"]), 1)
            self.assertEqual(got, {k: v for k, v in truth.items()
                                   if k != "pause"}, seed)
            ways.add(truth["way_in"])
        self.assertEqual(ways, set(incident.WAYS))

    def test_rules(self):
        for seed in range(1, 41):
            files, truth, _ = incident.build(seed)
            good = rule(RULES[solve(files)["way_in"]])
            self.assertIsNone(incident.judge_rule(good, seed), seed)
            for name, bad in LAZY.items():
                self.assertIsNotNone(incident.judge_rule(bad, seed),
                                     (name, seed))
            self.assertIsNotNone(incident.judge_rule(
                rule({"address": truth["stranger"]}), seed))

    def test_a_rule_that_wakes_up_too_late(self):
        """It names the attacker of each night, and only what came later."""
        seed = 1
        late = {"address": [incident.build(n)[1]["stranger"]
                            for n in range(1, 100)],
                "path|startswith": "/api/orders/", "status": 404}
        self.assertIn("only after", incident.judge_rule(rule(late), seed))

    def test_the_night_is_not_bare(self):
        """Honest people come from outside, and the numbers vary."""
        for seed in range(1, 41):
            files, truth, _ = incident.build(seed)
            others = [x.split() for x in files["web.log"].splitlines()
                      if not x.startswith(("192.0.2.",
                                           truth["stranger"] + " "))]
            for path, status in (("/login", "403"), ("/login", "200"),
                                 ("/api/orders/", "404")):
                self.assertTrue(any(path in x[6] and x[8] == status
                                    for x in others))
            self.assertGreater(len({x[9] for x in others}), 10)
            self.assertGreaterEqual(
                files["auth.log"].count("Accepted password"), 2)

    def test_empty_form_wins_nothing(self):
        rows = incident.mark({}, {}, 5)
        self.assertFalse(any(won for _, won, _ in rows))


if __name__ == "__main__":
    unittest.main()
