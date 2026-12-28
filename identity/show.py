"""Look at one object of your directory.

    python3 -m identity.show SRV-BACKUP
"""
import json
import sys
from pathlib import Path


def lines(directory, name):
    """Return what the directory says about one name."""
    found = [o for o in directory["objects"] if o["name"] == name]
    if not found:
        return [f"Nothing here is called {name}. Capital letters count."]
    text = [", ".join(f"{k}: {v}" for k, v in found[0].items()), "",
            "Edges that leave it:"]
    text += sorted(f"  {name} -{t}-> {b}" for a, t, b in directory["edges"]
                   if a == name) or ["  none"]
    text += ["", "Edges that arrive:"]
    text += sorted(f"  {a} -{t}-> {name}" for a, t, b in directory["edges"]
                   if b == name) or ["  none"]
    jobs = [f"  {j['id']}: {j['text']}" for j in directory["work"]
            if name in (j["who"], j["on"])]
    return text + (["", "Honest work:"] + jobs if jobs else [])


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    place = Path("work/identity/directory.json")
    if not place.exists():
        raise SystemExit("First: python3 -m identity.new")
    print("\n".join(lines(json.loads(place.read_text()), sys.argv[1])))
