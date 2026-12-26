from tools.case import Case

GOOD = "def area(a, b):\n    return a * b\n"


class Test(Case):
    chapter = "ch11"

    def test_step1_danger(self):
        code = "import os\nos.system('ls')\nx = eval('1')\n"
        self.assertEqual(
            sorted(self.m.screen(code)),
            ["line 2: os.system", "line 3: eval"],
        )
        self.assertEqual(self.m.screen(GOOD), [])

    def test_step1_shell(self):
        for value in ("True", "1", "flag"):
            code = f"import subprocess\nsubprocess.run('ls', shell={value})"
            self.assertEqual(self.m.screen(code), ["line 2: shell=True"])
        code = "import subprocess\nsubprocess.run(['ls'], shell=False)"
        self.assertEqual(self.m.screen(code), [])

    def test_step1_broken_code(self):
        deep = "x = " + "f" + ".a" * 20000 + "()"
        for code in ("def f(:", "x = " + "-" * 200000 + "1", deep):
            self.assertEqual(self.m.screen(code), ["not valid Python"])

    def test_step2_invented_package(self):
        code = "import os, helpdesk_utils.mail\nfrom requests import get\n"
        self.assertEqual(
            self.m.unknown_packages(code), ["helpdesk_utils", "requests"]
        )
        self.assertEqual(
            self.m.unknown_packages(code, ["requests"]), ["helpdesk_utils"]
        )

    def test_step2_hidden_inside_function(self):
        code = "def f():\n    import leftpad9\n    return 1\n"
        self.assertEqual(self.m.unknown_packages(code), ["leftpad9"])

    def test_step2_import_without_a_name(self):
        code = "from . import helper\nimport json\n"
        self.assertEqual(self.m.unknown_packages(code), ["(local)"])

    def test_step3_empty_folder(self):
        code = "import os\ndef f():\n    return os.listdir('.')\n"
        self.assertEqual(self.m.run_alone(code, "f", []), ("ok", []))

    def test_step3_answer_and_error(self):
        self.assertEqual(self.m.run_alone(GOOD, "area", [3, 4]), ("ok", 12))
        status, text = self.m.run_alone(GOOD, "area", [3])
        self.assertEqual(status, "error")
        self.assertIn("TypeError", text)

    def test_step3_timeout(self):
        code = "def f():\n    while True:\n        pass\n"
        self.assertEqual(
            self.m.run_alone(code, "f", [], 0.5), ("timeout", None)
        )

    def test_step3_no_secrets(self):
        import os

        os.environ["SHOP_KEY"] = "secret"
        code = "import os\ndef f():\n    return os.environ.get('SHOP_KEY')\n"
        self.assertEqual(self.m.run_alone(code, "f", []), ("ok", None))

    def test_step3_prints_do_not_confuse(self):
        code = "def f():\n    print('working', end='')\n    return 5\n"
        self.assertEqual(self.m.run_alone(code, "f", []), ("ok", 5))

    def test_step3_silent_exit(self):
        code = "import os\ndef f():\n    os._exit(0)\n"
        self.assertEqual(
            self.m.run_alone(code, "f", []), ("error", "no answer")
        )

    def test_step3_a_print_is_not_an_answer(self):
        code = ("import sys\ndef total(a, b):\n    print(a + b)\n"
                "    sys.exit(0)\n")
        self.assertEqual(
            self.m.run_alone(code, "total", [3, 4]), ("error", "no answer")
        )

    def test_step3_print_after_the_answer(self):
        code = ("import atexit\ndef f():\n"
                "    atexit.register(print, 9)\n    return 5\n")
        self.assertEqual(self.m.run_alone(code, "f", []), ("ok", 5))

    def test_step4_accepts_good(self):
        works = [([3, 4], 12)]
        self.assertEqual(self.m.accept(GOOD, "area", works, []), [])

    def test_step4_wrong_answer(self):
        works = [([3, 4], 12), ([3, 4], 13), ([3], 3)]
        attacks = [([1, 1], lambda status, value: False)]
        self.assertEqual(
            self.m.accept(GOOD, "area", works, attacks),
            ["wrong answer for [3, 4]", "wrong answer for [3]",
             "unsafe with [1, 1]"],
        )

    def test_step4_attack_is_tried(self):
        def safe(status, value):
            return status == "error" or value >= 0

        reasons = self.m.accept(
            GOOD, "area", [([3, 4], 12)], [([-1, 5], safe)]
        )
        self.assertEqual(reasons, ["unsafe with [-1, 5]"])

    def test_step4_approved_and_timeout(self):
        code = "import mugtools\ndef area(a, b):\n    return a * b\n"
        args = (code, "area", [([3, 4], 12)])

        def run(code, name, args):
            return ("ok", 12) if args == [3, 4] else ("timeout", None)

        self.assertEqual(
            self.m.accept(*args, [], run), ["unapproved package: mugtools"]
        )
        self.assertEqual(
            self.m.accept(*args, [], run, approved=["mugtools"]), []
        )
        attacks = [([-1, 5], lambda status, value: value >= 0)]
        self.assertEqual(
            self.m.accept(*args, attacks, run, ["mugtools"]),
            ["unsafe with [-1, 5]"],
        )

    def test_step4_risky_code_never_runs(self):
        ran = []

        def run(*args):
            ran.append(args)
            return "ok", 12

        code = "def area(a, b):\n    return eval(f'{a}*{b}')\n"
        reasons = self.m.accept(code, "area", [([3, 4], 12)], [], run)
        self.assertEqual(reasons, ["line 2: eval"])
        self.assertEqual(ran, [])

    def test_step5_second_try(self):
        seen = []

        def write(reasons):
            seen.append(reasons)
            return "good" if reasons else "bad"

        def check(code):
            return [] if code == "good" else ["unsafe"]

        code, history = self.m.improve(write, check)
        self.assertEqual(code, "good")
        self.assertEqual(history, [["unsafe"], []])
        self.assertEqual(seen, [[], ["unsafe"]])

    def test_step5_gives_up(self):
        code, history = self.m.improve(
            lambda reasons: "bad", lambda code: ["unsafe"], rounds=2
        )
        self.assertIsNone(code)
        self.assertEqual(history, [["unsafe"], ["unsafe"]])
