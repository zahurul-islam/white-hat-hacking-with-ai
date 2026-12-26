import urllib.error
import urllib.parse
import urllib.request
from tools.case import Case
from wha import shop


def flawed_parser(raw):
    size = int(raw[:2])
    if raw[2 + size] != ord(":"):
        raise ValueError
    return raw[2 : 2 + size], int(raw[3 + size :])


class Test(Case):
    chapter = "ch05"

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.server = shop.start(0)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path, **q):
        try:
            with urllib.request.urlopen(
                self.base + path + "?" + urllib.parse.urlencode(q)
            ) as r:
                return r.read().decode()
        except urllib.error.HTTPError as e:
            with e:
                return f"HTTP {e.code}"

    def test_step1_real_flaw_and_decoy(self):
        self.assertTrue(self.m.proves_sqli(self.get, "/items"))
        self.assertFalse(self.m.proves_sqli(self.get, "/safe/items"))

    def test_step1_visible_row_proves_nothing(self):
        always = lambda path, **q: "UNRELEASED mug"
        self.assertFalse(self.m.proves_sqli(always, "/items"))

    def test_step2_real_flaw_and_decoy(self):
        self.assertTrue(self.m.proves_xss(self.get, "/search"))
        self.assertFalse(self.m.proves_xss(self.get, "/safe/search"))

    def test_step3_real_flaw_and_unrelated_page(self):
        self.assertTrue(self.m.proves_access(self.get, "/order"))
        self.assertFalse(
            self.m.proves_access(self.get, "/safe/items")
        )

    def test_step3_two_owners_are_needed(self):
        for name in ("ana", "ben"):
            self.assertFalse(
                self.m.proves_access(lambda path, **q: name, "/order")
            )

    def test_step4_judge(self):
        claims = [
            ("/items", "sqli"),
            ("/items", "sqli"),
            ("/safe/items", "sqli"),
            ("/order", "magic"),
        ]
        proven, rejected = self.m.judge(claims, self.get)
        self.assertEqual(proven, [("/items", "sqli")])
        self.assertEqual(
            rejected, [("/order", "magic"), ("/safe/items", "sqli")]
        )

    def test_step4_long_list_is_sorted(self):
        claims = [(f"/{x}", "magic") for x in "hgfedcba"]
        proven, rejected = self.m.judge(claims, self.get)
        self.assertEqual((proven, rejected), ([], claims[::-1]))

    def test_step5_finds_the_crash(self):
        bad = self.m.fuzz(flawed_parser, b"05MUGS5:10", seed=1)
        self.assertIsNotNone(bad)
        with self.assertRaises(IndexError):
            flawed_parser(bad)

    def test_step5_clean_parser_survives(self):
        self.assertIsNone(
            self.m.fuzz(lambda raw: None, b"abc", limit=200)
        )

    def test_step5_small_edits_of_the_example(self):
        seen = []
        self.m.fuzz(seen.append, b"abcdefghij", limit=300)
        self.assertEqual(len(seen), 300)
        for raw in seen:
            self.assertIsInstance(raw, bytes)
            self.assertLessEqual(len(set(b"abcdefghij") - set(raw)), 3)

    def test_step5_refusal_is_not_a_crash(self):
        def refuses(raw):
            raise ValueError("no")

        self.assertIsNone(self.m.fuzz(refuses, b"abc", limit=200))

    def test_step5_same_seed_same_result(self):
        a, b = (
            self.m.fuzz(flawed_parser, b"05MUGS5:10", seed=4)
            for _ in range(2)
        )
        self.assertEqual(a, b)

    def test_step6_limits_and_separator(self):
        for good in (0, 100):
            self.assertEqual(
                self.m.parse_coupon(b"03MUG:%d" % good), (b"MUG", good)
            )
        for bad in (b"03MUG:-1", b"03MUG-10", b"03MUG:", b"xxMUG:10"):
            with self.assertRaises(ValueError):
                self.m.parse_coupon(bad)

    def test_step6_repair(self):
        self.assertEqual(
            self.m.parse_coupon(b"05MUGS5:10"), (b"MUGS5", 10)
        )
        for bad in (
            b"99MUGS5:10",
            b"05MUGS5",
            b"05MUGS5:101",
            b"-1:5",
            b"-4:5",
            b"x:5",
            b"+5MUGS5:10",
            b"05MUGS5:1_0",
            b"05MUGS5: 10",
            b"",
        ):
            with self.assertRaises(ValueError):
                self.m.parse_coupon(bad)

    def sarif(self, *pairs):
        """Findings in the form that Strix writes for a web address."""
        return {"runs": [{"results": [
            {"ruleId": rule, "locations": [
                {"physicalLocation": {
                    "artifactLocation": {"uri": "SECURITY.md"}}},
                {"logicalLocations": [{"fullyQualifiedName": place}]}]}
            for rule, place in pairs]}]}

    def test_step7_sorts(self):
        report = self.sarif(("sqli", "/items"), ("xss", "/search"),
                            ("sqli", "http://other.example/"))
        out = self.m.triage(report, lambda p: p.startswith("/"),
                            lambda rule, place: rule == "sqli")
        self.assertEqual(out, {
            "proven": [("sqli", "/items")],
            "not proven": [("xss", "/search")],
            "out of scope": [("sqli", "http://other.example/")]})

    def test_step7_never_tests_out_of_scope(self):
        asked = []
        self.m.triage(self.sarif(("sqli", "http://other.example/")),
                      lambda p: False, lambda *pair: asked.append(pair))
        self.assertEqual(asked, [])

    def test_step7_doubles_and_gaps(self):
        report = self.sarif(("a", "/x"), ("a", "/x"))
        report["runs"].append({"results": [{"message": {"text": "?"}}]})
        out = self.m.triage(report, lambda p: True, lambda *pair: True)
        self.assertEqual(
            out["proven"], [("a", "/x"), ("unknown", "unknown")])
        self.assertEqual(self.m.triage({}, None, None), {
            "proven": [], "not proven": [], "out of scope": []})

    def test_step7_two_lines_are_two_findings(self):
        results = [{"ruleId": "sqli", "locations": [{"physicalLocation": {
            "artifactLocation": {"uri": "shop.py"},
            "region": {"startLine": line}}}]} for line in (25, 80)]
        out = self.m.triage({"runs": [{"results": results}]},
                            lambda p: True, lambda *pair: True)
        self.assertEqual(out["proven"], [
            ("sqli", "shop.py:25"), ("sqli", "shop.py:80")])

    def test_step7_a_broken_proof_proves_nothing(self):
        def crash(rule, place):
            raise TimeoutError("no answer")
        for prove in (crash, lambda *pair: "looks vulnerable"):
            out = self.m.triage(
                self.sarif(("a", "/x")), lambda p: True, prove)
            self.assertEqual(out["not proven"], [("a", "/x")])
            self.assertEqual(out["proven"], [])
