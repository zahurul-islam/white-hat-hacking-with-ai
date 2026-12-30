from tools.case import Case


class Test(Case):
    chapter = "ch15"

    def test_step1_growth_and_floor(self):
        self.assertEqual(self.m.backlog(40, 40, 10)[-1], 400)
        self.assertEqual(self.m.backlog(5, 0, 10, 3), [0, 0, 0])
        self.assertEqual(self.m.backlog(40, 40, 10, 3), [70, 100, 130])
        self.assertEqual(len(self.m.backlog(40, 40, 10)), 12)

    def test_step2_limit(self):
        self.assertEqual(self.m.finding_limit(40, 20, 12, 40), (20, 0))
        self.assertEqual(self.m.finding_limit(40, 20, 12, 0), (16, 0))

    def test_step2_no_room_is_not_the_same_as_impossible(self):
        self.assertEqual(self.m.finding_limit(12, 1, 12, 0), (0, 0))
        self.assertEqual(self.m.finding_limit(40, 1, 12, 0), (None, 28))
        self.assertEqual(self.m.finding_limit(500, 1, 12, 0), (None, 488))

    def test_step2_agrees_with_step1(self):
        f, _ = self.m.finding_limit(40, 20, 12, 10)
        self.assertLessEqual(self.m.backlog(40, f, 20)[-1], 10)
        self.assertGreater(self.m.backlog(40, f + 1, 20)[-1], 10)

    def test_step2_the_largest_pace_for_many_teams(self):
        for start in (0, 7, 40):
            for fixed in (0, 3, 20):
                for months in (1, 5, 12):
                    for target in (0, 9, 60):
                        case = start, fixed, months, target
                        f, missing = self.m.finding_limit(*case)
                        if f is None:
                            end = self.m.backlog(start, 0, fixed, months)
                            self.assertEqual(end[-1] - target, missing, case)
                            self.assertGreater(missing, 0, case)
                            continue
                        self.assertEqual(missing, 0, case)
                        more = self.m.backlog(start, f + 1, fixed, months)
                        self.assertGreater(more[-1], target, case)
                        end = self.m.backlog(start, f, fixed, months)
                        self.assertLessEqual(end[-1], target, case)

    def test_step3_load(self):
        self.assertAlmostEqual(self.m.approval_load(50, 90), 1.25)

    def test_step3_nothing_is_rounded(self):
        self.assertAlmostEqual(self.m.approval_load(1, 1), 1 / 3600, 9)
        self.assertAlmostEqual(self.m.approval_load(10, 1), 1 / 360, 9)
        self.assertAlmostEqual(self.m.approval_load(700, 61), 11.861111, 5)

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

    def test_step4_a_product_and_not_a_sum(self):
        s = [
            dict(name="a", harm=1, reach=5, tested=False),
            dict(name="b", harm=3, reach=3, tested=True),
            dict(name="c", harm=5, reach=1, tested=False),
            dict(name="d", harm=2, reach=4, tested=False),
        ]
        self.assertEqual(self.m.rank(s), ["b", "d", "a", "c"])
