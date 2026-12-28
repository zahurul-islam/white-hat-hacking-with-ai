"""Chapter 11: a gate for tools that an agent has written."""
import ast
import json
import os
import secrets
import subprocess
import sys
import tempfile

DANGER = {"eval", "exec", "compile", "__import__", "os.system",
          "os.popen", "pickle.loads", "pickle.load"}


# === STEP 1: Read the code before it runs ===
def screen(code):
    """List the risky calls in a tool, without running it."""
    # TODO: parse the code. For each call, get its name with
    # ast.unparse(node.func). Report names in DANGER as 'line 2:
    # eval', and any shell= whose value is not the word False as
    # 'line 2: shell=True'. If the code cannot be read, return ['not
    # valid Python']. Strange code can raise SyntaxError, ValueError,
    # MemoryError or RecursionError.
    raise NotImplementedError("step 1")


# === STEP 2: Find packages nobody approved ===
def unknown_packages(code, approved=()):
    """Imported packages that are neither built in nor approved."""
    # TODO: collect the first part of each imported name. An import
    # without a module name, such as 'from . import x', counts as
    # '(local)'. Leave out sys.stdlib_module_names and the approved
    # list. Return the rest sorted.
    raise NotImplementedError("step 2")


# === STEP 3: Run it somewhere else ===
RUNNER = """
import json, sys
job = json.load(sys.stdin)
space = {}
exec(job["code"], space)
value = space[job["name"]](*job["args"])
print("\\n" + job["mark"] + json.dumps(value))
"""


def run_alone(code, name, args, seconds=2):
    """Call one function in a separate process."""
    # TODO: start sys.executable with -I, -c and RUNNER in an empty
    # folder, with an empty environment and a time limit. (Windows
    # needs SYSTEMROOT in it.) Send the job as JSON with the keys
    # code, name, args and mark, a new random word. The answer is the
    # last line that begins with the mark. Return ('ok', value),
    # ('error', last line of stderr) or ('timeout', None). Without an
    # answer and without a text in stderr, return ('error', 'no
    # answer').
    raise NotImplementedError("step 3")


# === STEP 4: Accept or refuse ===
def accept(code, name, works, attacks, run=run_alone, approved=()):
    """Return the list of reasons to refuse. Empty means accepted.

    works is a list of (args, expected). attacks is a list of
    (args, safe), where safe(status, value) is True if all is well.
    """
    # TODO: return the findings of screen() if there are any. Then
    # return 'unapproved package: NAME' for each unknown package.
    # Only after that run the tool. Report 'wrong answer for ARGS'
    # for a normal case and 'unsafe with ARGS' for an attack. If safe
    # itself fails, count that as unsafe.
    raise NotImplementedError("step 4")


# === STEP 5: Send it back with reasons ===
def improve(write, check, rounds=3):
    """Ask for a tool until it is accepted. Return (code, history).

    write(reasons) returns code. check(code) returns the reasons to
    refuse it. The code is None if no version was accepted.
    """
    # TODO: call write with an empty list first, and later with the
    # reasons of the round before. Put the reasons of each round in
    # history, also the empty list of a success. Give up after the
    # allowed number of rounds.
    raise NotImplementedError("step 5")
