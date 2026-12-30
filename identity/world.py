"""The generator. It builds a directory of Kestrel Parcels from a number.

Do not read this before you have finished: it says where the flaws are.
The company, its people and its machines are invented.
"""
import random
from datetime import date, datetime, timedelta

from identity import truth

VERSION = 1             # raise it when the same number gives a new company
TODAY = date(2026, 12, 18)
TOP = "Domain Admins"
FIRST = ("ada amir anja bilal carla chen dina emil eva farid femi greta hana "
         "hugo ines ivan jana jonas kofi lara lena luis maja mara marek mina "
         "nadia nils noor olga omar otto paula pavel petra rafi rosa samir "
         "sara selma sofia tariq tomas uma vera viktor yara yusuf zoe").split()
LAST = ("abel berg costa dahl eriks farah grant haas iqbal jansen klein lind "
        "moreau novak okoye pohl quist rahman silva torres usman vogel weber "
        "young zaman").split()
TEAMS = ("Dispatch", "Drivers", "Warehouse", "Accounts", "Customer Care",
         "Marketing")
OLD_GROUPS = ("Route Pilot 2023", "Label Project", "Christmas Helpers",
              "Depot Move", "Scanner Test", "Tablet Rollout")
RINGS = (("Site North", "Site South", "Site Harbour"),
         ("Parcel Day", "Summer Party", "First Aid"))
EXTRAS = ("mail", "track", "hr", "map", "label", "stock")


class Unlucky(Exception):
    """This draw has a shape that we do not want. Draw again."""


