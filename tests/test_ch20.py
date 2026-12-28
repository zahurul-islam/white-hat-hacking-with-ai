import copy

from tools.case import Case

KEY = b"only for this test"
NOW = 1_800_000_000
MARA = {"name": "mara", "rights": ["read:own", "refund:own"]}
DESK = {"name": "desk-agent", "rights": ["read:own", "read:all", "mail"]}


class Test(Case):
    chapter = "ch20"

    def token(self, key=KEY, **more):
        claims = {"sub": "mara", "aud": "orders", "exp": NOW + 60, **more}
        return self.m.issue(key, claims)

    def refused(self, call, *args, word=""):
        with self.assertRaises(self.m.Refused) as caught:
            call(*args)
        self.assertIn(word, str(caught.exception))

    def test_step1_a_good_token(self):
        claims = self.m.check(self.token(), KEY, "orders", NOW)
        self.assertEqual(claims["sub"], "mara")

    def test_step1_wrong_key_or_changed_text(self):
        good = self.token()
        body, mark = good.split(".")
        other = self.m.pack({"sub": "nils", "aud": "orders",
                             "exp": NOW + 60})
        for bad in (self.token(key=b"another"), f"{other}.{mark}",
                    f"{body}.", f"{body}.{mark[:-1]}", f"{body}.é"):
            self.refused(self.m.check, bad, KEY, "orders", NOW,
                         word="signature")

    def test_step1_another_service(self):
        for audience in ("payments", "order", "orders2", ["orders"]):
            self.refused(self.m.check, self.token(aud=audience), KEY,
                         "orders", NOW, word="this token is for")

    def test_step1_time(self):
        for end in (NOW, NOW - 1, True, None, "soon", float("inf")):
            self.refused(self.m.check, self.token(exp=end), KEY,
                         "orders", NOW)

    def test_step1_nonsense(self):
        naked = "e30"
        for bad in ("", "a", "a.b.c", None, 7,
                    f"{naked}.{self.m.sign(KEY, naked)}",
                    self.m.issue(KEY, ["orders"]),
                    self.m.issue(KEY, {"aud": "orders"})):
            self.refused(self.m.check, bad, KEY, "orders", NOW)

    def test_step1_the_end_is_an_int(self):
        for end in (NOW + 60.0, NOW + 60.5, str(NOW + 60), [NOW + 60], 1e300):
            self.refused(self.m.check, self.token(exp=end), KEY,
                         "orders", NOW)
        claims = self.m.check(self.token(exp=NOW + 1), KEY, "orders", NOW)
        self.assertEqual(claims["exp"], NOW + 1)

    def test_step1_the_signature_comes_first(self):
        for more in ({"aud": "payments"}, {"exp": NOW - 1}):
            self.refused(self.m.check, self.token(key=b"another", **more),
                         KEY, "orders", NOW, word="signature")
        self.refused(self.m.check, "%%%.abc", KEY, "orders", NOW,
                     word="signature")

    def test_step2_only_what_all_three_contain(self):
        task = {"rights": ["read:own"], "aud": "orders"}
        self.assertEqual(self.m.delegate(MARA, DESK, task, NOW), {
            "sub": "mara", "act": "desk-agent", "aud": "orders",
            "rights": ["read:own"], "exp": NOW + 600})

    def test_step2_the_agents_own_rights_do_not_help(self):
        for right in ("read:all", "mail", "refund:own", "fly"):
            task = {"rights": ["read:own", right], "aud": "orders"}
            self.refused(self.m.delegate, MARA, DESK, task, NOW,
                         word=right)

    def test_step2_an_empty_task_gets_nothing(self):
        self.refused(self.m.delegate, MARA, DESK,
                     {"rights": [], "aud": "orders"}, NOW)

    def test_step2_the_minutes(self):
        task = {"rights": ["read:own"], "aud": "orders"}
        for minutes in (1, 45):
            claims = self.m.delegate(MARA, DESK, task, NOW, minutes)
            self.assertEqual(claims["exp"], NOW + 60 * minutes)

    def test_step2_sorted_and_only_the_rights_of_the_task(self):
        rights = ["d", "b", "a", "c"]
        person = {"name": "mara", "rights": rights}
        agent = {"name": "desk-agent", "rights": rights[::-1]}
        for asked, given in ((["b"], ["b"]), (["c", "a"], ["a", "c"]),
                             (["d", "b", "d"], ["b", "d"])):
            claims = self.m.delegate(
                person, agent, {"rights": asked, "aud": "x"}, NOW)
            self.assertEqual(claims["rights"], given)

    def test_step3_limits_add_up(self):
        first = self.m.mint(KEY, "refunds")
        small = self.m.narrow(first, "euros<=50")
        mine = self.m.narrow(small, "customer=mara")
        good = {"euros": 50, "customer": "mara"}
        self.assertTrue(self.m.holds(mine, KEY, good))
        self.assertFalse(self.m.holds(mine, KEY, {**good, "euros": 51}))
        self.assertFalse(
            self.m.holds(mine, KEY, {**good, "customer": "nils"}))
        self.assertTrue(self.m.holds(first, KEY, {}))

    def test_step3_the_old_pass_stays_as_it_was(self):
        first = self.m.mint(KEY, "refunds")
        before = copy.deepcopy(first)
        self.m.narrow(first, "euros<=50")
        self.assertEqual(first, before)

    def test_step3_nobody_can_take_a_limit_away(self):
        first = self.m.narrow(self.m.mint(KEY, "refunds"), "euros<=50")
        mine = self.m.narrow(first, "customer=mara")
        facts = {"euros": 50, "customer": "mara"}
        for forged in (
            {**mine, "limits": []},
            {**mine, "limits": ["customer=mara"]},
            {**mine, "limits": mine["limits"][::-1]},
            {**mine, "limits": ["euros<=500", "customer=mara"]},
            {**mine, "name": "everything"},
            {**mine, "seal": ""},
        ):
            self.assertFalse(self.m.holds(forged, KEY, facts), forged)
        self.assertFalse(self.m.holds(mine, b"other", facts))

    def test_step3_unclear_limits_fail(self):
        for limit in ("euros<=", "euros<=5O", "euros<=-1", "only mara",
                      "", "shop=north", "euros=50", "euros<=" + "9" * 5000):
            pass_ = self.m.narrow(self.m.mint(KEY, "x"), limit)
            self.assertFalse(self.m.holds(pass_, KEY, {"euros": 50}),
                             limit)
        pass_ = self.m.narrow(self.m.mint(KEY, "x"), "euros<=50")
        for value in (None, "5", True, float("nan"), 5.0):
            self.assertFalse(
                self.m.holds(pass_, KEY, {"euros": value}), value)

    def holds_with(self, facts, *limits):
        pass_ = self.m.mint(KEY, "x")
        for limit in limits:
            pass_ = self.m.narrow(pass_, limit)
        return self.m.holds(pass_, KEY, facts)

    def test_step3_each_limit_reads_its_own_fact(self):
        limits = ("euros<=50", "shop=north", "days<=3")
        good = {"euros": 50, "shop": "north", "days": 3}
        self.assertTrue(self.holds_with(good, *limits))
        for bad in ({"days": 4}, {"shop": "south"}, {"euros": 51}):
            self.assertFalse(self.holds_with({**good, **bad}, *limits), bad)
        for name in good:
            less = {k: v for k, v in good.items() if k != name}
            self.assertFalse(self.holds_with(less, *limits), name)

    def test_step3_one_to_twelve_digits(self):
        self.assertTrue(self.holds_with({"n": 5}, "n<=" + "9" * 12))
        self.assertFalse(self.holds_with({"n": 5}, "n<=" + "9" * 13))
        self.assertTrue(self.holds_with({"n": 5}, "n<=5"))

    def test_step3_a_second_sign_belongs_to_the_text(self):
        self.assertTrue(self.holds_with({"note": "a=b"}, "note=a=b"))
        self.assertFalse(self.holds_with({"note": "a"}, "note=a=b"))

    def broker(self, answer="fine"):
        sent = []

        def send(url, headers):
            sent.append((url, headers))
            return answer
        keys = {"billing": ("api.billing.example", "s3cret-value")}
        return self.m.Broker(keys, send), sent

    def test_step4_the_key_goes_to_its_own_host(self):
        b, sent = self.broker()
        url = "https://api.billing.example/v1/invoices?id=7"
        self.assertEqual(b.call("billing", url), "fine")
        self.assertEqual(
            sent, [(url, {"Authorization": "Bearer s3cret-value"})])
        self.assertEqual(b.log, [("billing", url)])

    def test_step4_no_other_place_gets_it(self):
        b, sent = self.broker()
        for url in (
            "https://evil.example/", "http://api.billing.example/",
            "https://api.billing.example.evil.example/",
            "https://api.billing.example@evil.example/",
            "https://me:x@api.billing.example/",
            "https://api.billing.example:8443/",
            "https://evil.example/api.billing.example",
            "https://api.billing.example:x/", "https://[bad/", "",
        ):
            self.refused(b.call, "billing", url)
        self.refused(b.call, "payroll", "https://api.billing.example/")
        self.assertEqual((sent, b.log), ([], []))

    def test_step4_a_failed_request_is_in_the_log(self):
        def send(url, headers):
            raise TimeoutError
        b = self.m.Broker({"billing": ("pay.example", "s3cret")}, send)
        with self.assertRaises(TimeoutError):
            b.call("billing", "https://pay.example/1")
        self.assertEqual(b.log, [("billing", "https://pay.example/1")])

    def test_step4_the_answer_does_not_show_the_key(self):
        b, _ = self.broker("you sent Bearer s3cret-value, thanks")
        shown = b.call("billing", "https://api.billing.example/echo")
        self.assertEqual(shown, "you sent Bearer [key], thanks")

    def test_step4_every_copy_of_the_key_is_hidden(self):
        b, _ = self.broker("s3cret-value, key=s3cret-value;s3cret-value")
        self.assertEqual(b.call("billing", "https://api.billing.example/"),
                         "[key], key=[key];[key]")

    def test_step4_any_port_is_refused(self):
        b, sent = self.broker()
        for port in ("443", "80", "0", "0443"):
            self.refused(b.call, "billing",
                         f"https://api.billing.example:{port}/")
        self.assertEqual(sent, [])

    def test_step4_each_name_has_its_own_host(self):
        sent = []
        b = self.m.Broker(
            {"billing": ("pay.example", "one"),
         "post": ("mail.example", "two")},
            lambda url, headers: sent.append(headers["Authorization"]) or "")
        self.refused(b.call, "billing", "https://mail.example/")
        self.refused(b.call, "post", "https://pay.example/")
        b.call("post", "https://mail.example/")
        self.assertEqual(sent, ["Bearer two"])
