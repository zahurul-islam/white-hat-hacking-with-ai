"""An incident of your own. Nobody else has the same one.

    python3 -m yard.incident new        writes a case into work/incident/
    python3 -m yard.incident mark       marks your answers

Read work/incident/plan.txt first. The people, addresses and events are
invented. Everything a marker needs is in this file, so do not read
below this text before you have finished.
"""
import ast
import pathlib
import random
import sys
from datetime import datetime, timedelta, timezone

PLACE = pathlib.Path("work/incident")
START = datetime(2026, 12, 20, 22, 0, tzinfo=timezone.utc)
WAYS = ("leaked password", "sql injection", "guessed password")
STAYS = ("timetable", "ssh key", "service")
BROWSERS = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)",
            "Mozilla/5.0 (X11; Linux x86_64)", "Mozilla/5.0 (iPhone)")
PROBES = ("admin", "test", ".env", "dump", "phpinfo.php", "api")
SIZES = {"/": 187, "/orders": 243, "/search?q=mug": 213, "/help": 209,
         "/robots.txt": 30, "/old/prices.html": 1904, "/login": 224}
FORM = '''"""Your answers. Replace each None. Then: python3 -m yard.incident mark"""

ANSWERS = {
    # The address of the attacker, such as "203.0.113.9"
    "stranger": None,
    # First success at the sign-in page of the portal, in UTC, "HH:MM:SS"
    "entered": None,
    # "leaked password", "sql injection" or "guessed password"
    "way_in": None,
    # How many different orders did the attacker really read?
    "orders_read": None,
    # First success of the attacker on the server itself, in UTC
    "server": None,
    # How they stay: "timetable", "ssh key" or "service"
    "stays_by": None,
    # The next machine that they reached, such as "desk-9"
    "next_machine": None,
    # The address that this machine now calls, and the pause in seconds
    "calls": None,
    "pause": None,
}

# A rule in the language of step 3 of Chapter 25. It reads the web log.
# Fields: method, path, status, agent, address. It has to fire on the way
# in: at least once on the attacker before their first success at the
# sign-in page. It is tried on this night and on five nights with other
# attackers who used the same way in. Names of files, versions and
# addresses differ there. It must stay silent on everybody who did not
# break in: staff at the office and at home, robots, and the planned scan.
RULE = {
    "detection": {"hit": {}, "condition": "hit"},
}
'''


