"""Author's test: the live programs of Part VI with bad input, and with
exercises that are finished only up to their own chapter."""
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
IMPORT = re.compile(r"^from solutions\.ch(\d\d) import (.*)$", re.M)


class Live(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.place = pathlib.Path(folder.name)
        for name in ("live", "yard", "wha", "solutions", "exercises"):
            shutil.copytree(ROOT / name, self.place / name,
                            ignore=shutil.ignore_patterns("__pycache__"))

    def run_live(self, number, *words):
        done = subprocess.run(
            [sys.executable, "-m", f"live.run{number}", *words],
            cwd=self.place, capture_output=True, text=True, timeout=120)
        self.assertEqual(done.returncode, 0, done.stderr)
        return done.stdout

    def test_every_import_of_a_later_chapter_is_marked(self):
        for path in sorted((ROOT / "live").glob("run*.py")):
            for chapter, rest in IMPORT.findall(path.read_text()):
                if int(chapter) > int(path.stem[3:]):
                    self.assertIn("keep this line", rest, path.name)

    def test_chapter_23_needs_nothing_from_later(self):
        for n in range(1, 24):
            name = f"ch{n:02}.py"
            shutil.copy(self.place / "solutions" / name,
                        self.place / "exercises" / name)
        path = self.place / "live" / "run23.py"
        path.write_text(re.sub(r"^from solutions(?!.*keep this line)",
                               "from exercises", path.read_text(),
                               flags=re.M))
        self.assertIn("from exercises.ch23", path.read_text())
        self.assertIn("4 of 6", self.run_live("23"))

    def test_a_damaged_log_stops_nothing(self):
        night = self.place / "yard" / "evidence"
        with open(night / "web.log", "a") as log:
            log.write('203.0.113.50 broken\n203.0.113.50 - - [14/Dec/2026:'
                      '01:40:00 +0000] "-" 400 5 "-" "x"\n')
        with open(night / "auth.log", "a") as log:
            log.write("2026-12-14T02:41:00+01:00\ndesk-3 is damaged\n")
        text = self.run_live("25")
        self.assertIn("185 lines in all", text)
        self.assertIn("4 lines not judged", text)
        for part in ("no time  web:175 203.0.113.50 broken",
                     "no time  auth:9 desk-3 is damaged"):
            self.assertIn(part, text)
        full = self.run_live("25", "--full")
        self.assertIn("no time  auth:8 2026-12-14T02:41:00+01:00", full)

    def test_the_full_view_points_to_the_true_lines(self):
        logs = {n: (ROOT / "yard/evidence" / f"{n}.log").read_text()
                .splitlines() for n in ("web", "auth")}
        rows = re.findall(r"^\d\d:\d\d:\d\d (web|auth):(\d+) (.*)$",
                          self.run_live("25", "--full"), re.M)
        self.assertEqual(len(rows), 181)
        self.assertEqual(len({r[:2] for r in rows}), 181)
        for name, number, text in rows:
            line = logs[name][int(number) - 1]
            self.assertTrue(all(word in line for word in text.split()),
                            (line, text))


if __name__ == "__main__":
    unittest.main()
