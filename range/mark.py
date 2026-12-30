"""Mark your work on the practice target.

    python3 -m range.mark --start      copy the starter to work/range/
    python3 -m range.mark              mark your findings
    python3 -m range.mark --only 2     mark one finding
    python3 -m range.mark --show 2     run it once, with every request
    python3 -m range.mark --close      end round one and keep the result
    python3 -m range.mark --finish     end round two: see what you missed
    python3 -m range.mark --repair     mark your repaired copy (round three)

Each proof runs many times, each time on a fresh site, in an order that
changes. In some of the sites something has been repaired. That is how the
marker knows what your proof really shows. This file gives nothing away.
Its neighbour checks.py gives everything away.
"""
import argparse
import datetime
import functools
import json
import pathlib
import random
import re
import shutil
import subprocess
import sys
import threading
import types

from range import checks
from range.client import Client
from range.host import on_free_ports, stop

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
WORK = ROOT / "work" / "range"
MINE, COPY = WORK / "findings.py", WORK / "app.py"
RECORD = WORK / "results.json"
RUN_SECONDS, ALL_SECONDS = 10, 120      # for one run, for one finding
SEVERITIES = ("high", "medium", "low")
WORDS = 5                               # the shortest reason that counts
KINDS = ("access", "configuration", "cross-site-request", "encryption",
         "extra-fields", "information", "injection", "logic", "path", "race",
         "recovery", "redirect", "script", "server-request", "session",
         "token", "upload")

CONFIRMED, AGAIN = "confirmed", "counted before"
ALARM, MISSING = "false alarm", "not proved"
WHY_ALARM = ("it is also true on a site where everything we planted is "
             "repaired. The rules allow it, or your proof looks at the "
             "wrong thing")
WHY_ANSWER = ("it is also true on a site where this is repaired in another "
              "way. Look at the effect with a second request, not at the "
              "answer")
WHY_WIDE = ("more than one weakness can make it true. Write one proof for "
            "each")
WHY_CHAIN = ("it needs more than one weakness at the same time. Prove each "
             "one alone")
WHY_NOT = "it is not true on the site"
WHY_CHANGES = "it does not give the same answer each time"


# ---- one fresh site
@functools.lru_cache(maxsize=256)
def program(repaired):
    return compile(checks.edited(dict(repaired)), "site", "exec")


class Fresh:
    """A new site on two free ports, for one run."""

    def __init__(self, repaired):
        module = types.ModuleType("site")
        exec(program(tuple(sorted(repaired.items()))), module.__dict__)
        self.servers = on_free_ports(module, checks.PEOPLE["eva"])

    def __enter__(self):
        return [s.server_address[1] for s in self.servers]

    def __exit__(self, *rest):
        threading.Thread(target=stop, args=(self.servers,),
                         daemon=True).start()


def all_repaired(but=()):
    return {key: random.randrange(len(checks.BY_KEY[key].repairs))
            for key in checks.KEYS if key not in but}


# ---- one finding, in a program of its own
class Stopped(Exception):
    """The proof ended the program, or took too long."""


class Proof:
    """The child process that runs one proof."""

    def __init__(self, path, number, *more):
        self.child = subprocess.Popen(
            [sys.executable, "-m", "range.worker", str(path), str(number),
             *more], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, encoding="utf-8", cwd=ROOT)
        self.late = False
        self.all = self.clock(ALL_SECONDS)

    def __enter__(self):
        self.first = self.read()
        return self

    def __exit__(self, *rest):
        self.all.cancel()
        self.child.kill()
        self.child.communicate()

    def clock(self, seconds):
        def ring():
            self.late = True
            self.child.kill()
        timer = threading.Timer(seconds, ring)
        timer.daemon = True
        timer.start()
        return timer

    def read(self):
        timer = self.clock(RUN_SECONDS)
        try:
            return json.loads(self.child.stdout.readline())
        except ValueError:
            raise Stopped(
                f"it did not end within {RUN_SECONDS} seconds"
                if self.late else "it ended the program") from None
        finally:
            timer.cancel()

    def run(self, repaired):
        with Fresh(repaired) as ports:
            try:
                self.child.stdin.write(json.dumps(ports) + "\n")
                self.child.stdin.flush()
            except OSError:
                pass                    # read() says why
            return self.read()


