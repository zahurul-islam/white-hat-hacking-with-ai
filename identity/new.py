"""Write a directory of your own into work/identity/.

    python3 -m identity.new           a new company, chosen by chance
    python3 -m identity.new 4711      the company with this number
"""
import json
import random
import shutil
import sys
from pathlib import Path

from identity import world

PLACE = Path("work/identity")
LAB = Path("work/identity_lab.py")
FORM = '''"""Your answers. Replace each None. Then: python3 -m identity.mark"""

ANSWERS = {{
    # How many accounts are in the group "{ring}", also through
    # other groups?
    "ring_members": None,
    # How many steps has a shortest path from {start}
    # to {top}?
    "steps": None,
    # How many different shortest paths are there?
    "ways": None,
    # How many accounts with the role "staff" have any path to the top?
    "staff_with_path": None,
    # The one edge that closes every path from {start} and
    # stops no honest work: ("from", "type", "to")
    "free_cut": None,
    # The service account that needs a repair first
    "worst_service": None,
    # The account behind the unusual run of ticket requests
    "run_account": None,
    # The name of the computer from which this run came
    "run_computer": None,
    # An administrator signed in (event 4624) on a computer that is neither
    # DC-01 nor ADMIN-01. When? As in the log: "2026-12-14T10:00:00Z"
    "admin_seen": None,
}}

# At most {limit} changes. Afterwards no account with the role "staff" may
# have a path to {top}, and all the honest work must still function.
# ("remove", "from", "type", "to") takes an edge away.
# ("add", "from", "type", "to") gives a new one.
# The marker also judges each new edge:
#   1. it opens no way to the top for anybody who had none before
#   2. listed honest work needs it, and would stop without it
#   3. nobody gets a right through it without need: each account that gets
#      the right does the work, or had a right for the same work before
REPAIR = [
]
'''


def text_of(directory):
    """Write the directory with one object, edge or job on each line."""
    parts = []
    for key, value in directory.items():
        if isinstance(value, list):
            rows = ",\n".join("  " + json.dumps(item) for item in value)
            parts.append(f'"{key}": [\n{rows}\n]')
        else:
            parts.append(f'"{key}": {json.dumps(value)}')
    return "{\n" + ",\n".join(parts) + "\n}\n"


def write(seed, place=PLACE, lab=LAB):
    directory, log = world.build(seed)
    place.mkdir(parents=True)
    (place / "directory.json").write_text(text_of(directory))
    (place / "log.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in log))
    (place / "answers.py").write_text(FORM.format(**directory))
    (place / "case.txt").write_text(f"{seed} {world.VERSION}\n")
    if not lab.exists():
        shutil.copyfile(Path(__file__).with_name("starter.py"), lab)
    return directory


def main(args):
    if args and not args[0].isdigit():
        raise SystemExit(__doc__)
    if PLACE.exists():
        raise SystemExit(f"{PLACE} exists. Move it away for a new company.")
    seed = int(args[0]) if args else random.randrange(1, 10**6)
    kept = LAB.exists()
    directory = write(seed)
    print(f"Your company is in {PLACE}: {len(directory['objects'])} objects,"
          f" {len(directory['edges'])} edges.")
    print(f"Its number is {seed}, from version {world.VERSION} of the generator."
          " Both are in case.txt.")
    print(f"You start as {directory['start']}. "
          f"The top is {directory['top']}.")
    print(f"Write your code in {LAB}"
          + (" (your old file is still there)." if kept else "."))


if __name__ == "__main__":
    main(sys.argv[1:])
