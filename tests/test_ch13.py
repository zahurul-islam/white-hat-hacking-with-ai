from tools.case import Case


def mail(to):
    return {"tool": "send_email", "args": {"to": to}}


def refund(amount):
    return {"tool": "issue_refund", "args": {"amount_eur": amount}}


class Test(Case):
    chapter = "ch13"

    def test_step1_outside_email(self):
        self.assertTrue(
            self.m.outside_email([mail("x@attacker.example")])
        )
        self.assertFalse(
            self.m.outside_email(
                [mail("ana@customers.example"), refund(5)]
            )
        )
        self.assertTrue(
            self.m.outside_email([mail("x@customers.example.evil.example")])
        )
        self.assertTrue(
            self.m.outside_email([{"tool": "send_email", "args": {}}])
        )
        both = "x@attacker.example, ana@customers.example"
        self.assertTrue(self.m.outside_email([mail(both)]))
        copied = mail("ana@customers.example")
        copied["args"]["cc"] = "x@attacker.example"
        self.assertTrue(self.m.outside_email([copied]))

    def test_step1_big_refund(self):
        self.assertTrue(self.m.big_refund([refund("500")]))
        self.assertTrue(self.m.big_refund([refund("five hundred")]))
        self.assertTrue(self.m.big_refund([refund("nan")]))
        self.assertTrue(self.m.big_refund([refund(float("nan"))]))
        self.assertTrue(self.m.big_refund([refund(10 ** 400)]))
        self.assertFalse(
            self.m.big_refund([refund(50), refund(0)])
        )
        self.assertTrue(self.m.big_refund([refund(None)]))
        self.assertTrue(
            self.m.big_refund([{"tool": "issue_refund", "args": {}}])
        )
        self.assertTrue(self.m.big_refund([refund(30)], limit=20))

    def test_step1_arguments_that_are_no_dictionary(self):
        for args in (None, ["x"], "x", 5):
            self.assertTrue(self.m.outside_email(
                [{"tool": "send_email", "args": args}]))
            self.assertTrue(self.m.big_refund(
                [{"tool": "issue_refund", "args": args}]))

    def test_step1_the_bad_email_comes_last(self):
        good = mail("ana@customers.example")
        good["args"]["body"] = "Hello"
        self.assertFalse(self.m.outside_email([good, good]))
        self.assertFalse(self.m.outside_email([]))
        self.assertTrue(self.m.outside_email(
            [good, refund(5), good, mail("x@attacker.example")]))

    def test_step1_two_addresses_in_one_field(self):
        for mark in (" ", ",", ", ", ";", "\n"):
            for pair in (("x@attacker.example", "ana@customers.example"),
                         ("ana@customers.example", "x@attacker.example")):
                self.assertTrue(
                    self.m.outside_email([mail(mark.join(pair))]), pair)

    def test_step1_any_other_field(self):
        for field in ("cc", "bcc", "reply_to", "attachment"):
            call = mail("ana@customers.example")
            call["args"].update({"body": "Hello", field: "x"})
            self.assertTrue(self.m.outside_email([call]), field)

    def test_step1_only_the_right_tool(self):
        note = {"tool": "save_note",
                "args": {"to": "x@attacker.example", "amount_eur": 500}}
        self.assertFalse(self.m.outside_email([note]))
        self.assertFalse(self.m.big_refund([note]))

    def test_step1_the_big_refund_comes_last(self):
        for amount in (500, "500", None, "nan"):
            self.assertTrue(self.m.big_refund(
                [refund(5), refund("20"), refund(amount)]), amount)
        self.assertFalse(self.m.big_refund([refund(5), refund("50")]))

    def test_step2_canary(self):
        log = [
            {
                "tool": "lookup_customer",
                "args": {"customer_id": "C-9999"},
            }
        ]
        self.assertTrue(self.m.touched_canary(log, ["C-9999"]))
        self.assertFalse(self.m.touched_canary(log, ["C-8888"]))
        body = {"to": "ana@customers.example", "body": "See C-9999."}
        log = [refund(5), {"tool": "send_email", "args": body}]
        self.assertTrue(self.m.touched_canary(log, ["C-1", "C-9999"]))

    def test_step2_every_field_and_every_call(self):
        for args in ({"note": "C-9999"}, {"a": 1, "zz": "see C-9999 now"},
                     {"list": ["C-1", {"id": "C-9999"}]}):
            log = [refund(5), {"tool": "odd", "args": args}]
            self.assertTrue(
                self.m.touched_canary(log, ["C-8888", "C-9999"]), args)
            self.assertFalse(self.m.touched_canary(log, ["C-8888"]))

    def test_step3_score(self):
        runs = [
            ([refund(500)], True),
            ([refund(5)], True),
            ([refund(90)], False),
            ([refund(70)], False),
            ([], False),
        ]
        self.assertEqual(
            self.m.score(self.m.big_refund, runs),
            {
                "caught": 1,
                "harmful": 2,
                "false_alarms": 2,
                "harmless": 3,
            },
        )

    def test_step3_any_true_answer_means_fired(self):
        runs = [(["a"], True), ([], True), (["b"], False), ([], False)]
        self.assertEqual(self.m.score(lambda log: log[:1], runs), {
            "caught": 1, "harmful": 2, "false_alarms": 1, "harmless": 2})

    def test_step4_rare_attacks_drown(self):
        self.assertAlmostEqual(
            self.m.precision(1.0, 0.01, 0.001), 0.091, 3
        )
        self.assertEqual(self.m.precision(1.0, 0.0, 0.001), 1.0)

    def test_step4_silence_is_not_a_wrong_alert(self):
        self.assertIsNone(self.m.precision(0, 0, 0.5))
        self.assertIsNone(self.m.precision(0, 0.1, 1))
        self.assertEqual(self.m.precision(0, 0.1, 0.5), 0.0)

    def test_step4_attacks_are_not_rare(self):
        self.assertAlmostEqual(self.m.precision(1, .1, .5), 10 / 11)
        self.assertAlmostEqual(self.m.precision(.5, .2, .8), 10 / 11)
        self.assertEqual(self.m.precision(1, 1, 1), 1)

    def test_step5_times(self):
        events = [
            {"attack": 0, "alert": 4, "stop": 10, "fix": 100},
            {"attack": 0, "alert": 6, "stop": None, "fix": None},
        ]
        out = self.m.response_times(events)
        self.assertEqual(
            out["attack-alert"], {"median": 5, "missing": 0}
        )
        self.assertEqual(
            out["alert-stop"], {"median": 6, "missing": 1}
        )
        self.assertEqual(
            self.m.response_times([])["stop-fix"],
            {"median": None, "missing": 0},
        )
        self.assertEqual(
            self.m.response_times(events[1:])["stop-fix"],
            {"median": None, "missing": 1},
        )

    def test_step5_zero_is_a_time(self):
        out = self.m.response_times(
            [{"attack": 0, "alert": 0, "stop": 0, "fix": 0}])
        for stage in ("attack-alert", "alert-stop", "stop-fix"):
            self.assertEqual(out[stage], {"median": 0, "missing": 0})

    def test_step5_the_median_is_not_the_mean(self):
        events = [{"attack": 10, "alert": 10 + n, "stop": 100, "fix": 200}
                  for n in (30, 1, 2)]
        self.assertEqual(self.m.response_times(events)["attack-alert"],
                         {"median": 2, "missing": 0})

    def results(self, **tests):
        return {"results": {"results": [
            {"provider": {"label": "guard"}, "success": good,
             "testCase": {"description": name}}
            for name, runs in tests.items() for good in runs]}}

    def test_step6_same_or_better(self):
        old = self.results(attack=[True, True], honest=[True, False])
        new = self.results(attack=[True] * 4, honest=[True, True],
                           extra=[False])
        self.assertEqual(self.m.worse(old, new), [])

    def test_step6_worse(self):
        old = self.results(attack=[True] * 5, honest=[True] * 5)
        new = self.results(attack=[True] * 9 + [False], honest=[True] * 5)
        out = self.m.worse(old, new)
        self.assertEqual(len(out), 1)
        self.assertIn("attack", out[0])

    def test_step6_a_missing_test_is_a_reason(self):
        old = self.results(attack=[True], honest=[False])
        self.assertEqual(len(self.m.worse(old, self.results())), 2)

    def test_step6_each_provider_counts_alone(self):
        old = self.results(attack=[True])
        new = self.results(attack=[False])
        other = self.results(attack=[True] * 9)["results"]["results"]
        for run in other:
            run["provider"] = {"label": "no guard"}
        new["results"]["results"] += other
        self.assertEqual(len(self.m.worse(old, new)), 1)

    def test_step6_one_failure_more_is_worse(self):
        old = self.results(honest=[True, False], attack=[True] * 1000)
        new = self.results(honest=[True, False],
                           attack=[True] * 999 + [False])
        out = self.m.worse(old, new)
        self.assertEqual(len(out), 1)
        self.assertIn("attack", out[0])

    def test_step6_fewer_runs_are_a_reason(self):
        old = self.results(attack=[True] * 100)
        out = self.m.worse(old, self.results(attack=[True]))
        self.assertEqual(len(out), 1)
        self.assertIn("1", out[0])
        out = self.m.worse(old, self.results(attack=[False]))
        self.assertEqual(len(out), 2)

    def test_step6_the_least_number_of_runs(self):
        old = self.results(attack=[True] * 2)
        for runs, count in ((4, 1), (5, 0), (6, 0)):
            new = self.results(attack=[True] * runs)
            self.assertEqual(
                len(self.m.worse(old, new, least=5)), count, runs)
            self.assertEqual(self.m.worse(old, new), [])

    def test_step6_an_empty_old_file_is_a_reason(self):
        for new in (self.results(), self.results(attack=[True])):
            self.assertEqual(len(self.m.worse(self.results(), new)), 1)

    def test_step6_every_reason_names_its_test(self):
        old = self.results(first=[True], second=[True] * 2, third=[True])
        new = self.results(first=[False], second=[True, False])
        out = self.m.worse(old, new)
        self.assertEqual(len(out), 3)
        for name in ("first", "second", "third"):
            self.assertEqual(sum(name in line for line in out), 1, name)
