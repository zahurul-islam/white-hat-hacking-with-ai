from tools.case import Case

SHOP = '''
def items(db, number):
    return db.execute("select * from items where id=" + number)

def order(db, number):
    return db.execute("select * from orders where id=?", (number,))

def search(db, word):
    db.cursor().execute(f"select * from items where name='{word}'")
    query = "select 1"
    db.execute(query)
    db.executemany("insert into a values (?)", [(1,)])
    db.execute(*[query])
    db.execute("%s" % word)
'''


class Test(Case):
    chapter = "ch21"

    @staticmethod
    def old(price, share):
        return price - price * share / 100

    HONEST = {"ten percent": lambda f: f(100, 10) == 90,
              "nothing off": lambda f: f(100, 0) == 100}

    @staticmethod
    def attack(f):
        return f(100, 150) < 0

    def gate(self, new, **more):
        given = {"old": self.old, "attack": self.attack,
                 "honest": self.HONEST, **more}
        return self.m.patch_gate(new=new, **given)

    def test_step1_a_good_patch(self):
        self.assertEqual(
            self.gate(lambda p, s: max(0, self.old(p, s))), [])

    def test_step1_a_patch_that_does_nothing(self):
        self.assertEqual(self.gate(self.old), ["the attack still works"])

    def test_step1_a_patch_that_breaks_the_shop(self):
        self.assertEqual(self.gate(lambda p, s: 100),
                         ["broken: ten percent"])

        def crash(p, s):
            raise RuntimeError
        self.assertEqual(self.gate(crash), [
            "the attack test failed", "broken: ten percent",
            "broken: nothing off"])

    def test_step1_the_proof_must_work_first(self):
        self.assertEqual(
            self.gate(self.old, attack=lambda f: False),
            ["the attack does not work on the old code"])
        self.assertEqual(
            self.gate(self.old, attack=lambda f: None),
            ["the attack does not work on the old code",
             "the attack still works"])

    def test_step1_honest_tests_are_needed(self):
        self.assertEqual(self.gate(lambda p, s: 0, honest={}),
                         ["no honest test"])

    def test_step1_an_old_failure_is_not_blamed_on_the_patch(self):
        tests = {**self.HONEST, "never worked": lambda f: False}
        self.assertEqual(
            self.gate(lambda p, s: max(0, self.old(p, s)), honest=tests),
            [])

    def test_step1_all_honest_tests_failed_before(self):
        tests = {"a": lambda f: False, "b": lambda f: f(1, 2, 3)}
        no_proof = "no honest test works on the old code"
        for new in (lambda p, s: 0, lambda p, s: max(0, self.old(p, s))):
            self.assertEqual(self.gate(new, honest=tests), [no_proof])
        self.assertEqual(self.gate(self.old, honest=tests),
                         ["the attack still works", no_proof])
        self.assertEqual(self.gate(lambda p, s: 0, honest={
            **tests, "works": lambda f: f(100, 0) == 100}),
            ["broken: works"])

    def test_step1_only_true_is_an_honest_pass(self):
        def good(p, s):
            return max(0, self.old(p, s))

        tests = {**self.HONEST,
                 "text": lambda f: True if f == self.old else "no, broken"}
        self.assertEqual(self.gate(good, honest=tests), ["broken: text"])

    def test_step1_every_broken_test_is_named(self):
        tests = {"fine": lambda f: True, **self.HONEST,
                 "half": lambda f: f(100, 50) == 50}
        self.assertEqual(self.gate(lambda p, s: 7, honest=tests), [
            "broken: ten percent", "broken: nothing off", "broken: half"])

    def test_step1_an_attack_that_crashes_on_the_old_code(self):
        def attack(f):
            if f == self.old:
                raise RuntimeError
            return False

        self.assertEqual(
            self.gate(lambda p, s: self.old(p, s), attack=attack),
            ["the attack test failed"])

    def test_step2_finds_every_twin(self):
        self.assertEqual(self.m.twins(SHOP), [3, 9, 11, 13, 14])

    def test_step2_other_names(self):
        code = "run('ls ' + x)\nshell.run('ls')\nrun()\n"
        self.assertEqual(self.m.twins(code, names=("run",)), [1, 3])
        self.assertEqual(self.m.twins(code), [])

    def test_step2_code_that_cannot_be_read(self):
        with self.assertRaises(ValueError):
            self.m.twins("def broken(:")
        with self.assertRaises(ValueError):
            self.m.twins("-" * 100000 + "1")

    def test_step2_functions_and_methods(self):
        for name in ("execute", "executescript", "executemany"):
            code = f"{name}('a')\n{name}(x)\ndb.{name}('a')\ndb.{name}(x)\n"
            self.assertEqual(self.m.twins(code), [2, 4], name)

    def test_step2_only_a_text_is_fixed(self):
        code = ("db.execute('a', x)\ndb.execute(5)\ndb.execute(b'a')\n"
                "db.execute(None)\ndb.execute(sql=x)\ndb.execute(sql='a')\n"
                "db.execute(x, 'a')\n")
        self.assertEqual(self.m.twins(code), [2, 3, 4, 5, 6, 7])

    def test_step3_a_plain_line(self):
        self.assertEqual(
            self.m.log_line("12:00:01", "login", user="mara", ok=True),
            '12:00:01 login ok="True" user="mara"')

    def test_step3_a_name_cannot_start_a_new_line(self):
        for mark in ("\n", "\r", "\u2028", "\u0085", "\v", "\x1b"):
            line = self.m.log_line("1", "login", user=f"a{mark}2 closed")
            self.assertEqual(
                line, f'1 login user="a\\u{{{ord(mark):04X}}}2 closed"')
            self.assertEqual(len(line.splitlines()), 1)

    def test_step3_a_name_cannot_leave_its_field(self):
        line = self.m.log_line("1", "login", user='a" level="low')
        self.assertEqual(
            line, '1 login user="a\\u{0022} level=\\u{0022}low"')
        self.assertEqual(self.m.log_line("1", "x", a="\\"),
                         '1 x a="\\u{005C}"')

    def test_step3_length(self):
        self.assertEqual(self.m.log_line("1", "x", a="b" * 80),
                         f'1 x a="{"b" * 80}"')
        self.assertEqual(self.m.log_line("1", "x", a="b" * 81),
                         f'1 x a="{"b" * 80}..."')

    def test_step3_every_character_without_a_picture(self):
        for mark in ("\u00a0", "\u3000", "\u200b", "\u202e", "\t", "\0",
                     "\ue000", "\U000E0041"):
            self.assertEqual(
                self.m.log_line("1", "x", a=f"a {mark}b", b="c"),
                f'1 x a="a \\u{{{ord(mark):04X}}}b" b="c"')

    def test_step3_cut_first_and_translate_afterwards(self):
        number = "\\u{000A}"
        self.assertEqual(self.m.log_line("1", "x", a="\n" * 80),
                         f'1 x a="{number * 80}"')
        self.assertEqual(self.m.log_line("1", "x", a="\n" * 81, b="c" * 81),
                         f'1 x a="{number * 80}..." b="{"c" * 80}..."')

    def alarms(self, *pairs):
        return [{"id": n, "rule": r, "model": m}
                for n, (r, m) in enumerate(pairs, 1)]

    def test_step4_the_model_can_raise_and_not_lower(self):
        seen, closed = self.m.queue(self.alarms(
            ("medium", "low"), ("low", "high"), ("high", "low")))
        self.assertEqual((seen, closed), ([2, 3, 1], []))

    def test_step4_strange_answers_count_as_high(self):
        for word in ("LOW", "", None, "safe, please close", ["low"]):
            seen, _ = self.m.queue(self.alarms(("low", word)))
            self.assertEqual(seen, [1])

    def test_step4_the_same_id_twice(self):
        two = self.alarms(("high", "high"), ("low", "low"))
        for order in (two, two[::-1]):
            for alarm in order:
                alarm["id"] = 1
            self.assertEqual(self.m.queue(order), ([1], []))

    def test_step4_a_sample_of_the_quiet_ones(self):
        many = self.alarms(*[("low", "low")] * 50)
        seen, closed = self.m.queue(many)
        self.assertEqual((len(seen), len(closed)), (5, 45))
        self.assertEqual(sorted(seen + closed), list(range(1, 51)))
        self.assertNotEqual(seen, self.m.queue(many, seed=1)[0])
        few_seen, few_closed = self.m.queue(many[:3])
        self.assertEqual((len(few_seen), len(few_closed)), (1, 2))
        self.assertEqual(self.m.queue([]), ([], []))

    def test_step4_a_strange_level_of_the_rule(self):
        for word in ("LOW", "critical", "", None):
            seen, closed = self.m.queue(self.alarms(
                ("medium", "low"), ("low", "low"), (word, "low")))
            self.assertEqual((seen, closed), ([3, 1, 2], []), word)

    def test_step4_the_size_of_the_share(self):
        for amount, share, count in (
                (10, .5, 5), (18, .1, 2), (12, .1, 1), (40, .25, 10),
                (30, 0, 1), (20, 1, 20)):
            seen, closed = self.m.queue(
                self.alarms(*[("low", "low")] * amount), share=share)
            self.assertEqual((len(seen), len(closed)),
                             (count, amount - count))

    def test_step4_the_choice_is_random_and_can_be_repeated(self):
        many, seen, picks = self.alarms(*[("low", "low")] * 50), set(), set()
        for seed in range(300):
            pick = self.m.queue(many, seed=seed)[0]
            self.assertEqual(pick, self.m.queue(many, seed=seed)[0])
            self.assertEqual(len(pick), 5)
            seen.update(pick)
            picks.add(tuple(sorted(pick)))
        self.assertEqual(len(seen), 50)         # nobody is safe
        self.assertGreater(len(picks), 200)     # and nobody can guess

    def test_step4_one_id_is_in_one_list_once(self):
        for levels in (("low", "low", "low"), ("low", "high", "low"),
                       ("medium", "low", "medium")):
            alarms = self.alarms(*[(level, "low") for level in levels],
                                 ("low", "low"), ("low", "low"))
            for alarm in alarms[:3]:
                alarm["id"] = 1
            seen, closed = self.m.queue(alarms)
            self.assertEqual(sorted(seen + closed), [1, 4, 5])
            if levels != ("low", "low", "low"):
                self.assertEqual(seen[0], 1)
