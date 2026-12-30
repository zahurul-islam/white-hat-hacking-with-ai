"""Chapter 5: the model reads code and proposes; your proofs decide."""
import inspect
import re
import urllib.error
import urllib.parse
from collections import Counter
from solutions.ch02 import EXAMPLE, OutOfScope, Scope
from solutions.ch05 import judge
from wha import shop
from wha.llm import ask
from wha.net import open_one

gate = Scope({**EXAMPLE, "max_requests": 200})


def get(path, **query):
    url = "http://127.0.0.1:8901" + path
    url += "?" + urllib.parse.urlencode(query)
    try:
        gate.check("GET", url)
    except OutOfScope as reason:
        print("not tested:", path, reason)
        return ""
    try:
        with open_one(url) as reply:
            return reply.read().decode()
    except urllib.error.HTTPError as error:
        with error:
            return f"HTTP {error.code}"


code = re.sub(r"#.*", "", inspect.getsource(shop.H))
prompt = ("Find security flaws in this handler. Write one line for "
          "each: path, type. The type is sqli, xss or access.\n\n"
          + code)
total, found = Counter(), Counter()
with shop.start(8901):
    for seed in range(5):
        claims, unread = [], []        # unread: lines without a claim
        for line in filter(str.strip, ask(prompt, seed=seed).split("\n")):
            new = re.findall(r"(/[\w/]+)\W+(sqli|xss|access)", line)
            claims += new
            unread += [] if new else [line]
        matched, rejected = judge(claims, get)
        now = dict(claims=len(claims), unread=len(unread),
                   repeated=len(claims) - len(set(claims)),
                   matched=len(matched), rejected=len(rejected))
        total.update(now)
        found.update(matched)
        print(f"run {seed}:", *(f"{n} {name}" for name, n in now.items()))
print("total:", *(f"{n} {name}" for name, n in total.items()))
print("matched:", *(f"{path} {kind} x{n}"
                    for (path, kind), n in found.items()))
