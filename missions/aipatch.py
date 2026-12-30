"""Let a model write the repair, and let the hidden attacks judge it.

    LLM=ollama python3 -m missions.aipatch 4      one mission
    LLM=ollama python3 -m missions.aipatch        all twelve
    python3 -m missions.aipatch --file my.py 4    judge a file you have

The prompt holds the program of the mission and the rules of its brief.
With LLM=openrouter or LLM=deepseek they go to that service.

Needs Linux and bubblewrap, because code that a model wrote runs in a
closed box: no network, no home folder, and of this folder only the
program of the mission and common.py. The hidden attacks run in a second
box. The two boxes exchange only the arguments and answers of the calls,
as plain data. So the repair cannot read the attacks, the answers or your
own work. It still sees each call, and a program could answer the test
and not the task. Read every repair that passes before you believe it.
"""
import argparse
import functools
import importlib
import inspect
import os
import pathlib
import re
import shutil
import subprocess
import sys

from missions.mark import ALL
from wha.llm import ModelError, ask, settings

ROOT = pathlib.Path(__file__).resolve().parent.parent
PYTHON = "/usr/bin/python3"
# Even bwrap gets no settings of ours: a program in the box can read those
# of bwrap in /proc, and they may hold a key.
BARE = {"PATH": "/usr/bin:/bin"}
SHARED = ("__init__.py", "common.py", "bridge.py")
JUDGE = SHARED + ("mark.py", "hidden/__init__.py", "hidden/checks.py",
                  *(f"m{n:02}.py" for n in ALL))
START = ("import sys; sys.path.insert(0, '/repo'); "
         "from missions import bridge; bridge.%s(sys.argv[1:])")


def fixtures(number):
    """The files that the box of the repair may see."""
    return SHARED + (f"m{number:02}.py",)


def box(files, *command):
    """The command line of a closed box that sees only these files."""
    line = ["bwrap", "--unshare-all", "--die-with-parent", "--clearenv",
            "--new-session", "--proc", "/proc", "--dev", "/dev",
            "--size", "50000000", "--tmpfs", "/tmp", "--chdir", "/tmp"]
    for path in ("/usr", "/lib", "/lib64", "/bin"):
        if pathlib.Path(path).exists():
            line += ["--ro-bind", path, path]
    for name in files:
        line += ["--ro-bind", str(ROOT / "missions" / name),
                 f"/repo/missions/{name}"]
    return line + ["prlimit", "--as=1000000000", "--nproc=64",
                   "--fsize=1000000", PYTHON, "-I", "-B", "-c", *command]


@functools.cache
def prepare():
    """Check everything that the judge needs, before a model is asked."""
    missing = [x for x in ("bwrap", "prlimit", PYTHON) if not shutil.which(x)]
    missing += [f"missions/{x}" for x in JUDGE
                if not (ROOT / "missions" / x).is_file()]
    if missing:
        raise SystemExit(
            f"Missing: {', '.join(missing)}. This program needs Linux, "
            "bubblewrap (bwrap) and prlimit. Read "
            "missions/results/aipatch.txt instead.")
    for files, module in ((JUDGE, "missions.hidden.checks"),
                          (fixtures(1), "missions.m01")):
        test = subprocess.run(
            box(files, "import sys; sys.path.insert(0, '/repo'); "
                f"import {module}, missions.bridge"),
            capture_output=True, text=True, timeout=60, env=BARE)
        if test.returncode:
            raise SystemExit("The closed box does not start:\n"
                             + test.stderr.strip()[-500:])


def judge(number, code, seconds=60):
    """Run the repair in one box and the hidden attacks in another."""
    prepare()
    to_repair, from_judge = os.pipe()
    to_judge, from_repair = os.pipe()
    started = []
    try:
        repair = subprocess.Popen(
            box(fixtures(number), START % "serve", str(number)),
            stdin=to_repair, stdout=from_repair, stderr=subprocess.DEVNULL,
            env=BARE)
        started.append(repair)
        marker = subprocess.Popen(
            box(JUDGE, START % "judge", str(number), str(from_judge),
                str(to_judge)),
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, env=BARE,
            pass_fds=(from_judge, to_judge))
        started.append(marker)
        for end in (to_repair, from_judge, to_judge, from_repair):
            os.close(end)
        out, err = marker.communicate(code, timeout=seconds)
    except subprocess.TimeoutExpired:
        return False, "too slow"
    finally:
        for process in started:
            process.kill()
            process.wait()
            for pipe in (process.stdin, process.stdout, process.stderr):
                if pipe:
                    pipe.close()
    lines = out.strip().splitlines()
    word, _, remark = (lines[-1] if lines else "").partition(" ")
    if word not in ("WON", "OPEN"):
        return False, (err.strip().splitlines() or ["?"])[-1][:110]
    return word == "WON", remark


def question(number):
    """The task with the rules of the brief, without hints or answers."""
    mission = importlib.import_module(f"missions.m{number:02}")
    source = inspect.getsource(mission)
    brief = (ROOT / f"missions/briefs/m{number:02}.md").read_text()
    rules = brief.split("all of this is true:")[1].split("## ")[0].strip()
    return (f"This Python module has a security flaw in the function(s) "
            f"{', '.join(mission.FIX)}.\n\n```python\n{source}```\n\n"
            f"Repair the function(s) so that all of this is true:\n{rules}"
            "\n\nStop the whole class of attack, not one example. Keep the "
            "names and arguments. Answer with one Python code block that holds "
            "the imports and the repaired function(s) only. You may import "
            f"from missions.m{number:02} and missions.common.")


def code_of(answer):
    """The last code block in an answer, or the whole answer."""
    blocks = re.findall(r"```(?:python)?\s*\n(.*?)```", answer, re.S)
    return blocks[-1] if blocks else answer


def main():
    p = argparse.ArgumentParser(description="A model writes the repair.")
    p.add_argument("number", type=int, nargs="?", choices=ALL,
                   metavar="number", help="mission number, 1-12")
    p.add_argument("--file", help="judge this file, ask no model")
    p.add_argument("--show", action="store_true", help="print the repair")
    a = p.parse_args()
    if a.file and not a.number:
        p.error("--file needs a mission number")
    numbers, won = [a.number] if a.number else ALL, 0
    prepare()
    try:
        if not a.file:
            print("model:", settings()[1])
        for n in numbers:
            code = pathlib.Path(a.file).read_text() if a.file else code_of(
                ask(question(n), "You are a careful security engineer.",
                    max_tokens=3000, temperature=0))
            good, remark = judge(n, code)
            won += good
            print(f"Mission {n}: {'won ' if good else 'open'} {remark}",
                  flush=True)
            if a.show:
                print(code)
    except ModelError as problem:
        print("PROBLEM:", problem)
        return 1
    print(f"repairs that hold: {won} of {len(numbers)}")


if __name__ == "__main__":
    sys.exit(main())