def series(proof, plan):
    """Run a plan of (name, repaired) in a random order. Return answers."""
    random.shuffle(plan)
    answers = {}
    for name, repaired in plan:
        reply = proof.run(repaired)
        if reply["rule"]:
            raise Stopped(reply["rule"])
        if name == "open" and reply["error"]:
            raise Stopped("it stopped: " + reply["error"])
        answers.setdefault(name, []).append(reply["said"])
    return answers


def examine(proof):
    """Return (word, reason, key) for one proof."""
    plan = [("open", {})] * random.randint(3, 5)
    plan += [("closed", {key: n for key in checks.KEYS}) for n in (0, 1)]
    plan += [("closed", all_repaired()) for _ in range(random.randint(1, 3))]
    plan += [(key, {key: 0}) for key in checks.KEYS]
    said = series(proof, plan)
    if not any(said["open"]):
        if all(said["closed"]):
            return ALARM, WHY_ALARM, ""
        never = not any(any(answers) for answers in said.values())
        return MISSING, WHY_NOT if never else WHY_CHANGES, ""
    if not all(said["open"]):
        return MISSING, WHY_CHANGES, ""
    if all(said["closed"]):
        return ALARM, WHY_ALARM, ""
    if any(said["closed"]):
        return MISSING, WHY_ANSWER, ""
    shown = [key for key in checks.KEYS if not said[key][0]]
    if len(shown) != 1:
        return MISSING, WHY_CHAIN if shown else WHY_WIDE, ""
    key = shown[0]
    plan = [("open", {})] * random.randint(2, 3)
    plan += [("alone", all_repaired(but=[key])) for _ in range(3)]
    plan += [("other", {key: n}) for n in
             range(len(checks.BY_KEY[key].repairs))]
    plan += [("closed", all_repaired()) for _ in range(random.randint(1, 2))]
    said = series(proof, plan)
    if not all(said["open"]):
        return MISSING, WHY_CHANGES, ""
    if any(said["other"] + said["closed"]):
        return MISSING, WHY_ANSWER, ""
    if not all(said["alone"]):
        return MISSING, WHY_CHAIN, ""
    return CONFIRMED, "", key


def judge(path, number):
    """Judge finding `number` (from 0) of a file. Return (word, why, key)."""
    try:
        with Proof(path, number) as proof:
            return examine(proof)
    except Stopped as problem:
        return MISSING, str(problem), ""


def listing(path):
    """The findings of a file as plain data, or a message."""
    try:
        with Proof(path, -1) as proof:
            return proof.first
    except Stopped as problem:
        return str(problem)


# ---- points
def points_for(facts, key):
    """Return (points, remarks) for a confirmed finding."""
    flaw, points, remarks = checks.BY_KEY[key], 2, []
    kind, place = facts["kind"].strip().lower(), facts["place"].lower()
    if kind in flaw.kinds:
        points += 1
    elif kind not in KINDS:
        remarks.append("kind: use one of the words in the README")
    else:
        remarks.append("the kind does not fit")
    if re.search(flaw.place, place):
        points += 1
    else:
        remarks.append("the place does not fit")
    if facts["severity"].strip().lower() not in SEVERITIES:
        remarks.append("severity: high, medium or low")
    elif len(facts["reason"].split()) < WORDS:
        remarks.append(f"reason: write a sentence of {WORDS} words or more")
    else:
        points += 1
    return points, remarks


def mark(path, only=None, say=print):
    """Mark a file. Return (points, {key: number of the finding}, alarms)."""
    facts = listing(path)
    if not isinstance(facts, list):
        problem = facts["error"] if isinstance(facts, dict) else facts
        raise SystemExit(f"Your file cannot be loaded: {problem}")
    if only is not None and not 1 <= only <= len(facts):
        raise SystemExit(f"There is no finding {only} in your file.")
    points, found, alarms = 0, {}, 0
    for number, fact in enumerate(facts, 1):
        if only not in (None, number):
            continue
        word, why, key = (judge(path, number - 1) if fact["ready"] else
                          (MISSING, "there is no proof function", ""))
        if word == ALARM:
            alarms += 1
            points -= 1
        if key in found:
            word, why = AGAIN, f"the same weakness as finding {found[key]}"
        elif key:
            found[key] = number
            more, remarks = points_for(fact, key)
            points += more
            why = "; ".join([f"{more} of 5 points", *remarks])
        say(f"{number:2}  {word:15} {fact['title'][:50]}")
        if why:
            say(f"    {why}")
    return points, found, alarms


