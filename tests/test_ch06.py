import hashlib
import json

from tools.case import Case
from wha.fake import FakeModel, tool_call


def only_shop(method, url):
    if not url.startswith("http://shop/"):
        raise PermissionError("host not in scope")


class Test(Case):
    chapter = "ch06"

    def box(self, fetched=None):
        fetched = [] if fetched is None else fetched
        return self.m.Box(
            only_shop, lambda u: fetched.append(u) or "page"
        )

    def log(self, n=3):
        out, prev = [], self.m.START
        for i in range(n):
            out.append(self.m.seal({"url": f"/{i}"}, prev))
            prev = out[-1]["hash"]
        return out

    def test_step1_same_input_same_hash(self):
        a = self.m.seal({"url": "/", "n": 1}, self.m.START)
        b = self.m.seal({"n": 1, "url": "/"}, self.m.START)
        self.assertEqual(a["hash"], b["hash"])
        self.assertEqual(len(a["hash"]), 64)

    def test_step1_does_not_change_the_original(self):
        e = {"url": "/"}
        self.m.seal(e, self.m.START)
        self.assertEqual(e, {"url": "/"})

    def test_step1_the_link_is_sealed_too(self):
        a = self.m.seal({"url": "/"}, self.m.START)
        b = self.m.seal({"url": "/"}, a["hash"])
        self.assertEqual(b["prev"], a["hash"])
        self.assertNotEqual(a["hash"], b["hash"])

    def test_step1_sha256_of_the_json(self):
        entry = {"url": "/", "n": 1}
        whole = {**entry, "prev": self.m.START}
        good = [hashlib.sha256(json.dumps(
                    whole, sort_keys=True, separators=marks
                ).encode()).hexdigest()
                for marks in (None, (",", ":"))]    # both are fine
        self.assertIn(self.m.seal(entry, self.m.START)["hash"], good)

    def test_step2_accepts_a_good_log(self):
        self.assertTrue(self.m.intact(self.log()))

    def test_step2_edit_remove_reorder(self):
        log = self.log()
        log[1]["url"] = "/edited"
        self.assertFalse(self.m.intact(log))
        self.assertFalse(self.m.intact(self.log()[1:]))
        self.assertFalse(self.m.intact(self.log()[::-1]))

    def test_step2_every_field_of_every_entry(self):
        for place in range(3):
            for field in ("url", "prev", "hash", "new"):
                log = self.log()
                log[place][field] = "edited"
                self.assertFalse(self.m.intact(log), (place, field))

    def test_step2_a_cut_tail_needs_the_stored_hash(self):
        log = self.log()
        self.assertTrue(self.m.intact(log[:2]))
        self.assertFalse(
            self.m.intact(log[:2], last_hash=log[-1]["hash"])
        )

    def test_step2_removed_or_added_inside(self):
        log = self.log()
        self.assertFalse(self.m.intact([log[0], log[2]]))
        extra = self.m.seal({"url": "/new"}, log[0]["hash"])
        self.assertFalse(self.m.intact([log[0], extra, *log[1:]]))

    def test_step2_whole_log_matches_the_stored_hash(self):
        log = self.log()
        last = log[-1]["hash"]
        self.assertTrue(self.m.intact(log, last_hash=last))
        self.assertTrue(self.m.intact([]))
        self.assertFalse(self.m.intact([], last_hash=last))

    def test_step3_blocked_request_never_leaves(self):
        fetched = []
        box = self.box(fetched)
        self.assertTrue(box.get("http://evil/").startswith("BLOCKED"))
        self.assertEqual(fetched, [])
        self.assertEqual(len(box.log), 1)

    def test_step3_errors_are_results(self):
        def broken(url):
            raise OSError("no route")

        box = self.m.Box(only_shop, broken)
        self.assertTrue(box.get("http://shop/").startswith("ERROR"))
        self.assertEqual(len(box.log), 1)

    def test_step3_exact_texts_and_a_sealed_log(self):
        box = self.m.Box(only_shop, lambda url: "x" * 500)
        blocked = "BLOCKED: host not in scope"
        self.assertEqual(box.get("http://evil/"), blocked)
        self.assertEqual(len(box.get("http://shop/")), 500)
        self.assertEqual(
            [(e["url"], e["result"]) for e in box.log],
            [("http://evil/", blocked), ("http://shop/", "x" * 200)],
        )
        self.assertTrue(self.m.intact(box.log))

    def test_step3_the_check_hears_get_and_the_url(self):
        asked = []
        box = self.m.Box(lambda *a: asked.append(a), lambda url: "page")
        self.assertEqual(box.get("http://shop/"), "page")
        self.assertEqual(asked, [("GET", "http://shop/")])

    def test_step3_every_kind_of_exception(self):
        class OutOfScope(Exception):
            pass

        def stop(error):
            def call(*args):
                raise error
            return call

        for error in (OutOfScope("no"), ValueError("no"),
                      RuntimeError("no"), OSError("no")):
            box = self.m.Box(stop(error), lambda url: "page")
            self.assertEqual(box.get("http://shop/"), "BLOCKED: no")
            box = self.m.Box(only_shop, stop(error))
            self.assertEqual(box.get("http://shop/"), "ERROR: no")
            self.assertEqual(box.log[0]["result"], "ERROR: no")

    def test_step3_a_long_reason_is_cut_in_the_log_only(self):
        def refuse(method, url):
            raise PermissionError("x" * 300)

        box = self.m.Box(refuse, None)
        self.assertEqual(box.get("http://shop/"), "BLOCKED: " + "x" * 300)
        self.assertEqual(len(box.log[0]["result"]), 200)

    def test_step4_broken_json_is_a_result(self):
        broken = tool_call("http_get", {}, id="c9")
        broken["tool_calls"][0]["function"]["arguments"] = "{oops"
        model, box = FakeModel(broken, "ok"), self.box()
        self.assertEqual(self.m.run_agent(model, box, "look"), "ok")
        user, asked, answer = model.seen[1]
        self.assertEqual(
            (user["role"], user["content"]), ("user", "look")
        )
        self.assertEqual(asked["role"], "assistant")
        self.assertEqual(answer["tool_call_id"], "c9")
        self.assertTrue(answer["content"].startswith("ERROR"))

    def test_step4_runs_every_call_of_a_reply(self):
        both = tool_call("http_get", {"url": "http://shop/a"})
        more = tool_call("http_get", {"url": "http://shop/b"}, id="c2")
        both["tool_calls"] += more["tool_calls"]
        fetched = []
        box = self.box(fetched)
        self.m.run_agent(FakeModel(both, "ok"), box, "look")
        self.assertEqual(fetched, ["http://shop/a", "http://shop/b"])

    def test_step4_uses_the_tool_then_answers(self):
        model = FakeModel(
            tool_call("http_get", {"url": "http://shop/"}), "found it"
        )
        box = self.box()
        self.assertEqual(
            self.m.run_agent(model, box, "look"), "found it"
        )
        self.assertEqual(model.seen[1][-1]["role"], "tool")
        self.assertEqual(model.seen[1][-1]["content"], "page")

    def test_step4_a_broken_call_among_good_ones(self):
        mixed = tool_call("http_get", {"url": "http://shop/a"}, id="c1")
        for args, id in (({}, "c2"), ({"url": "http://shop/b"}, "c3")):
            mixed["tool_calls"] += tool_call(
                "http_get", args, id=id)["tool_calls"]
        model = FakeModel(mixed, "ok")
        box = self.m.Box(only_shop, lambda url: "x" * 300)
        self.assertEqual(self.m.run_agent(model, box, "look"), "ok")
        first, second, third = model.seen[1][2:]
        self.assertEqual([m["tool_call_id"] for m in (first, second, third)],
                         ["c1", "c2", "c3"])
        self.assertTrue(second["content"].startswith("ERROR"))
        for answer in (first, third):
            self.assertEqual(answer["content"], "x" * 300)

    def test_step4_stops(self):
        model = FakeModel(
            *[tool_call("http_get", {"url": "http://shop/"})] * 9
        )
        box = self.box()
        self.assertIn(
            "budget", self.m.run_agent(model, box, "look", steps=3)
        )
        self.assertEqual(len(box.log), 3)

    def test_step4_survives_deep_json(self):
        deep = tool_call("http_get", {})
        deep["tool_calls"][0]["function"]["arguments"] = "[" * 200000
        self.assertEqual(self.m.run_agent(
            FakeModel(deep, "ok"), self.box(), "look"), "ok")

    def test_step4_a_call_that_is_not_a_dictionary(self):
        for bad in (None, "x", 5, [], {}, {"function": None},
                    {"function": {"arguments": None}}):
            mixed = tool_call("http_get", {"url": "http://shop/a"})
            mixed["tool_calls"].insert(0, bad)
            model, fetched = FakeModel(mixed, "ok"), []
            box = self.box(fetched)
            self.assertEqual(self.m.run_agent(model, box, "look"), "ok")
            first, second = model.seen[1][2:]
            self.assertTrue(first["content"].startswith("ERROR"), bad)
            self.assertEqual(second["content"], "page")
            self.assertEqual(fetched, ["http://shop/a"])

    def test_step4_an_unusable_reply_ends_the_run(self):
        for bad in (None, "text", [], {"tool_calls": 5},
                    {"tool_calls": {"a": 1}}, {"tool_calls": "x"}):
            box = self.box()
            answer = self.m.run_agent(lambda messages: bad, box, "look")
            self.assertTrue(answer.startswith("stopped"), bad)
            self.assertNotIn("budget", answer)
            self.assertEqual(box.log, [])

    def test_step4_an_answer_at_once_leaves_an_empty_log(self):
        box = self.box()
        self.assertEqual(
            self.m.run_agent(FakeModel("done"), box, "look"), "done")
        self.assertEqual(box.log, [])

    def test_step4_steps_count_replies_and_not_requests(self):
        three = tool_call("http_get", {"url": "http://shop/"})
        three["tool_calls"] *= 3
        box = self.box()
        self.m.run_agent(FakeModel(three, three, three), box, "look",
                         steps=2)
        self.assertEqual(len(box.log), 6)

    def test_step4_survives_nonsense(self):
        model = FakeModel(
            tool_call("http_get", {"wrong": 1}),
            tool_call("http_get", ["x"]),
            "ok",
        )
        self.assertEqual(
            self.m.run_agent(model, self.box(), "look"), "ok"
        )

    PAPER = {"signed_by": "Mara Lind", "from": "2027-01-04",
             "until": "2027-01-15", "max_budget": 5,
             "targets": ["http://127.0.0.1:8901"]}

    def test_step5_command(self):
        words = self.m.pentest_command(
            self.PAPER, "http://127.0.0.1:8901", "2027-01-15", 5)
        self.assertEqual(words[:7], [
            "strix", "-n", "--target", "http://127.0.0.1:8901",
            "--max-budget", "5", "--instruction"])
        self.assertEqual(len(words), 8)
        self.assertIn("http://127.0.0.1:8901", words[7])

    def test_step5_first_day_small_budget_second_target(self):
        paper = {**self.PAPER, "targets": ["http://127.0.0.1:1", "t"]}
        for budget in (0.5, 4.5):
            words = self.m.pentest_command(paper, "t", "2027-01-04", budget)
            self.assertEqual(words[3], "t")
            self.assertEqual(words[5], str(budget))

    def refused(self, target="http://127.0.0.1:8901",
                today="2027-01-10", budget=2, **change):
        with self.assertRaises(PermissionError):
            self.m.pentest_command(
                {**self.PAPER, **change}, target, today, budget)

    def test_step5_wrong_target(self):
        for target in ("http://127.0.0.1:8901.evil.example",
                       "http://127.0.0.1:89", "127.0.0.1", ""):
            self.refused(target=target)

    def test_step5_paper_and_days(self):
        self.refused(signed_by="")
        self.refused(signed_by=None)
        self.refused(today="2027-01-03")
        self.refused(today="2027-01-16")

    def test_step5_budget(self):
        for budget in (0, -1, 6, 5.4, 5.01, float("nan"), float("inf"),
                       None, "2", True):
            self.refused(budget=budget)

    def test_step5_no_signature_at_all(self):
        paper = {k: v for k, v in self.PAPER.items() if k != "signed_by"}
        with self.assertRaises(PermissionError):
            self.m.pentest_command(
                paper, "http://127.0.0.1:8901", "2027-01-10", 2)
