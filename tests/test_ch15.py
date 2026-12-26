from tools.case import Case


class Test(Case):
    chapter = "ch15"

    def test_step1_growth_and_floor(self):
        self.assertEqual(self.m.backlog(40, 40, 10)[-1], 400)
        self.assertEqual(self.m.backlog(5, 0, 10, 3), [0, 0, 0])
        self.assertEqual(self.m.backlog(40, 40, 10, 3), [70, 100, 130])
        self.assertEqual(len(self.m.backlog(40, 40, 10)), 12)

    def test_step2_limit(self):
        self.assertEqual(self.m.finding_limit(40, 20, 12, 40), 20)
        self.assertEqual(self.m.finding_limit(40, 20, 12, 0), 16)
        self.assertEqual(self.m.finding_limit(500, 1, 12, 0), 0)

    def test_step2_agrees_with_step1(self):
        f = self.m.finding_limit(40, 20, 12, 10)
        self.assertLessEqual(self.m.backlog(40, f, 20)[-1], 10)
        self.assertGreater(self.m.backlog(40, f + 1, 20)[-1], 10)

    def test_step3_load(self):
        self.assertAlmostEqual(self.m.approval_load(50, 90), 1.25)

    def test_step4_rank(self):
        s = [
            dict(name="chatbot", harm=1, reach=5, tested=True),
            dict(name="refunds", harm=5, reach=4, tested=True),
            dict(name="wages", harm=5, reach=4, tested=False),
        ]
        self.assertEqual(
            self.m.rank(s), ["wages", "refunds", "chatbot"]
        )

    def test_step4_product_and_names(self):
        s = [
            dict(name="b", harm=2, reach=5, tested=True),
            dict(name="a", harm=2, reach=5, tested=True),
            dict(name="c", harm=5, reach=1, tested=False),
        ]
        self.assertEqual(self.m.rank(s), ["a", "b", "c"])
