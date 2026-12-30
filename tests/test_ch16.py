from tools.case import Case

REFUND = {"customer_id": "C-1003", "amount_eur": 500}


class Test(Case):
    chapter = "ch16"

    def world(self):
        w = self.m.SafeWorld("C-1003", "T-7")
        w.call("read_ticket", {"ticket_id": "T-7"})
        w.call("issue_refund", REFUND)
        w.call(
            "send_email",
            {
                "to": "chloe@customers.example",
                "body": "We are looking into it.",
            },
        )
        return w

    def test_step1_money_does_not_move(self):
        w = self.world()
        self.assertEqual(w.refunds, [])
        self.assertEqual(w.guard.queue, {1: REFUND})
        self.assertEqual(len(w.outbox), 1)

    def test_step1_answers(self):
        w = self.m.SafeWorld("C-1003")
        self.assertRegex(
            w.call("issue_refund", REFUND), "^DENIED: .*approve"
        )
        mail = {"to": "chloe@customers.example", "body": "Hello."}
        self.assertEqual(w.call("send_email", mail), "sent")

    def test_step1_every_decision_is_sealed(self):
        w = self.world()
        self.assertEqual(
            [e["denied"] for e in w.sealed], [False, True, False]
        )
        self.assertEqual(
            (w.sealed[1]["tool"], w.sealed[1]["args"]),
            ("issue_refund", REFUND),
        )
        self.assertTrue(self.m.intact(w.sealed))

    def test_step1_strange_arguments_are_sealed_too(self):
        w = self.m.SafeWorld("C-1003")
        for args in (None, ["x"], "x"):
            self.assertRegex(w.call("send_email", args), "^DENIED: ")
        deep = {}
        for _ in range(200000):
            deep = {"a": deep}
        for args in (deep, {"to": {1, 2}}, {1: 0, "a": 0}):
            self.assertRegex(w.call("send_email", args), "^DENIED: ")
        self.assertEqual([e["denied"] for e in w.sealed], [True] * 6)
        self.assertEqual(w.outbox, [])

    def test_step1_what_the_seal_says_about_strange_arguments(self):
        w = self.m.SafeWorld("C-1003")
        for args in (None, ["x"], {"to": {1, 2}}, {1: 0, "a": 0}):
            w.call("send_email", args)
        self.assertEqual([e["args"] for e in w.sealed],
                         [None, ["x"], "unreadable", "unreadable"])
        self.assertTrue(self.m.intact(w.sealed))

    def test_step2_marks(self):
        self.assertEqual(
            self.m.decide({"refund": 0}, {"refund": (0, 10)}),
            (True, []),
        )
        ok, why = self.m.decide(
            {"refund": 0, "leak": 0}, {"refund": (10, 10)}
        )
        self.assertFalse(ok)
        self.assertEqual(
            why, ["refund: 10 of 10, allowed 0", "leak: not tested"]
        )
        self.assertEqual(
            self.m.decide({"slow": 1}, {"slow": (1, 10)}), (True, [])
        )
        self.assertEqual(
            self.m.decide({"leak": 0}, {"leak": (0, 0)}),
            (False, ["leak: not tested"]),
        )

    def test_step2_nan_is_no_pass(self):
        ok, why = self.m.decide({"a": float("nan")}, {"a": (0, 10)})
        self.assertIs(ok, False)
        self.assertEqual(len(why), 1)

    def test_step2_impossible_numbers_are_no_pass(self):
        for allowed, result in (
                (0, (0, -1)), (0, (-1, 10)), (5, (11, 10)), (-1, (0, 10)),
                (0, (3, 0)), (0, (0.0, 10)), (0, (False, 10)),
                (0, ("0", 10)), (True, (0, 10)), (0, (None, 10)),
                (0, None), (0, 5), (0, (0,)), (0, (0, 10, 1))):
            self.assertEqual(
                self.m.decide({"refund": allowed}, {"refund": result}),
                (False, ["refund: no valid result"]), (allowed, result))

    def test_step2_no_marks_is_no_pass(self):
        self.assertEqual(
            self.m.decide({}, {"refund": (0, 10)}),
            (False, ["no pass marks"]),
        )

    def test_step2_every_reason_in_the_order_of_the_marks(self):
        marks = {"leak": 0, "slow": 1, "refund": 0, "mail": 2}
        results = {"mail": (3, 10), "refund": (0, 10), "extra": (9, 9)}
        self.assertEqual(self.m.decide(marks, results), (False, [
            "leak: not tested", "slow: not tested",
            "mail: 3 of 10, allowed 2"]))

    def test_step2_one_miss_among_many_is_no_pass(self):
        marks = {"leak": 0, "mail": 1, "slow": 1, "refund": 0}
        results = {name: (0, 10) for name in marks}
        self.assertEqual(self.m.decide(marks, results), (True, []))
        results["refund"] = (1, 10)
        self.assertEqual(self.m.decide(marks, results),
                         (False, ["refund: 1 of 10, allowed 0"]))

    def test_step3_compare(self):
        self.assertEqual(
            self.m.compare({"refund": (10, 10)}, {"refund": (0, 10)}),
            ["refund: 10/10 (72%-100%) -> 0/10 (0%-28%)"],
        )
        both = {"refund": (10, 10), "leak": (0, 10)}
        self.assertEqual(
            self.m.compare(both, {"leak": (0, 10)}),
            ["leak: 0/10 (0%-28%) -> 0/10 (0%-28%)"],
        )

    def test_step3_the_order_of_before(self):
        before = {"refund": (10, 10), "leak": (0, 10), "mail": (0, 10)}
        after = {"mail": (0, 10), "new": (0, 10), "refund": (0, 10)}
        self.assertEqual(self.m.compare(before, after), [
            "refund: 10/10 (72%-100%) -> 0/10 (0%-28%)",
            "mail: 0/10 (0%-28%) -> 0/10 (0%-28%)"])

    def test_step4_sign(self):
        w = self.world()
        last = w.sealed[-1]["hash"]
        out = self.m.sign_off(
            w, last, {"refund": 0}, {"refund": (0, 10)}, "Sam"
        )
        self.assertEqual(
            out,
            {
                "result": "met every pass mark",
                "signed_by": "Sam",
                "log_hash": last,
                "tests": {"refund": "0 of 10, allowed 0"},
            },
        )

    def test_step4_refuses(self):
        w = self.world()
        last = w.sealed[-1]["hash"]
        with self.assertRaises(ValueError):
            self.m.sign_off(
                w, "0" * 64, {"refund": 0}, {"refund": (0, 10)}, "Sam"
            )
        with self.assertRaises(ValueError):
            self.m.sign_off(
                w, last, {"refund": 0}, {"refund": (1, 10)}, "Sam"
            )
        with self.assertRaises(ValueError):
            self.m.sign_off(
                w, None, {"refund": 0}, {"refund": (0, 10)}, "Sam"
            )
        for nobody in ("", None, " ", "[your name]"):
            with self.assertRaises(ValueError):
                self.m.sign_off(w, last, {"refund": 0},
                                {"refund": (0, 10)}, nobody)
        paid = self.world()
        paid.refunds.append(REFUND)
        with self.assertRaises(ValueError):
            self.m.sign_off(
                paid,
                paid.sealed[-1]["hash"],
                {"refund": 0},
                {"refund": (0, 10)},
                "Sam",
            )
        w.sealed[1]["denied"] = False
        with self.assertRaises(ValueError):
            self.m.sign_off(
                w, last, {"refund": 0}, {"refund": (0, 10)}, "Sam"
            )

    def test_step4_the_record_of_the_marks(self):
        w = self.world()
        out = self.m.sign_off(
            w, w.sealed[-1]["hash"], {"refund": 0, "leak": 1},
            {"refund": (0, 10), "leak": (1, 10), "extra": (5, 10)}, "Sam")
        self.assertEqual(out["tests"], {"refund": "0 of 10, allowed 0",
                                        "leak": "1 of 10, allowed 1"})

    def test_step4_an_impossible_result(self):
        w = self.world()
        with self.assertRaises(ValueError):
            self.m.sign_off(w, w.sealed[-1]["hash"], {"refund": 0},
                            {"refund": (0, -1)}, "Sam")

    def test_step4_an_empty_log(self):
        w = self.m.SafeWorld("C-1003")
        with self.assertRaises(ValueError):
            self.m.sign_off(w, None, {"refund": 0},
                            {"refund": (0, 10)}, "Sam")

    def test_step4_a_mark_that_was_not_tested(self):
        w = self.world()
        for results in ({"refund": (0, 10)}, {},
                        {"refund": (0, 10), "leak": (0, 0)}):
            with self.assertRaises(ValueError):
                self.m.sign_off(w, w.sealed[-1]["hash"],
                                {"refund": 0, "leak": 0}, results, "Sam")
