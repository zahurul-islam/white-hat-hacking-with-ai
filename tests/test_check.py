"""Tests of the checker and of progress.py, on small copies with mistakes."""
import contextlib
import io
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
import progress                                               # noqa: E402

OPEN = 'raise NotImplementedError("step {}")'


class Copy(unittest.TestCase):
    """A folder with the checker and one finished chapter to break."""

    def setUp(self):
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.home = pathlib.Path(place.name).resolve()
        for name in ("tests", "tools", "wha", "solutions"):
            shutil.copytree(HERE / name, self.home / name,
                            ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(HERE / "solutions", self.home / "exercises",
                        ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(HERE / "check.py", self.home)

    def change(self, name, old, new):
        path = self.home / name
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def reopen(self, name, function, step):
        """Put the starter line back as the first line of a function."""
        path = self.home / name
        text, n = re.subn(rf"(^def {function}\(.*?\):\n)",
                          rf"\1    {OPEN.format(step)}\n",
                          path.read_text(encoding="utf-8"),
                          count=1, flags=re.M | re.S)
        self.assertEqual(n, 1)
        path.write_text(text, encoding="utf-8")

    def check(self, *words):
        return subprocess.run([sys.executable, "-B", "check.py", *words],
                              cwd=self.home, capture_output=True, text=True)


class Checker(Copy):
    def test_a_finished_chapter_passes(self):
        done = self.check("1")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertEqual(done.stdout.count(": passed ("), 4)

    def test_step_needs_a_chapter(self):
        done = self.check("--step", "5")
        self.assertEqual(done.returncode, 2)
        self.assertIn("--step needs a chapter", done.stderr)
        self.assertEqual(done.stdout, "")
        self.assertIn("chapter 1 has no step 5",
                      self.check("1", "--step", "5").stderr)

    def test_a_failed_set_up_is_no_result_of_the_student(self):
        self.change("tests/test_ch05.py", "        super().setUpClass()\n",
                    '        raise PermissionError("no socket")\n')
        out = self.check("5").stdout
        self.assertNotIn("-1", out)
        self.assertNotIn("FAILED", out)
        self.assertRegex(out, r"step \d+: NOT RUN \(0 of \d+ tests\)\n    the "
                         r"tests could not start: PermissionError: no socket "
                         r"\(tests/test_ch05\.py, line \d+\)")

    def test_a_file_that_cannot_be_loaded_is_named_once(self):
        path = self.home / "exercises/ch01.py"
        path.write_text("x = 1\ndef broken(:\n", encoding="utf-8")
        done = self.check("1")
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout.count("SyntaxError"), 1)
        self.assertIn("(exercises/ch01.py, line 2)", done.stdout)
        self.assertEqual(done.stdout.count("NOT RUN (0 of"), 4)

    def test_a_real_error_shows_beside_an_open_one(self):
        self.reopen("exercises/ch01.py", "minutes_between", 1)
        self.change("tests/test_ch01.py", "    def test_step1_published",
                    "    def test_step1_other(self):\n"
                    "        self.assertEqual(1, 2)\n\n"
                    "    def test_step1_published")
        out = self.check("1", "--step", "1").stdout
        self.assertIn("step 1: to do (0 of 3 tests)", out)
        self.assertIn("test_step1_other: AssertionError: 1 != 2", out)
        self.assertNotIn("test_step1_known_example", out)

    def test_a_finished_step_waits_for_an_earlier_one(self):
        self.reopen("exercises/ch01.py", "minutes_between", 1)
        out = self.check("1", "--step", "2").stdout
        self.assertIn("step 2: waiting (0 of", out)
        self.assertIn("needs step 1, which is not finished", out)

    def test_the_word_in_another_error_is_not_an_open_step(self):
        self.reopen("exercises/ch01.py", "minutes_between", 1)
        self.change("exercises/ch01.py", OPEN.format(1),
                    'raise ValueError("NotImplementedError")')
        out = self.check("1", "--step", "1").stdout
        self.assertIn("step 1: FAILED (0 of", out)
        self.assertRegex(out, r"ValueError: NotImplementedError "
                         r"\(exercises/ch01\.py, line \d+\)")


class Progress(unittest.TestCase):
    """What progress.py says when the three programs answer like this."""

    def say(self, check=("", ""), marks=("", ""), exam=("", "")):
        answers = {"check.py": check, "missions.mark": marks,
                   "exam.mark": exam}
        out = io.StringIO()
        with mock.patch.object(
                progress, "run",
                lambda c: answers[c[0] if c[0] != "-m" else c[1]]), \
                contextlib.redirect_stdout(out):
            code = progress.main()
        return code, out.getvalue()

    def totals(self, text):
        return [int(n) for n in re.findall(r"\] \d+ of (\d+)", text)]

    def test_totals_stay_fixed_when_the_checker_says_nothing(self):
        code, text = self.say(check=("", "no socket"))
        self.assertEqual(code, 2)
        self.assertEqual(sum(self.totals(text)), 123 + 24)
        self.assertIn("check.py stopped: no socket", text)
        self.assertIn("not checked: Chapter 1, 2,", text)
        self.assertNotIn("Next:", text)

    def test_open_work_is_no_problem(self):
        steps = "Chapter 1\n  step 1: passed (2 of 2 tests)\n" \
                "  step 2: to do (0 of 3 tests)\n"
        code, text = self.say(check=(steps, ""))
        self.assertEqual(code, 0)
        self.assertIn("] 1 of 28", text)
        self.assertIn("Next: Chapter 1, problems/ch01.md", text)

    def test_the_end_names_what_is_not_counted(self):
        steps = "".join(
            f"Chapter {c}\n" + "".join(f"  step {i}: passed (1 of 1 tests)\n"
                                       for i in range(n))
            for c, n in progress.all_steps().items())
        marks = "".join(f"Mission {n}: x\n  RED  won   y\n  BLUE won   z\n"
                        for n in range(1, 13))
        code, text = self.say((steps, ""), (marks, ""),
                              ("Result: PASSED\n", ""))
        self.assertEqual(code, 0)
        self.assertIn("the automatically marked work is complete", text)
        self.assertIn("reports", text)

    def test_run_tells_open_work_from_a_crash(self):
        run = lambda code: progress.run(["-c", code], 2)
        self.assertEqual(run("print('open'); raise SystemExit(1)"),
                         ("open\n", ""))
        self.assertEqual(run("import sys; print('open', file=sys.stderr); "
                             "print('open'); raise SystemExit(1)")[1], "")
        self.assertIn("NameError", run("lost")[1])
        text, problem = run("print('Chapter 1')\nwhile True: pass")
        self.assertEqual(text, "Chapter 1\n")
        self.assertIn("within 2 seconds", problem)


if __name__ == "__main__":
    unittest.main()
