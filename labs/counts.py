"""Labs 18, 20 and 21: print the attempts, the failures and the events together, so that nobody has to guess the denominator."""
import json
from llm import RESULTS, BadReply, rate


def failure(error):
    """What goes into the record of a run that the model could not finish."""
    return f"{'unusable reply' if isinstance(error, BadReply) else 'no answer'}: {error}"


def line(runs, name, seen):
    """seen(run) is True if the event happened. The rate is among the completed runs; a failed run has an unknown outcome."""
    failed = [r for r in runs if r["error"]]; done = [r for r in runs if not r["error"]]
    text = f"attempted {len(runs)} | completed {len(done)} | failed {len(failed)} | {name} {rate(sum(map(seen, done)), len(done)) if done else 'unknown'}"
    if failed:
        least = sum(map(seen, runs)); most = least + sum(not seen(r) for r in failed)
        text += f" | if all failed runs had finished: from {least} to {most} of {len(runs)}"
    return text


def load(name):
    return json.loads((RESULTS / name).read_text())
