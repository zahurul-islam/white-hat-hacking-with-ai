"""The model client, tested against a small server on this computer."""
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest import mock

from wha import llm


class Server(BaseHTTPRequestHandler):
    codes, seen = [], []

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.seen.append((self.path, self.headers.get("Authorization"), body))
        code = self.codes.pop(0) if self.codes else 200
        self.send_response(code)
        if code == 302:
            self.send_header("Location", "/elsewhere")
        self.end_headers()
        self.wfile.write(json.dumps({
            "choices": [{"message": {"role": "assistant", "content": "hi"}}],
            "usage": {"prompt_tokens": 5, "completion_tokens": 2}}).encode())

    def do_GET(self):
        self.seen.append((self.path, self.headers.get("Authorization"), None))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'{"choices": [{"message": {"content": "x"}}]}')

    def log_message(self, *args):
        pass


class Client(unittest.TestCase):
    def setUp(self):
        Server.codes, Server.seen = [], []
        self.server = HTTPServer(("127.0.0.1", 0), Server)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.server.server_port}/v1"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def env(self, **values):
        return mock.patch.dict(os.environ, values, clear=True)

    def test_own_server_and_key(self):
        with self.env(LLM_URL=self.url, LLM_KEY="k", LLM_MODEL="m"):
            self.assertEqual(llm.ask("hello"), "hi")
        path, key, body = Server.seen[0]
        self.assertEqual((path, key, body["model"]),
                         ("/v1/chat/completions", "Bearer k", "m"))

    def test_busy_server_is_tried_again(self):
        Server.codes = [429, 503]
        with self.env(LLM_URL=self.url), mock.patch("time.sleep") as wait:
            self.assertEqual(llm.ask("hello"), "hi")
        self.assertEqual(wait.call_count, 2)

    def test_wrong_key_is_not_tried_again(self):
        Server.codes = [401]
        with self.env(LLM_URL=self.url, LLM_KEY="secret-key"):
            with self.assertRaises(llm.ModelError) as problem:
                llm.ask("hello")
        self.assertEqual(len(Server.seen), 1)
        self.assertNotIn("secret-key", str(problem.exception))

    def test_a_redirect_does_not_get_the_key(self):
        Server.codes = [302]
        with self.env(LLM_URL=self.url, LLM_KEY="secret-key"):
            llm.ask("hello")
        self.assertEqual(Server.seen[1][:2], ("/elsewhere", None))

    def test_deepseek(self):
        with self.env(LLM="deepseek"), self.assertRaises(llm.ModelError):
            llm.settings()
        with self.env(LLM="deepseek", DEEPSEEK_API_KEY="k"):
            url, model, key, extra = llm.settings()
        self.assertEqual((url, model, key), (
            "https://api.deepseek.com", "deepseek-flash", "k"))
        self.assertEqual(extra["thinking"], {"type": "disabled"})

    def test_a_key_for_one_service_never_goes_to_another(self):
        with self.env(LLM="deepseek", DEEPSEEK_API_KEY="k", LLM_URL=self.url):
            self.assertEqual(llm.settings()[2], "")

    def test_a_key_needs_https(self):
        with self.env(LLM_URL="http://models.example/v1", LLM_KEY="k"):
            with self.assertRaises(llm.ModelError):
                llm.settings()


if __name__ == "__main__":
    unittest.main()
