"""Mark your work in the identity lab.

    python3 -m identity.mark

One point for each of the five functions, for each of the nine questions
and for the repair. The rules are in identity/README.md. The small cases
behind the rules are in identity/cases.py, and you may read them.
"""
import ast
import contextlib
import copy
import importlib.util
import io
import json
import subprocess
import sys
import time
from pathlib import Path

from identity import truth, world
from identity.cases import CASES

PLACE = Path("work/identity")
LAB = Path("work/identity_lab.py")
OTHERS = (101, 202, 303, 404, 505)      # other companies for your code
SECONDS = 10
HINTS = {
    "ring_members": "count accounts and not groups, each account once",
    "steps": "count the edges of the path, not the objects",
    "ways": "use step 2, and count the paths",
    "staff_with_path": "a path of any length counts, for each account with "
                       "the role staff",
    "free_cut": "it must close every path from your start and stop no work",
    "worst_service": "the first name from step 4",
    "run_account": "the name from step 5, in small letters and without @",
    "run_computer": "take the address of the run and find its computer",
    "admin_seen": "event 4624, an account with the role admin, and not on "
                  "DC-01 or ADMIN-01",
}


class Shape(Exception):
    """The function gave back something of the wrong form."""


def sequence(value, what):
    if isinstance(value, (list, tuple, set, frozenset)):
        return list(value)
    raise Shape(f"give back {what}, not {type(value).__name__}")


def as_edge(value):
    if (isinstance(value, (list, tuple)) and len(value) == 3
            and all(isinstance(x, str) for x in value)):
        return tuple(value)
    raise Shape(f"an edge is (from, type, to), not {value!r:.60}")


def once(items):
    if len(set(items)) != len(items):
        raise Shape("something stands twice in your result")
    return items


def texts(value, what):
    items = sequence(value, what)
    if not all(isinstance(x, str) for x in items):
        raise Shape(f"give back {what}, and each one is a text")
    return sorted(once(items))


def tidy(name, value):
    """Bring a result into one form, so that details of style do not matter."""
    if name == "members":
        return texts(value, "a list of names")
    if name == "shortest_paths":
        return sorted(once([tuple(as_edge(e) for e in sequence(
            p, "each path as a list of edges"))
            for p in sequence(value, "a list of paths")]))
    if name == "single_cuts":
        rows = []
        for row in sequence(value, "a list"):
            if not isinstance(row, (list, tuple)) or len(row) != 2:
                raise Shape("each entry is (edge, list of work that stops)")
            rows.append((as_edge(row[0]), tuple(texts(
                row[1], "the ids of the work as a list"))))
        costs = [len(cost) for _, cost in rows]
        if costs != sorted(costs):
            raise Shape("the cheapest cut comes first")
        return sorted(once(rows))
    if name == "risky_services":
        if not isinstance(value, (list, tuple)):
            raise Shape("give back a list, because the order matters")
        return list(value)
    if not isinstance(value, dict):
        raise Shape(f"give back a dictionary, not {type(value).__name__}")
    return dict(value)


def try_one(name, function, args, wanted):
    """Return None, or a reason. The arguments must stay as they are."""
    mine = copy.deepcopy(args)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            value = function(*mine)
        if wanted is ValueError:
            return f"no ValueError came, but {value!r:.60}"
        got, right = tidy(name, value), tidy(name, wanted)
    except NotImplementedError:
        return "to do"
    except Shape as problem:
        return str(problem)
    except (Exception, SystemExit) as error:
        if wanted is ValueError and isinstance(error, ValueError):
            return None
        return f"your code stopped: {error!r:.90}"
    if mine != args:
        return "your function changed the directory or the log. Use a copy"
    if got == right:
        return None
    return f"wanted {short(right)}, got {short(got)}"


def short(value):
    text = repr(value)
    return text if len(text) < 230 else text[:225] + " ..."


def load_lab():
    spec = importlib.util.spec_from_file_location("identity_lab", LAB)
    module = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(module)
    return module


def arguments(name, directory, log):
    """Return the calls that we make on a whole directory."""
    top = directory["top"]
    if name == "members":
        return [(directory, o["name"]) for o in directory["objects"]
                if o["kind"] == "group"]
    if name in ("shortest_paths", "single_cuts"):
        staff = [o["name"] for o in directory["objects"]
                 if o.get("role") == "staff"]
        return [(directory, n, top) for n in [directory["start"], *staff]]
    return [(directory,)] if name == "risky_services" else [(directory, log)]