def draw(rng):
    """Return (directory, facts for the log)."""
    objects, edges, work = [], [], []

    def add(kind, name, **more):
        objects.append({"name": name, "kind": kind, **more})
        return name

    def link(a, kind, b):
        if (a, kind, b) not in edges:
            edges.append((a, kind, b))

    def job(text, who, needs, on):
        work.append({"text": text, "who": who, "needs": needs, "on": on})

    names = [f"{f}.{rng.choice(LAST)}" for f in
             rng.sample(FIRST, rng.randrange(33, 47))]
    helpdesk, servers = names[:2], names[2:5]
    outside, staff = names[5:7], names[7:]
    admins = ["adm-" + n.split(".")[0] for n in servers[:rng.choice((2, 3))]]
    for n in helpdesk + servers:
        add("user", n, role="it", enabled=True)
    for n in outside + staff:
        add("user", n, role="staff", enabled=True)
    for n in admins:
        add("user", n, role="admin", enabled=True)

    for g in (TOP, "All Staff", "Helpdesk", "Server Team", "Desk Admins",
              "Parcel Program Owners", *TEAMS):
        add("group", g)
    ring = rng.choice(RINGS)
    old = rng.sample(OLD_GROUPS, 3)
    for g in (*ring, *old):
        add("group", g)

    # Computers, each with an address
    desks = [f"DESK-{n:02}" for n in range(1, rng.randrange(14, 21))]
    farm = ["DC-01", "ADMIN-01", "SRV-BACKUP", "SRV-PRINT", "SRV-FILE",
            "SRV-APP", "SRV-WEB", "SRV-DB", "SRV-MON"]
    spots = rng.sample(range(20, 240), len(desks) + len(farm))
    for c, spot in zip(desks + farm, spots):
        add("computer", c, address=f"192.0.2.{spot}")

    # Service accounts
    extras = rng.sample(EXTRAS, 5)
    helper, retired, silent = (f"svc-{x}" for x in extras[:3])
    plain = [f"svc-{x}" for x in extras[3:]]
    homes = {"svc-backup": "SRV-BACKUP", "svc-print": "SRV-PRINT",
             "svc-file": "SRV-FILE", "svc-app": "SRV-APP",
             "svc-web": "SRV-WEB", "svc-db": "SRV-DB",
             "svc-monitor": "SRV-MON", helper: "SRV-MON", retired: "SRV-MON",
             silent: "SRV-MON", plain[0]: "SRV-WEB", plain[1]: "SRV-DB"}
    ages = rng.sample(range(400, 3400), len(homes))
    fresh = rng.sample(["svc-print", "svc-file", "svc-web", *plain],
                       rng.choice((1, 2, 3, 4)))
    for (name, home), age in zip(homes.items(), ages):
        managed = name == "svc-monitor"
        old_cipher = name in ("svc-db", retired, silent) or (
            not managed and name not in fresh and rng.random() < 0.4)
        if managed:
            age = rng.randrange(1, 30)
        elif name in fresh:
            age = rng.randrange(20, 366)
        elif name == retired:
            age += 1000
        spn = [f"{name[4:].upper()}/{home.lower()}.kestrel.example"]
        add("service", name, enabled=name != retired, managed=managed,
            spns=[] if name == silent else spn,
            password_set=(TODAY - timedelta(days=age)).isoformat(),
            encryption=["AES256", "RC4"] if old_cipher else ["AES256"])
        if name not in (retired, helper):
            link(home, "HasSession", name)

    # An honest company
    teams = {t: [] for t in TEAMS}
    for i, n in enumerate(staff):
        teams[TEAMS[i % len(TEAMS)]].append(n)
    for t, people in teams.items():
        link(t, "MemberOf", "All Staff")
        for n in people:
            link(n, "MemberOf", t)
    for n in helpdesk:
        link(n, "MemberOf", "Helpdesk")
    for n in servers:
        link(n, "MemberOf", "Server Team")
    for n in admins:
        link(n, "MemberOf", TOP)
        link("ADMIN-01", "HasSession", n)
    link("DC-01", "HasSession", admins[0])
    link("Helpdesk", "MemberOf", "Desk Admins")
    for c in desks:
        link("Desk Admins", "AdminTo", c)
    for c in desks + farm:
        link(TOP, "AdminTo", c)
    for c in farm[2:]:
        link("Server Team", "AdminTo", c)
    for n in staff:
        link("Helpdesk", "ForceChangePassword", n)
    for c, n in zip(desks, rng.sample(staff, len(desks))):
        link(c, "HasSession", n)
    link("svc-backup", "MemberOf", TOP)
    link("svc-web", "AdminTo", "SRV-WEB")
    link("All Staff", "CanRDP", "SRV-FILE")
    a, b, c = ring                                  # groups in a circle
    link(a, "MemberOf", b)
    link(b, "MemberOf", c)
    link(c, "MemberOf", a)

    # The first weakness: a long way from one team to an administrator
    team = rng.choice(TEAMS)
    start = rng.choice(teams[team])
    others = [n for n in staff if n not in teams[team]]
    crowd, first, second = old
    link(team, "MemberOf", rng.choice(ring))
    for g in ring:
        for n in rng.sample(others, rng.randrange(1, 4)):
            link(n, "MemberOf", g)
    far = rng.choice(("SRV-APP", "SRV-FILE", "SRV-WEB"))
    entries = rng.sample(("group", "person", "desk"), 2)
    if "group" in entries:
        link(team, "MemberOf", first)
        link(first, rng.choice(("AddMember", "GenericAll", "WriteDacl",
                                "MemberOf")), crowd)
    if "person" in entries:
        link(team, rng.choice(("ForceChangePassword", "GenericAll",
                               "WriteDacl")), outside[0])
    link(outside[0], "MemberOf", crowd)
    if "desk" in entries:
        link(team, rng.choice(("AdminTo", "ReadLAPSPassword",
                               "GenericAll")), desks[0])
        link(desks[0], "HasSession", outside[1])
    link(outside[1], "MemberOf", crowd)
    if rng.random() < 0.3:                          # left from an old task
        link(start, rng.choice(("AddMember", "GenericAll")), crowd)
    link(crowd, "AdminTo", far)
    if rng.random() < 0.4:
        link(crowd, "ReadLAPSPassword", far)
    if rng.random() < 0.4:                          # a longer way round
        link(crowd, "ForceChangePassword", helper)
        link(helper, "AdminTo", far)
    wrong = rng.choice(admins)
    link(far, "HasSession", wrong)                  # the forgotten session
    link(team, "CanRDP", far)
    link("All Staff", "CanRDP", "ADMIN-01")

    # The second weakness: too much right for a small task
    owners = "Parcel Program Owners"
    crew = rng.sample(others, rng.choice((2, 3)))
    for n in crew:
        link(n, "MemberOf", owners)
    if rng.random() < 0.5:
        link(owners, "MemberOf", "Server Team")
        job(f"{crew[0]} restarts the print server", crew[0], ["AdminTo"],
            "SRV-PRINT")
    else:
        link(owners, rng.choice(("AdminTo", "GenericAll",
                                 "ReadLAPSPassword")), "SRV-BACKUP")
        job(f"{crew[0]} signs in to SRV-BACKUP to read the report", crew[0],
            ["CanRDP", "AdminTo", "GenericAll", "ReadLAPSPassword"],
            "SRV-BACKUP")

    # The other honest work
    link(second, "MemberOf", "All Staff")
    link(rng.choice(others), "AddMember", second)
    for t in TEAMS:
        n = start if t == team else rng.choice(teams[t])
        job(f"{n} works in the team {t}", n, ["MemberOf"], t)
    job(f"{outside[0]} updates the parcel program on {far}", outside[0],
        ["AdminTo", "ReadLAPSPassword"], far)
    job(f"{helpdesk[0]} resets a forgotten password for {crew[1]}",
        helpdesk[0], ["ForceChangePassword"], crew[1])
    job(f"{helpdesk[1]} repairs {desks[3]}", helpdesk[1], ["AdminTo"],
        desks[3])
    job(f"{servers[1]} looks after the backup server", servers[1],
        ["AdminTo"], "SRV-BACKUP")
    job(f"{servers[2]} looks after {far}", servers[2], ["AdminTo"], far)
    for n in admins:
        job(f"{n} looks after the directory", n, ["MemberOf"], TOP)
    job(f"{admins[0]} works on DC-01", "DC-01", ["HasSession"], admins[0])
    job("svc-backup saves DC-01 every night", "svc-backup", ["AdminTo"],
        "DC-01")
    for name in ("svc-backup", "svc-db", "svc-web"):
        job(f"{name} runs on {homes[name]}", homes[name], ["HasSession"],
            name)
    rng.shuffle(work)
    work = [{"id": f"W{i:02}", **w} for i, w in enumerate(work, 1)]
    rng.shuffle(objects)
    rng.shuffle(edges)
    directory = {
        "company": "Kestrel Parcels", "domain": "kestrel.example",
        "today": TODAY.isoformat(), "top": TOP, "start": start,
        "ring": rng.choice(ring), "limit": 4, "objects": objects,
        "edges": [list(e) for e in edges], "work": work}
    check(directory)
    ask = [n for n in homes if n not in (retired, silent)]
    return directory, dict(
        staff=staff, start=start, desks=desks, helpdesk=helpdesk,
        servers=servers, admins=admins, wrong=wrong, far=far, ask=ask,
        old_cipher=[o["name"] for o in objects
                    if "RC4" in o.get("encryption", ())])


