"""Author's test: every company can be solved, and the marker is fair.

It contains a way to solve them. Do not read it before you have finished.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from identity import cases, mark, new, show, truth, world

ROOT = Path(__file__).resolve().parent.parent
SEEDS = range(1, 41)


def repair_for(d):
    """Close the ways one after the other, and give small rights back."""
    changes = [("remove", *world.answers(*world.build(d["seed"]))
                ["free_cut"][0])]
    edges = truth.without(d["edges"], changes[0][1:])
    for name in truth.staff_with_path(d, edges):
        paths = truth.shortest_paths(dict(d, edges=edges), name, d["top"])
        if not paths:
            continue
        edge = paths[0][1]                  # what the group may do
        changes.append(("remove", *edge))
        edges = truth.without(edges, edge)
        for job in d["work"]:
            if not truth.works(edges, job):
                right = [t for t in ("CanRDP", "AdminTo")
                         if t in job["needs"]][0]
                changes.append(("add", job["who"], right, job["on"]))
                edges.append(changes[-1][1:])
    return changes


def company(seed):
    directory, log = world.build(seed)
    directory["seed"] = seed
    return directory, log


class Companies(unittest.TestCase):
    def test_each_number_gives_its_own_company(self):
        self.assertEqual(world.build(5), world.build(5))
        self.assertEqual(len({json.dumps(world.build(s)[0])
                              for s in SEEDS}), len(SEEDS))

    def test_every_company_can_be_solved(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                d, log = company(seed)
                self.assertTrue(60 <= len(d["objects"]) <= 120)
                right = world.answers(d, log)
                self.assertEqual(len(right["free_cut"]), 1)
                self.assertEqual(len(truth.ticket_runs(d, log)), 1)
                self.assertTrue(2 <= right["ways"] <= 8)
                self.assertTrue(all(truth.works(d["edges"], j)
                                    for j in d["work"]))
                changes = repair_for(d)
                self.assertLess(len(changes), d["limit"])
                self.assertIsNone(truth.judge_repair(d, changes))

    def test_the_data_is_whole(self):
        for seed in SEEDS:
            d, log = company(seed)
            kind = truth.kinds(d)
            self.assertEqual(len(kind), len(d["objects"]))
            for a, t, b in d["edges"]:
                self.assertIn(kind[a], truth.SHAPES[t][0])
                self.assertIn(kind[b], truth.SHAPES[t][1])
            self.assertEqual(len(d["edges"]),
                             len({tuple(e) for e in d["edges"]}))
            self.assertNotEqual(log, sorted(log, key=lambda e: e["time"]))


    def test_a_remote_sign_in_comes_from_another_computer(self):
        for seed in SEEDS:
            d, log = company(seed)
            place = {o["name"]: o.get("address") for o in d["objects"]}
            far = [e for e in log if e.get("logon_type") == 10]
            self.assertTrue(far)
            for e in far:
                self.assertNotEqual(e["address"], place[e["computer"]])


class Repairs(unittest.TestCase):
    def test_wrong_repairs_get_a_reason(self):
        d, _ = company(3)
        good = repair_for(d)
        crew = good[2][1]
        for changes, reason in (
                ([], "still reach the top"),
                (good[:1], "still reach the top"),
                (good[:2], "honest work stops"),
                (good + good[:2], "only 4 are allowed"),
                (good + [("add", "DESK-01", "HasSession", crew)], "session"),
                (good + [("add", crew, "AdminTo", "Helpdesk")], "cannot go"),
                (good + [("add", crew, "Likes", "Helpdesk")], "unknown type"),
                (good + [("add", crew, "AddMember", "Domain Admins")],
                 "still reach the top"),
                (good + [("add", "svc-db", "MemberOf", "Domain Admins")],
                 "opens a new way to the top, for svc-db"),
                (good + [("add", "Server Team", "MemberOf",
                          "Domain Admins")], "no listed work"),
                (good + [("add", "Helpdesk", "ForceChangePassword",
                          good[0][3])], "no listed work"),
                (good + [("add", "All Staff", "AdminTo", "SRV-DB")],
                 "no listed work"),
                (good + [("add", "All Staff", "CanRDP", "DC-01")],
                 "no listed work"),
                (good + [("add", "All Staff", "MemberOf", "All Staff")],
                 "to itself"),
                (good[:2] + [("add", "All Staff", *good[2][2:])],
                 "too wide"),
                ([("remove", "nobody", "MemberOf", "Helpdesk")], "called"),
                ([("remove", crew, "AdminTo", "DC-01")], "no edge"),
                ([("delete", crew, "AdminTo", "DC-01")], "first word"),
                ([crew], "write"), ("text", "has to be a list")):
            with self.subTest(reason=reason):
                self.assertIn(reason, truth.judge_repair(d, changes) or "")


    def test_a_sensible_group_passes_too(self):
        for seed in SEEDS:
            with self.subTest(seed=seed):
                d, _ = company(seed)
                good = repair_for(d)
                owners = ("add", good[1][1], *good[2][2:])
                self.assertIsNone(truth.judge_repair(
                    d, [*good[:2], owners]))
                # A group without members, which this one person joins
                full = {b for _, t, b in d["edges"] if t == "MemberOf"}
                empty = next(o["name"] for o in d["objects"]
                             if o["kind"] == "group" and o["name"] not in full
                             and o["name"] not in ("Helpdesk", owners[1]))
                self.assertIsNone(truth.judge_repair(d, [
                    *good[:2], ("add", good[2][1], "MemberOf", empty),
                    ("add", empty, *good[2][2:])]))


class Marker(unittest.TestCase):
    def setUp(self):
        self.box = tempfile.TemporaryDirectory()
        self.addCleanup(self.box.cleanup)
        self.home = Path(self.box.name)
        self.place = self.home / "work" / "identity"
        self.lab = self.home / "work" / "identity_lab.py"

    def run_it(self, module, *args):
        paths = [str(ROOT), os.environ.get("PYTHONPATH", "")]
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(filter(None, paths)))
        return subprocess.run([sys.executable, "-m", module, *args],
                              cwd=self.home, env=env, text=True,
                              capture_output=True, timeout=60)

    def test_the_starter_wins_nothing(self):
        self.assertEqual(self.run_it("identity.mark").returncode, 2)
        self.assertEqual(self.run_it("identity.new", "11").returncode, 0)
        done = self.run_it("identity.mark")
        self.assertEqual(done.returncode, 1)
        self.assertIn("Points: 0 of 15", done.stdout)
        again = self.run_it("identity.new")
        self.assertNotEqual(again.returncode, 0)
        self.assertIn("Move it away", again.stderr)

    def test_right_work_wins_everything(self):
        new.write(12, self.place, self.lab)
        self.lab.write_text("from identity.truth import *\n")
        d, log = company(12)
        right = world.answers(d, log)
        right["free_cut"] = right["free_cut"][0]
        (self.place / "answers.py").write_text(
            f"ANSWERS = {right!r}\nREPAIR = {repair_for(d)!r}\n")
        done = self.run_it("identity.mark")
        self.assertIn("Points: 15 of 15", done.stdout)
        self.assertEqual(done.returncode, 0)

    def test_code_that_never_ends_or_leaves_is_only_open(self):
        new.write(13, self.place, self.lab)
        self.lab.write_text(
            "import os\n"
            "def members(d, g):\n    while True: pass\n"
            "def shortest_paths(d, a, b):\n    while True: pass\n"
            "def single_cuts(d, a, b):\n    os._exit(0)\n"
            "def risky_services(d):\n    return 1 / 0\n")
        begin = time.monotonic()
        done = self.run_it("identity.mark")
        self.assertLess(time.monotonic() - begin, 18)
        self.assertEqual(done.returncode, 1)
        for text in ("no result in time", "ended the program",
                     "ZeroDivisionError", "no function ticket_runs"):
            self.assertIn(text, done.stdout)

    def test_answers_are_data_and_not_a_program(self):
        new.write(14, self.place, self.lab)
        (self.place / "answers.py").write_text("ANSWERS = open('x')\n")
        done = self.run_it("identity.mark")
        self.assertIn("cannot be read", done.stdout)
        self.assertIn("of 15", done.stdout)

    def test_the_cases_agree_with_the_marker(self):
        for name, rows in cases.CASES.items():
            for rule, args, wanted in rows:
                with self.subTest(name=name, rule=rule):
                    self.assertIsNone(mark.try_one(
                        name, getattr(truth, name), args, wanted))

    def test_show(self):
        d, _ = company(15)
        text = "\n".join(show.lines(d, "SRV-BACKUP"))
        self.assertIn("SRV-BACKUP -HasSession-> svc-backup", text)
        self.assertIn("Nothing here", show.lines(d, "srv-backup")[0])


if __name__ == "__main__":
    unittest.main()
