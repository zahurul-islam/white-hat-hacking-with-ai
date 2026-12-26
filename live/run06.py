"""Chapter 6: a real agent in your box, with your gate and log."""
from solutions.ch02 import EXAMPLE, Scope
from solutions.ch06 import Box, intact, run_agent
from wha import shop
from wha.llm import chat, tool
from wha.net import open_one

server = shop.start(8901)
gate = Scope({**EXAMPLE, "max_requests": 12})


def fetch(url):
    with open_one(url) as page:
        return page.read().decode()[:1500]


TOOLS = [tool("http_get", "Fetch one page of the target", url="string")]
box = Box(gate.check, fetch)
goal = ("You are testing the web shop at http://127.0.0.1:8901/ "
        "with permission. Look at its pages and report, in three "
        "short sentences, what a tester should examine next.")
report = run_agent(lambda m: chat(m, TOOLS, seed=1), box, goal, steps=8)

for entry in box.log:
    start = entry["result"][:40].replace("\n", " ")
    print(entry["url"], "->", start)
print("log intact:", intact(box.log, box.log[-1]["hash"]))
print("REPORT:", report)
server.shutdown()
