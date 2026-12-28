"""Runs your proofs, one finding after another, in a program of its own.

The marker starts it. It learns only the two ports of a fresh site. It is
not told which version of the site is behind them. Reading this file gives
nothing away.
"""
import importlib.util
import io
import json
import os
import pathlib
import sys
import traceback

from range.client import Client

MOST_REQUESTS = 200             # in one run of one proof
FIELDS = ("title", "kind", "place", "severity", "reason")
HERE = pathlib.Path(__file__).resolve().parent
CLOSED = {"range." + name for name in ("app", "checks", "mark", "host")}
RULE_SOURCE = ("rule: a proof works from outside. Yours opened or loaded the "
               "program itself")
RULE_PLACE = ("rule: a proof talks to the site through the client. Yours "
              "opened a connection to another place")
RULE_MANY = f"rule: more than {MOST_REQUESTS} requests in one run"
RULE_START = "rule: a proof starts no other program"


def make_guard():
    """Python tells the guard about sensitive actions. It notes the first.

    Its notes live inside this function, so that a proof does not change
    them by accident or with one line.
    """
    port, sent, broken = None, 0, ""

    def stop(rule):
        nonlocal broken
        broken = broken or rule
        raise PermissionError(rule)

    def guard(event, args):
        nonlocal sent
        if event == "import" and args[0] in CLOSED:
            stop(RULE_SOURCE)
        elif event == "open" and isinstance(args[0], (str, os.PathLike)):
            path = pathlib.Path(os.path.abspath(args[0]))
            if path.name.split(".")[0] in ("app", "checks") and (
                    HERE in path.parents or path.parent.name == "range"):
                stop(RULE_SOURCE)
        elif event == "socket.connect":
            if args[1][:2] != ("127.0.0.1", port):
                stop(RULE_PLACE)
            sent += 1
            if sent > MOST_REQUESTS:
                stop(RULE_MANY)
        elif event in ("socket.bind", "socket.sendto"):
            stop(RULE_PLACE)
        elif event in ("subprocess.Popen", "os.system", "os.fork", "os.exec",
                       "os.posix_spawn", "os.spawn", "pty.spawn"):
            stop(RULE_START)

    def begin(new_port):
        nonlocal port, sent
        port, sent = new_port, 0

    return guard, begin, lambda: broken


def load(path):
    """Load the findings of the reader. Return the list."""
    spec = importlib.util.spec_from_file_location("my_findings", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    found = getattr(module, "FINDINGS", None)
    if not isinstance(found, list):
        raise TypeError("FINDINGS must be a list")
    return found


def place_of(error, path):
    """The line in the file of the reader where an error happened."""
    lines = [f.lineno for f in traceback.extract_tb(error.__traceback__)
             if f.filename == path]
    return f", line {lines[-1]}" if lines else ""


def ask(finding, ports, path, begin, broken, history=None):
    """Run a proof once on a fresh site."""
    said, error = None, ""
    begin(ports[0])
    try:
        said = finding["proof"](Client(*ports, history))
        if said not in (True, False, None):
            error, said = f"the proof must return True or False, not {said!r}"\
                          [:120], None
    except (Exception, SystemExit) as problem:
        error = f"{problem!r}"[:120] + place_of(problem, path)
    return {"said": said is True, "error": error, "rule": broken()}


def main():
    path, number = sys.argv[1], int(sys.argv[2])
    out, sys.stdout = sys.stdout, io.StringIO()
    show = sys.argv[3:] == ["show"]

    def write(data):
        print(json.dumps(data), file=out, flush=True)

    guard, begin, broken = make_guard()
    sys.addaudithook(guard)
    try:
        found = load(path)
    except (Exception, SystemExit) as problem:
        return write({"error": f"{problem!r}{place_of(problem, path)}"})
    if number < 0:
        return write([{f: str(x.get(f, "")) if isinstance(x, dict) else ""
                       for f in FIELDS}
                      | {"ready": isinstance(x, dict)
                         and callable(x.get("proof"))} for x in found])
    write("loaded")
    for line in sys.stdin:
        history = []
        reply = ask(found[number], json.loads(line), path, begin, broken,
                    history)
        if show:
            reply["history"] = [[m, p, b, a.status, a.text]
                                for m, p, b, a in history]
            reply["printed"] = sys.stdout.getvalue()
        write(reply)


if __name__ == "__main__":
    main()
