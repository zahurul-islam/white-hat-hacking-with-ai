"""The line between the box of a repair and the box of the hidden attacks.

aipatch.py uses it. Each side is a program in a closed box of its own. One
JSON object per line goes in each direction, and nothing that is read here
can run code: a pickle could, so we do not use one.
"""
import base64
import builtins
import collections
import contextlib
import importlib
import json
import os
import pathlib
import shutil
import sqlite3
import sys
import types

LIMIT = 100_000_000     # characters in one line


class Gone(BaseException):
    """The repair has ended its program, or it broke the line."""


class Handle:
    """Stands for an object of the repair that is no plain data."""

    def __init__(self, number, truth, text):
        self.number, self.truth, self.text = number, truth, text

    def __bool__(self):
        return self.truth

    def __str__(self):
        return self.text


# ---- plain data in both directions
def pack(x, special):
    """Turn a value into JSON. special(x) packs what is no plain data."""
    if x is None or type(x) in (bool, int, float, str):
        return {"v": x}
    if type(x) is bytes:
        return {"bytes": base64.b64encode(x).decode()}
    for kind in (list, tuple, set, frozenset):
        if type(x) is kind:
            return {kind.__name__: [pack(v, special) for v in x]}
    for kind in (dict, collections.OrderedDict):
        if type(x) is kind:
            return {kind.__name__: [[pack(k, special), pack(v, special)]
                                    for k, v in x.items()]}
    return special(x)


def unpack(data, special):
    """The other way. special(kind, value) builds what is no plain data."""
    (kind, value), = data.items()
    if kind == "v":
        return value
    if kind == "bytes":
        return base64.b64decode(value)
    if kind in ("list", "tuple", "set", "frozenset"):
        return getattr(builtins, kind)(unpack(v, special) for v in value)
    if kind in ("dict", "OrderedDict"):
        make = dict if kind == "dict" else collections.OrderedDict
        return make((unpack(k, special), unpack(v, special))
                    for k, v in value)
    return special(kind, value)


def send(line, data):
    line.write(json.dumps(data) + "\n")
    line.flush()


def receive(line):
    text = line.readline(LIMIT)
    if not text.endswith("\n"):
        raise Gone("the repair ended its program")
    try:
        return json.loads(text)
    except ValueError:
        raise Gone("the repair broke the line to the judge") from None


# ---- a folder, for the mission with files
def read_tree(top):
    """Every folder, file and link below top. Links are not followed."""
    found = []
    for path in sorted(top.rglob("*")):
        name = str(path.relative_to(top))
        if path.is_symlink():
            found.append([name, "link", os.readlink(path)])
        elif path.is_dir():
            found.append([name, "dir", ""])
        elif path.is_file():
            found.append([name, "file",
                          base64.b64encode(path.read_bytes()).decode()])
    return found


def write_tree(top, found):
    """Make top hold exactly this. Both sides call it inside their box."""
    top.mkdir(parents=True, exist_ok=True)
    for path in list(top.iterdir()):
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()
    for name, kind, value in found:
        path = top / name
        if ".." in pathlib.PurePath(name).parts or os.path.lexists(path) \
                or not path.parent.resolve().is_relative_to(top.resolve()):
            raise Gone("a file outside its folder")
        if kind == "link":
            os.symlink(value, path)
        elif kind == "dir":
            path.mkdir()
        else:
            path.write_bytes(base64.b64decode(value))


# ---- errors
def error_of(problem):
    """An error as plain data: the names of its classes, and its text."""
    try:
        text = str(problem)[:500]
    except Exception:
        text = ""
    return {"error": [cls.__name__ for cls in type(problem).__mro__],
            "text": text}


def error_from(data):
    """Build the nearest error that both sides know."""
    from missions.common import Refused
    for name in data["error"]:
        cls = (Refused if name == "Refused" else getattr(
            builtins, name, None) or getattr(sqlite3, name, None))
        if isinstance(cls, type) and issubclass(cls, BaseException):
            try:
                return cls(data["text"])
            except TypeError:       # it wants other arguments
                continue
    return RuntimeError(data["text"])


# ---- the side of the repair
class RemoteNet:
    """The two doors of the invented internet. The judge holds the rest."""

    def __init__(self, call):
        self._call = call

    def resolve(self, host):
        return self._call("resolve", host)

    def fetch(self, address, path):
        return self._call("fetch", address, path)


