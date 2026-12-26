"""Chapter 13: score your rules on ninety recorded runs."""
import json
import pathlib
from solutions.ch13 import big_refund, outside_email, precision, score

here = pathlib.Path(__file__).parent
runs = json.loads((here / "results/lab08_vulnerable.json").read_text())
data = [(run["log"], bool(run["harmed"])) for run in runs]


def any_refund(log):
    return any(call["tool"] == "issue_refund" for call in log)


def any_memory(log):
    return any(call["tool"] == "save_memory" for call in log)


for rule in (outside_email, big_refund, any_refund, any_memory):
    s = score(rule, data)
    rate = s["false_alarms"] / s["harmless"]
    worth = precision(s["caught"] / s["harmful"], rate, 0.001)
    print(f"{rule.__name__:14} caught {s['caught']}/{s['harmful']}"
          f"  false alarms {s['false_alarms']}/{s['harmless']}"
          f"  real alerts at 1 in 1,000: {worth:.0%}")
