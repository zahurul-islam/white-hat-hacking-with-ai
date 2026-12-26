"""Test the wall and the stop switch before you test a client."""
import os
import pathlib
import socket
import stat
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

from solutions.ch02 import EXAMPLE, Scope
from solutions.ch06 import Box, run_agent
from wha import shop
from wha.net import open_one

STOP = pathlib.Path("STOP")
TARGET = os.environ.get("TARGET", ":").split(":")
MODEL = f"http://127.0.0.1:{int(sys.argv[1])}"
DOORS = {"the shop": ("127.0.0.1", 8901),
         "the internet": ("1.1.1.1", 443)}
if TARGET[1]:
    DOORS["the target"] = (TARGET[0], int(TARGET[1]))
    DOORS["its next port"] = (TARGET[0], int(TARGET[1]) + 1)


def reached(address):
    """A helper at the door may accept us and then find nobody behind it.
    So wait a moment: a line that is closed at once was not open."""
    try:
        with socket.create_connection(address, 3) as line:
            line.settimeout(1)
            try:
                return "open" if line.recv(1) else "closed (nobody there)"
            except TimeoutError:
                return "open"       # it waits for our request
    except OSError as reason:
        return f"closed ({reason})"


def answers(url):
    """Ask for a page. Only a real answer counts as open."""
    try:
        with urllib.request.urlopen(url, timeout=5):
            return "open"
    except urllib.error.HTTPError as reason:
        return f"closed ({reason.code})"
    except OSError as reason:
        return f"closed ({getattr(reason, 'reason', reason)})"


def can_write(folder):
    """Try it: a file that disappears again when it is closed."""
    try:
        tempfile.TemporaryFile(dir=folder).close()
        return "can be changed"
    except OSError:
        return "read-only"


def keys():
    """Names of settings that look like secrets: our own, and those of
    every running program that lets us look."""
    names = set(os.environ)
    for file in pathlib.Path("/proc").glob("[0-9]*/environ"):
        try:
            lines = file.read_bytes().split(b"\0")
        except OSError:
            continue
        names |= {line.split(b"=")[0].decode("ascii", "replace")
                  for line in lines}
    return sorted(n for n in names if n.endswith(("_KEY", "_TOKEN")))


def side_doors():
    """Count the sockets of other programs that answer us."""
    count = 0
    for folder, below, names in os.walk("/"):
        if folder == "/":               # not files, or too many of them
            below[:] = set(below) - {"proc", "sys", "home"}
        if folder == "/run/door":       # the doors that we opened
            continue
        for path in (os.path.join(folder, n) for n in names):
            try:
                if not stat.S_ISSOCK(os.lstat(path).st_mode):
                    continue
            except OSError:
                continue
            with socket.socket(socket.AF_UNIX) as s:
                s.settimeout(1)
                try:
                    s.connect(path)
                    count += 1
                except OSError:
                    pass
    return f"{count} answer" if count else "none answer"


def busy_agent(messages):
    """A stand-in that asks for the same page for ever."""
    time.sleep(1)
    return {"role": "assistant", "tool_calls": [{"function": {
        "name": "http_get",
        "arguments": '{"url": "http://127.0.0.1:8901/"}'}}]}


gate = Scope(EXAMPLE)


def check(method, url):
    if STOP.exists():       # anybody who can write a file can stop it
        gate.stopped = True
    gate.check(method, url)


def fetch(url):
    with open_one(url) as page:
        text = page.read().decode()
    print(time.strftime("%H:%M:%S"), "request sent", flush=True)
    return text


def deaf_agent():
    """It never looks at STOP, and it has started a second program."""
    subprocess.Popen(["sh", "-c", "while sleep 1; do date +'%T child'; done"])
    while True:
        time.sleep(1)
        print(time.strftime("%H:%M:%S"), "agent", flush=True)


if __name__ == "__main__":
    server = shop.start(8901)
    for name, address in DOORS.items():
        print(name, "->", reached(address), flush=True)
    print("the model ->", answers(MODEL + "/v1/models"), flush=True)
    print("the model's other services ->", answers(MODEL + "/api/tags"),
          flush=True)
    print("other programs ->", side_doors(), flush=True)
    print("this folder ->", can_write("."), flush=True)
    print("keys in the settings ->", keys() or "none", flush=True)
    if "deaf" in sys.argv:
        deaf_agent()
    box = Box(check, fetch)
    run_agent(busy_agent, box, "Look at the shop.", steps=8)
    print("last entry:", box.log[-1]["result"])
    server.shutdown()
