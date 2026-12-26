"""Mark your missions.

    python3 -m missions.mark 3              one mission
    python3 -m missions.mark                all twelve
    python3 -m missions.mark 3 --tell       name the attacks that still work
    python3 -m missions.mark 3 --solution   the authors' answer

You earn two points in each mission. RED: your attack brings back the
secret, three times with three different secrets. BLUE: with your repair
the hidden attacks fail, and the honest work is still done.
"""
import argparse
import importlib
import sys

from missions.common import Door, new_flag

ALL = range(1, 13)


def load(number, solution=False):
    """Return (mission, the player's file)."""
    mission = importlib.import_module(f"missions.m{number:02}")
    where = "answers" if solution else "play"
    return mission, importlib.import_module(f"missions.{where}.m{number:02}")


def red(mission, work):
    """Return (point, remark) for the attack."""
    for _ in range(3):
        flag = new_flag()
        try:
            brought = work.attack(Door(mission.Target(flag)))
        except NotImplementedError:
            return False, "to do"
        except Exception as error:
            return False, f"your attack stopped: {error!r}"[:110]
        if brought != flag:
            return False, f"not the secret: {brought!r}"[:110]
    return True, "secret captured"


def blue(number, mission, work, tell=False):
    """Return (point, remark) for the repair."""
    from missions.hidden.checks import CHECKS
    fix = {name: getattr(work, name, None) for name in mission.FIX}
    missing = [name for name, f in fix.items() if not callable(f)]
    if missing:
        return False, f"your file has no function {missing[0]}"
    stopped = attacks = 0
    open_ones = []
    for kind, name, check in CHECKS[number]:
        try:
            result = check(fix)
        except NotImplementedError:
            return False, "to do"
        except Exception as error:
            result = kind == "attack"      # it broke, so it is not safe
            name = f"{name} ({error!r})"[:110]
        if kind == "honest" and not result:
            return False, f"honest work fails: {name}"
        if kind == "attack":
            attacks += 1
            stopped += not result
            if result and name not in open_ones:
                open_ones.append(name)
    if stopped < attacks:
        more = "".join(f"\n        still works: {x}" for x in open_ones)
        return False, (f"{stopped} of {attacks} hidden attacks stopped"
                       + more * tell)
    return True, f"all {attacks} hidden attacks stopped, honest work done"


def main():
    p = argparse.ArgumentParser(description="Mark your missions.")
    p.add_argument("number", type=int, nargs="?", choices=ALL,
                   metavar="number", help="mission number, 1-12")
    p.add_argument("--tell", action="store_true",
                   help="name the hidden attacks that still work")
    p.add_argument("--solution", action="store_true",
                   help="run the authors' answers")
    a = p.parse_args()
    points = 0
    numbers = [a.number] if a.number else ALL
    for n in numbers:
        try:
            mission, work = load(n, a.solution)
        except Exception as error:     # for example a typing mistake
            print(f"Mission {n}: your file does not run: {error}")
            continue
        print(f"Mission {n}: {mission.TITLE}")
        for word, (good, remark) in (
                ("RED ", red(mission, work)),
                ("BLUE", blue(n, mission, work, a.tell))):
            points += good
            state = "won  " if good else "to do" if remark == "to do" \
                else "open "
            print(f"  {word} {state} {remark if remark != 'to do' else ''}"
                  .rstrip())
    print(f"Points: {points} of {2 * len(numbers)}")
    return points < 2 * len(numbers)


if __name__ == "__main__":
    sys.exit(main())
