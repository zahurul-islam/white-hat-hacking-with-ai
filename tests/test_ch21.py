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
