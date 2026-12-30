import hashlib
import pathlib

from tools.case import Case

DATA = b"a scanner"
SUM = hashlib.sha256(DATA).hexdigest()
OTHER = "0" * 64


def f(name, cvss, epss, kev=False, reached=None):
    return dict(id=name, cvss=cvss, epss=epss, kev=kev, reached=reached)


class Test(Case):
    chapter = "ch24"

    def test_step1_right_and_wrong(self):
        v = self.m.verify
        self.assertIs(v("scan.tgz", DATA, f"{SUM}  scan.tgz\n"), True)
        self.assertIs(v("scan.tgz", DATA + b"!", f"{SUM}  scan.tgz"),
                      False)
        self.assertIs(v("scan.tgz", DATA,
                        f"\n{SUM.upper()} *scan.tgz\n{OTHER}  b"), True)

    def test_step1_whole_hash_not_a_prefix(self):
        near = SUM[:6] + ("0" if SUM[6] != "0" else "1") + SUM[7:]
        self.assertIs(
            self.m.verify("scan.tgz", DATA, f"{near}  scan.tgz"), False)

    def test_step1_the_name_must_fit_exactly(self):
        for name in ("my-scan.tgz", "scan.tgz.sig", "SCAN.tgz"):
            with self.assertRaises(ValueError):
                self.m.verify("scan.tgz", DATA, f"{SUM}  {name}")

    def test_step1_the_number_of_another_file(self):
        sums = f"{OTHER}  scan.tgz\n{SUM}  other.tgz"
        self.assertIs(self.m.verify("scan.tgz", DATA, sums), False)

    def test_step1_two_numbers(self):
        with self.assertRaises(ValueError):
            self.m.verify("s", DATA, f"{SUM}  s\n{OTHER}  s")
        self.assertTrue(self.m.verify("s", DATA, f"{SUM}  s\n{SUM}  s"))

    def test_step1_a_short_number_proves_nothing(self):
        for short in (SUM[:10], SUM[:-1], SUM[1:], SUM + "0"):
            self.assertIs(self.m.verify("scan.tgz", DATA,
                                        f"{short}  scan.tgz"), False)

    def test_step1_the_whole_name_counts(self):
        for name in ("my scan.tgz", "old/scan.tgz", "**scan.tgz",
                     "scan.tgz old"):
            with self.assertRaises(ValueError, msg=name):
                self.m.verify("scan.tgz", DATA, f"{SUM}  {name}")
        self.assertIs(self.m.verify("my scan.tgz", DATA,
                                    f"{SUM} *my scan.tgz"), True)

    def test_step2_groups(self):
        got = self.m.order([
            f("quiet", 5.0, 0.01), f("loud", 9.8, 0.02),
            f("attacked", 6.5, 0.4, kev=True), f("likely", 6.0, 0.3),
            f("away", 10.0, 0.9, kev=True, reached=False)])
        self.assertEqual(got, [("attacked", 1), ("likely", 2),
                               ("loud", 2), ("quiet", 3), ("away", 4)])

    def test_step2_edges(self):
        got = dict(self.m.order([f("a", 9, 0), f("b", 8.9, 0.099),
                                 f("c", 0, 0.1), f("d", 0, 0)]))
        self.assertEqual(got, {"a": 2, "b": 3, "c": 2, "d": 3})

    def test_step2_unknown_is_not_harmless(self):
        got = self.m.order([f("known", 9.5, 0.5), f("nothing", None, None),
                            f("half", 5.0, None), f("low", 4.0, 0.05)])
        self.assertEqual(got, [("nothing", 2), ("known", 2), ("half", 3),
                               ("low", 3)])

    def test_step2_one_number_is_missing(self):
        got = self.m.order([f("rated", 8.0, 0.05), f("gap", None, 0.05)])
        self.assertEqual(got, [("gap", 3), ("rated", 3)])
        got = dict(self.m.order([f("likely", None, 0.1),
                                 f("severe", 9, None)]))
        self.assertEqual(got, {"likely": 2, "severe": 2})

    def test_step2_attacked_without_numbers(self):
        got = self.m.order([f("a", None, 0.01, kev=True),
                            f("b", None, None, kev=True, reached=True),
                            f("c", 2.0, None, kev=True)])
        self.assertEqual(got, [("b", 1), ("c", 1), ("a", 1)])

    def test_step2_ties(self):
        got = self.m.order([f("b", 5, .01), f("a", 5, .01),
                            f("c", 7, .01)])
        self.assertEqual([n for n, _ in got], ["c", "a", "b"])

    def test_step2_zero_is_a_number(self):
        got = self.m.order([f("a", 5, 0), f("b", 5, 0.05),
                            f("c", 0, 0.05)])
        self.assertEqual(got, [("b", 3), ("c", 3), ("a", 3)])
        got = dict(self.m.order([f("d", 0, None), f("e", None, 0)]))
        self.assertEqual(got, {"d": 3, "e": 3})

    def test_step2_reached_is_not_attacked(self):
        got = self.m.order([f("a", 9.8, 0.5, reached=True),
                            f("b", 5, 0.01, reached=True)])
        self.assertEqual(got, [("a", 2), ("b", 3)])

    @staticmethod
    def part(name, version, kind="pypi"):
        return dict(name=name, version=version,
                    purl=f"pkg:{kind}/{name}@{version}")

    def test_step3_news(self):
        p = self.part
        old = {"components": [p("Flask", "3.1.3"), p("gone", "1"),
                              p("two", "1")]}
        new = {"components": [p("flask", "3.1.3"), p("two", "2"),
                              p("two", "1"), p("fresh", "0.1"),
                              dict(name="/requirements.txt")]}
        self.assertEqual(self.m.news(old, new),
                         ["+ pypi/fresh 0.1", "~ pypi/two 1 -> 1,2"])
        self.assertEqual(self.m.news(new, new), [])

    def test_step3_version_replaced(self):
        old = {"components": [self.part("pkg", "1")]}
        new = {"components": [self.part("pkg", "2")]}
        self.assertEqual(self.m.news(old, new), ["~ pypi/pkg 1 -> 2"])

    def test_step3_same_name_other_world(self):
        old = {"components": [self.part("colors", "1", "npm")]}
        new = {"components": [self.part("colors", "1", "pypi"),
                              dict(name="hand", version="2")]}
        self.assertEqual(self.m.news(old, new),
                         ["+ hand 2", "+ pypi/colors 1"])
        self.assertEqual(self.m.parts(new), {("pypi", "colors"): {"1"},
                                             ("", "hand"): {"2"}})
        self.assertEqual(self.m.parts({}), {})

    def test_step3_two_worlds_give_two_lines(self):
        p = self.part
        new = {"components": [p("colors", "1", "npm"), p("colors", "1")]}
        self.assertEqual(self.m.news({}, new),
                         ["+ npm/colors 1", "+ pypi/colors 1"])
        old = {"components": [p("colors", "0", "npm"), p("colors", "0")]}
        self.assertEqual(self.m.news(old, new),
                         ["~ npm/colors 0 -> 1", "~ pypi/colors 0 -> 1"])

    def test_step3_a_version_went_away(self):
        p = self.part
        two = {"components": [p("a", "1"), p("a", "2")]}
        self.assertEqual(self.m.news(two, {"components": [p("a", "1")]}),
                         ["~ pypi/a 1,2 -> 1"])

    def test_step3_versions_sorted_as_text(self):
        p = self.part
        many = [p("a", str(n)) for n in (9, 3, 10, 7, 1, 8, 5, 2, 6, 4)]
        self.assertEqual(self.m.news({}, {"components": many}),
                         ["+ pypi/a 1,10,2,3,4,5,6,7,8,9"])

    def test_step3_the_first_slash_ends_the_type(self):
        part = dict(name="@Shop/mug", version="1",
                    purl="pkg:npm/@shop/mug@1")
        self.assertEqual(self.m.parts({"components": [part]}),
                         {("npm", "@shop/mug"): {"1"}})

    def test_step4_the_yard(self):
        text = pathlib.Path(
            "yard/project/.github/workflows/check.yml").read_text()
        self.assertEqual(self.m.loose(text), [
            (7, "actions/checkout@v4"), (10, "example-org/scan-action@v2")])

    def test_step4_pins(self):
        h, d = "a1" * 20, "b2" * 32
        text = (f"- uses: a/b@{h} # v4\n  uses: './own'\n"
                f"- uses: 'a/b@v1'  # {h}\n# - uses: a/c@v1\n"
                f"- uses: docker://x/y@sha256:{d}\n"
                f"- uses: docker://x/y:{h}\n- uses: a/d@{h[:-1]}\n"
                f"- uses: a/e\n- uses: a/f@{h}0\n")
        self.assertEqual([n for n, _ in self.m.loose(text)],
                         [3, 6, 7, 8, 9])
        self.assertEqual(self.m.loose(text)[0][1], "a/b@v1")

    def test_step4_pins_that_are_none(self):
        h, d = "a1" * 20, "b2" * 32
        for ref in (f"a/b@{h.upper()}", f"docker://x/y@{h}", "../own",
                    f"docker://x/y@{d}", f"docker://x/y@sha256:{h}",
                    f"docker://x/y@sha256:{d}0", f"a/b@{h}#x", f"a/b{h}",
                    f"a/b@sha256:{d}", f"a/b@{'g' * 40}"):
            self.assertEqual(self.m.loose(f"- uses: {ref}"), [(1, ref)])

    def test_step4_many_spaces(self):
        self.assertEqual(self.m.loose("-   uses:   a/b@v1   # x"),
                         [(1, "a/b@v1")])

    def test_step4_a_hash_that_is_no_comment(self):
        for name in ("'Build #1'", '"Build #1"', "Build#1", "'it''s #1'",
                     '"a \\" #1"'):
            line = f"- {{name: {name}, uses: a/b@v1}}"
            with self.assertRaises(ValueError, msg=line):
                self.m.loose(line)
        self.assertEqual(self.m.loose(
            "- name: 'Build #1'\n  uses: a/b@v1 # it's {uses: x}\n"),
            [(2, "a/b@v1")])

    def test_step4_other_ways_to_write_it(self):
        text = ('- "uses": a/b@v1\n  uses : a/c@v1\n'
                "- 'uses' : 'a/d@v1'\n# - {uses: a/e@v1}\n"
                "- name: ok # {uses: x}\n")
        self.assertEqual(self.m.loose(text),
                         [(1, "a/b@v1"), (2, "a/c@v1"), (3, "a/d@v1")])

    def test_step4_refuse_what_you_cannot_judge(self):
        for line in ("- {uses: a/b@v1}", '- {name: x, "uses": a/b@v1}',
                     "- uses:", "  uses:   # the next line", "- uses: ''"):
            with self.assertRaises(ValueError, msg=line):
                self.m.loose("- uses: ./own\n" + line + "\n    a/b@v1")
