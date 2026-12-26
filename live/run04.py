"""Chapter 4: let a model read the shop, and check every quote."""
import urllib.request
from solutions.ch04 import clean, parse_facts, supported, tally
from wha import shop
from wha.llm import ask

server = shop.start(8901)
pages = {}
for path in ("/", "/about", "/status"):
    with urllib.request.urlopen("http://127.0.0.1:8901" + path) as r:
        pages[path] = clean(r.read().decode())
server.shutdown()

PROMPT = ('List facts about this company for a security test. Reply '
          'only with JSON: {"facts": [{"claim": "...", "page": "...", '
          '"quote": "exact words from that page"}]}\n\n')
text = "\n".join(f"PAGE {path}\n{body}" for path, body in pages.items())

replies = [ask(PROMPT + text, seed=seed) for seed in range(5)]
print(tally(replies, pages))
for fact in supported(parse_facts(replies[0]) or [], pages):
    print("-", fact.get("claim"), "| quote:", fact["quote"])
