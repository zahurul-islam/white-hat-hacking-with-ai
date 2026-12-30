import copy
from tools.case import Case


class Test(Case):
    chapter = "ch03"

    def setUp(self):
        super().setUp()
        self.model = copy.deepcopy(self.m.MODEL)

    def test_step1_complete_model(self):
        self.assertEqual(self.m.missing_risks(self.model), [])

    def test_step1_reason_must_not_be_empty(self):
        self.model["not_applicable"]["ASI05"] = ""
        self.assertEqual(self.m.missing_risks(self.model), ["ASI05"])

    def test_step1_white_space_is_not_a_reason(self):
        for blank in ("   ", "\t", " \n\t ", None):
            self.model["not_applicable"] = dict.fromkeys(
                ("ASI05", "ASI07", "ASI10"), blank)
            self.assertEqual(
                self.m.missing_risks(self.model),
                ["ASI05", "ASI07", "ASI10"], repr(blank))

    def test_step1_several_gaps_in_order(self):
        self.model["not_applicable"] = {}
        self.assertEqual(
            self.m.missing_risks(self.model),
            ["ASI05", "ASI07", "ASI10"],
        )

    def test_step2_works_with_a_list_and_sorts(self):
        tools = sorted(self.m.TOOLS)
        self.assertEqual(self.m.missing_tools(self.model, tools), [])
        self.assertEqual(
            self.m.missing_tools(self.model, ["zip", *tools, "add"]),
            ["add", "zip"],
        )

    def test_step2_new_tool_is_noticed(self):
        self.assertEqual(
            self.m.missing_tools(
                self.model, self.m.TOOLS | {"close_account"}
            ),
            ["close_account"],
        )

    def test_step2_only_tools_that_the_agent_has(self):
        self.assertEqual(
            self.m.missing_tools(self.model, ["pay"]), ["pay"])

    def test_step3_blank_tests(self):
        for blank in (None, "", "   ", "\t\n"):
            self.model["threats"][1]["test"] = blank
            self.assertEqual(self.m.untested(self.model), ["TM-2"])

    def test_step3_missing_key_and_order(self):
        self.assertEqual(self.m.untested(self.model), [])
        del self.model["threats"][0]["test"]
        self.model["threats"][2]["test"] = ""
        self.assertEqual(
            self.m.untested(self.model), ["TM-1", "TM-3"]
        )

    def test_step3_order_of_the_model(self):
        self.model["threats"].reverse()
        for t in self.model["threats"]:
            t["test"] = ""
        self.assertEqual(self.m.untested(self.model),
                         ["TM-4", "TM-3", "TM-2", "TM-1"])

    def test_step4_clean(self):
        self.assertEqual(self.m.review(self.model, self.m.TOOLS), [])

    def test_step4_reports_every_problem(self):
        self.model["threats"].pop()
        self.model["threats"][0]["test"] = ""
        problems = self.m.review(self.model, self.m.TOOLS)
        found = " ".join(problems)
        self.assertIn("ASI04", found)
        self.assertIn("search_kb", found)
        self.assertIn("TM-1", found)
        self.assertEqual(len(problems), 3)

    def test_step4_one_text_for_each_gap(self):
        del self.model["not_applicable"]["ASI05"]
        del self.model["not_applicable"]["ASI10"]
        for t in self.model["threats"][:2]:
            t["test"] = ""
        tools = self.m.TOOLS | {"close_account", "wire_money"}
        problems = self.m.review(self.model, tools)
        self.assertEqual(len(problems), 6)
        for name in ("ASI05", "ASI10", "close_account", "wire_money",
                     "TM-1", "TM-2"):
            self.assertEqual(
                sum(name in text for text in problems), 1, name)