def show(path, number):
    """Run one proof once on the open site and print the traffic."""
    facts = listing(path)
    if not isinstance(facts, list) or not 1 <= number <= len(facts) \
            or not facts[number - 1]["ready"]:
        raise SystemExit("There is no such finding with a proof.")
    try:
        with Proof(path, number - 1, "show") as proof:
            reply = proof.run({})
    except Stopped as problem:
        raise SystemExit(f"The proof was stopped: {problem}") from None
    for method, place, body, status, text in reply["history"]:
        print(f"> {method} {place}" + (f"\n> {body}" if body else ""))
        print(f"< {status} {text[:600]}\n")
    if reply["printed"]:
        print("Printed by your proof:\n" + reply["printed"])
    print("Your proof said:", reply["said"], reply["rule"] or reply["error"])


# ---- the end of a round
def records():
    return (json.loads(RECORD.read_text(encoding="utf-8"))
            if RECORD.exists() else {})


def keep(name, points, found, alarms):
    """Keep the first result of a round. A later one does not replace it."""
    kept = records()
    if name not in kept:
        kept[name] = {"date": datetime.date.today().isoformat(),
                      "points": points, "found": len(found),
                      "false_alarms": alarms}
        RECORD.write_text(json.dumps(kept, indent=1) + "\n",
                          encoding="utf-8")
    return kept[name]


def close(path):
    if "round_one" in records():
        raise SystemExit("Round one is closed already. Its result is in "
                         "work/range/results.json.")
    points, found, alarms = mark(path)
    keep("round_one", points, found, alarms)
    print(f"\nRound one is closed. Different weaknesses: {len(found)}. "
          f"False alarms: {alarms}. Points: {points}.\n"
          "Now you may read range/app.py, but not range/checks.py. Round "
          "two is in the README.")


def finish(path):
    if "round_one" not in records():
        raise SystemExit("This shows every weakness. End round one first, "
                         "with --close.")
    points, found, alarms = mark(path)
    total, most = len(checks.FLAWS), 5 * len(checks.FLAWS)
    first, again = records()["round_one"], "round_two" in records()
    second = keep("round_two", points, found, alarms)
    print("\nThis run, which is not kept. " if again else "\nRound two. ",
          end="")
    print(f"You found {len(found)} of {total} planted weaknesses and "
          f"{points} of {most} points. False alarms: {alarms}.\n"
          f"In round one, without the source, you had {first['found']} of "
          f"{total} and {first['points']} points.")
    if again:
        print(f"Your first result of round two, of {second['date']}, stays "
              f"in work/range/results.json: {second['found']} of {total} "
              f"and {second['points']} points, "
              f"{second['false_alarms']} false alarms.")
    for word, group in (
            ("Found", [f for f in checks.FLAWS if f.key in found]),
            ("Missed", [f for f in checks.FLAWS if f.key not in found])):
        print(f"\n{word}" + ("" if group else ": none"))
        for flaw in group:
            print(f"- {flaw.title} (we say: {flaw.severity})")
            print(f"    {flaw.lesson}")
    print("\nNext is the repair round: python3 -m range.mark --repair")