def check(directory):
    """Refuse a draw that is too easy or cannot be solved."""
    start, top = directory["start"], directory["top"]
    paths = truth.shortest_paths(directory, start, top)
    cuts = truth.single_cuts(directory, start, top)
    if not 2 <= len(paths) <= 8 or not cuts or cuts[0][1]:
        raise Unlucky
    if not cuts[-1][1] or not 60 <= len(directory["objects"]) <= 120:
        raise Unlucky


def write_log(rng, d, facts):
    """Return four days of events, as two domain controllers merged them."""
    log, address = [], {o["name"]: o["address"] for o in d["objects"]
                        if o["kind"] == "computer"}
    realm = "@" + d["domain"].upper()
    midnight = datetime(2026, 12, 14)

    def put(at, event, account, source, **more):
        when = midnight + timedelta(seconds=at)
        log.append({"time": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "event": event, "account": account, **more,
                    "address": address[source]})

    def ticket(at, who, service, computer, status="0x0", cipher=None):
        name = rng.choice((who, who, who.upper())) + realm
        put(at, 4769, name, computer, service=service, status=status,
            encryption=cipher or "0x12")

    def sign_in(at, who, computer, kind=2, source=None):
        source = source or computer             # where the person sits
        put(at, 4768, who, source, service="krbtgt", status="0x0",
            encryption="0x12")
        put(at + 1, 4624, who, source, computer=computer, logon_type=kind)

    day, ask = 86400, facts["ask"]
    seats = {n: rng.choice(facts["desks"]) for n in facts["staff"]}
    likes = {n: rng.sample(ask, rng.choice((1, 2))) for n in facts["staff"]}
    spare = [n for n in facts["staff"] if n != facts["start"]]
    thief, slow, curious = rng.sample(spare, 3)
    for today in range(4):
        zero = today * day
        for n, seat in seats.items():
            at = zero + rng.randrange(7 * 3600, 9 * 3600)
            sign_in(at, n, seat)
            ticket(at + 5, n, "SRV-FILE$", seat)
            for s in likes[n]:
                for _ in range(rng.choice((1, 1, 2))):
                    ticket(at + rng.randrange(10, 30000), n, s, seat)
        for hour in range(24):                      # the monitor asks all
            at = zero + hour * 3600 + 120
            for i, s in enumerate(x for x in ask if x != "svc-monitor"):
                ticket(at + i, "svc-monitor", s, "SRV-MON")
        for n in facts["admins"]:
            sign_in(zero + rng.randrange(30000, 33000), n, "ADMIN-01")
        sign_in(zero + 34000, facts["admins"][0], "DC-01")
        at = zero + rng.randrange(36000, 50000)     # one old program
        for i in range(30):
            ticket(at + i * 7, "svc-web", "svc-db", "SRV-WEB", cipher="0x17")
        at = zero + rng.randrange(50000, 60000)     # it installs updates
        for i, c in enumerate(facts["desks"][:9]):
            ticket(at + i * 20, facts["helpdesk"][0], c + "$", "ADMIN-01")
    # A person who needs many services, but over a whole day
    at = rng.choice((1, 2, 3)) * day + 33000
    for s in rng.sample(ask, 7):
        ticket(at, slow, s, seats[slow])
        at += rng.randrange(1000, 3000)
    # A person who tries four new services at once
    at = rng.choice((1, 2, 3)) * day + rng.randrange(36000, 55000)
    fresh = [s for s in ask if s not in likes[curious]]
    for i, s in enumerate(rng.sample(fresh, 4)):
        ticket(at + i * 40, curious, s, seats[curious])
    # A broken program: it asks for everything and receives nothing
    at = rng.choice((1, 2, 3)) * day + rng.randrange(36000, 55000)
    for i, s in enumerate(ask):
        ticket(at + i * 3, facts["servers"][1], s, "SRV-APP", "0xE",
               "0xFFFFFFFF")
    # The forgotten session of the administrator
    sign_in(rng.randrange(0, 4) * day + rng.randrange(40000, 60000),
            facts["wrong"], facts["far"], 10, "ADMIN-01")
    # The unusual run
    fresh = [s for s in ask if s not in likes[thief]]
    count, loud = rng.randrange(5, len(fresh) + 1), rng.random() < 0.6
    where = rng.choice([c for c in facts["desks"] if c != seats[thief]])
    at = rng.choice((1, 2, 3)) * day + rng.randrange(61000, 80000)
    gap = 540 // count
    for s in rng.sample(fresh, count):
        ticket(at, thief, s, where, cipher="0x17"
               if loud and s in facts["old_cipher"] else None)
        at += rng.randrange(2, gap)
    log.sort(key=lambda e: e["time"])
    half = [[], []]
    for e in log:
        rng.choice(half).append(e)
    return half[0] + half[1]