def check(name, seed):
    """Return None if the function follows all rules, or a reason."""
    try:
        function = getattr(load_lab(), name, None)
    except (Exception, SystemExit) as error:
        return f"your file does not load: {error!r:.110}"
    if not callable(function):
        return f"your file has no function {name}"
    for rule, args, wanted in CASES[name]:
        why = try_one(name, function, args, wanted)
        if why:
            return why if why == "to do" else f"{why}\n    rule: {rule}"
    for number in (*OTHERS, seed):
        directory, log = world.build(number)
        for args in arguments(name, directory, log):
            why = try_one(name, function, args, getattr(truth, name)(*args))
            if why and number == seed:
                return "right elsewhere, but not on your own directory"
            if why:
                asked = args[1] if isinstance(args[-1], str) else "all"
                return (f"{why}\n    in the directory with the number "
                        f"{number}, asked for {asked}")
    return None


def limit_memory():
    """A path that runs in a circle must not fill the whole computer."""
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (2**30, 2**30))
    except (ImportError, ValueError, OSError):
        pass                                # Windows: the clock is enough


def judge_functions(seed):
    """Run each function in a process of its own, with a time limit."""
    running = {name: subprocess.Popen(
        [sys.executable, "-m", "identity.mark", "--check", name, str(seed)],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        for name in CASES}
    results, end = {}, time.monotonic() + SECONDS     # one clock for all
    for name, process in running.items():
        try:
            out, _ = process.communicate(
                timeout=max(0.1, end - time.monotonic()))
            results[name] = json.loads(out.splitlines()[-1])
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            results[name] = ("no result in time. Do you walk in a circle, "
                             "or try every path?")
        except (ValueError, IndexError):
            results[name] = "your code ended the program"
    return results


def read_answers(path):
    """Read ANSWERS and REPAIR without running the file."""
    found = {}
    for node in ast.parse(path.read_text()).body:
        if isinstance(node, ast.Assign) and isinstance(
                node.targets[0], ast.Name):
            found[node.targets[0].id] = ast.literal_eval(node.value)
    return found.get("ANSWERS", {}), found.get("REPAIR", [])


def judge_answers(given, right, empty="to do"):
    """Return [(name, won, remark)] for the questions."""
    rows = []
    for name, wanted in right.items():
        value = given.get(name)
        if name == "free_cut":
            won = isinstance(value, (list, tuple)) and tuple(value) in wanted
        else:
            won = type(value) is type(wanted) and value == wanted
        rows.append((name, won, "" if won else empty if value is None
                     else "not yet: " + HINTS[name]))
    return rows


def main(args):
    if args[:1] == ["--check"]:
        limit_memory()
        print("\n" + json.dumps(check(args[1], int(args[2]))))
        return 0
    if args:
        print(__doc__)
        return 2
    if not (PLACE / "case.txt").exists() or not LAB.exists():
        print("There is no company yet. First: python3 -m identity.new")
        return 2
    number, *version = (PLACE / "case.txt").read_text().split() or [""]
    if not number.isdecimal() or version not in ([], [str(world.VERSION)]):
        print("case.txt is damaged, or this company is from another version "
              f"of the generator. This one is version {world.VERSION}.")
        return 2
    seed = int(number)
    directory, log = world.build(seed)
    rows = [(name, why is None, why or "")
            for name, why in judge_functions(seed).items()]
    empty = "to do"
    try:
        given, repair = read_answers(PLACE / "answers.py")
        if not isinstance(given, dict):
            raise ValueError("ANSWERS is not a dictionary")
    except (OSError, SyntaxError, ValueError) as error:
        empty = f"answers.py cannot be read: {error}"
        given, repair = {}, []
    rows += judge_answers(given, world.answers(directory, log), empty)
    why = truth.judge_repair(directory, repair) if repair else empty
    rows.append(("repair", why is None, why or ""))
    for name, won, remark in rows:
        print(f"  {name:16} {'won' if won else 'open':5} {remark}".rstrip())
    points = sum(won for _, won, _ in rows)
    print(f"Points: {points} of {len(rows)}")
    if points == len(rows):
        print("Now write half a page for the owner: which path was open, "
              "what you changed, and what is still weak.")
    return 0 if points == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