# ---- the repair round
class Repaired:
    """The copy of the reader, in a program of its own."""

    def __init__(self, path):
        self.path = path
        self.open()

    def open(self):
        self.child = subprocess.Popen(
            [sys.executable, "-m", "range.host", str(self.path),
             checks.PEOPLE["eva"]], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            encoding="utf-8", errors="replace", cwd=ROOT)

    def close(self):
        self.child.kill()
        return self.child.communicate()[1]

    def try_it(self, visit):
        """Run one visit on a fresh start. Return a complaint or ''."""
        timer = threading.Timer(60, self.child.kill)
        timer.start()
        try:
            try:
                self.child.stdin.write("fresh\n")
                self.child.stdin.flush()
                places = json.loads(self.child.stdout.readline())
            except (OSError, ValueError):
                lines = self.close().strip().splitlines() or ["no answer"]
                raise SystemExit("Your copy does not start: "
                                 + lines[-1]) from None
            if len(places) != 2 or any(p[0] != "127.0.0.1" for p in places):
                raise SystemExit("Stopped: your copy must start two servers "
                                 "on 127.0.0.1, and nowhere else.")
            client = Client(*(p[1] for p in places))
            client.later = self.later
            try:
                visit(client)
            except checks.Fault as fault:
                return str(fault)
            except Exception as error:
                return ("an answer has another form than before, or none: "
                        f"{error!r}")[:150]
            return ""
        finally:
            timer.cancel()

    def later(self):
        """Move the clock of the copy more than an hour forward."""
        self.child.stdin.write("later\n")
        self.child.stdin.flush()
        self.child.stdout.readline()


def repair(path, say=print):
    """Mark a repaired copy. Return ({name: complaint}, {name: complaint})."""
    site = Repaired(path)
    try:
        honest = {(v.__doc__ or "").strip(): site.try_it(v)
                  for v in (*checks.HONEST, checks.safe_places)}
        attacks = {flaw.key: site.try_it(checks.ATTACKS[flaw.key])
                   for flaw in checks.FLAWS}
    finally:
        site.close()
    say("Honest use")
    for name, fault in honest.items():
        say(f"  {'FAIL' if fault else 'ok  '}  {name}"
            + (f"\n        {fault}" if fault else ""))
    say("Attacks")
    for key, fault in attacks.items():
        say(f"  {'OPEN' if fault else 'held'}  {checks.BY_KEY[key].title}"
            + (f"\n        {fault}" if fault else ""))
    say(f"\nHonest use: {sum(not f for f in honest.values())} of "
        f"{len(honest)}. Attacks held: "
        f"{sum(not f for f in attacks.values())} of {len(attacks)}.")
    return honest, attacks


def main():
    parser = argparse.ArgumentParser(
        prog="python3 -m range.mark",
        description="Mark your work on the practice target.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--start", action="store_true",
                       help="copy the starter to work/range/findings.py")
    group.add_argument("--only", type=int, metavar="N",
                       help="mark one finding")
    group.add_argument("--show", type=int, metavar="N",
                       help="run a proof once and print its requests")
    group.add_argument("--close", action="store_true",
                       help="end round one and keep its result")
    group.add_argument("--finish", action="store_true",
                       help="end round two and show what you missed")
    group.add_argument("--repair", action="store_true",
                       help="mark your repaired copy, after --finish")
    args = parser.parse_args()
    if not checks.unchanged():
        raise SystemExit("range/app.py was changed. Get it back with:\n"
                         "  git restore range/app.py")
    if args.start:
        WORK.mkdir(parents=True, exist_ok=True)
        if MINE.exists():
            raise SystemExit("work/range/findings.py exists. We left it as "
                             "it is.")
        shutil.copy(HERE / "findings.py", MINE)
        print("Write in work/range/findings.py")
        return 0
    if args.repair:
        if "round_two" not in records():
            raise SystemExit("The repair round names every weakness. End "
                             "round two first, with --finish.")
        if not COPY.exists():
            shutil.copy(checks.APP, COPY)
            print("Your copy is work/range/app.py. Repair it there.\n")
        honest, attacks = repair(COPY)
        return int(any(honest.values()) or any(attacks.values()))
    if not MINE.exists():
        raise SystemExit("Start with: python3 -m range.mark --start")
    if args.show is not None:
        show(MINE, args.show)
    elif args.close:
        close(MINE)
    elif args.finish:
        finish(MINE)
    else:
        points, found, alarms = mark(MINE, args.only)
        print(f"\nDifferent weaknesses confirmed: {len(found)}. "
              f"False alarms: {alarms}. Points so far: {points}.\n"
              "The marker does not say whether there are more.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
