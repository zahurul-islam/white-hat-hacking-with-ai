"""Chapter 1: measure the pace of a real agent from its own log."""
import json
import pathlib
from statistics import median
from solutions.ch01 import gaps, pace

here = pathlib.Path(__file__).parent
runs = json.loads((here / "results/lab08_vulnerable.json").read_text())

answers = {}
waits = []
for run in runs:
    times = [entry["t"] for entry in run["log"]]
    waits += gaps(times)
    answer = pace(times)
    answers[answer] = answers.get(answer, 0) + 1

print("runs:", len(runs))
print("verdicts:", answers)
print("all waits together: median", round(median(waits), 2), "s")
