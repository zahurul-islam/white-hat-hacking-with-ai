"""Files, addresses and sessions."""
import http.server
import os
import pathlib
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from unittest import mock

from yard import three_repairs as t


class Files(unittest.TestCase):
    def test_only_files_inside_the_folder(self):
        with tempfile.TemporaryDirectory() as place:
            place = pathlib.Path(place)
            (place / "files").mkdir()
            (place / "files-private").mkdir()
            (place / "secret.txt").write_text("x")
            os.symlink(place / "secret.txt", place / "files" / "link")
            folder = str(place / "files")
            self.assertTrue(t.inside(folder, "mug.txt"))
            self.assertTrue(t.inside(folder, "red/mug.txt"))
            for bad in ("../secret.txt", "a/../../secret.txt", "/etc/passwd",
                        "../files-private/a", "link", "", "."):
                self.assertIsNone(t.inside(folder, bad), bad)


class Addresses(unittest.TestCase):
    def test_only_the_chosen_servers(self):
        self.assertTrue(t.allowed("https://api.example.com/rates?day=1"))
        for bad in ("http://api.example.com/", "file:///etc/passwd",
                    "https://127.0.0.1/", "https://api.example.com.evil.test/",
                    "https://api.example.com@evil.test/",
                    "https://api.example.com:22/", "//api.example.com/", ""):
            self.assertFalse(t.allowed(bad), bad)
            with self.assertRaises(ValueError):
                t.fetch(bad)

    def test_a_redirect_is_not_followed(self):
        seen = []

        class Site(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append(self.path)
                self.send_response(302)
                self.send_header("Location", "/inner")
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *a):
                pass
        with http.server.HTTPServer(("127.0.0.1", 0), Site) as site:
            threading.Thread(target=site.serve_forever, daemon=True).start()
            try:
                with self.assertRaises(urllib.error.HTTPError) as answer:
                    urllib.request.build_opener(
                        urllib.request.ProxyHandler({}), t.Stay).open(
                        f"http://127.0.0.1:{site.server_port}/a", timeout=5)
                answer.exception.close()
            finally:
                site.shutdown()
        self.assertEqual(seen, ["/a"])


class Sessions(unittest.TestCase):
    def test_a_session_works_ends_and_can_be_closed(self):
        token = t.start("ben")
        self.assertGreaterEqual(len(token), 43)
        self.assertEqual(t.who(token), "ben")
        self.assertIsNone(t.who("1234"))
        with mock.patch.object(t.time, "time",
                               return_value=t.time.time() + 9 * 3600):
            self.assertIsNone(t.who(token))
        t.logout(token)
        self.assertIsNone(t.who(token))
        t.logout(token)


if __name__ == "__main__":
    unittest.main()
