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

    def test_step3_blank_tests(self):
        for blank in (None, "", "   "):
            self.model["threats"][1]["test"] = blank
            self.assertEqual(self.m.untested(self.model), ["TM-2"])

    def test_step3_missing_key_and_order(self):
        self.assertEqual(self.m.untested(self.model), [])
        del self.model["threats"][0]["test"]
        self.model["threats"][2]["test"] = ""
        self.assertEqual(
            self.m.untested(self.model), ["TM-1", "TM-3"]
        )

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
