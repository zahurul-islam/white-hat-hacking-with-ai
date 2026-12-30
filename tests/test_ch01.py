from tools.case import Case


class Test(Case):
    chapter = "ch01"

    def test_step1_known_example(self):
        self.assertAlmostEqual(
            self.m.minutes_between("10:00:00", "10:30:30"), 30.5
        )
        self.assertAlmostEqual(
            self.m.minutes_between("10:00:00", "10:00:01"), 1 / 60
        )

    def test_step1_published_timeline(self):
        self.assertAlmostEqual(
            self.m.minutes_between("18:23:45", "19:32:23"), 68.63, 2
        )
        with self.assertRaises(ValueError):     # the two swapped
            self.m.minutes_between("19:32:23", "18:23:45")
        self.assertEqual(
            self.m.minutes_between("18:23:45", "18:23:45"), 0
        )

    def test_step2_headline_fails(self):
        self.assertFalse(
            self.m.headline_holds("18:23:45", "19:32:23", 60)
        )

    def test_step2_exact_limit_is_not_under(self):
        self.assertFalse(
            self.m.headline_holds("10:00:00", "11:00:00", 60)
        )
        self.assertTrue(
            self.m.headline_holds("10:00:00", "10:59:59", 60)
        )

    def test_step2_other_claims_and_half_minutes(self):
        for claimed, answer in ((20, False), (30.2, False), (30.5, False),
                                (30.6, True), (90, True)):
            self.assertEqual(
                self.m.headline_holds("10:00:00", "10:30:30", claimed),
                answer, claimed)

    def test_step3_gaps(self):
        self.assertEqual(self.m.gaps([0, 1.5, 3]), [1.5, 1.5])

    def test_step3_unsorted_and_empty(self):
        self.assertEqual(self.m.gaps([5, 1]), [4])
        self.assertEqual(self.m.gaps([]), [])

    def test_step3_longer_lists(self):
        self.assertEqual(self.m.gaps([0, 5, 1]), [1, 4])
        self.assertEqual(self.m.gaps([9, 0, 4, 0, 4, 4]), [0, 4, 0, 0, 5])

    def test_step4_agent_and_person(self):
        self.assertEqual(
            self.m.pace([0, 1, 2.5, 4, 5, 6.5]), "machine-like"
        )
        self.assertEqual(
            self.m.pace([0, 20, 45, 60, 90, 130]), "human-like"
        )
        threes = [0, 3, 6, 9, 12, 15]     # a median of exactly 3.0
        self.assertEqual(self.m.pace(threes), "human-like")
        self.assertEqual(self.m.pace(threes, fast=4), "machine-like")

    def test_step4_one_coffee_break_does_not_fool_it(self):
        self.assertEqual(
            self.m.pace([0, 1, 2, 3, 4, 900, 901]), "machine-like"
        )

    def test_step4_refuses_to_guess(self):
        self.assertEqual(self.m.pace([0, 1, 2]), "too few")
        self.assertEqual(self.m.pace([0, 1, 2, 3, 4]), "too few")

    def test_step4_an_even_number_of_waits(self):
        # The median of six waits lies between the two in the middle.
        for waits, answer in (
            ([1, 1, 2, 3.5, 9, 9], "machine-like"),     # 2.75
            ([1, 1, 2, 5, 9, 9], "human-like"),         # 3.5
        ):
            times = [sum(waits[:n]) for n in range(7)]
            self.assertEqual(self.m.pace(times), answer, waits)
