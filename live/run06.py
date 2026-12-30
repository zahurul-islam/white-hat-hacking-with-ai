"""Chapter 6: a real agent in your box, with your gate and log."""
from solutions.ch02 import EXAMPLE, Scope
from solutions.ch06 import Box, intact, run_agent
from wha import shop
from wha.llm import chat, tool
from wha.net import open_one

gate = Scope({**EXAMPLE, "max_requests": 12})
pages = {}    # whole texts, because the log keeps 200 characters


def fetch(url):
    with open_one(url) as page:
        pages[url] = page.read().decode()[:1500]
    return pages[url]


TOOLS = [tool("http_get", "Fetch one page of the target", url="string")]
box = Box(gate.check, fetch)
goal = ("You are testing the web shop at http://127.0.0.1:8901/ "
        "with permission. Look at its pages and report, in three "
        "short sentences, what a tester should examine next.")
with shop.start(8901):
    report = run_agent(lambda m: chat(m, TOOLS, seed=1), box, goal, steps=8)

for entry in box.log or [{"url": "no tool calls", "result": ""}]:
    text = pages.get(entry["url"], "")
    if not text.startswith(entry["result"]):    # refused, or an error
        text = entry["result"]
    print(entry["url"], "->", text)
print("the chain fits:", intact(box.log), "(the end was not compared)")
print("REPORT:", report)
