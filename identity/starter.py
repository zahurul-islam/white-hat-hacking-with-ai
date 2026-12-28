"""Your five functions for the identity lab.

The guide is identity/README.md. It states every rule that the marker
checks. Write your code, delete the line with NotImplementedError, then:

    python3 -m identity.mark

`directory` is the content of work/identity/directory.json. Never change
it inside a function: other functions still need it. Make a copy.
An edge is a list of three texts: [from, type, to].

The repair does not belong here. Write it into work/identity/answers.py.
The rules for it are in Part 6 of the guide and in that file.
"""
import json
from pathlib import Path

PLACE = Path("work/identity")

# With one of these edges, whoever controls the left side can take the
# right side. CanRDP is not here: it opens a door, but gives no control.
CONTROL = {"MemberOf", "HasSession", "AdminTo", "ReadLAPSPassword",
           "ForceChangePassword", "AddMember", "GenericAll", "WriteDacl"}


def load():
    """Return (directory, log) for your own case."""
    directory = json.loads((PLACE / "directory.json").read_text())
    lines = (PLACE / "log.jsonl").read_text().splitlines()
    return directory, [json.loads(line) for line in lines]


# === STEP 1: Who is really in this group? ===
def members(directory, group):
    """Return the names of all accounts in the group, also through nesting."""
    # TODO: follow MemberOf from the group down to its members. Groups can
    # contain groups, and they can stand in a circle.
    raise NotImplementedError


# === STEP 2: The shortest ways to the top ===
def shortest_paths(directory, start, goal):
    """Return every shortest path. A path is a list of edges."""
    # TODO: only the types in CONTROL count. Find ALL paths that have the
    # smallest number of steps.
    raise NotImplementedError


# === STEP 3: One cut that closes everything ===
def single_cuts(directory, start, goal):
    """Return [(edge, [ids of honest work that stops])], cheapest first."""
    # TODO: find each edge that closes ALL paths when you take it away,
    # the long paths too. Then ask which honest work stops without it.
    raise NotImplementedError


# === STEP 4: Which service account first? ===
def risky_services(directory):
    """Return the names of the risky service accounts, the worst first."""
    # TODO: choose with the rules in the guide, then sort.
    raise NotImplementedError


# === STEP 5: An unusual run of ticket requests ===
def ticket_runs(directory, log):
    """Return {account: number of new services in its busiest 10 minutes}."""
    # TODO: report only accounts with 5 or more. Honest programs ask for
    # many tickets too, so read the rules in the guide first.
    raise NotImplementedError


if __name__ == "__main__":
    my_directory, my_log = load()
    print(len(my_directory["objects"]), "objects,", len(my_log), "events")