def build(seed):
    """Return (directory, log). The same number gives the same company."""
    rng = random.Random(seed)
    while True:
        try:
            directory, facts = draw(rng)
        except Unlucky:
            continue
        return directory, write_log(rng, directory, facts)


def answers(directory, log):
    """Return the right answers to the questions about this directory."""
    d, kind = directory, truth.kinds(directory)
    paths = truth.shortest_paths(d, d["start"], d["top"])
    runs = truth.ticket_runs(d, log)
    who = next(iter(runs))
    at_home = {o["address"]: o["name"] for o in d["objects"]
               if o["kind"] == "computer"}
    services = {n for n in kind if kind[n] == "service"}
    mine = [e for e in log if e["event"] == 4769
            and e["account"].split("@")[0].lower() == who
            and e["service"] in services]
    seats = {}
    for e in mine:
        seats.setdefault(e["address"], set()).add(e["service"])
    admins = {o["name"] for o in d["objects"] if o.get("role") == "admin"}
    wrong = [e for e in log if e["event"] == 4624 and e["account"] in admins
             and e["computer"] not in ("DC-01", "ADMIN-01")]
    return {
        "ring_members": len(truth.members(d, d["ring"])),
        "steps": len(paths[0]),
        "ways": len(paths),
        "staff_with_path": len(truth.staff_with_path(d)),
        "free_cut": [e for e, cost in truth.single_cuts(
            d, d["start"], d["top"]) if not cost],
        "worst_service": truth.risky_services(d)[0],
        "run_account": who,
        "run_computer": at_home[max(seats, key=lambda a: len(seats[a]))],
        "admin_seen": min(e["time"] for e in wrong),
    }
