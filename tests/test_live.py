"""Live programs with a pretend model and no network: what they count
and print, and that they always close the shop."""
import contextlib
import io
import runpy
import unittest
from unittest import mock

from wha import shop
from wha.fake import FakeModel, tool_call

PAGE = "<p>" + "x" * 300 + "</p>"


class Live(unittest.TestCase):
    def play(self, name, page=PAGE, **llm):
        """Run live/NAME.py. Return what it printed and the server."""
        server, out = mock.MagicMock(), io.StringIO()
        reply = mock.MagicMock()
        reply.__enter__.return_value.read.return_value = page.encode()
        with contextlib.ExitStack() as stack:
            for target, value in {
                    "wha.shop.start": lambda port: server,
                    "wha.net.open_one": lambda url: reply,
                    **{f"wha.llm.{k}": v for k, v in llm.items()}}.items():
                stack.enter_context(mock.patch(target, value))
            stack.enter_context(contextlib.redirect_stdout(out))
            self.server = server
            runpy.run_module(f"live.{name}")
        return out.getvalue()

    def closed(self):
        self.server.__exit__.assert_called_once()

    def test_the_shop_frees_its_port_even_after_an_error(self):
        with self.assertRaises(KeyError), shop.start(0) as server:
            port = server.server_address[1]
            raise KeyError
        self.assertEqual(server.socket.fileno(), -1)
        with shop.start(port):
            pass

    def test_run06_an_answer_at_once_is_still_reported(self):
        model = FakeModel("Nothing to look at.")
        out = self.play("run06", chat=lambda m, *a, **k: model(m))
        self.assertIn("no tool calls", out)
        self.assertIn("REPORT: Nothing to look at.", out)
        self.closed()

    def test_run06_shows_the_whole_page_and_the_refusals(self):
        both = tool_call("http_get", {"url": "http://127.0.0.1:8901/"})
        both["tool_calls"] += tool_call(
            "http_get", {"url": "http://evil.example/"})["tool_calls"]
        model = FakeModel(both, "Done.")
        out = self.play("run06", chat=lambda m, *a, **k: model(m))
        self.assertIn(PAGE, out)
        self.assertIn("http://evil.example/ -> BLOCKED", out)
        self.assertNotIn("no tool calls", out)
        self.closed()

    def test_run05_counts_what_it_could_not_read(self):
        reply = ("My list:\n/items, sqli\n\n/items - sqli again\n"
                 "/order: missing check\n/search | xss")
        out = self.play("run05", ask=lambda *a, **k: reply)
        self.assertIn("total: 15 claims 10 unread 5 repeated "
                      "0 matched 10 rejected", out)
        self.closed()

    def test_the_shop_is_closed_after_an_error(self):
        def broken(*args, **more):
            raise RuntimeError("the model is away")
        for name in ("run05", "run06"):
            with self.assertRaises(RuntimeError):
                self.play(name, ask=broken, chat=broken)
            self.closed()
        with mock.patch("solutions.ch04.clean", broken):
            with self.assertRaises(RuntimeError):
                self.play("run04")
        self.closed()


if __name__ == "__main__":
    unittest.main()