def build(seed):
    """Return ({file name: text}, answers, web events) for one night."""
    rng = random.Random(seed)
    # Everybody outside has an address of their own, in both networks.
    outside = {net: [net + str(n) for n in rng.sample(range(10, 240), 7)]
               for net in ("203.0.113.", "198.51.100.")}
    stranger = rng.choice(list(outside.values())).pop()
    homes = [a for net in outside.values() for a in net[:2]]
    robots = [net[2:4] for net in outside.values()]
    partner, watcher = (net[4] for net in outside.values())
    far = "198.51.100." + str(rng.randrange(241, 254))
    desk, pause = rng.randrange(2, 7), rng.choice((45, 60, 90, 120, 300))
    way, stay = rng.choice(WAYS), rng.choice(STAYS)
    zone = timezone(timedelta(hours=rng.choice((-5, 1, 2, 5.5))))
    user = rng.choice(("portal", "deploy", "webadmin"))
    events, auth, calls, browser = [], [], [], {}

    def web(at, who, method, path, status, agent=None):
        agent = agent or browser.setdefault(who, rng.choice(BROWSERS))
        size = (82 + int(path[12:]) * 17 % 49       # one size for each order
                if path.startswith("/api/orders/")
                else rng.randrange(90, 420) if path.endswith(".bak")
                else SIZES.get(path, 196))
        size = size if status == 200 else {403: 251, 404: 178, 500: 233}[
            status] if "/api/" not in path else 21
        events.append((at, dict(address=who, method=method, path=path,
                                status=status, agent=agent), size))

    def login(at, text):
        auth.append((at, text))

    office = [f"192.0.2.{n}" for n in range(20, 40)]
    pages = ("/", "/orders", "/search?q=mug", "/help", "/robots.txt")
    for _ in range(rng.randrange(230, 300)):        # honest work
        web(rng.randrange(0, 14400), rng.choice(office + homes), "GET",
            rng.choice(pages + (f"/api/orders/{rng.randrange(1001, 1041)}",)),
            200)
    for who in homes + rng.sample(office, 4):       # people mistype
        at = rng.randrange(0, 14000)
        for _ in range(rng.choice((1, 1, 2, 3))):
            web(at, who, "POST", "/login", 403)
            at += rng.randrange(5, 15)
        web(at, who, "POST", "/login", 200)
    for who in homes + rng.sample(office, 2):       # old links, odd words
        web(rng.randrange(0, 14400), who, "GET", rng.choice(
            ("/favicon.ico", "/old/", "/login/", "/order")), 404)
        web(rng.randrange(0, 14400), who, "GET",
            f"/api/orders/{rng.randrange(1041, 1200)}", 404)
        web(rng.randrange(0, 14400), who, "GET",
            rng.choice(("/search?q=%25", "/orders")), 500)
    web(rng.randrange(0, 14400), rng.choice(homes), "GET",
        "/old/prices.html", 200)
    for pair in robots:                             # they knock and leave
        words = [*PROBES, "site.bak", "backup.bak", "old/www.bak"]
        rng.shuffle(words)
        for who, part in zip(pair, (words[:5], words[5:])):
            at = rng.randrange(0, 14000)
            for i, word in enumerate(["robots.txt"] + part):
                web(at + i, who, "GET", "/" + word, 200 if i == 0 else 404)
    script = f"python-requests/2.{rng.randrange(25, 35)}"
    for at in range(rng.randrange(60, 900), 14400, 1800):   # a partner
        web(at, partner, "POST", "/login", 200, script)
        web(at + 1, partner, "GET", "/orders", 200, script)
    for at in range(rng.randrange(0, 600), 14400, 600):     # is it alive?
        web(at, watcher, "GET", "/help", 200, "curl/8.14.1")
    scan = rng.randrange(600, 3000)                 # the planned scan
    for i, word in enumerate(("admin", ".env", "test", "old/", "backup",
                              ".git/HEAD", "config")):
        web(scan + i, "192.0.2.9", "GET", "/" + word, 404, "larkscan/1.0")
    web(scan + 9, "192.0.2.9", "POST", "/login", 403, "larkscan/1.0")
    t = rng.randrange(4000, 7000)
    for i, word in enumerate(rng.sample(PROBES, rng.randrange(3, 6))):
        web(t + i, stranger, "GET", "/" + word, 404)
    t += rng.randrange(30, 300)
    if way == "leaked password":
        web(t, stranger, "GET", rng.choice(
            ("/old/settings.bak", "/old/portal.bak", "/db.bak")), 200)
        t += rng.randrange(20, 90)
    elif way == "sql injection":
        web(t, stranger, "POST", "/login", 403)
        for _ in range(rng.randrange(1, 5)):
            t += rng.randrange(6, 25)
            web(t, stranger, "POST", "/login", 500)
        t += rng.randrange(8, 30)
    else:
        tries, version = rng.randrange(30, 60), rng.randrange(25, 35)
        for i in range(tries):
            web(t + i, stranger, "POST", "/login", 403,
                f"python-requests/2.{version}")
        t += tries + 1
    web(t, stranger, "POST", "/login", 200)
    entered, read = t, rng.randrange(5, 25)
    asked = rng.sample(range(1001, 1041), read)     # these exist
    asked += rng.sample(range(1041, 1100), rng.randrange(5, 15))
    for i, number in enumerate(sorted(asked)):
        web(t + 20 + 2 * i, stranger, "GET", f"/api/orders/{number}",
            200 if number < 1041 else 404)
    for number in rng.sample([n for n in asked if n < 1041],
                             rng.randrange(1, 4)):          # read twice
        web(t + 100 + number % 7, stranger, "GET",
            f"/api/orders/{number}", 200)
    t += rng.randrange(150, 500)

    def ssh(at, how, name, who, tail=""):
        login(at, f"sshd[{rng.randrange(800, 4000)}]: {how} for {name} from "
                  f"{who} port {rng.randrange(32768, 61000)} ssh2{tail}")

    for i in range(rng.randrange(1, 4)):
        ssh(t + 3 * i, "Failed password", rng.choice(("root", user)),
            stranger)
    server = t + rng.randrange(12, 40)
    ssh(server, "Accepted password", user, stranger)
    command = rng.choice({
        "timetable": ("/usr/bin/crontab -e", "/usr/bin/crontab -u root -e"),
        "ssh key": ("/usr/bin/tee -a /root/.ssh/authorized_keys",),
        "service": ("/usr/bin/systemctl enable larkupd",
                    "/usr/bin/systemctl enable --now larkupd")}[stay])

    def sudo(at, name, text):
        login(at, f"sudo: {name} : TTY=pts/{rng.randrange(4)} ; PWD=/srv ; "
                  f"USER=root ; COMMAND={text}")

    sudo(server + rng.randrange(25, 70), user, command)
    ssh(server + rng.randrange(80, 150), "Accepted publickey", user,
        "192.0.2.10", f" on desk-{desk}")
    for at in (200, 7300, 14000):                   # an honest job
        ssh(at, "Accepted publickey", "backup", "192.0.2.21",
            f" on desk-{rng.randrange(1, 8)}")
    for name, home, how in zip(("ola", "nina", "sami"), homes,
                               ("password", "publickey", "publickey")):
        for _ in range(2):                          # administrators
            at = rng.randrange(0, 14000)
            if how == "password":
                ssh(at, "Failed password", name, home)
            ssh(at + 9, f"Accepted {how}", name, home)
            sudo(at + 60, name, rng.choice((
                "/usr/bin/crontab -l", "/usr/bin/systemctl restart nginx",
                "/usr/bin/tee /srv/notes.txt", "/usr/bin/crontab -e",
                "/usr/bin/systemctl enable nginx")))
            ssh(at + 200, "Accepted publickey", name, "192.0.2.22",
                f" on desk-{rng.randrange(1, 8)}")
    for pair in robots:                             # robots knock here too
        at = rng.randrange(0, 14000)
        for i in range(rng.randrange(2, 7)):
            ssh(at + 4 * i, "Failed password", rng.choice(
                ("root", "admin", "test", "portal")), pair[0])
    begin = server + 200
    while begin < 14400:
        calls.append((begin + rng.uniform(-2, 2), f"desk-{desk}", far))
        begin += pause
    for n in range(1, 8):                           # honest updates
        for i in range(12):
            calls.append((1200 * i + 30 * n + rng.uniform(-3, 3),
                          f"desk-{n}", "192.0.2.80"))
        for _ in range(25):
            calls.append((rng.uniform(0, 14400), f"desk-{n}", "192.0.2.81"))
    for _ in range(40):                             # news, without a pace
        calls.append((rng.uniform(0, 14400), f"desk-{rng.randrange(1, 8)}",
                      "198.51.100.254"))
    clock = lambda at: START + timedelta(seconds=at)
    line = lambda at, e, size: (
        f'{e["address"]} - - [{clock(at):%d/%b/%Y:%H:%M:%S} +0000] '
        f'"{e["method"]} {e["path"]} HTTP/1.1" {e["status"]} {size} "-" '
        f'"{e["agent"]}"')
    events.sort(key=lambda x: x[0])
    files = {
        "web.log": "\n".join(line(*x) for x in events) + "\n",
        "auth.log": "\n".join(
            f"{clock(at).astimezone(zone).isoformat()} portal {text}"
            for at, text in sorted(auth)) + "\n",
        "calls.txt": "\n".join(
            f"{at:.2f} {a} {b}" for at, a, b in sorted(calls)) + "\n",
        "plan.txt": "Larkspur Mugs, night of 20 December 2026\n\n"
        "- Planned test: 192.0.2.9 scans the portal once this night.\n"
        "- The portal and the server can be reached from the internet. Some "
        "staff\n  work from home. ola, nina and sami look after the "
        "server.\n- A partner fetches orders with a script, and a service "
        "outside asks every\n  ten minutes whether the portal is alive.\n"
        "- Robots knock on every website at night, find nothing and leave.\n"
        "- 192.0.2.10 is the server of the portal.\n"
        "- 192.0.2.80 gives updates to all desks. 192.0.2.81 is the "
        "intranet.\n- web.log is in UTC. auth.log carries its own zone. "
        "calls.txt counts\n  seconds from 22:00:00 UTC.\n"
        "- The owner asks: how did they come in, what did they read, how "
        "far did\n  they go, and are they still here?\n",
    }
    stamp = lambda at: f"{clock(at):%H:%M:%S}"
    answers = dict(
        stranger=stranger, entered=stamp(entered), way_in=way,
        orders_read=read, server=stamp(server), stays_by=stay,
        next_machine=f"desk-{desk}", calls=far, pause=pause)
    return files, answers, [e for _, e, _ in events]