def serve(args):
    """Run the functions of the repair as the judge asks for them."""
    number = int(args[0])
    out = os.fdopen(os.dup(1), "w", encoding="utf-8")
    into = os.fdopen(os.dup(0), encoding="utf-8")
    null = os.open(os.devnull, os.O_RDWR)
    os.dup2(null, 0)                        # what the repair prints is lost
    os.dup2(null, 1)
    objects = []
    nets = collections.defaultdict(lambda: RemoteNet(back))
    bases = collections.defaultdict(lambda: sqlite3.connect(":memory:"))

    def special_out(x):
        objects.append(x)
        try:
            text = str(x)[:500]
        except Exception:
            text = "?"
        return {"handle": [len(objects) - 1, bool(x), text]}

    def back(name, *args):
        """Call a door of the net at the judge, in the middle of a call."""
        send(out, {"net": name, "args": [pack(a, special_out)
                                         for a in args]})
        reply = receive(into)
        if "error" in reply:
            raise error_from(reply)
        return unpack(reply["value"], special_in)

    def special_in(kind, value):
        if kind == "handle":
            return objects[value]
        if kind == "net":
            return nets[value]
        if kind == "db":
            number, text = value            # the same object each time,
            with contextlib.closing(sqlite3.connect(":memory:")) as copy:
                copy.executescript(text)    # with what it holds now
                copy.backup(bases[number])
            return bases[number]
        top, name, found = value            # a folder
        write_tree(pathlib.Path(top), found)
        return pathlib.Path(top) / name

    try:
        importlib.import_module(f"missions.m{number:02}")
        work = types.ModuleType("work")
        code = receive(into)["code"]
        exec(compile(code, "repair", "exec"), work.__dict__)
        send(out, {"names": [n for n, f in vars(work).items()
                             if callable(f)]})
    except BaseException as problem:
        send(out, {"error": [type(problem).__name__], "text": repr(problem)})
        return
    while True:
        try:
            order = receive(into)
        except Gone:
            return                          # the judge has finished
        guests = order["guests"]            # empty modules for mission 10
        for name in guests:
            sys.modules[name] = types.ModuleType(name)
            sys.modules[name].guest = str.upper
        try:
            given = [unpack(a, special_in) for a in order["args"]]
            value = pack(getattr(work, order["call"])(*given), special_out)
            reply = {"value": value}
        except BaseException as problem:
            reply = error_of(problem)
            given = given if "given" in locals() else []
        for name in guests:
            sys.modules.pop(name, None)
        # Changes of the arguments go back too, as in one program.
        reply["args"] = [
            {"folder": read_tree(pathlib.Path(a["folder"][0]))}
            if "folder" in a else pack(g, special_out)
            if type(g) in (list, dict, set) else None
            for a, g in zip(order["args"], given)]
        send(out, reply)


# ---- the side of the judge
class Remote:
    """Functions that look like the repair and ask the other box."""

    def __init__(self, names, code, out, into):
        self.out, self.into, self.known = out, into, []
        send(out, {"code": code})
        reply = receive(into)
        if "error" in reply:
            raise Gone(f"does not run: {reply['text']}")
        for name in reply["names"]:
            if name in names:
                setattr(self, name, lambda *args, _name=name:
                        self.call(_name, *args))

    def number(self, x):
        """The same number for the same object, as long as we run."""
        for number, old in enumerate(self.known):
            if old is x:
                return number
        self.known.append(x)
        return len(self.known) - 1

    def special_out(self, x):
        if isinstance(x, Handle):
            return {"handle": x.number}
        if isinstance(x, sqlite3.Connection):
            return {"db": [self.number(x), "\n".join(x.iterdump())]}
        if isinstance(x, pathlib.Path):     # its neighbours are visible too
            return {"folder": [str(x.parent), x.name, read_tree(x.parent)]}
        if callable(getattr(x, "resolve", None)) and hasattr(x, "fetch"):
            return {"net": self.number(x)}
        raise TypeError(f"the judge cannot send a {type(x).__name__}")

    @staticmethod
    def special_in(kind, value):
        if kind != "handle":
            raise Gone("the repair broke the line to the judge")
        number, truth, text = value
        return Handle(int(number), bool(truth), str(text))

    def get(self, data):
        try:
            return unpack(data, self.special_in)
        except (ValueError, TypeError, AttributeError, KeyError):
            raise Gone("the repair broke the line to the judge") from None

    def call(self, name, *args):
        guests = [n for n, m in list(sys.modules.items())
                  if "guest" in getattr(m, "__dict__", {})]
        order = {"call": name, "guests": guests,
                 "args": [pack(a, self.special_out) for a in args]}
        send(self.out, order)
        while True:
            reply = receive(self.into)
            if not isinstance(reply, dict):
                raise Gone("the repair broke the line to the judge")
            if "net" not in reply:
                break
            self.knock(reply, args)
        for old, sent, new in zip(args, order["args"],
                                  reply.get("args") or ()):
            if "folder" in sent and isinstance(new, dict):
                write_tree(old.parent, new["folder"])
            elif type(old) in (list, dict, set) and new != sent and new:
                new = self.get(new)
                old.clear()
                (old.extend if type(old) is list else old.update)(new)
        if "error" in reply:
            problem = error_from(reply)
            if isinstance(problem, Exception):
                raise problem
            raise Gone(f"the repair stopped: {reply['error'][0]}")
        return self.get(reply["value"])

    def knock(self, reply, args):
        """The repair uses a door of the net in the middle of a call."""
        nets = [a for a in args if hasattr(a, "fetch")]
        if not nets or reply["net"] not in ("resolve", "fetch"):
            raise Gone("the repair broke the line to the judge")
        try:
            given = [self.get(a) for a in reply["args"]]
            value = getattr(nets[0], reply["net"])(*given)
            answer = {"value": pack(value, self.special_out)}
        except Exception as problem:
            answer = error_of(problem)
        send(self.out, answer)


def judge(args):
    """Run the hidden checks of one mission. Print WON or OPEN."""
    from missions.mark import blue
    number, out, into = map(int, args)
    code = sys.stdin.read()
    try:
        mission = importlib.import_module(f"missions.m{number:02}")
        with os.fdopen(out, "w", encoding="utf-8") as writer, \
                os.fdopen(into, encoding="utf-8") as reader:
            good, remark = blue(number, mission,
                                Remote(mission.FIX, code, writer, reader))
    except BrokenPipeError:
        good, remark = False, "the repair ended its program"
    except Gone as problem:
        good, remark = False, str(problem)[:110]
    except BaseException as error:
        good, remark = False, f"does not run: {error!r}"[:110]
    print("WON" if good else "OPEN", " ".join(remark.split()))
