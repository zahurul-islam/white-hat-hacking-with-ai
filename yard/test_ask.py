"""One request, no redirect: the token must not travel on."""
import http.server
import threading
import unittest

from yard.ask import ask


class Ask(unittest.TestCase):
    def setUp(self):
        self.seen = seen = []

        class Page(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                seen.append((self.path, self.headers.get("Authorization")))
                self.send_response(302 if self.path == "/old" else 200)
                self.send_header("Location", "/new")
                self.send_header("Content-Length", "0")
                self.end_headers()

            def log_message(self, *args):
                pass

        self.server = http.server.HTTPServer(("127.0.0.1", 0), Page)
        threading.Thread(target=self.server.serve_forever).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def test_a_redirect_is_shown_and_not_followed(self):
        port = self.server.server_port
        status, text = ask("GET", f"http://127.0.0.1:{port}/old", token="t")
        self.assertEqual((status, text), (302, "goes to /new "))
        self.assertEqual(self.seen, [("/old", "Bearer t")])


if __name__ == "__main__":
    unittest.main()
