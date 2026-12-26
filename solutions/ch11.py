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
    found = []
    try:
        for node in ast.walk(ast.parse(code)):
            if isinstance(node, ast.Call):
                name = ast.unparse(node.func)
                if name in DANGER:
                    found.append(f"line {node.lineno}: {name}")
                for option in node.keywords:
                    value = ast.unparse(option.value)
                    if option.arg == "shell" and value != "False":
                        found.append(
                            f"line {node.lineno}: shell=True")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        return ["not valid Python"]
    return found


# === STEP 2: Find packages nobody approved ===
def unknown_packages(code, approved=()):
    """Imported packages that are neither built in nor approved."""
    names = set()
    for node in ast.walk(ast.parse(code)):
        if isinstance(node, ast.Import):
            names |= {x.name.split(".")[0] for x in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "(local)").split(".")[0])
    return sorted(names - sys.stdlib_module_names - set(approved))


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
    root = os.environ.get("SYSTEMROOT", "")     # for Windows
    mark = secrets.token_hex(8)
    job = json.dumps({"code": code, "name": name, "args": args,
                      "mark": mark})
    with tempfile.TemporaryDirectory() as folder:
        try:
            done = subprocess.run(
                [sys.executable, "-I", "-c", RUNNER], input=job,
                capture_output=True, text=True, timeout=seconds,
                errors="replace", cwd=folder,
                env={"SYSTEMROOT": root})
        except subprocess.TimeoutExpired:
            return "timeout", None
    if done.returncode:
        lines = done.stderr.strip().splitlines() or ["no message"]
        return "error", lines[-1]
    answers = [line for line in done.stdout.splitlines()
               if line.startswith(mark)]
    try:
        return "ok", json.loads(answers[-1][len(mark):])
    except (IndexError, ValueError, RecursionError):
        return "error", "no answer"


# === STEP 4: Accept or refuse ===
def accept(code, name, works, attacks, run=run_alone, approved=()):
    """Return the list of reasons to refuse. Empty means accepted.

    works is a list of (args, expected). attacks is a list of
    (args, safe), where safe(status, value) is True if all is well.
    """
    reasons = screen(code)
    if not reasons:
        packages = unknown_packages(code, approved)
        reasons = [f"unapproved package: {p}" for p in packages]
    if reasons:
        return reasons
    for args, expected in works:
        if run(code, name, args) != ("ok", expected):
            reasons.append(f"wrong answer for {args}")
    for args, safe in attacks:
        try:
            fine = safe(*run(code, name, args))
        except Exception:
            fine = False
        if not fine:
            reasons.append(f"unsafe with {args}")
    return reasons


# === STEP 5: Send it back with reasons ===
def improve(write, check, rounds=3):
    """Ask for a tool until it is accepted. Return (code, history).

    write(reasons) returns code. check(code) returns the reasons to
    refuse it. The code is None if no version was accepted.
    """
    reasons, history = [], []
    for _ in range(rounds):
        code = write(reasons)
        reasons = check(code)
        history.append(reasons)
        if not reasons:
            return code, history
    return None, history
