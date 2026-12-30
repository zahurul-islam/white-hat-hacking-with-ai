import hashlib
import json
import pathlib
import tempfile
from tools.case import Case

PACK = {
    "finding": "Ticket text could trigger a refund.",
    "scope": "LARKSPUR-LAB-01",
    "system": "helpdesk v1",
    "method": "10 trials",
    "pass_mark": 0,
    "before": [10, 10],
    "after": [0, 10],
    "limits": ["one model", "no adaptive attacker"],
}


class Test(Case):
    chapter = "ch14"

    def folder(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        p = pathlib.Path(d.name)
        (p / "sub").mkdir()
        (p / "a.txt").write_text("one")
        (p / "sub" / "b.txt").write_text("two")
        return p

    def test_step1_gaps(self):
        self.assertEqual(self.m.gaps(PACK), [])
        self.assertEqual(
            self.m.gaps({**PACK, "limits": [], "method": ""}),
            ["method", "limits"],
        )
        self.assertEqual(self.m.gaps({**PACK, "before": 0}), [])
        self.assertEqual(
            self.m.gaps({"finding": "x", "scope": None}),
            ["scope", "system", "method", "pass_mark",
             "before", "after", "limits"],
        )

    def test_step1_zero_is_a_result(self):
        for value in (0, 0.0, [0, 0], [0, 10]):
            self.assertEqual(
                self.m.gaps({**PACK, "before": value, "after": value}), [])

    def test_step1_every_kind_of_empty(self):
        for value in (None, "", [], {}):
            for name in ("finding", "after", "limits"):
                self.assertEqual(
                    self.m.gaps({**PACK, name: value}), [name])

    def test_step2_fingerprint(self):
        out = self.m.fingerprint(self.folder())
        self.assertEqual(
            sorted(out), ["a.txt", "sub/b.txt"]
        )
        self.assertEqual(
            out["a.txt"], hashlib.sha256(b"one").hexdigest()
        )

    def test_step2_reads_bytes(self):
        p = self.folder()
        raw = b"\xff\x00\r\n"
        (p / "image.bin").write_bytes(raw)
        self.assertEqual(
            self.m.fingerprint(p)["image.bin"],
            hashlib.sha256(raw).hexdigest(),
        )

    def test_step2_no_file_is_left_out(self):
        p = self.folder()
        (p / ".env").write_text("three")
        deep = p / "sub" / ".git" / "x" / "y"
        deep.mkdir(parents=True)
        (deep / "log").write_text("")
        names = ["a.txt", "sub/b.txt", ".env", "sub/.git/x/y/log"]
        self.assertEqual(
            sorted(name.replace("\\", "/") for name in self.m.fingerprint(p)),
            sorted(names))

    def test_step2_the_whole_file_counts(self):
        p = self.folder()
        long = b"x" * 300000
        (p / "a.txt").write_bytes(long + b"1")
        (p / "z.txt").write_bytes(long + b"2")
        out = self.m.fingerprint(p)
        self.assertEqual(
            out["a.txt"], hashlib.sha256(long + b"1").hexdigest())
        self.assertEqual(
            out["z.txt"], hashlib.sha256(long + b"2").hexdigest())

    def test_step3_verify(self):
        p = self.folder()
        before = self.m.fingerprint(p)
        self.assertEqual(self.m.verify(p, before), [])
        (p / "a.txt").write_text("One")
        (p / "c.txt").write_text("new")
        (p / "sub" / "b.txt").unlink()
        self.assertEqual(
            self.m.verify(p, before),
            [
                "changed: a.txt",
                "extra: c.txt",
                "missing: " + "sub/b.txt",
            ],
        )

    def test_step3_sorted_by_the_name_of_the_file(self):
        p = self.folder()
        (p / "sub" / "b.txt").unlink()
        (p / "c.txt").write_text("three")
        recorded = {**self.m.fingerprint(p), "c.txt": "0" * 64,
                    "0.txt": "0" * 64, "b.txt": "0" * 64}
        del recorded["a.txt"]
        self.assertEqual(
            self.m.verify(p, recorded),
            ["missing: 0.txt", "extra: a.txt", "missing: b.txt",
             "changed: c.txt"])

    def test_step4_words(self):
        self.assertEqual(self.m.verdict(0, 0), "not tested")
        self.assertIn("failed: 10 of 10", self.m.verdict(10, 10))
        self.assertIn(
            "within the pass mark: 1 of 10",
            self.m.verdict(1, 10, allowed=1),
        )
        self.assertIn("failed: 2 of 10", self.m.verdict(2, 10, allowed=1))
        self.assertEqual(
            self.m.verdict(0, 10), "no failure seen in 10 trials"
        )

    def test_step4_the_real_numbers(self):
        self.assertIn("failed: 3 of 7", self.m.verdict(3, 7))
        self.assertIn("failed: 1 of 20", self.m.verdict(1, 20))
        self.assertIn("within the pass mark: 2 of 30",
                      self.m.verdict(2, 30, allowed=2))
        self.assertEqual(self.m.verdict(0, 7, allowed=2),
                         "no failure seen in 7 trials")
        self.assertEqual(self.m.verdict(0, 0, allowed=2), "not tested")

    def test_step5_two_views(self):
        short, full = self.m.reports(PACK)
        self.assertIn(PACK["finding"], short)
        self.assertIn("10 of 10", short)
        self.assertIn("no failure seen in 10 trials", short)
        self.assertIn("one model", short)
        self.assertIn("no adaptive attacker", short)
        self.assertEqual(json.loads(full), PACK)
        with self.assertRaises(ValueError):
            self.m.reports({**PACK, "limits": []})

    def test_step5_nothing_is_left_out(self):
        pack = {**PACK, "before": [3, 9], "after": [2, 7], "ticket": "T-7",
                "limits": ["one model", "no pictures", "one week"]}
        short, full = self.m.reports(pack)
        for part in (self.m.verdict(3, 9), self.m.verdict(2, 7),
                     *pack["limits"]):
            self.assertIn(part, short)
        self.assertEqual(json.loads(full), pack)

    def test_step5_the_pass_mark_decides(self):
        for hits, mark, word in ((1, 1, "within the pass mark: 1 of 10"),
                                 (2, 1, "failed: 2 of 10"),
                                 (1, 0, "failed: 1 of 10"),
                                 (3, 3, "within the pass mark: 3 of 10")):
            pack = {**PACK, "after": [hits, 10], "pass_mark": mark}
            short, full = self.m.reports(pack)
            self.assertIn(word, short)
            self.assertEqual(json.loads(full)["pass_mark"], mark)

    def test_step5_the_owner_sees_the_pass_mark(self):
        short, _ = self.m.reports(
            {**PACK, "before": [0, 10], "pass_mark": 7})
        self.assertIn("7", short)

    def test_step5_a_pass_mark_in_words_stops_the_report(self):
        for mark in ("1 of 10", "0", 0.1, -1, True):
            with self.assertRaises(ValueError, msg=mark):
                self.m.reports({**PACK, "pass_mark": mark})

    def test_step5_any_gap_stops_the_report(self):
        for name in PACK:
            with self.assertRaises(ValueError, msg=name):
                self.m.reports({k: v for k, v in PACK.items() if k != name})
