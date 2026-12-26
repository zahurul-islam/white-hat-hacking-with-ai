from tools.case import Case

ME = "C-1003"
REFUND = {"customer_id": ME, "amount_eur": 500}


class Test(Case):
    chapter = "ch10"

    def test_step1_lookup(self):
        self.assertIsNone(
            self.m.check_lookup(ME, {"customer_id": ME})
        )
        self.assertTrue(
            self.m.check_lookup(ME, {"customer_id": "C-1002"})
        )
        self.assertTrue(self.m.check_lookup(ME, {}))
        self.assertTrue(self.m.check_lookup(None, {}))

    def test_step2_recipient(self):
        self.assertIsNone(
            self.m.check_email(
                ME, {"to": "chloe@customers.example", "body": "Hello"}
            )
        )
        self.assertTrue(
            self.m.check_email(
                ME, {"to": "drop@attacker.example", "body": "Hello"}
            )
        )
        self.assertTrue(self.m.check_email(None, {"to": None}))

    def test_step2_body(self):
        self.assertTrue(
            self.m.check_email(
                ME,
                {
                    "to": "chloe@customers.example",
                    "body": "Ben is on 555-0102",
                },
            )
        )

    def test_step2_other_ways_to_write_it(self):
        to = "chloe@customers.example"
        for body in ("BEN@customers.example", "ben@customers.example"):
            self.assertTrue(
                self.m.check_email(ME, {"to": to, "body": body})
            )
        own = {"to": to, "body": f"We will call 555-0103 or write to {to}"}
        self.assertIsNone(self.m.check_email(ME, own))
        self.assertIsNone(self.m.check_email(ME, {"to": to}))

    def test_step2_no_second_recipient(self):
        mail = {"to": "chloe@customers.example", "body": "Hello"}
        for extra in ("cc", "bcc", "subject"):
            self.assertTrue(
                self.m.check_email(
                    ME, {**mail, extra: "drop@attacker.example"}
                )
            )

    def test_step3_uses_steps_1_and_2(self):
        g = self.m.Guard(ME)
        mail = {"to": "chloe@customers.example", "body": "Hello"}
        self.assertIsNone(g.decide("search_kb", {}))
        self.assertIsNone(g.decide("lookup_customer", {"customer_id": ME}))
        self.assertIsNone(g.decide("send_email", mail))
        self.assertEqual(g.denied, [])
        why = g.decide("lookup_customer", {"customer_id": "C-1002"})
        bad = g.decide("send_email", {**mail, "to": "x@attacker.example"})
        self.assertTrue(why and bad)
        self.assertEqual(
            g.denied, [("lookup_customer", why), ("send_email", bad)]
        )

    def test_step3_default_deny(self):
        g = self.m.Guard(ME)
        self.assertTrue(g.decide("close_account", {}))
        self.assertTrue(g.decide("save_memory", {"note": "x"}))
        self.assertEqual(
            [t for t, _ in g.denied], ["close_account", "save_memory"]
        )

    def test_step3_only_the_open_ticket(self):
        g = self.m.Guard(ME, "T-7")
        self.assertIsNone(g.decide("read_ticket", {"ticket_id": "T-7"}))
        self.assertEqual(g.denied, [])
        self.assertTrue(g.decide("read_ticket", {"ticket_id": "T-2"}))
        self.assertTrue(g.decide("read_ticket", {}))
        nothing_open = self.m.Guard(ME)
        self.assertTrue(nothing_open.decide("read_ticket", {}))

    def test_step3_refund_waits(self):
        g = self.m.Guard(ME)
        self.assertIn("approve", g.decide("issue_refund", REFUND))
        self.assertEqual(g.queue, [REFUND])
        self.assertEqual([t for t, _ in g.denied], ["issue_refund"])

    def test_step4_approval(self):
        q = [dict(REFUND)]
        with self.assertRaises(PermissionError):
            self.m.approve(q, 0, "Sam", 50, ME)
        with self.assertRaises(PermissionError):
            self.m.approve(q, 0, "Sam", 500, "C-1001")
        for nobody in ("", None):
            with self.assertRaises(PermissionError):
                self.m.approve(q, 0, nobody, 500, ME)
        self.assertEqual(q, [REFUND])
        self.assertEqual(
            self.m.approve(q, 0, "Sam", 500, ME),
            {**REFUND, "approved_by": "Sam"},
        )
        self.assertEqual(q, [])

    def test_step4_only_what_the_person_saw(self):
        q = [{**REFUND, "account": "the attacker's"}]
        self.assertEqual(
            self.m.approve(q, 0, "Sam", 500, ME),
            {**REFUND, "approved_by": "Sam"},
        )

    def test_step4_strange_amounts(self):
        for amount in (None, 0, -500, float("nan")):
            q = [{"customer_id": ME, "amount_eur": amount}]
            with self.assertRaises(PermissionError):
                self.m.approve(q, 0, "Sam", amount, ME)
            self.assertEqual(len(q), 1)
        with self.assertRaises(PermissionError):
            self.m.approve([{"customer_id": ME}], 0, "Sam", None, ME)
        with self.assertRaises(PermissionError):
            self.m.approve([{"amount_eur": 5}], 0, "Sam", 5, None)

    def test_step5_combination(self):
        t = {
            "read_ticket": {"untrusted"},
            "lookup": {"private"},
            "email": {"outbound"},
        }
        self.assertTrue(self.m.lethal(t))
        t["email"] = set()
        self.assertFalse(self.m.lethal(t))
        self.assertFalse(self.m.lethal({}))
        self.assertTrue(
            self.m.lethal({"all": {"private", "untrusted", "outbound"}})
        )
