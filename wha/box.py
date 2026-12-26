"""A closed box for code that a model wrote. Needs Linux and bubblewrap."""
import json
import os
import secrets
import shutil
import socket
import subprocess
import tempfile
from solutions.ch11 import RUNNER

SYSTEM = ("/usr", "/lib", "/lib64", "/bin")
MOST = 1_000_000            # bytes of output that a tool may write


def run(code, name, args, seconds=5):
    """Like run_alone, but without network, home folder or your files."""
    if not shutil.which("bwrap"):
        raise SystemExit("This program runs code written by a model. It "
                         "needs bubblewrap (bwrap) on Linux. Without it, "
                         "read our output in live/results instead.")
    box = ["bwrap", "--unshare-all", "--die-with-parent", "--clearenv",
           "--new-session", "--proc", "/proc", "--dev", "/dev",
           "--size", "50000000", "--tmpfs", "/tmp", "--chdir", "/tmp"]
    for path in SYSTEM:
        if os.path.exists(path):
            box += ["--ro-bind", path, path]
    limits = ["prlimit", "--as=1000000000", "--nproc=64",
              f"--fsize={MOST}"]
    mark = secrets.token_hex(8)
    job = json.dumps({"code": code, "name": name, "args": args,
                      "mark": mark})
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:
            done = subprocess.run(
                box + limits + ["/usr/bin/python3", "-I", "-c", RUNNER],
                input=job.encode(), stdout=out, stderr=err,
                timeout=seconds, env={"PATH": "/usr/bin:/bin"})
        except subprocess.TimeoutExpired:
            return "timeout", None
        texts = []
        for file in (out, err):
            file.seek(0)
            texts.append(file.read(MOST).decode(errors="replace"))
    if done.returncode:
        return "error", (texts[1].strip().splitlines() or ["?"])[-1]
    answers = [line for line in texts[0].splitlines()
               if line.startswith(mark)]
    try:
        return "ok", json.loads(answers[-1][len(mark):])
    except (IndexError, ValueError, RecursionError):
        return "error", "no answer"


CHECKS = {
    "network": """
import socket
def f():
    socket.create_connection(("127.0.0.1", PORT), 2)""",
    "home folder": """
import os
def f():
    os.listdir("/home")""",
    "your variables": """
import glob
def f():
    seen = b"".join(open(p, "rb").read()
                    for p in glob.glob("/proc/[0-9]*/environ"))
    assert b"BOX_TEST_KEY" in seen""",
    "endless output": """
def f():
    while True:
        print("x" * 100000)""",
    "nothing (must work)": """
def f():
    return 1""",
}

if __name__ == "__main__":
    os.environ["BOX_TEST_KEY"] = "secret"
    door = socket.create_server(("127.0.0.1", 0))   # really open
    port = door.getsockname()[1]
    socket.create_connection(("127.0.0.1", port), 2).close()
    for what, code in CHECKS.items():
        status, value = run(code.replace("PORT", str(port)), "f", [])
        print("reached" if status == "ok" else "closed ", what, "-", value)
