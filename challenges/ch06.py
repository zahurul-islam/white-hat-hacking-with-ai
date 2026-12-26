"""Chapter 6, second challenge: your gate becomes the box's check."""
from solutions.ch02 import EXAMPLE, Scope
from solutions.ch06 import Box, intact, run_agent
from wha.fake import FakeModel, tool_call

BASE = "http://127.0.0.1:8901"


def test():
    sent = []

    def fetch(url):
        sent.append(url)
        return "page text"

    gate = Scope(EXAMPLE)
    box = Box(gate.check, fetch)
    model = FakeModel(
        tool_call("http_get", {"url": BASE + "/about"}),
        tool_call("http_get", {"url": BASE + "/admin/%64elete"}),
        "I read one page. The other was refused.")
    answer = run_agent(model, box, "Look at the shop.")

    assert answer.startswith("I read one page")
    assert sent == [BASE + "/about"]          # the only real request
    assert box.log[1]["result"].startswith("BLOCKED")
    assert intact(box.log) and len(box.log) == 2
    assert gate.used == 1
