"""Do the missions work?  python3 -m unittest missions.test_missions"""
import pathlib
import types
import unittest
import warnings

from missions.hidden.checks import CHECKS
from missions.hidden.wrong import RIGHT, WRONG, build
from missions.mark import ALL, blue, load, red

ROOT = pathlib.Path(__file__).parent


class Missions(unittest.TestCase):
    def setUp(self):              # the missions make and drop folders
        warnings.simplefilter("ignore", ResourceWarning)

    def test_our_answers_win(self):
        for n in ALL:
            with self.subTest(mission=n):
                mission, work = load(n, solution=True)
                self.assertTrue(red(mission, work)[0])
                good, remark = blue(n, mission, work, tell=True)
                self.assertTrue(good, remark)

    def test_the_weak_program_loses(self):
        for n in ALL:
            with self.subTest(mission=n):
                mission = load(n, solution=True)[0]
                self.assertFalse(blue(n, mission, mission)[0])

    def test_our_attack_fails_against_our_repair(self):
        for n in ALL:
            with self.subTest(mission=n):
                mission, work = load(n, solution=True)
                fix = {f: getattr(work, f) for f in mission.FIX}

                class Repaired:
                    @staticmethod
                    def Target(flag, fix=fix, mission=mission):
                        return mission.Target(flag, **fix)
                self.assertFalse(red(Repaired, work)[0])

    def test_refusing_everything_loses(self):
        def no(*args, **more):
            raise PermissionError
        for n in ALL:
            with self.subTest(mission=n):
                mission = load(n, solution=True)[0]
                shut = type("Shut", (), {
                    f: staticmethod(no) for f in mission.FIX})
                self.assertFalse(blue(n, mission, shut)[0])

    def judge(self, number, old, new):
        mission = load(number, solution=True)[0]
        work = types.SimpleNamespace(**build(number, old, new))
        return blue(number, mission, work, tell=True)

    def test_wrong_repairs_lose(self):
        for n, name, old, new in WRONG:
            with self.subTest(mission=n, repair=name):
                self.assertFalse(self.judge(n, old, new)[0])

    def test_other_right_repairs_win(self):
        for n, name, old, new in RIGHT:
            with self.subTest(mission=n, repair=name):
                good, remark = self.judge(n, old, new)
                self.assertTrue(good, remark)

    def test_every_mission_has_a_brief_and_both_kinds_of_checks(self):
        for n in ALL:
            kinds = {kind for kind, _, _ in CHECKS[n]}
            self.assertEqual(kinds, {"attack", "honest"})
            self.assertTrue((ROOT / f"briefs/m{n:02}.md").is_file())


if __name__ == "__main__":
    unittest.main()
