from tools.case import Case

LISTING = """State  Recv-Q Send-Q Local Address:Port  Peer Address:Port
LISTEN 0      128          0.0.0.0:22         0.0.0.0:*
LISTEN 0      128             [::]:22            [::]:*
LISTEN 0      4096       127.0.0.1:5432       0.0.0.0:*
LISTEN 0      4096   127.0.0.53%lo:53         0.0.0.0:*
LISTEN 0      511                *:8080             *:*
LISTEN 0      128            [::1]:631           [::]:*
LISTEN 0      128       192.0.2.10:9100       0.0.0.0:*
ESTAB  0      0         192.0.2.10:22      192.0.2.21:50122
"""


def e(mode, owner="root", group="root"):
    return {"owner": owner, "group": group, "mode": mode}


class Test(Case):
    chapter = "ch22"

    def test_step1_outside_only(self):
        self.assertEqual(self.m.doors(LISTING), {
            22: ["0.0.0.0", "[::]"],
            8080: ["*"], 9100: ["192.0.2.10"]})

    def test_step1_order_and_empty(self):
        self.assertEqual(list(self.m.doors(LISTING)), [22, 8080, 9100])
        self.assertEqual(self.m.doors(""), {})

    def test_step1_all_of_127_is_inside(self):
        line = "LISTEN 0 1 127.8.8.8:99 0.0.0.0:*"
        self.assertEqual(self.m.doors(line), {})

    def door(self, *places):
        return self.m.doors("\n".join(
            f"LISTEN 0 128 {place} *:*" for place in places))

    def test_step1_ports_are_sorted_as_numbers(self):
        got = self.door("*:100", "*:9", "*:8080", "*:22")
        self.assertEqual(list(got), [9, 22, 100, 8080])

    def test_step1_only_the_first_word_counts(self):
        text = ("LISTENER 0 1 *:81 *:*\nx LISTEN 0 *:82 *:*\n"
                "ESTAB 0 0 *:83 LISTEN\nLISTEN 0 1 *:84 *:*")
        self.assertEqual(self.m.doors(text), {84: ["*"]})

    def test_step1_the_address_as_it_was_written(self):
        got = self.door("192.0.2.1%eth0:22", "192.0.2.1%eth0:22",
                        "[fe80::1]%eth0:22")
        self.assertEqual(got, {22: ["192.0.2.1%eth0",
                                    "[fe80::1]%eth0"]})

    def test_step1_127_at_the_start_of_an_ipv6_address(self):
        self.assertEqual(self.door("[127::1]:90"), {90: ["[127::1]"]})

    def test_step2_one_class_only(self):
        f = e(0o047, "mara", "shop")
        self.assertFalse(self.m.may("mara", ["shop"], f, "r"))
        self.assertTrue(self.m.may("nils", ["shop"], f, "r"))
        self.assertFalse(self.m.may("nils", ["shop"], f, "w"))
        self.assertTrue(self.m.may("eve", [], f, "w"))

    def test_step2_root(self):
        self.assertTrue(self.m.may("root", [], e(0, "mara"), "w"))
        self.assertFalse(self.m.may("root", [], e(0o644), "x"))
        self.assertTrue(self.m.may("root", [], e(0o001, "mara"), "x"))

    def test_step2_answers_are_booleans(self):
        self.assertIs(self.m.may("mara", [], e(0o600, "mara"), "r"), True)
        self.assertIs(self.m.may("mara", [], e(0o600, "mara"), "x"), False)

    def test_step2_all_answers_of_every_class(self):
        for user, groups, shift in (("mara", [], 6), ("nils", ["shop"], 3),
                                    ("eve", ["other"], 0)):
            for digit in range(8):
                # The two other classes may do exactly the opposite.
                mode = (7 - digit) * 0o111 & ~(7 << shift)
                entry = e(mode | digit << shift, "mara", "shop")
                for right, bit in (("r", 4), ("w", 2), ("x", 1)):
                    self.assertIs(self.m.may(user, groups, entry, right),
                                  bool(digit & bit), msg=(user, entry))

    def test_step2_root_and_each_x_bit(self):
        for mode in (0o100, 0o010, 0o001):
            for owner in ("root", "mara"):
                self.assertIs(self.m.may("root", [], e(mode, owner), "x"),
                              True)
        self.assertIs(self.m.may("root", [], e(0o666, "mara"), "x"), False)

    FILES = {"/": e(0o755), "/srv": e(0o755), "/srv/ok.sh": e(0o755),
             "/srv/open.sh": e(0o757), "/drop": e(0o777),
             "/drop/a.sh": e(0o755), "/tmp": e(0o1777),
             "/tmp/b.sh": e(0o755), "/list": e(0o773),
             "/list/c.sh": e(0o755), "/half": e(0o776),
             "/half/d.sh": e(0o755), "/top.sh": e(0o755)}

    def jobs(self, *paths, user="eve"):
        return self.m.takeovers([("root", p) for p in paths],
                                self.FILES, user, [])

    def test_step3_file_and_folder(self):
        self.assertEqual(self.jobs("/srv/ok.sh", "/srv/open.sh",
                                   "/drop/a.sh"),
                         ["/srv/open.sh", "/drop/a.sh"])

    def test_step3_folder_needs_write_and_execute(self):
        self.assertEqual(self.jobs("/half/d.sh"), [])
        self.assertEqual(self.jobs("/list/c.sh"), ["/list/c.sh"])

    def test_step3_sticky(self):
        self.assertEqual(self.jobs("/tmp/b.sh"), [])
        files = {"/own": e(0o1777, "eve"), "/own/x": e(0o755)}
        self.assertEqual(self.m.takeovers([("root", "/own/x")], files,
                                          "eve", []), ["/own/x"])

    def test_step3_owner_can_chmod(self):
        # The owner of a root-run file can change its mode, even with
        # no write bit set, so owning it is a takeover.
        own_file = {"/x": e(0o755), "/x/job": e(0o555, "eve")}
        self.assertEqual(
            self.m.takeovers([("root", "/x/job")], own_file, "eve", []),
            ["/x/job"])
        # The owner of the folder can do the same by swapping the file.
        own_dir = {"/mine": e(0o555, "eve"), "/mine/job": e(0o755)}
        self.assertEqual(
            self.m.takeovers([("root", "/mine/job")], own_dir, "eve", []),
            ["/mine/job"])
        # Someone who owns neither cannot.
        self.assertEqual(
            self.m.takeovers([("root", "/x/job")], own_file, "nils", []),
            [])

    def test_step3_own_file_in_a_sticky_folder(self):
        for mode in (0o755, 0o555):
            files = {"/tmp": e(0o1777), "/tmp/mine.sh": e(mode, "eve")}
            jobs = [("root", "/tmp/mine.sh")]
            self.assertEqual(self.m.takeovers(jobs, files, "eve", []),
                             ["/tmp/mine.sh"])
            self.assertEqual(self.m.takeovers(jobs, files, "nils", []),
                             [])

    def test_step3_unknown_other_users_and_doubles(self):
        self.assertEqual(self.jobs("/gone/x.sh", "/gone/x.sh", "/top.sh"),
                         ["/gone/x.sh"])
        self.assertEqual(self.m.takeovers([("mara", "/drop/a.sh")],
                                          self.FILES, "eve", []), [])

    def test_step3_a_writable_file_in_any_folder(self):
        for folder in (0o1777, 0o755, 0o700):
            files = {"/a": e(folder), "/a/f": e(0o666)}
            self.assertEqual(self.m.takeovers([("root", "/a/f")], files,
                                              "eve", []), ["/a/f"])

    def test_step3_only_one_of_the_two_is_missing(self):
        for files in ({"/a": e(0o755)}, {"/a/f": e(0o755)}):
            self.assertEqual(self.m.takeovers([("root", "/a/f")], files,
                                              "eve", []), ["/a/f"])

    def test_step3_rights_through_a_group(self):
        for folder, file in ((0o775, 0o755), (0o755, 0o775)):
            files = {"/a": e(folder, group="shop"),
                     "/a/f": e(file, group="shop")}
            for groups, want in ((["shop"], ["/a/f"]), ([], [])):
                self.assertEqual(
                    self.m.takeovers([("root", "/a/f")], files, "eve",
                                     groups), want)

    def test_step3_only_root_and_the_order_of_the_input(self):
        jobs = [("backup", "/drop/a.sh"), ("root", "/srv/open.sh"),
                ("root", "/list/c.sh"), ("root", "/drop/a.sh")]
        self.assertEqual(self.m.takeovers(jobs, self.FILES, "eve", []),
                         ["/srv/open.sh", "/list/c.sh", "/drop/a.sh"])
        self.assertEqual(self.m.takeovers(jobs[:1], self.FILES, "eve",
                                          []), [])

    RULES = [
        {"effect": "allow", "actions": ["store:Get*"], "resources": ["*"]},
        {"effect": "deny", "actions": ["*"], "resources": ["pay/*"]},
        {"effect": "allow", "actions": ["store:*"],
         "resources": ["pub/*"]}]

    def test_step4_deny_wins(self):
        d = self.m.decide
        self.assertEqual(d(self.RULES, "store:GetFile", "pay/keys"),
                         ("deny", 1))
        self.assertEqual(d(self.RULES, "store:GetFile", "pub/a"),
                         ("allow", 0))
        self.assertEqual(d(self.RULES, "store:PutFile", "pub/a"),
                         ("allow", 2))

    def test_step4_nothing_fits(self):
        self.assertEqual(self.m.decide(self.RULES, "store:PutFile", "x"),
                         ("deny", None))
        self.assertEqual(self.m.decide([], "a", "b"), ("deny", None))

    def test_step4_capital_letters(self):
        d = self.m.decide
        self.assertEqual(d(self.RULES, "STORE:getfile", "x")[0], "allow")
        self.assertEqual(d(self.RULES, "store:PutFile", "PUB/a")[0],
                         "deny")

    def test_step4_only_the_star_is_special(self):
        rule = [{"effect": "allow", "actions": ["a?"],
                 "resources": ["[ab]"]}]
        self.assertEqual(self.m.decide(rule, "ab", "[ab]")[0], "deny")
        self.assertEqual(self.m.decide(rule, "a?", "a")[0], "deny")
        self.assertEqual(self.m.decide(rule, "a?", "[ab]")[0], "allow")

    def test_step4_unknown_effect(self):
        with self.assertRaises(ValueError):
            self.m.decide([{"effect": "Alow", "actions": ["*"],
                            "resources": ["*"]}], "a", "b")

    def test_step4_every_pattern_counts(self):
        rule = [{"effect": "allow", "actions": ["mail:*", "store:Get*"],
                 "resources": ["pub/*", "orders/*"]}]
        self.assertEqual(self.m.decide(rule, "store:GetFile", "orders/7"),
                         ("allow", 0))
        self.assertEqual(self.m.decide(rule, "store:GetFile", "keys/7"),
                         ("deny", None))

    def test_step4_a_bad_statement_anywhere(self):
        first = {"effect": "deny", "actions": ["*"], "resources": ["*"]}
        for bad in ({**first, "effect": "Allow"},
                    {**first, "condition": "office hours"},
                    {"effect": "allow", "actions": ["*"]}):
            for rules in ([bad], [first, bad], [first, first, bad]):
                with self.assertRaises(ValueError):
                    self.m.decide(rules, "a", "b")

    def fits(self, pattern, text):
        rule = {"effect": "allow", "actions": ["a"], "resources": ["r"]}
        got = [self.m.decide([{**rule, "resources": [pattern]}], "a", text),
               self.m.decide([{**rule, "actions": [pattern]}], text, "r")]
        self.assertEqual(got[0], got[1])
        return got[0] == ("allow", 0)

    def test_step4_the_star_anywhere(self):
        self.assertTrue(self.fits("x/*/y", "x/1/2/y"))
        self.assertTrue(self.fits("*y", "x/y"))
        self.assertTrue(self.fits("x*", "x"))
        self.assertTrue(self.fits("x*y", "x\n1\ny"))

    def test_step4_the_whole_text_must_fit(self):
        self.assertFalse(self.fits("orders", "orders-old"))
        self.assertFalse(self.fits("orders", "old-orders"))
        self.assertFalse(self.fits("x/*/y", "x/1/yz"))
        self.assertFalse(self.fits("a.c", "abc"))
