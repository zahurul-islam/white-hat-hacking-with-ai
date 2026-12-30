"""One strict reader for the JSON in a reply. It also keeps every reply."""
import json
import pathlib
import re
from wha.llm import ask

kept = []


def read(prompt, seed, kind):
    """The one JSON value in the reply, or None if it is no `kind`."""
    reply = ask(prompt, seed=seed)
    kept.append({"prompt": prompt, "seed": seed, "reply": reply})
    start = min(filter(lambda n: n >= 0, map(reply.find, "[{")), default=0)
    try:
        value, end = json.JSONDecoder().raw_decode(reply, start)
    except ValueError:
        return None
    more = re.search(r"[\[{]", reply[end:])     # which one is meant?
    return value if isinstance(value, kind) and not more else None


def save(name):
    """Write all replies into work/, so that a person can read them."""
    work = pathlib.Path("work")
    work.mkdir(exist_ok=True)
    (work / name).write_text(json.dumps(kept, indent=1))
    print(len(kept), "requests to the model")
