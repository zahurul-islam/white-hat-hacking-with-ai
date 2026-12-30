"""Chapter 1: measure the pace of a real agent from its own log."""
import json
import pathlib
from statistics import median
from solutions.ch01 import gaps, pace

# A fixed example: the first run of Lab 8.
here = pathlib.Path(__file__).parent
runs = json.loads((here / "results/lab08_vulnerable.json").read_text())

answers = {}
waits = []
for run in runs:
    times = [entry["t"] for entry in run["log"]]
    waits += gaps(times)
    answer = pace(times)
    answers[answer] = answers.get(answer, 0) + 1

print("runs:", len(runs), "of 25 December 2026")
print("verdicts:", answers)
print("all waits together: median", round(median(waits), 2), "s")
apart = [wait for wait in waits if wait > 0]
print(len(waits) - len(apart), "of", len(waits), "waits are 0 s;",
      "median of the others", round(median(apart), 2), "s")
