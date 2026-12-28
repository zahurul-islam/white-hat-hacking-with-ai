"""How the marker finds the truth. Do not read this before you have finished.

There is no answer file in this lab. But every reader has a directory of
their own, so the marker has to work out the answers itself. This is the
code for that, and it does the same work as your five functions.
"""
from collections import deque
from datetime import date, datetime, timedelta

CONTROL = ("MemberOf", "HasSession", "AdminTo", "ReadLAPSPassword",
           "ForceChangePassword", "AddMember", "GenericAll", "WriteDacl")
DOOR = "CanRDP"
PEOPLE = ("user", "group", "computer", "service")
# type: (kinds it may start from, kinds it may lead to)
SHAPES = {
    "MemberOf": (("user", "group", "computer", "service"), ("group",)),
    "HasSession": (("computer",), ("user", "service")),
    "AdminTo": (PEOPLE, ("computer",)),
    "ReadLAPSPassword": (PEOPLE, ("computer",)),
    "CanRDP": (PEOPLE, ("computer",)),
    "ForceChangePassword": (PEOPLE, ("user", "service")),
    "AddMember": (PEOPLE, ("group",)),
    "GenericAll": (PEOPLE, PEOPLE),
    "WriteDacl": (PEOPLE, PEOPLE),
}


def kinds(directory):
    return {o["name"]: o["kind"] for o in directory["objects"]}


def onward(edges, types=CONTROL):
    """Return {name: [edges that leave it]}, each edge once."""
    found = {}
    for edge in dict.fromkeys(map(tuple, edges)):
        if edge[1] in types:
            found.setdefault(edge[0], []).append(edge)
    return found


def distances(edges, start, types=CONTROL):
    """Return {name: steps from start} for everything within reach."""
    ways, far, queue = onward(edges, types), {start: 0}, deque([start])
    while queue:
        here = queue.popleft()
        for _, _, there in ways.get(here, ()):
            if there not in far:
                far[there] = far[here] + 1
                queue.append(there)
    return far


def members(directory, group):
    kind = kinds(directory)
    if kind.get(group) != "group":
        raise ValueError(f"not a group: {group}")
    turned = [(b, t, a) for a, t, b in directory["edges"]]
    return sorted(name for name in distances(turned, group, ("MemberOf",))
                  if kind[name] != "group")


def shortest_paths(directory, start, goal):
    far, ways = distances(directory["edges"], start), onward(
        directory["edges"])

    def walk(here):
        if here == goal:
            return [[]]
        return [[edge] + rest for edge in ways.get(here, ())
                if far[edge[2]] == far[here] + 1 <= far[goal]
                for rest in walk(edge[2])]

    return sorted(walk(start)) if goal in far else []


def works(edges, job):
    """Does this piece of honest work still function?"""
    circle = distances(edges, job["who"], ("MemberOf",))
    return any(a in circle and t in job["needs"] and b == job["on"]
               for a, t, b in edges)


def without(edges, edge):
    return [e for e in edges if tuple(e) != tuple(edge)]


def single_cuts(directory, start, goal):
    edges = directory["edges"]
    fine = [j for j in directory["work"] if works(edges, j)]
    paths = shortest_paths(directory, start, goal)
    found = []
    for edge in paths[0] if paths else ():
        rest = without(edges, edge)
        if goal not in distances(rest, start):
            found.append((edge, sorted(
                j["id"] for j in fine if not works(rest, j))))
    return sorted(found, key=lambda pair: (len(pair[1]), pair[0]))


def risky_services(directory):
    today, rows = date.fromisoformat(directory["today"]), []
    for o in directory["objects"]:
        if (o["kind"] != "service" or not o["enabled"] or o["managed"]
                or not o["spns"]):
            continue
        age = (today - date.fromisoformat(o["password_set"])).days
        old_cipher = "RC4" in o["encryption"]
        if age > 365 or old_cipher:
            top = directory["top"] in distances(directory["edges"], o["name"])
            rows.append((not top, not old_cipher, -age, o["name"]))
    return [row[-1] for row in sorted(rows)]


def moment(text):
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ")


def ticket_runs(directory, log):
    services = {o["name"] for o in directory["objects"]
                if o["kind"] == "service"}
    asked = {}
    for e in log:
        if (e["event"] == 4769 and e["status"] == "0x0"
                and e["service"] in services):
            who = e["account"].split("@")[0].lower()
            asked.setdefault(who, []).append((moment(e["time"]),
                                              e["service"]))
    days = [moment(e["time"]).date() for e in log]
    first_day, found = min(days, default=None), {}
    for who, rows in asked.items():
        rows.sort()
        day_one = {}
        for at, service in rows:
            day_one.setdefault(service, at.date())
        new = [(at, s) for at, s in rows
               if at.date() > first_day and day_one[s] == at.date()]
        most = max((len({s for t, s in new
                         if at <= t <= at + timedelta(minutes=10)})
                    for at, _ in new), default=0)
        if most >= 5:
            found[who] = most
    return found


