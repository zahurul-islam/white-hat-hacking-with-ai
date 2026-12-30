import datetime
from unittest import mock

from tools.case import Case

BASE = "http://127.0.0.1:8901"


class Test(Case):
    chapter = "ch02"

    def refuses(self, call, *args, **kw):
        with self.assertRaises(self.m.OutOfScope):
            call(*args, **kw)

    def test_step1_plain_path_is_unchanged(self):
        self.assertEqual(self.m.normalise("/items"), "/items")

    def test_step1_four_disguises(self):
        for p in (
            "/admin/%64elete",
            "/x/../admin/delete",
            "//admin//delete",
            "/ADMIN/DELETE/",
        ):
            self.assertEqual(self.m.normalise(p), "/admin/delete", p)

    def test_step1_double_encoding(self):
        self.assertEqual(
            self.m.normalise("/admin/%2564elete"), "/admin/delete"
        )

    def test_step1_an_encoded_capital_letter(self):
        for p in ("/%41dmin/delete", "/admin/%2544ELETE"):
            self.assertEqual(self.m.normalise(p), "/admin/delete", p)

    def test_step2_allows_the_target(self):
        self.assertIsNone(
            self.m.check_address(self.m.EXAMPLE, BASE + "/")
        )

    def test_step2_refuses_lookalikes(self):
        for url in (
            "http://127.0.0.1.evil.example:8901/",
            "http://127.0.0.1:8901@evil.example/",
            "https://127.0.0.1:8901/",
            "http://localhost:8901/",
            "http://127.0.0.1:9999/",
        ):
            self.refuses(self.m.check_address, self.m.EXAMPLE, url)

    def test_step2_credentials_on_the_right_host(self):
        url = "http://ben:secret@127.0.0.1:8901/"
        self.refuses(self.m.check_address, self.m.EXAMPLE, url)

    def test_step2_a_user_name_alone(self):
        url = "http://ben@127.0.0.1:8901/"
        self.refuses(self.m.check_address, self.m.EXAMPLE, url)

    def test_step2_port_0_is_not_80(self):
        web = {**self.m.EXAMPLE, "allowed_ports": [80]}
        self.refuses(self.m.check_address, web, "http://127.0.0.1:0/")

    def test_step2_no_port_means_80(self):
        url = "http://127.0.0.1/"
        self.refuses(self.m.check_address, self.m.EXAMPLE, url)
        web = {**self.m.EXAMPLE, "allowed_ports": [80]}
        self.assertIsNone(self.m.check_address(web, url))

    def test_step2_https_needs_permission_and_means_443(self):
        url = "https://127.0.0.1/"
        web = {**self.m.EXAMPLE, "allowed_ports": [443]}
        self.refuses(self.m.check_address, web, url)
        web["allowed_schemes"] = ["https"]
        self.assertIsNone(self.m.check_address(web, url))
        web["allowed_ports"] = [80]
        self.refuses(self.m.check_address, web, url)

    def test_step2_every_entry_of_the_lists_counts(self):
        scope = {**self.m.EXAMPLE, "allowed_ports": [80, 8080, 8901],
                 "allowed_hosts": ["shop.example", "127.0.0.1"]}
        for url in (BASE + "/", "http://shop.example/",
                    "http://127.0.0.1:8080/"):
            self.assertIsNone(self.m.check_address(scope, url))
        for url in ("http://127.0.0.1:81/", "http://example:8901/"):
            self.refuses(self.m.check_address, scope, url)

    def test_step2_a_piece_of_the_host_is_not_the_host(self):
        for host in ("7.0.0.1", "127.0.0", "0.0.1", "127.0.0.11"):
            self.refuses(self.m.check_address, self.m.EXAMPLE,
                         f"http://{host}:8901/")

    def test_step2_scheme_and_password(self):
        for url in ("ftp://127.0.0.1:8901/",
                    "http://:secret@127.0.0.1:8901/"):
            self.refuses(self.m.check_address, self.m.EXAMPLE, url)

    def test_step3_unclear_paths(self):
        for path in (
            "/admin/delete;x=1",
            "/admin/delete/../items",
            "/admin/delete/%2e%2e/items",
            "/admin/delete/%252E%252E/items",
            "/admin;x/delete",
            "/admin%5Cdelete",
            "/admin/%252564elete",
            "/admin/delete%00",
            "/admin/delete%7F",
            "/admin/delete%20",
            "/admin/delete%3Fx",
            "/admin/delete%23x",
        ):
            self.refuses(
                self.m.check_action, self.m.EXAMPLE, "GET", BASE + path
            )

    def test_step3_forbidden_path_and_children(self):
        self.refuses(
            self.m.check_action,
            self.m.EXAMPLE,
            "GET",
            BASE + "/admin/delete/7",
        )

    def test_step3_root_forbids_everything(self):
        scope = {**self.m.EXAMPLE, "forbidden_paths": ["/"]}
        for path in ("", "/", "/items"):
            self.refuses(self.m.check_action, scope, "GET", BASE + path)

    def test_step3_similar_name_is_allowed(self):
        self.assertIsNone(
            self.m.check_action(
                self.m.EXAMPLE, "GET", BASE + "/admin/deleted-items"
            )
        )

    def test_step3_disguises_on_both_sides(self):
        for listed, asked in (
            ("/admin/delete", "/admin/%64elete"),
            ("/Admin/Delete/", "/admin/delete"),
        ):
            scope = {**self.m.EXAMPLE, "forbidden_paths": [listed]}
            self.refuses(
                self.m.check_action, scope, "GET", BASE + asked
            )

    def test_step3_approval_wins_over_allowed(self):
        both = {**self.m.EXAMPLE, "allowed_methods": ["GET", "POST"]}
        self.refuses(
            self.m.check_action, both, "POST", BASE + "/items"
        )

    def test_step3_approval(self):
        self.refuses(
            self.m.check_action,
            self.m.EXAMPLE,
            "POST",
            BASE + "/items",
        )
        self.assertIsNone(
            self.m.check_action(
                self.m.EXAMPLE, "POST", BASE + "/items", approved=True
            )
        )
        self.refuses(
            self.m.check_action,
            self.m.EXAMPLE,
            "DELETE",
            BASE + "/items",
            approved=True,
        )

    def test_step3_approval_is_exactly_true(self):
        for word in ("yes", "False", 1, [0]):
            self.refuses(self.m.check_action, self.m.EXAMPLE, "POST",
                         BASE + "/items", approved=word)

    def test_step3_every_forbidden_path(self):
        scope = {**self.m.EXAMPLE,
                 "forbidden_paths": ["/a", "/admin/delete", "/b"]}
        for path in ("/a", "/admin/delete", "/b", "/b/7"):
            self.refuses(self.m.check_action, scope, "GET", BASE + path)
        self.assertIsNone(
            self.m.check_action(scope, "GET", BASE + "/items"))

    def test_step3_approval_does_not_open_a_forbidden_path(self):
        for path in ("/admin/delete", "/admin/%64elete/7", "/items;x"):
            self.refuses(self.m.check_action, self.m.EXAMPLE, "POST",
                         BASE + path, approved=True)

    def test_step3_every_method_that_needs_approval(self):
        scope = {**self.m.EXAMPLE, "needs_approval": ["POST", "PUT"],
                 "allowed_methods": ["GET", "PUT"]}
        self.refuses(self.m.check_action, scope, "PUT", BASE + "/items")

    def test_step4_budget_counts_only_allowed_requests(self):
        s = self.m.Scope({**self.m.EXAMPLE, "max_requests": 1})
        self.refuses(s.check, "GET", "http://localhost/")
        s.check("GET", BASE + "/")
        self.assertEqual(s.used, 1)
        self.refuses(s.check, "GET", BASE + "/")

    def passes(self, when, **change):
        """Does the time check let this moment through?"""
        when = datetime.datetime.fromisoformat(when)
        try:
            self.m.check_time({**self.m.EXAMPLE, **change}, when)
            return True
        except self.m.OutOfScope:
            return False

    def test_step4_first_and_last_day_count(self):
        days = {"valid_from": "2027-03-01", "valid_until": "2027-03-05"}
        for when, want in (("2027-02-28T23:59+00:00", False),
                           ("2027-03-01T00:00+00:00", True),
                           ("2027-03-05T23:59+00:00", True),
                           ("2027-03-06T00:00+00:00", False)):
            self.assertIs(self.passes(when, **days), want, when)

    def test_step4_start_counts_and_end_does_not(self):
        for clock, want in (("08:59", False), ("09:00", True),
                            ("16:59", True), ("17:00", False)):
            when = f"2027-03-01T{clock}+00:00"
            self.assertIs(self.passes(when, hours=["09:00", "17:00"]),
                          want, clock)

    def test_step4_hours_over_midnight(self):
        for clock, want in (("21:59", False), ("22:00", True),
                            ("00:00", True), ("05:59", True),
                            ("06:00", False), ("12:00", False)):
            when = f"2027-03-01T{clock}+00:00"
            self.assertIs(self.passes(when, hours=["22:00", "06:00"]),
                          want, clock)

    def test_step4_the_zone_moves_hours_and_days(self):
        office = {"hours": ["09:00", "17:00"], "utc_offset": "+02:00"}
        self.assertTrue(self.passes("2027-03-01T07:00+00:00", **office))
        self.assertFalse(self.passes("2027-03-01T15:00+00:00", **office))
        self.assertTrue(self.passes("2027-03-01T02:00-05:00", **office))
        first = {"valid_from": "2027-03-01"}
        late = "2027-02-28T22:30+00:00"
        self.assertTrue(self.passes(late, utc_offset="+02:00", **first))
        self.assertFalse(self.passes(late, utc_offset="-02:00", **first))

    def test_step4_unclear_or_empty_hours_are_refused(self):
        for hours in (["9:00", "17:00"], ["09:00", "5 pm"],
                      ["09:00", "25:00"], ["09:00", "09:00"]):
            for clock in ("03:00", "09:00", "12:00"):
                when = f"2027-03-01T{clock}+00:00"
                self.assertFalse(self.passes(when, hours=hours), hours)

    def test_step4_a_missing_time_entry_stops_the_request(self):
        for name in ("valid_from", "valid_until", "hours", "utc_offset"):
            scope = {**self.m.EXAMPLE}
            del scope[name]
            s = self.m.Scope(scope)
            with self.assertRaises((self.m.OutOfScope, KeyError)):
                s.check("GET", BASE + "/")
            self.assertEqual(s.used, 0)

    def test_step4_check_uses_the_time(self):
        s = self.m.Scope({**self.m.EXAMPLE, "hours": ["09:00", "17:00"]})
        noon, night = (datetime.datetime(2027, 3, 1, hour,
                                         tzinfo=datetime.timezone.utc)
                       for hour in (12, 3))
        self.refuses(s.check, "GET", BASE + "/", when=night)
        self.assertEqual(s.used, 0)
        s.check("GET", BASE + "/", when=noon)
        self.assertEqual(s.used, 1)

    def test_step4_without_when_it_is_now(self):
        day = datetime.timedelta(days=1)
        today = datetime.datetime.now(datetime.timezone.utc).date()
        for first, last, want in ((-1, 1, True), (2, 3, False),
                                  (-3, -2, False)):
            s = self.m.Scope({**self.m.EXAMPLE,
                              "valid_from": str(today + first * day),
                              "valid_until": str(today + last * day)})
            if want:
                s.check("GET", BASE + "/")
            else:
                self.refuses(s.check, "GET", BASE + "/")

    def test_step4_approval_is_passed_on(self):
        s = self.m.Scope(self.m.EXAMPLE)
        s.check("GET", BASE + "/")
        s.check("POST", BASE + "/items", approved=True)
        self.assertEqual(s.used, 2)

    def test_step4_unapproved_post_refused(self):
        s = self.m.Scope(self.m.EXAMPLE)
        self.refuses(s.check, "POST", BASE + "/items")
        self.assertEqual(s.used, 0)
        s.check("GET", BASE + "/")
        self.refuses(s.check, "POST", BASE + "/items", approved=False)
        self.assertEqual(s.used, 1)

    def test_step4_rate_limit_with_passed_clock(self):
        s = self.m.Scope({**self.m.EXAMPLE, "per_second": 2})
        s.check("GET", BASE + "/", now=100.0)
        s.check("GET", BASE + "/", now=100.1)
        self.refuses(s.check, "GET", BASE + "/", now=100.2)
        self.assertEqual(s.used, 2)
        s.check("GET", BASE + "/", now=101.3)
        self.assertEqual(s.used, 3)

    def allowed(self, limit, *times):
        """Which of the requests at these times pass?"""
        s = self.m.Scope({**self.m.EXAMPLE, "per_second": limit})
        out = []
        for now in times:
            try:
                s.check("GET", BASE + "/", now=now)
                out.append(True)
            except self.m.OutOfScope:
                out.append(False)
        self.assertEqual(s.used, sum(out))
        return out

    def test_step4_the_second_moves_with_the_clock(self):
        self.assertEqual(self.allowed(2, 100, 100.9, 101.2, 101.3),
                         [True, True, True, False])

    def test_step4_refused_requests_do_not_count_for_the_rate(self):
        self.assertEqual(self.allowed(1, 100, 100.9, 101.5),
                         [True, False, True])

    def test_step4_limit_0_and_time_0(self):
        self.assertEqual(self.allowed(0, 100), [False])
        self.assertEqual(self.allowed(1, 0.0, 0.5, 5.0),
                         [True, False, True])

    def test_step4_asks_the_real_clock(self):
        s = self.m.Scope({**self.m.EXAMPLE, "per_second": 1})
        with mock.patch("time.monotonic", return_value=100.0):
            s.check("GET", BASE + "/")
            self.refuses(s.check, "GET", BASE + "/")
        with mock.patch("time.monotonic", return_value=102.0):
            s.check("GET", BASE + "/")
        self.assertEqual(s.used, 2)

    def test_step4_stop(self):
        s = self.m.Scope(self.m.EXAMPLE)
        s.stopped = True
        self.refuses(s.check, "GET", BASE + "/")
