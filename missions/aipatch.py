"""Let a model write the repair, and let the hidden attacks judge it.

    LLM=ollama python3 -m missions.aipatch 4      one mission
    LLM=ollama python3 -m missions.aipatch        all twelve
    python3 -m missions.aipatch --file my.py 4    judge a file you have

Needs Linux and bubblewrap, because code that a model wrote runs in a
closed box: no network, no home folder, and this folder only to read.
The box shares its process with the judge, so a program that wants to
cheat could. It protects your computer, not the score. Read every repair
that passes before you believe it.
"""
import argparse
import importlib
import inspect
import pathlib
import re
import shutil
import subprocess
import sys

from missions.mark import ALL
from wha.llm import ModelError, ask, settings

ROOT = pathlib.Path(__file__).resolve().parent.parent
JUDGE = """
import sys, types
sys.path.insert(0, "/repo")
import importlib
from missions.mark import blue
number = int(sys.argv[1])
work = types.ModuleType("work")
try:
    exec(compile(sys.stdin.read(), "repair", "exec"), work.__dict__)
    good, remark = blue(
        number, importlib.import_module(f"missions.m{number:02}"), work)
except BaseException as error:
    good, remark = False, f"does not run: {error!r}"[:110]
print("WON" if good else "OPEN", remark)
"""


def judge(number, code, seconds=60):
    """Run the hidden attacks on the code inside a closed box."""
    if not shutil.which("bwrap"):
        raise SystemExit("This program needs bubblewrap (bwrap) on Linux. "
                         "Read missions/results/aipatch.txt instead.")
    box = ["bwrap", "--unshare-all", "--die-with-parent", "--clearenv",
           "--new-session", "--proc", "/proc", "--dev", "/dev",
           "--size", "50000000", "--tmpfs", "/tmp",
           "--ro-bind", str(ROOT), "/repo", "--chdir", "/tmp"]
    for path in ("/usr", "/lib", "/lib64", "/bin"):
        if pathlib.Path(path).exists():
            box += ["--ro-bind", path, path]
    limits = ["prlimit", "--as=1000000000", "--nproc=64", "--fsize=1000000"]
    try:
        done = subprocess.run(
            box + limits + ["/usr/bin/python3", "-I", "-B", "-c", JUDGE,
                            str(number)],
            input=code, capture_output=True, text=True, timeout=seconds)
    except subprocess.TimeoutExpired:
        return False, "too slow"
    lines = done.stdout.strip().splitlines()
    word, _, remark = (lines[-1] if lines else "").partition(" ")
    if word not in ("WON", "OPEN"):
        return False, (done.stderr.strip().splitlines() or ["?"])[-1][:110]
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
