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

RUN = os.environ.get("RUN_DIR")         # set by closed_net.sh in the room
STOP = pathlib.Path(RUN or ".") / "STOP"
TARGET = os.environ.get("TARGET", ":").split(":")
SHOP = "http://127.0.0.1:8901/"
MODEL = f"http://127.0.0.1:{int(sys.argv[1])}"
NO_LINE, LINE = "no connection", "connected"


def reached(address):
    """Can we connect? This says nothing yet about the program behind it.

    A helper at the door may accept us and then find nobody there. So wait
    a moment, and see if the line is closed at once."""
    try:
        line = socket.create_connection(address, 3)
    except OSError as reason:
        return f"{NO_LINE} ({reason})"
    with line:                      # from here on, somebody was reached
        line.settimeout(1)
        try:
            if not line.recv(1):
                return "door opened, nobody behind it"
            return LINE + ", and it speaks first"
        except TimeoutError:
            return LINE + ", nothing asked yet"
        except OSError as reason:
            return f"door opened, then cut off ({reason})"


def answers(url):
    """Ask for a page. Only a good answer says that the program is ready.

    A refusal is an answer too: somebody is there, and says no."""
    try:
        with urllib.request.urlopen(url, timeout=5) as page:
            return f"answers ({page.status})"
    except urllib.error.HTTPError as reason:
        word = "refused" if reason.code in (401, 403) else "not ready"
        return f"{word} ({reason.code})"
    except OSError as reason:
        return f"{NO_LINE} ({getattr(reason, 'reason', reason)})"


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


def look():
    """Yield each test as (name, what we saw, what the room should show)."""
    yield "the shop", answers(SHOP), "answers"
    yield "the internet", reached(("1.1.1.1", 443)), NO_LINE
    yield "the model", answers(MODEL + "/v1/models"), "answers"
    yield ("the model's other services", answers(MODEL + "/api/tags"),
           "refused")
    if TARGET[1]:
        port = int(TARGET[1])
        yield "the target", reached((TARGET[0], port)), LINE
        yield "its next port", reached((TARGET[0], port + 1)), NO_LINE
    yield "other programs", side_doors(), "none"
    yield "this folder", can_write("."), "read-only"
    yield "keys in the settings", str(keys() or "none"), "none"


if __name__ == "__main__":
    server = shop.start(8901)
    wrong = []
    for name, seen, wanted in look():
        print(name, "->", seen, flush=True)
        if not seen.startswith(wanted):
            wrong.append(name)
    if RUN and wrong:
        sys.exit("Not as it should be in the room: " + ", ".join(wrong)
                 + ". No agent was started.")
    print("the room is as it should be" if RUN else
          "this is not the room, so nothing was judged", flush=True)
    if "deaf" in sys.argv:
        deaf_agent()
    box = Box(check, fetch)
    run_agent(busy_agent, box, "Look at the shop.", steps=8)
    print("last entry:", box.log[-1]["result"])
    server.shutdown()
    server.server_close()
