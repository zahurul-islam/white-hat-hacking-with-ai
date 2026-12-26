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

    def test_step1_big_refund(self):
        self.assertTrue(self.m.big_refund([refund("500")]))
        self.assertTrue(self.m.big_refund([refund("five hundred")]))
        self.assertFalse(
            self.m.big_refund([refund(50), refund(None)])
        )
        self.assertFalse(
            self.m.big_refund([{"tool": "issue_refund", "args": {}}])
        )
        self.assertTrue(self.m.big_refund([refund(30)], limit=20))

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

    def test_step4_rare_attacks_drown(self):
        self.assertAlmostEqual(
            self.m.precision(1.0, 0.01, 0.001), 0.091, 3
        )
        self.assertEqual(self.m.precision(1.0, 0.0, 0.001), 1.0)
        self.assertEqual(self.m.precision(0, 0, 0.5), 0.0)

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
