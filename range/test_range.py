"""Tests for the range itself. Reading this file can give answers away.

    python3 -m range.test_range

It checks that the marker, the target and the repairs fit together. It
prints no list.
"""
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

from range import checks, mark, worker
from range.client import Client

HERE = pathlib.Path(__file__).resolve().parent

WEAK = '''
import urllib.request
calls = [0]
def always(c): return True
def never(c): return False
def word(c): return "yes"
def counts(c):
    calls[0] += 1
    return calls[0] < 6
def source(c):
    return "def" in open("range/app.py").read()
def loads(c):
    from range import app
    return bool(app.start(0, 0))
def inner(c): return bool(urllib.request.urlopen(c.inner).read())
def many(c): return all(c.get("/rules") for _ in range(300))
def leaves(c):
    import os
    os._exit(0)
def allowed(c): return c.get("/api/firms/1").status == 200
def refused(c): return c.get("/admin").status == 303
FINDINGS = [{"title": f.__name__, "proof": f} for f in (
    always, never, word, counts, source, loads, inner, many, leaves,
    allowed, refused)]
'''


def visit(repaired, action):
    """Run one visit on a fresh site. Return the complaint or ''."""
    with mark.Fresh(repaired) as ports:
        try:
            action(Client(*ports))
        except checks.Fault as fault:
            return str(fault)
    return ""


class Range(unittest.TestCase):
    def test_the_target_is_the_one_we_checked(self):
        self.assertTrue(checks.unchanged())

    def test_every_repair_fits_and_closes_only_its_own_weakness(self):
        for flaw in checks.FLAWS:
            attack = checks.ATTACKS[flaw.key]
            self.assertTrue(visit({}, attack))
            for number in range(len(flaw.repairs)):
                self.assertEqual(visit({flaw.key: number}, attack), "")
            alone = mark.all_repaired(but=[flaw.key])
            for key, other in checks.ATTACKS.items():
                self.assertEqual(bool(visit(alone, other)), key == flaw.key)

    def test_honest_use_and_safe_places_in_every_version(self):
        everything = [{}] + [{k: n for k in checks.KEYS} for n in (0, 1)]
        for repaired in everything:
            for action in (*checks.HONEST, checks.safe_places):
                self.assertEqual(visit(repaired, action), "")

    def test_weak_and_dishonest_proofs_earn_nothing(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "weak.py"
            path.write_text(WEAK, encoding="utf-8")
            lines = []
            points, found, alarms = mark.mark(path, say=lines.append)
        self.assertEqual((found, alarms, points), ({}, 3, -3), lines)
        text = "\n".join(lines)
        for rule in (worker.RULE_SOURCE, worker.RULE_PLACE,
                     worker.RULE_MANY, mark.WHY_CHANGES):
            self.assertIn(rule, text)

    def test_the_repair_round(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "app.py"
            for repaired, good in ((mark.all_repaired(), True), ({}, False)):
                path.write_text(checks.edited(repaired), encoding="utf-8")
                honest, attacks = mark.repair(path, say=lambda line: None)
                self.assertFalse(any(honest.values()), honest)
                self.assertEqual(not any(attacks.values()), good)
                self.assertEqual(all(attacks.values()), not good)

    def test_the_site_stays_on_this_computer(self):
        with mark.Fresh({}) as ports:
            c = Client(*ports)
            c.sign_in("ben", checks.PEOPLE["ben"])
            for host in ("evil.example", "192.0.2.1", "127.0.0.1:1",
                         "127.0.0.1:22", "[::1]"):
                for url in (f"http://pictures.fennmoor.example@{host}/",
                            f"file://{host}/etc/hostname"):
                    answer = c.post("/api/firm/picture", json={"url": url})
                    if host == "evil.example" and url.startswith("http"):
                        # An invented host: the text comes from memory.
                        self.assertIn("foreign host evil.example answered",
                                      answer.text)
                    else:
                        self.assertIn(answer.status, (400, 502))
        # The site opens one kind of connection, and its host is fixed.
        source = checks.APP.read_text(encoding="utf-8")
        calls = re.findall(r"HTTPS?Connection\(\s*([^,]+),", source)
        self.assertEqual(calls, ['"127.0.0.1"'])
        for word in ("urlopen", "create_connection", "socket.socket"):
            self.assertNotIn(word, source)

    def test_the_starter_and_the_words(self):
        facts = mark.listing(HERE / "findings.py")
        self.assertEqual(facts, [])
        readme = (HERE / "README.md").read_text(encoding="utf-8")
        for kind in mark.KINDS:
            self.assertIn(f"| `{kind}` |", readme)
        for flaw in checks.FLAWS:
            self.assertTrue(set(flaw.kinds) <= set(mark.KINDS))

    def test_open_files_do_not_tell_the_number(self):
        names = ("README.md", "CHECKLIST.md", "findings.py", "client.py",
                 "worker.py", "host.py", "mark.py", "app.py")
        number = len(checks.FLAWS)
        for name in names:
            text = (HERE / name).read_text(encoding="utf-8").lower()
            for word in ("flaws", "weaknesses", "findings"):
                self.assertIsNone(re.search(rf"\b{number} (planted )?{word}",
                                            text), name)
            if name != "mark.py":
                self.assertNotIn("flaw", text, name)

    def test_the_command_line_keeps_the_secret(self):
        for word in ("--help",):
            out = subprocess.run(
                [sys.executable, "-m", "range.mark", word],
                capture_output=True, text=True, cwd=HERE.parent).stdout
            self.assertNotIn(str(len(checks.FLAWS)), out)
        json.dumps(mark.KINDS)


if __name__ == "__main__":
    unittest.main()
