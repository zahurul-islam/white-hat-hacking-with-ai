from tools.case import Case


class Test(Case):
    chapter = "ch12"

    def failing(self, times, error):
        left = [times]

        def action():
            if left[0]:
                left[0] -= 1
                raise error
            return "paid"

        return action

    def test_step1_waits_longer(self):
        waits = []
        action = self.failing(3, self.m.Temporary("busy"))
        self.assertEqual(self.m.retry(action, waits.append), "paid")
        self.assertEqual(waits, [1, 2, 4])

    def test_step1_unknown_is_not_repeated(self):
        waits = []
        action = self.failing(1, self.m.Unknown("no answer"))
        with self.assertRaises(self.m.Unknown):
            self.m.retry(action, waits.append)
        self.assertEqual(waits, [])

    def test_step1_gives_up(self):
        waits = []
        action = self.failing(9, self.m.Temporary("busy"))
        with self.assertRaises(self.m.Temporary):
            self.m.retry(action, waits.append, tries=3)
        self.assertEqual(waits, [1, 2])

    def test_step1_first_wait(self):
        waits = []
        action = self.failing(2, self.m.Temporary("busy"))
        self.m.retry(action, waits.append, first=5)
        self.assertEqual(waits, [5, 10])

    def test_step1_at_least_one_try(self):
        with self.assertRaises(ValueError):
            self.m.retry(lambda: "ok", None, tries=0)

    def test_step2_pays_once(self):
        once, paid = self.m.Once(), []

        def pay():
            paid.append(18)
            return "receipt 1"

        self.assertEqual(once.run("T-1", pay), ("done", "receipt 1"))
        self.assertEqual(once.run("T-1", pay), ("repeat", "receipt 1"))
        self.assertEqual(paid, [18])

    def test_step2_lost_answer(self):
        once, paid = self.m.Once(), []

        def pay():
            paid.append(18)
            raise self.m.Unknown("no answer")

        self.assertEqual(once.run("T-1", pay), ("unknown", None))
        self.assertEqual(once.run("T-1", pay), ("unknown", None))
        self.assertEqual(paid, [18])

    def test_step2_other_errors_are_unknown_too(self):
        once = self.m.Once()
        action = self.failing(1, RuntimeError("line cut"))
        self.assertEqual(once.run("T-1", action), ("unknown", None))
        self.assertEqual(once.run("T-1", action), ("unknown", None))

    def test_step2_note_comes_before_the_action(self):
        once, inner = self.m.Once(), []

        def pay():
            inner.append(once.run("T-1", lambda: "second payment"))
            return "receipt 1"

        self.assertEqual(once.run("T-1", pay), ("done", "receipt 1"))
        self.assertEqual(inner, [("unknown", None)])

    def test_step2_temporary_may_try_again(self):
        once = self.m.Once()
        action = self.failing(1, self.m.Temporary("busy"))
        with self.assertRaises(self.m.Temporary):
            once.run("T-1", action)
        self.assertEqual(once.run("T-1", action), ("done", "paid"))

    def test_step3_opens_and_rests(self):
        now, calls = [0], []

        def broken():
            calls.append(now[0])
            raise self.m.Unknown("no answer")

        breaker = self.m.Breaker(lambda: now[0], limit=2, rest=60)
        for _ in range(2):
            with self.assertRaises(self.m.Unknown):
                breaker.call(broken)
        with self.assertRaises(self.m.Temporary):
            breaker.call(broken)
        self.assertEqual(calls, [0, 0])
        now[0] = 60
        self.assertEqual(breaker.call(lambda: "up"), "up")
        self.assertEqual(breaker.call(lambda: "up"), "up")

    def test_step3_success_resets(self):
        breaker = self.m.Breaker(lambda: 0, limit=2)
        for _ in range(3):
            with self.assertRaises(self.m.Unknown):
                breaker.call(self.failing(1, self.m.Unknown("x")))
            self.assertEqual(breaker.call(lambda: "up"), "up")

    def test_step3_one_test_call(self):
        now, inner = [0], []
        breaker = self.m.Breaker(lambda: now[0], limit=1, rest=60)
        with self.assertRaises(self.m.Unknown):
            breaker.call(self.failing(1, self.m.Unknown("x")))
        now[0] = 61

        def slow():
            now[0] += 500               # longer than the rest
            try:
                breaker.call(lambda: "second call")
            except self.m.Temporary:
                inner.append("refused")
            return "ok"

        self.assertEqual(breaker.call(slow), "ok")
        self.assertEqual(inner, ["refused"])

    def test_step3_failed_test_call_rests_again(self):
        now = [0]
        breaker = self.m.Breaker(lambda: now[0], limit=2, rest=60)
        for now[0] in (0, 0, 60):
            with self.assertRaises(self.m.Unknown):
                breaker.call(self.failing(1, self.m.Unknown("x")))
        now[0] = 119
        with self.assertRaises(self.m.Temporary):
            breaker.call(lambda: "up")
        now[0] = 120
        self.assertEqual(breaker.call(lambda: "up"), "up")

    def test_step3_bad_input_is_not_an_outage(self):
        breaker = self.m.Breaker(lambda: 0, limit=1)
        with self.assertRaises(KeyError):
            breaker.call(self.failing(1, KeyError("bad id")))
        self.assertEqual(breaker.call(lambda: "up"), "up")

    def test_step4_limits(self):
        budget = self.m.Budget(steps=3, euros=50)
        budget.spend(steps=1, euros=30)
        with self.assertRaises(PermissionError):
            budget.spend(steps=1, euros=30)
        self.assertEqual(budget.used, {"steps": 1, "euros": 30})
        budget.spend(euros=20)

    def test_step4_bad_amounts(self):
        budget = self.m.Budget(euros=50)
        for amount in (-10, float("nan")):
            with self.assertRaises(ValueError):
                budget.spend(euros=amount)
        with self.assertRaises(PermissionError):
            budget.spend(emails=1)
        with self.assertRaises(PermissionError):
            budget.spend(euros=20, emails=1)
        self.assertEqual(budget.used, {"euros": 0})

    def test_step5_reverse_order(self):
        log = []

        def broken():
            raise RuntimeError("no stock")

        steps = [
            ("refund", lambda: log.append("+r"), lambda: log.append("-r")),
            ("label", lambda: log.append("+l"), lambda: log.append("-l")),
            ("ship", broken, None),
        ]
        finished, report = self.m.all_or_nothing(steps)
        self.assertFalse(finished)
        self.assertEqual(log, ["+r", "+l", "-l", "-r"])
        self.assertEqual(
            report,
            ["refund: done", "label: done", "ship: failed, no stock",
             "label: undone", "refund: undone"],
        )

    def test_step5_email_needs_a_person(self):
        def broken():
            raise RuntimeError("no stock")

        steps = [("email", lambda: None, None), ("ship", broken, None)]
        finished, report = self.m.all_or_nothing(steps)
        self.assertFalse(finished)
        self.assertEqual(
            report[-1], "email: NEEDS A PERSON, cannot be undone"
        )

    def test_step5_undo_fails_and_the_rest_goes_on(self):
        log = []

        def lost():
            raise self.m.Unknown("no answer")

        def stuck():
            raise RuntimeError("printer off")

        steps = [
            ("refund", lambda: None, lambda: log.append("-r")),
            ("label", lambda: None, stuck),
            ("ship", lost, None),
            ("email", lambda: log.append("+e"), None),
        ]
        finished, report = self.m.all_or_nothing(steps)
        self.assertFalse(finished)
        self.assertEqual(log, ["-r"])
        self.assertEqual(
            report[2:],
            ["ship: NEEDS A PERSON, no answer",
             "label: NEEDS A PERSON, printer off", "refund: undone"],
        )

    def test_step5_all_good(self):
        steps = [("a", lambda: None, None), ("b", lambda: None, None)]
        self.assertEqual(
            self.m.all_or_nothing(steps), (True, ["a: done", "b: done"])
        )

    def test_step5_unknown_needs_a_person(self):
        def lost():
            raise self.m.Unknown("no answer")

        self.assertEqual(
            self.m.all_or_nothing([("refund", lost, None)]),
            (False, ["refund: NEEDS A PERSON, no answer"]),
        )
