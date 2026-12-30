import pathlib
from datetime import datetime, timezone

from tools.case import Case


def utc(*a):
    return datetime(2026, 12, 14, *a, tzinfo=timezone.utc)


W = '{} - - [14/Dec/2026:{}] "GET {} HTTP/1.1" 200 5 "-" "x"'


class Test(Case):
    chapter = "ch25"

    def test_step1_two_clocks(self):
        web = W.format("192.0.2.1", "01:30:00 +0000", "/a")
        auth = "2026-12-14T02:29:00+01:00 portal sshd[1]: hello there"
        self.assertEqual(self.m.timeline(web, auth), [
            (utc(1, 29), "auth", "sshd[1]: hello there"),
            (utc(1, 30), "web", "192.0.2.1 GET /a HTTP/1.1 200")])

    def test_step1_times_are_utc(self):
        # A time that is only made aware, not converted, compares
        # equal by instant; so check the offset is really zero.
        got = self.m.timeline("", "2026-12-14T02:29:00+01:00 portal x")
        self.assertEqual(got[0][0].utcoffset(),
                         timezone.utc.utcoffset(None))

    def test_step1_equal_times(self):
        web = W.format("a", "03:00:00 +0200", "/") + "\n\n"
        got = self.m.timeline(web, "2026-12-14T01:00:00+00:00 h x\n")
        self.assertEqual([r[1] for r in got], ["web", "auth"])

    def test_step1_nothing_is_lost(self):
        web = ("broken line\n" + W.format("a", "01:00:00 +0000", "/")
               + "\n" + W.format("a", "99:00:00 +0000", "/"))
        got = self.m.timeline(web, "yesterday portal hello")
        self.assertEqual([r[0] for r in got[1:]], [None] * 3)
        self.assertEqual(got[1], (None, "web", "broken line"))
        self.assertEqual(got[3], (None, "auth", "yesterday portal hello"))

    def test_step1_do_not_guess_the_zone(self):
        bad = "2026-12-14T01:00:00 portal x"
        good = "2026-12-14T03:00:00+01:00 portal sshd: y"
        for auth in (bad + "\n" + good, good + "\n" + bad):
            self.assertEqual(self.m.timeline("", auth), [
                (utc(2), "auth", "sshd: y"), (None, "auth", bad)])

    def test_step1_one_damaged_line_stops_nothing(self):
        good = W.format("a", "01:00:00 +0000", "/")
        old = good.replace("14/Dec/2026", "01/Jan/0001").replace(
            "+0000", "+0500")
        for auth in ("2026-12-14 damaged",
                     "0001-01-01T00:00:00+05:00 portal x"):
            got = self.m.timeline(old + "\n" + good, auth)
            self.assertEqual(got[0][0], utc(1))
            self.assertEqual(got[1:], [(None, "web", old),
                                       (None, "auth", auth)])

    def test_step1_a_time_alone_is_no_event(self):
        stamp = "2026-12-14T01:00:00+01:00"
        for auth in (stamp, stamp + " ", stamp + " portal",
                     stamp + " portal ", stamp + "  sshd[1]: no host"):
            self.assertEqual(self.m.timeline("", auth),
                             [(None, "auth", auth)], msg=auth)

    def test_step1_one_log_keeps_its_order(self):
        web = "\n".join(W.format("a", "01:00:00 +0000", p)
                        for p in ("/z", "/a", "/m"))
        auth = "\n".join("2026-12-14T01:00:00+00:00 h " + t
                         for t in ("z", "a", "m"))
        self.assertEqual([r[2][-1] if r[1] == "auth" else r[2][7]
                          for r in self.m.timeline(web, auth)],
                         list("zamzam"))

    def test_step1_a_damaged_line_stays_as_it_is(self):
        web, auth = "  broken web  ", "  broken auth  "
        self.assertEqual(self.m.timeline(web, auth),
                         [(None, "web", web), (None, "auth", auth)])

    def test_step1_the_night(self):
        read = lambda n: pathlib.Path(f"yard/evidence/{n}").read_text()
        got = self.m.timeline(read("web.log"), read("auth.log"))
        mine = [r for r in got if "203.0.113.50" in r[2]]
        self.assertEqual(mine[0][0], utc(1, 21, 40))
        self.assertEqual(mine[-1][:2], (utc(1, 28, 39), "auth"))
        self.assertEqual(len(got), 181)

    def test_step2_a_clock(self):
        calls = [(60 * i + (i % 3), "desk", "far") for i in range(12)]
        self.assertEqual(self.m.beats(calls[::-1]), {("desk", "far"): 61})

    def test_step2_people_and_short_lists(self):
        person = [(t, "a", "b") for t in
                  (1, 5, 70, 71, 200, 340, 341, 600, 900, 901, 1300)]
        self.assertEqual(self.m.beats(person), {})
        self.assertEqual(self.m.beats(
            [(i * 60, "a", "b") for i in range(9)]), {})
        self.assertEqual(self.m.beats([(5, "a", "b")], least=1), {})

    def test_step2_a_pause_is_no_disguise(self):
        times = [60 * i for i in range(10)] + [9000 + 60 * i
                                               for i in range(10)]
        self.assertEqual(self.m.beats([(t, "a", "b") for t in times]),
                         {("a", "b"): 60})

    @staticmethod
    def calls(*gaps):
        times = [0]
        for gap in gaps:
            times.append(times[-1] + gap)
        return [(t, "a", "b") for t in times]

    def test_step2_exactly_enough_calls(self):
        nine = self.calls(*[60] * 9)            # 9 pauses, 10 calls
        self.assertEqual(self.m.beats(nine), {("a", "b"): 60})
        self.assertEqual(self.m.beats(nine, least=11), {})

    def test_step2_four_of_five_pauses(self):
        yes = self.calls(*[100] * 8, 500, 500)  # 8 of 10 are near
        no = self.calls(*[100] * 7, 500, 500, 500)
        self.assertEqual(self.m.beats(yes), {("a", "b"): 100})
        self.assertEqual(self.m.beats(no), {})

    def test_step2_wobble(self):
        loose = self.calls(*[80, 100, 120] * 4)
        self.assertEqual(self.m.beats(loose), {})
        self.assertEqual(self.m.beats(loose, wobble=0.25),
                         {("a", "b"): 100})
        edge = self.calls(*[90, 100, 110] * 4)
        self.assertEqual(self.m.beats(edge), {("a", "b"): 100})
        self.assertEqual(self.m.beats(edge, wobble=0.05), {})

    def test_step2_the_median_is_rounded(self):
        self.assertEqual(self.m.beats(self.calls(*[60.7] * 12)),
                         {("a", "b"): 61})

    def test_step2_the_median_between_two_values(self):
        self.assertEqual(self.m.beats(self.calls(*[100, 104] * 6)),
                         {("a", "b"): 102})

    def test_step2_pauses_of_zero_count(self):
        twice = self.calls(*[0, 100] * 12, 0)
        self.assertEqual(self.m.beats(twice), {})

    def test_step2_short_pauses_differ_too(self):
        self.assertEqual(self.m.beats(self.calls(*[100] * 7, 10, 10, 10)),
                         {})

    def test_step2_a_burst(self):
        self.assertEqual(self.m.beats([(7, "a", "b")] * 20), {})

    def test_step2_the_directions_are_two_pairs(self):
        calls = [(60 * i, *(("a", "b") if i % 2 else ("b", "a")))
                 for i in range(12)]
        self.assertEqual(self.m.beats(calls), {})

    @staticmethod
    def rule(condition="sel", **parts):
        return {"detection": {**parts, "condition": condition}}

    EVENT = {"method": "POST", "path": "/login", "status": 500,
             "agent": "Larkupd/1.0"}

    def test_step3_all_fields(self):
        r = self.rule
        self.assertIs(self.m.fires(r(sel={"method": "post",
                                          "status": "500"}),
                                   self.EVENT), True)
        self.assertIs(self.m.fires(r(sel={"method": "POST",
                                          "status": 200}),
                                   self.EVENT), False)

    def test_step3_modifiers_and_lists(self):
        go = lambda **s: self.m.fires(self.rule(sel=s), self.EVENT)
        self.assertTrue(go(**{"agent|startswith": "larkupd/"}))
        self.assertTrue(go(**{"path|endswith": ["x", "GIN"]}))
        self.assertTrue(go(**{"path|contains": "og"}))
        self.assertFalse(go(path="og"))
        self.assertFalse(go(**{"path|startswith": "og"}))
        self.assertFalse(go(user="mara"))

    def test_step3_and_not(self):
        r = self.rule("sel and not known", sel={"path": "/login"},
                      known={"agent|contains": "larkupd"})
        self.assertFalse(self.m.fires(r, self.EVENT))
        self.assertTrue(self.m.fires(r, {"path": "/login", "agent": "x"}))
        self.assertFalse(self.m.fires(r, {"path": "/", "agent": "x"}))

    def test_step3_no_wildcards(self):
        r = self.rule(sel={"path": "/admin*"})
        with self.assertRaises(ValueError):
            self.m.fires(r, {"path": "/admin/delete"})
        r2 = self.rule(sel={"status": "5??"})
        with self.assertRaises(ValueError):
            self.m.fires(r2, {"status": "200"})

    def test_step3_a_wildcard_is_never_overlooked(self):
        for part in ({"path": ["/login", "*x"]}, {"path": ["no", "x?"]},
                     {"nofield": "*x"}, {"nofield": ["a", "b?"]},
                     {"method": "GET", "path": "*"},
                     {"path|contains": "l*n"}, {"path|endswith": "?n"},
                     {"nofield|startswith": "a*"}):
            for rule in (self.rule(sel=part),
                         self.rule("ok and not sel", sel=part,
                                   ok={"path": "/login"}),
                         self.rule("ok and not sel", sel=part,
                                   ok={"path": "no"}),
                         self.rule("sel and not ok", sel=part, ok={}),
                         self.rule("ok", sel=part, ok={})):
                with self.assertRaises(ValueError, msg=rule):
                    self.m.fires(rule, self.EVENT)

    def test_step3_only_two_kinds_of_condition(self):
        for text in ("a or not b", "a and b", "not a", "a AND NOT b", "",
                     "a and not b and not c", "a not", "a b"):
            rule = self.rule(text, a={}, b={"path": "no"}, c={})
            with self.assertRaises(ValueError, msg=text):
                self.m.fires(rule, self.EVENT)

    def test_step3_other_endings(self):
        for ending in ("re", "contains|all", "Contains"):
            with self.assertRaises(ValueError, msg=ending):
                self.m.fires(self.rule(sel={f"path|{ending}": "log"}),
                             self.EVENT)

    def test_step3_values_are_plain_text(self):
        go = lambda **s: self.m.fires(self.rule(sel=s), self.EVENT)
        self.assertIs(go(**{"path|contains": ".ogi"}), False)
        self.assertIs(go(**{"path|contains": "(["}), False)
        self.assertIs(go(path=".login"), False)
        self.assertIs(go(path="/login "), False)
        self.assertIs(self.m.fires(self.rule(sel={"path": "/login"}),
                                   {"path": "/login "}), False)

    def test_step3_an_empty_selection(self):
        self.assertIs(self.m.fires(self.rule(sel={}), self.EVENT), True)

    def test_step3_do_not_guess(self):
        bad = [self.rule("sel or b", sel={}, b={}),
               self.rule("other", sel={}),
               self.rule("sel and not other", sel={"path": "no"}),
               self.rule(sel={"path": "no", "agent|re": "x"})]
        for r in bad:
            with self.assertRaises(ValueError):
                self.m.fires(r, self.EVENT)

    def test_step4_order_matters(self):
        links = [(30, "b", "c"), (10, "a", "b"), (5, "b", "d"),
                 (40, "x", "y")]
        self.assertEqual(self.m.spread(links, "a", 0),
                         {"a": 0, "b": 10, "c": 30})

    def test_step4_before_the_break_in(self):
        self.assertEqual(self.m.spread([(5, "a", "b")], "a", 6), {"a": 6})
        self.assertEqual(self.m.spread([(6, "a", "b")], "a", 6),
                         {"a": 6, "b": 6})

    def test_step4_the_earliest_time_and_circles(self):
        links = [(9, "a", "b"), (3, "a", "b"), (4, "b", "a")]
        self.assertEqual(self.m.spread(links, "a", 1), {"a": 1, "b": 3})

    def test_step4_links_at_the_same_moment(self):
        links = [(5, "b", "c"), (5, "c", "d"), (5, "a", "b")]
        self.assertEqual(self.m.spread(links, "a", 0),
                         {"a": 0, "b": 5, "c": 5, "d": 5})

    def test_step4_links_have_a_direction(self):
        self.assertEqual(self.m.spread([(5, "x", "a"), (6, "b", "x")],
                                       "a", 1), {"a": 1})

    def test_step4_a_better_time_found_later(self):
        # At 5 the way to c opens too, but only in a second pass.
        links = [(5, "z", "b"), (7, "b", "c"), (5, "b", "c"),
                 (6, "c", "d"), (8, "c", "d")]
        for order in (links, links[::-1]):
            self.assertEqual(self.m.spread(order, "z", 5),
                             {"z": 5, "b": 5, "c": 5, "d": 6})
