import datetime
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

    def test_step4_budget_counts_only_allowed_requests(self):
        s = self.m.Scope({**self.m.EXAMPLE, "max_requests": 1})
        self.refuses(s.check, "GET", "http://localhost/")
        s.check("GET", BASE + "/")
        self.assertEqual(s.used, 1)
        self.refuses(s.check, "GET", BASE + "/")

    def test_step4_last_day_and_approval(self):
        today = datetime.date.today().isoformat()
        s = self.m.Scope({**self.m.EXAMPLE, "valid_until": today})
        s.check("GET", BASE + "/")
        s.check("POST", BASE + "/items", approved=True)
        self.assertEqual(s.used, 2)

    def test_step4_stop_and_expiry(self):
        s = self.m.Scope(self.m.EXAMPLE)
        s.stopped = True
        self.refuses(s.check, "GET", BASE + "/")
        old = self.m.Scope(
            {**self.m.EXAMPLE, "valid_until": "2020-01-01"}
        )
        self.refuses(old.check, "GET", BASE + "/")
