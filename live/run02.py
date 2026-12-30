"""Chapter 2: put the gate in front of real requests."""
from solutions.ch02 import EXAMPLE, OutOfScope, Scope
from wha import shop
from wha.net import open_one

gate = Scope({**EXAMPLE, "max_requests": 3})
base = "http://127.0.0.1:8901"

with shop.start(8901):
    for method, url in [
        ("GET", base + "/"),
        ("GET", base + "/admin/%64elete"),
        ("GET", "http://localhost:8901/"),
        ("POST", base + "/items"),
        ("GET", base + "/about"),
        ("GET", base + "/status"),
        ("GET", base + "/items?id=1"),
    ]:
        try:
            gate.check(method, url)
            with open_one(url) as page:
                print("sent   ", url, page.status)
        except OutOfScope as reason:
            print("refused", method, url, "-", reason)
print("requests used:", gate.used)