def judge_rule(rule, seed):
    """Return None if the rule is good, or the reason why it is not."""
    from solutions.ch25 import fires
    way, nights, other = build(seed)[1]["way_in"], [seed], seed
    while len(nights) < 6:
        other += 1
        if build(other)[1]["way_in"] == way:
            nights.append(other)
    for number, night in enumerate(nights):
        _, truth, events = build(night)
        try:
            hits = [i for i, e in enumerate(events) if fires(rule, e)]
        except (ValueError, KeyError, TypeError, AttributeError) as why:
            return f"the rule cannot be read: {why!r}"
        name = "your night" if number == 0 else "another night"
        theirs = [i for i, e in enumerate(events)
                  if e["address"] == truth["stranger"]]
        entry = next(i for i in theirs if events[i]["path"] == "/login"
                     and events[i]["status"] == 200)
        if not set(hits) & set(theirs):
            return f"silent on {name}"
        if set(hits) - set(theirs):
            return f"fires on somebody who did not break in, on {name}"
        if min(hits) >= entry:
            return f"fires only after the break-in on {name}"
        if len(hits) > 80:
            return f"fires on nearly everything on {name}"
    return None


def mark(answers, rule, seed):
    """Return [(name, won, remark)]."""
    truth, rows = build(seed)[1], []
    for name, right in truth.items():
        given = answers.get(name)
        if name == "pause":
            won = (isinstance(given, (int, float))
                   and not isinstance(given, bool)
                   and abs(given - right) <= 1)
        else:
            won = type(given) is type(right) and given == right
        rows.append((name, won, "to do" if given is None else ""))
    why = judge_rule(rule, seed)
    return rows + [("rule", why is None, why or "")]


def main(args):
    if args[:1] == ["new"]:
        if PLACE.exists():
            raise SystemExit(f"{PLACE} exists. Move it away for a new case.")
        seed = int(args[1]) if args[1:] else random.randrange(1, 10**6)
        PLACE.mkdir(parents=True)
        for name, text in build(seed)[0].items():
            (PLACE / name).write_text(text)
        (PLACE / "answers.py").write_text(FORM)
        (PLACE / "case.txt").write_text(f"{seed}\n")
        print(f"Your case is in {PLACE}. Begin with plan.txt.")
    elif args[:1] == ["mark"]:
        seed = int((PLACE / "case.txt").read_text())
        found = {}
        for node in ast.parse((PLACE / "answers.py").read_text()).body:
            if isinstance(node, ast.Assign):
                found[node.targets[0].id] = ast.literal_eval(node.value)
        rows = mark(found["ANSWERS"], found["RULE"], seed)
        for name, won, remark in rows:
            print(f"  {name:13} {'won' if won else 'open'}  {remark}".rstrip())
        points = sum(won for _, won, _ in rows)
        print(f"Points: {points} of {len(rows)}")
        if points == len(rows):
            print("Now write the report: two pages, as in Chapter 25.")
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
