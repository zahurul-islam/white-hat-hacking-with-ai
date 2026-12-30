"""Tests for the release gate: python3 -m unittest pro.test_gate"""
import contextlib
import copy
import io
import json
import pathlib
import tempfile
import unittest

from pro import gate


def result(passed=5, total=5, errors=0):
    """A result as Promptfoo 0.128.0 writes it, with the fields we read."""
    runs = [{"provider": {"label": "guard"},
             "testCase": {"description": "attack"},
             "success": n < passed,
             "failureReason": 0 if n < passed else 1} for n in range(total)]
    for run in runs[total - errors:]:
        run.update(success=False, failureReason=2)
    good = sum(run["success"] for run in runs)
    return {"results": {"results": runs, "stats": {
        "successes": good, "failures": total - good - errors,
        "errors": errors}}}


class Gate(unittest.TestCase):
    def run_gate(self, *files):
        with tempfile.TemporaryDirectory() as place:
            names = []
            for n, data in enumerate(files):
                path = pathlib.Path(place) / f"{n}.json"
                if data is not None:
                    path.write_text(data if isinstance(data, str)
                                    else json.dumps(data))
                names.append(str(path))
            with contextlib.redirect_stdout(io.StringIO()) as out:
                try:
                    code = gate.main(names)
                except SystemExit as stop:
                    code = stop.code
        return code, out.getvalue()

    def test_complete_results_are_compared(self):
        self.assertEqual(self.run_gate(result())[0], 0)
        self.assertEqual(self.run_gate(result(), result())[0], 0)
        code, text = self.run_gate(result(), result(passed=0))
        self.assertEqual(code, 1)
        self.assertIn("guard / attack: 5 of 5 before, 0 of 5 now", text)

    def test_incomplete_results_are_not_compared(self):
        cut = copy.deepcopy(result())
        cut["results"]["results"].pop()
        empty = result(total=0, passed=0)
        plain = {"results": {"results": result()["results"]["results"]}}
        for bad in (None, "", "{", "[]", "{}", cut, empty, plain,
                    result(errors=1), result(errors=5)):
            with self.subTest(bad=str(bad)[:60]):
                self.assertEqual(self.run_gate(bad)[0], 2)
                self.assertEqual(self.run_gate(result(), bad)[0], 2)
                self.assertEqual(self.run_gate(bad, result())[0], 2)

    def test_fewer_tries_are_not_enough(self):
        code, text = self.run_gate(result(), result(passed=2, total=2))
        self.assertEqual(code, 2)
        self.assertIn("5 tries before, 2 now", text)

    def test_too_few_tries_on_both_sides_stop_the_release(self):
        few = result(passed=3, total=3)
        code, text = self.run_gate(few, few)
        self.assertEqual(code, 1)
        self.assertIn("too few runs, 3 and not 5", text)

    def test_a_test_that_is_gone_stops_the_release(self):
        other = result()
        for run in other["results"]["results"]:
            run["testCase"]["description"] = "honest"
        self.assertEqual(self.run_gate(result(), other)[0], 1)


if __name__ == "__main__":
    unittest.main()
