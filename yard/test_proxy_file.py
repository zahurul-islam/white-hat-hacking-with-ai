"""Author's test: proxy_lab.py never overwrites a file.

It uses disposable files, and `clean` is replaced by a copy without work.
"""
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

LAB = pathlib.Path(__file__).with_name("proxy_lab.py")
TEXT = '[{"id": 1}]'


class Files(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.place = pathlib.Path(folder.name)
        code = LAB.read_text("utf-8")
        for name, result in (("with_session", "[]"), ("clean", "flows")):
            code = code.replace(f'raise NotImplementedError("write {name}")',
                                f"return {result}")
        (self.place / "lab.py").write_text(code, "utf-8")
        self.source = self.place / "flows.json"
        self.source.write_text(TEXT)

    def go(self, target, source="flows.json"):
        return subprocess.run([sys.executable, "lab.py", source, target],
                              cwd=self.place, capture_output=True, text=True)

    def test_a_new_file_is_written_once(self):
        self.assertEqual(self.go("clean.json").returncode, 0)
        made = (self.place / "clean.json").read_text()
        self.assertIn('"id": 1', made)
        self.assertNotEqual(self.go("clean.json").returncode, 0)
        self.assertEqual((self.place / "clean.json").read_text(), made)
        self.assertEqual(self.source.read_text(), TEXT)

    def test_other_names_of_the_recording(self):
        os.symlink("flows.json", self.place / "soft.json")
        os.link(self.source, self.place / "hard.json")
        for name in ("flows.json", "./flows.json", str(self.source),
                     "soft.json", "hard.json"):
            done = self.go(name)
            self.assertNotEqual(done.returncode, 0, name)
            self.assertIn("same file", done.stderr, name)
            self.assertEqual(self.source.read_text(), TEXT, name)

    def test_a_link_to_nowhere_is_not_followed(self):
        os.symlink("nowhere.json", self.place / "loose.json")
        self.assertNotEqual(self.go("loose.json").returncode, 0)
        self.assertFalse((self.place / "nowhere.json").exists())

    def test_a_missing_recording_makes_no_file(self):
        self.assertNotEqual(self.go("clean.json", "gone.json").returncode, 0)
        self.assertFalse((self.place / "clean.json").exists())


if __name__ == "__main__":
    unittest.main()
