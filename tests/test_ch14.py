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
    "pass_mark": "0 of 10",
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

    def test_step2_fingerprint(self):
        out = self.m.fingerprint(self.folder())
        self.assertEqual(
            sorted(out), ["a.txt", str(pathlib.Path("sub/b.txt"))]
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
                "missing: " + str(pathlib.Path("sub/b.txt")),
            ],
        )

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
