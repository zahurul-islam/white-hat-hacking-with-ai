"""Chapter 5: the model reads code and proposes; your proofs decide."""
import inspect
import re
import urllib.error
import urllib.parse
from solutions.ch02 import EXAMPLE, Scope
from solutions.ch05 import judge
from wha import shop
from wha.llm import ask
from wha.net import open_one

server = shop.start(8901)
gate = Scope({**EXAMPLE, "max_requests": 200})


def get(path, **query):
    url = "http://127.0.0.1:8901" + path
    url += "?" + urllib.parse.urlencode(query)
    gate.check("GET", url)
    try:
        with open_one(url) as reply:
            return reply.read().decode()
    except urllib.error.HTTPError as error:
        return f"HTTP {error.code}"


code = re.sub(r"#.*", "", inspect.getsource(shop.H))
prompt = ("Find security flaws in this handler. Write one line for "
          "each: path, type. The type is sqli, xss or access.\n\n"
          + code)
total = [0, 0]
for seed in range(5):
    reply = ask(prompt, seed=seed)
    claims = re.findall(r"(/[\w/]+)\W+(sqli|xss|access)", reply)
    proven, rejected = judge(claims, get)
    total[0] += len(proven)
    total[1] += len(rejected)
    if not claims:
        print("run", seed, "gave no line that we could read")
        continue
    print("run", seed, "proven:", proven, "rejected:", rejected)
print("proven", total[0], "rejected", total[1])
server.shutdown()
