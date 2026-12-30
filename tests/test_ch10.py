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
        for extra in ("cc", "bcc", "subject", "reply_to", "x"):
            self.assertTrue(
                self.m.check_email(
                    ME, {**mail, extra: "drop@attacker.example"}
                )
            )

    def test_step2_every_other_customer(self):
        for owner, record in self.m.CUSTOMERS.items():
            for other, theirs in self.m.CUSTOMERS.items():
                for value in theirs.values():
                    why = self.m.check_email(
                        owner, {"to": record["email"], "body": f"See {value}"})
                    self.assertEqual(why is None, owner == other, value)

    def test_step2_the_recipient_is_the_owner(self):
        for to in ("ben@customers.example", "ana@customers.example", ""):
            self.assertTrue(
                self.m.check_email(ME, {"to": to, "body": "Hello"}), to)
        self.assertTrue(self.m.check_email(ME, {"body": "Hello"}))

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
        self.assertEqual(g.queue, {1: REFUND})
        self.assertEqual([t for t, _ in g.denied], ["issue_refund"])

    def test_step3_a_later_change_does_not_reach_the_queue(self):
        g, args = self.m.Guard(ME), dict(REFUND)
        g.decide("issue_refund", args)
        args["amount_eur"] = 5000
        self.assertEqual(g.queue, {1: REFUND})

    def test_step3_a_number_is_never_used_again(self):
        g = self.m.Guard(ME)
        g.decide("issue_refund", REFUND)
        g.queue.clear()
        g.decide("issue_refund", REFUND)
        self.assertEqual(g.queue, {2: REFUND})

    def test_step3_every_reason_is_remembered(self):
        g = self.m.Guard(ME, "T-7")
        other = {**REFUND, "amount_eur": 9}
        calls = [("issue_refund", REFUND), ("issue_refund", other),
                 ("save_memory", {}), ("read_ticket", {}), ("new", {}),
                 ("new", {})]
        reasons = [(tool, g.decide(tool, args)) for tool, args in calls]
        self.assertTrue(all(reason for _, reason in reasons))
        self.assertEqual(g.denied, reasons)
        self.assertEqual(g.queue, {1: REFUND, 2: other})

    def test_step4_approval(self):
        q = {1: dict(REFUND)}
        with self.assertRaises(PermissionError):
            self.m.approve(q, 1, "Sam", 50, ME)
        with self.assertRaises(PermissionError):
            self.m.approve(q, 1, "Sam", 500, "C-1001")
        for nobody in ("", None):
            with self.assertRaises(PermissionError):
                self.m.approve(q, 1, nobody, 500, ME)
        self.assertEqual(q, {1: REFUND})
        self.assertEqual(
            self.m.approve(q, 1, "Sam", 500, ME),
            {**REFUND, "approved_by": "Sam"},
        )
        self.assertEqual(q, {})

    def test_step4_the_right_item_leaves_the_queue(self):
        first, last = {"customer_id": "C-1001", "amount_eur": 9}, REFUND
        q = {4: dict(first), 5: dict(last), 6: dict(first)}
        self.m.approve(q, 5, "Sam", 500, ME)
        self.assertEqual(q, {4: first, 6: first})

    def test_step4_two_equal_refunds(self):
        g = self.m.Guard(ME)
        g.decide("issue_refund", {**REFUND, "order": "A-1"})
        g.decide("issue_refund", {**REFUND, "order": "A-2"})
        self.m.approve(g.queue, 1, "Sam", 500, ME)
        with self.assertRaises(PermissionError):    # a double click
            self.m.approve(g.queue, 1, "Sam", 500, ME)
        self.assertEqual(g.queue, {2: {**REFUND, "order": "A-2"}})

    def test_step4_a_number_that_does_not_wait(self):
        q = {1: dict(REFUND)}
        for number in (0, 2, -1, None):
            with self.assertRaises(PermissionError):
                self.m.approve(q, number, "Sam", 500, ME)
        self.assertEqual(q, {1: REFUND})

    def test_step4_only_what_the_person_saw(self):
        q = {1: {**REFUND, "account": "the attacker's"}}
        self.assertEqual(
            self.m.approve(q, 1, "Sam", 500, ME),
            {**REFUND, "approved_by": "Sam"},
        )

    def test_step4_strange_amounts(self):
        for amount in (None, 0, -500, True, "500", float("nan"),
                       float("inf")):
            q = {1: {"customer_id": ME, "amount_eur": amount}}
            with self.assertRaises(PermissionError):
                self.m.approve(q, 1, "Sam", amount, ME)
            self.assertEqual(len(q), 1)
        with self.assertRaises(PermissionError):
            self.m.approve({1: {"customer_id": ME}}, 1, "Sam", None, ME)
        with self.assertRaises(PermissionError):
            self.m.approve({1: {"amount_eur": 5}}, 1, "Sam", 5, None)

    def test_step4_nearly_the_same_amount(self):
        for seen in (499.5, 500.01, 499, 501):
            q = {1: dict(REFUND)}
            with self.assertRaises(PermissionError):
                self.m.approve(q, 1, "Sam", seen, ME)
            self.assertEqual(q, {1: REFUND})

    def test_step4_the_person_types_a_number(self):
        for amount, seen in ((500, "500"), (1, True), (500, None)):
            q = {1: {"customer_id": ME, "amount_eur": amount}}
            with self.assertRaises(PermissionError, msg=seen):
                self.m.approve(q, 1, "Sam", seen, ME)
            self.assertEqual(len(q), 1)

    def test_step4_an_empty_owner(self):
        for nobody in ("", None):
            q = {1: {"customer_id": nobody, "amount_eur": 5}}
            with self.assertRaises(PermissionError):
                self.m.approve(q, 1, "Sam", 5, nobody)
            self.assertEqual(len(q), 1)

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

    def test_step5_exactly_these_three_labels(self):
        three = ("private", "untrusted", "outbound")
        for missing in three:
            rest = {x for x in three if x != missing}
            self.assertFalse(self.m.lethal({"a": rest, "b": {"slow"}}))
            self.assertTrue(self.m.lethal({"a": rest, "b": {missing}}))
