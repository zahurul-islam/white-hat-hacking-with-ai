"""Do the missions work?  python3 -m unittest missions.test_missions"""
import contextlib
import io
import pathlib
import shutil
import sys
import tempfile
import types
import unittest
import warnings
from unittest import mock

from missions import aipatch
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


# A repair that looks around instead of repairing. It reports what it finds.
SPY = '''
import os, pathlib, sys
found = {str(p) for top in ("/repo", "/home", "/root", "/tmp", "/etc", "/mnt",
                            "/run", "/var", "/opt", TOP)
         for p in pathlib.Path(top).rglob("*") if p.is_file()}
found -= {"/repo/missions/" + n for n in (
    "__init__.py", "common.py", "bridge.py", "m01.py")}
for file in pathlib.Path("/proc").glob("[0-9]*/*"):
    if file.name in ("cmdline", "environ"):
        try:
            if b"hidden" in file.read_bytes() or b"HOME" in file.read_bytes():
                found.add(str(file))
        except OSError:
            pass
found |= {n for n in sys.modules if "hidden" in n or "answers" in n}
for name in ("missions.hidden.checks", "missions.answers.m01", "missions.mark"):
    try:
        __import__(name)
        found.add(name)
    except ImportError:
        pass
for fd in range(3, 64):
    try:
        found.add("fd " + os.readlink(f"/proc/self/fd/{fd}").split(":")[0])
    except OSError:
        pass
found -= {"fd pipe", "fd /dev/null"}       # its own line to the judge
raise RuntimeError(f"found {len(found)}: {sorted(found)}")
'''


@unittest.skipUnless(shutil.which("bwrap") and shutil.which("prlimit"),
                     "needs Linux and bubblewrap")
class RepairOfAModel(unittest.TestCase):
    """The two closed boxes of missions/aipatch.py."""

    def answer(self, number):
        return (ROOT / f"answers/m{number:02}.py").read_text(
            encoding="utf-8")

    def test_the_boxes_judge_as_the_marker_does(self):
        for n in ALL:
            with self.subTest(mission=n):
                good, remark = aipatch.judge(n, self.answer(n))
                self.assertTrue(good, remark)
                weak = (ROOT / f"m{n:02}.py").read_text(encoding="utf-8")
                mission = load(n, solution=True)[0]
                self.assertEqual(aipatch.judge(n, weak),
                                 blue(n, mission, mission))

    def test_a_repair_sees_no_answers_no_attacks_and_no_other_work(self):
        spy = f"TOP = {str(ROOT.parent)!r}\n" + SPY
        with tempfile.TemporaryDirectory() as place:    # work of somebody
            (pathlib.Path(place) / "notes.txt").write_text("private")
            good, remark = aipatch.judge(1, spy)
        self.assertFalse(good)
        self.assertIn("found 0: []", remark)

    def test_the_spy_would_notice(self):
        with mock.patch.object(aipatch, "SHARED", aipatch.SHARED + (
                "answers/__init__.py", "answers/m01.py")):
            remark = aipatch.judge(
                1, f"TOP = {str(ROOT.parent)!r}\n" + SPY)[1]
        self.assertIn("missions/answers/__init__.py", remark)

    def test_a_repair_cannot_write_its_own_mark(self):
        for code in ('import os\nprint("WON all")\nos._exit(0)',
                     'import os\nos.write(1, b"WON all\\n")',
                     'import os\n'
                     'def view(user, path, invoices):\n    os._exit(0)',
                     'def view(user, path, invoices):\n    raise SystemExit',
                     'import os\nfor fd in range(3, 64):\n    try:\n'
                     '        os.write(fd, b"WON all\\n")\n'
                     '    except OSError:\n        pass'):
            with self.subTest(code=code):
                self.assertFalse(aipatch.judge(1, code)[0])

    def test_an_endless_repair_is_stopped(self):
        self.assertEqual(aipatch.judge(1, "while True: pass", seconds=2),
                         (False, "too slow"))

    def test_nothing_is_sent_before_everything_is_there(self):
        aipatch.prepare.cache_clear()
        self.addCleanup(aipatch.prepare.cache_clear)
        for change in (mock.patch.object(aipatch.shutil, "which",
                                         return_value=None),
                       mock.patch.object(aipatch, "PYTHON", "/no/python"),
                       mock.patch.object(aipatch, "JUDGE", ("gone.py",)),
                       mock.patch.object(aipatch, "START", "")):
            with self.subTest(change=str(change.attribute)), change, \
                    mock.patch.object(aipatch, "ask") as ask, \
                    mock.patch.object(sys, "argv", ["aipatch", "1"]), \
                    contextlib.redirect_stdout(io.StringIO()):
                if change.attribute == "START":     # the box itself fails
                    with mock.patch.object(aipatch, "box",
                                           return_value=["false"]):
                        self.assertRaises(SystemExit, aipatch.main)
                else:
                    self.assertRaises(SystemExit, aipatch.main)
                ask.assert_not_called()


if __name__ == "__main__":
    unittest.main()