def staff_with_path(directory, edges=None):
    edges = directory["edges"] if edges is None else edges
    return sorted(o["name"] for o in directory["objects"]
                  if o.get("role") == "staff"
                  and directory["top"] in distances(edges, o["name"]))


def rights(directory, edges):
    """Return {account: {(type, object)}}, with the rights of its groups."""
    held = {}
    for a, t, b in edges:
        if t != "MemberOf":
            held.setdefault(a, set()).add((t, b))
    return {o["name"]: set().union(*(held.get(g, ()) for g in distances(
        edges, o["name"], ("MemberOf",))))
        for o in directory["objects"] if o["kind"] != "group"}


def judge_added(directory, edges, added):
    """Judge the new edges. added is a list of (number, edge)."""
    before, top = directory["edges"], directory["top"]
    for o in directory["objects"]:              # (1) no new way to the top
        name = o["name"]
        if top in distances(edges, name) and top not in distances(
                before, name):
            path = shortest_paths(dict(directory, edges=edges), name, top)[0]
            number = next(n for n, e in added if e in path)
            return (f"change {number}: this opens a new way to the top, "
                    f"for {name}: " + drawn(path))
    had, has = rights(directory, before), rights(directory, edges)
    for number, edge in added:
        less = without(edges, edge)
        if all(works(less, j) for j in directory["work"]):      # (2) need
            return (f"change {number}: no listed work needs this new edge. "
                    "Leave it out")
        for name, mine in rights(directory, less).items():      # (3) width
            for t, b in sorted(has[name] - mine - had[name]):
                same = [j for j in directory["work"]
                        if j["on"] == b and t in j["needs"]]
                if any(j["who"] == name or any(
                        (x, b) in had[name] for x in j["needs"]
                        if x != DOOR or t == DOOR) for j in same):
                    continue
                return (f"change {number}: this is too wide. {name} would "
                        f"get {t} on {b}, had nothing like it before, and "
                        "no listed work of this account needs it")
    return None


def drawn(path):
    return path[0][0] + "".join(f" -{t}-> {b}" for _, t, b in path)


def judge_repair(directory, changes):
    """Return None if the repair holds, or the reason why it does not."""
    kind, limit = kinds(directory), directory["limit"]
    old = [tuple(e) for e in directory["edges"]]
    edges, numbers = old, {}
    if not isinstance(changes, (list, tuple)):
        return "REPAIR has to be a list"
    if len(changes) > limit:
        return f"{len(changes)} changes, and only {limit} are allowed"
    for number, change in enumerate(changes, 1):
        where = f"change {number}: "
        if (not isinstance(change, (list, tuple)) or len(change) != 4
                or not all(isinstance(x, str) for x in change)):
            return where + "write (\"remove\" or \"add\", from, type, to)"
        do, edge = change[0], tuple(change[1:])
        a, t, b = edge
        if do not in ("remove", "add"):
            return where + f"the first word is remove or add, not {do!r}"
        for name in (a, b):
            if name not in kind:
                return where + f"nothing here is called {name!r}"
        if do == "remove":
            if edge not in edges:
                return where + f"there is no edge {a} {t} {b}"
            edges = without(edges, edge)
            continue
        if a == b:
            return where + "an edge from an object to itself does nothing"
        if t == "HasSession":
            return where + "you cannot add a session, only end one"
        if t not in SHAPES:
            return where + f"unknown type {t!r}"
        if kind[a] not in SHAPES[t][0] or kind[b] not in SHAPES[t][1]:
            return where + f"{t} cannot go from a {kind[a]} to a {kind[b]}"
        if edge in edges:
            return where + f"the edge {a} {t} {b} is there already"
        edges = edges + [edge]
        numbers[edge] = number
    broken = [j for j in directory["work"] if not works(edges, j)]
    if broken:
        return f"honest work stops: {broken[0]['id']}, {broken[0]['text']}"
    left = staff_with_path(directory, edges)
    if left:
        path = shortest_paths(dict(directory, edges=edges), left[0],
                              directory["top"])[0]
        return (f"{len(left)} staff accounts still reach the top, such as: "
                + drawn(path))
    return judge_added(directory, edges, [
        (numbers[e], e) for e in edges if e not in old])
