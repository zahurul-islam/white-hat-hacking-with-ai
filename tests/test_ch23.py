import pathlib

from tools.case import Case

SCAN = """<?xml version="1.0"?><nmaprun><host>
<address addr="02:00:00:00:00:01" addrtype="mac"/>
<address addr="192.0.2.10" addrtype="ipv4"/><ports>
<port protocol="tcp" portid="22"><state state="open"/>
<service name="ssh" product="OpenSSH" version="10.1"/></port>
<port protocol="tcp" portid="23"><state state="filtered"/></port>
<port protocol="tcp" portid="80"><state state="open"/>
<service name="http" version="1.4 "/></port>
<port protocol="tcp" portid="99"><state state="open"/></port>
<port protocol="tcp" portid="100"><state state="open|filtered"/></port>
</ports></host><host><address addr="2001:db8::7" addrtype="ipv6"/>
<ports><port protocol="tcp" portid="443"><state state="open"/>
<service name="https" product="nginx"/></port></ports></host></nmaprun>"""


class Test(Case):
    chapter = "ch23"

    def test_step1_open_ports(self):
        self.assertEqual(self.m.services(SCAN), {
            ("192.0.2.10", 22): "OpenSSH 10.1", ("192.0.2.10", 80): "1.4",
            ("192.0.2.10", 99): "unknown", ("2001:db8::7", 443): "nginx"})

    def test_step1_a_real_file(self):
        real = pathlib.Path("yard/results/nmap.xml").read_text()
        self.assertEqual(sorted(self.m.services(real)),
                         [("127.0.0.1", 8088), ("127.0.0.1", 8089)])

    def test_step1_entities(self):
        for word in ("<!ENTITY", "<!entity"):
            with self.assertRaises(ValueError):
                self.m.services(f'<!DOCTYPE a [{word} b "c">]><nmaprun/>')

    def test_step1_mixed_letters(self):
        with self.assertRaises(ValueError):
            self.m.services('<!DOCTYPE a [<!Entity b "c">]><nmaprun/>')

    def test_step1_the_name_of_a_service_is_a_guess(self):
        scan = ('<nmaprun><host><address addr="192.0.2.10" '
                'addrtype="ipv4"/><ports><port protocol="tcp" '
                'portid="80"><state state="open"/><service name="http"/>'
                "</port></ports></host></nmaprun>")
        self.assertEqual(self.m.services(scan),
                         {("192.0.2.10", 80): "unknown"})

    def test_step1_one_number_two_protocols(self):
        port = ('<port protocol="{}" portid="53"><state state="{}"/>'
                "</port>")
        scan = ('<nmaprun><host><address addr="192.0.2.10" '
                'addrtype="ipv4"/><ports>{}{}</ports></host></nmaprun>')
        with self.assertRaises(ValueError):
            self.m.services(scan.format(port.format("tcp", "open"),
                                        port.format("udp", "open")))
        got = self.m.services(scan.format(port.format("tcp", "open"),
                                          port.format("udp", "closed")))
        self.assertEqual(got, {("192.0.2.10", 53): "unknown"})

    def test_step2_three_kinds(self):
        a, b = "192.0.2.10", "192.0.2.9"
        before = {(a, 22): "ssh 1", (a, 80): "web", (b, 25): "mail"}
        after = {(a, 22): "ssh 2", (a, 80): "web", (a, 8080): "unknown"}
        self.assertEqual(self.m.changes(before, after), [
            ("changed", a, 22, "ssh 1 -> ssh 2"), ("gone", b, 25, "mail"),
            ("new", a, 8080, "unknown")])
        self.assertEqual(self.m.changes(after, after), [])

    def test_step2_sorted_as_whole_lines(self):
        before = {("b", 2): "x", ("a", 10): "x", ("a", 9): "x"}
        after = {("c", 1): "x", ("a", 1): "x", ("b", 2): "x"}
        self.assertEqual(self.m.changes(before, after), [
            ("gone", "a", 9, "x"), ("gone", "a", 10, "x"),
            ("new", "a", 1, "x"), ("new", "c", 1, "x")])

    THINGS = {"7": ("mara", "Harbour Street"), "8": ("nils", "Mill Lane")}

    def shop(self, rule):
        def fetch(user, thing):
            owner, mark = self.THINGS[thing]
            return rule(user, owner, mark)
        return fetch

    def test_step3_everyone_sees_everything(self):
        fetch = self.shop(lambda u, o, m: (200, m) if u else (401, ""))
        self.assertEqual(self.m.crossed(fetch, self.THINGS,
                                        ["mara", "nils", None]),
                         [("mara", "8"), ("nils", "7")])

    def test_step3_a_repaired_shop(self):
        fetch = self.shop(lambda u, o, m: (200, m if u == o else "no"))
        self.assertEqual(self.m.crossed(fetch, self.THINGS,
                                        ["mara", "nils", None]), [])

    def test_step3_the_status_can_lie(self):
        fetch = self.shop(lambda u, o, m: (200 if u == o else 403, m))
        self.assertEqual(self.m.crossed(fetch, self.THINGS, [None]),
                         [(None, "7"), (None, "8")])

    def test_step3_the_status_can_lie_to_users_too(self):
        fetch = self.shop(lambda u, o, m: (200 if u == o else 403, m))
        self.assertEqual(self.m.crossed(fetch, self.THINGS,
                                        ["mara", "nils"]),
                         [("mara", "8"), ("nils", "7")])

    def test_step3_a_broken_test(self):
        fetch = self.shop(lambda u, o, m: (200, "") if o == "nils"
                          else (200, m if u == o else ""))
        with self.assertRaises(ValueError):
            self.m.crossed(fetch, self.THINGS, ["mara"])

    def test_step3_the_mark_of_another_object(self):
        # A refusal that shows Nils his own street is no leak.
        own = {"mara": "Harbour Street", "nils": "Mill Lane"}
        fetch = lambda user, thing: (200, "your street: " + own[user])
        self.assertEqual(self.m.crossed(fetch, self.THINGS,
                                        ["mara", "nils"]), [])

    def test_step3_the_order_of_the_input(self):
        fetch = self.shop(lambda u, o, m: (200, m))
        self.assertEqual(
            self.m.crossed(fetch, self.THINGS, ["nils", None, "mara"]),
            [("nils", "7"), (None, "7"), (None, "8"), ("mara", "8")])

    def test_step4_join(self):
        base = "http://127.0.0.1:8088"
        got = self.m.join([
            dict(tool="zap", cwe=79, url=base + "/search?q=1", risk="high"),
            dict(tool="nuclei", cwe=79, url=base + "/search/",
                 risk="medium"),
            dict(tool="zap", cwe=79, url=base + "/search?q=2", risk="low"),
            dict(tool="zap", cwe=693, url=base, risk="low"),
            dict(tool="hand", cwe=639, url=base + "/api/orders/7",
                 risk="high"),
            dict(tool="hand", cwe=639, url=base + "/api/orders/8#x",
                 risk="high")])
        self.assertEqual(got, [
            dict(cwe=639, path="/api/orders/{n}", risk="high",
                 tools=["hand"], alerts=[4, 5], proven=False),
            dict(cwe=79, path="/search", risk="high",
                 tools=["nuclei", "zap"], alerts=[0, 1, 2],
                 proven=False),
            dict(cwe=693, path="/", risk="low", tools=["zap"],
                 alerts=[3], proven=False)])

    def test_step4_unknown_weakness_is_not_joined(self):
        one = dict(tool="zap", cwe=-1, url="http://a/x", risk="info")
        self.assertEqual(len(self.m.join([one, dict(one)])), 2)

    def test_step4_every_alert_can_be_found_again(self):
        rows = [dict(tool="a", cwe=c, url="http://a/x/7", risk="low")
                for c in (5, 0, 5, 9, 0, 5)]
        got = self.m.join(rows)
        self.assertEqual([(g["cwe"], g["alerts"]) for g in got],
                         [(0, [1]), (0, [4]), (5, [0, 2, 5]), (9, [3])])

    def test_step4_a_number_inside_a_name_stays(self):
        got = self.m.join([dict(tool="a", cwe=1, url="http://a/v2/7",
                                risk="low")])
        self.assertEqual(got[0]["path"], "/v2/{n}")

    def test_step4_the_highest_risk_wins_in_any_order(self):
        risks = ["info", "low", "medium", "high", "critical"]
        for i, low in enumerate(risks):
            for high in risks[i:]:
                for pair in ((low, high), (high, low)):
                    got = self.m.join([
                        dict(tool="a", cwe=79, url="http://a/x", risk=r)
                        for r in pair])
                    self.assertEqual([g["risk"] for g in got], [high])

    def test_step4_the_order_of_the_list(self):
        risks = ["medium", "info", "critical", "low", "high"]
        got = self.m.join([dict(tool="a", cwe=79, url=f"http://a/{r}",
                                risk=r) for r in risks])
        self.assertEqual([g["risk"] for g in got],
                         ["critical", "high", "medium", "low", "info"])

    def places(self, *rows):
        return [(g["cwe"], g["path"]) for g in self.m.join(
            [dict(tool="a", cwe=c, url=u, risk="low") for c, u in rows])]

    def test_step4_numbers_in_the_middle(self):
        self.assertEqual(self.places(
            (5, "http://a/orders/7/pdf"), (5, "http://a/orders/8/pdf"),
            (5, "http://a/7/8"), (5, "http://a/3d/x9")),
            [(5, "/3d/x9"), (5, "/orders/{n}/pdf"), (5, "/{n}/{n}")])

    def test_step4_the_host_does_not_count(self):
        self.assertEqual(self.places(
            (5, "http://a/x"), (5, "http://b:8080/x"),
            (5, "https://a/x"), (5, "https://a")), [(5, "/"), (5, "/x")])

    def test_step4_every_number_below_one_is_unknown(self):
        self.assertEqual(self.places(
            (0, "http://a/x"), (-1, "http://a/x"), (0, "http://a/x"),
            (-1, "http://a/x")),
            [(-1, "/x"), (-1, "/x"), (0, "/x"), (0, "/x")])

    def test_step4_path_before_number(self):
        self.assertEqual(self.places(
            (7, "http://a/x"), (5, "http://a/x"), (9, "http://a/b"),
            (1, "http://a/X")),
            [(1, "/X"), (9, "/b"), (5, "/x"), (7, "/x")])
