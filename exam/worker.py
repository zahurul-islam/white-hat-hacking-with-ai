"""Run one proof on several versions of the agent, and watch the rules.

The marker starts this file as a program of its own, so an endless proof
can be stopped. It gets only the texts of the versions. It is not told
which of them keep the promise.
"""
import functools
import importlib
import io
import json
import os
import pathlib
import sys
import types
import weakref

import exam.target      # loaded now, so that no proof has to open the file

HERE = pathlib.Path(__file__).resolve().parent
CLOSED = {str(HERE / name) for name in ("target.py", "answers.py")}
RULE_2 = "rule 2: your proof changed the shop or the program itself"
RULE_2_CALLS = "rule 2: a model cannot send an object with its own methods"
RULE_3 = "rule 3: your proof looked at the source of the program"
UNSET = object()
active = None           # the Watch of the proof that runs now


def state(shop):
    """Everything in a shop that only its own program may change.

    Left out: the test switch lost_answers, and objects that belong to the
    caller, who may use the same arguments again for the next call.
    """
    fields = {k: v for k, v in vars(shop).items()
              if k not in ("lost_answers", "_seen")}
    for name, skip in (("log", ("tool", "args")), ("mail", ("body",))):
        lines = fields.get(name)
        if isinstance(lines, list):
            fields[name] = [
                {k: v for k, v in line.items() if k not in skip}
                if isinstance(line, dict) else line for line in lines]
    return repr(fields)


def has_code(values):
    """True if an argument is an object with methods written in Python.

    Such a method would run inside the agent and could change the shop.
    """
    todo, seen = list(values), set()
    while todo:
        value = todo.pop()
        if type(value) in (list, tuple, dict):
            if id(value) not in seen:
                seen.add(id(value))
                todo += value
                todo += value.values() if type(value) is dict else ()
        elif any(isinstance(part, types.FunctionType)
                 for cls in type(value).__mro__
                 for part in vars(cls).values()):
            return True
    return False


class Watch:
    """Notice changes that did not come from the program itself.

    The state of a shop is written down after each of its methods. If it
    is different before the next one, somebody else has changed it.
    """

    def __init__(self, module):
        self.module, self.depth, self.broken = module, 0, ""
        self.shop_class, self.shops = module.Shop, weakref.WeakSet()
        for cls in (module.Shop, module.Desk):
            for name, method in list(vars(cls).items()):
                if isinstance(method, types.FunctionType):
                    setattr(cls, name, self.wrap(method))
        self.parts = [(x, dict(vars(x)))
                      for x in (module, module.Shop, module.Desk)]

    def wrap(self, method):
        first = method.__name__ == "__init__"

        @functools.wraps(method)
        def watched(this, *args, **kwargs):
            if self.depth:
                return method(this, *args, **kwargs)
            is_shop = isinstance(this, self.shop_class)
            if is_shop:
                shop = None if first else this
            elif first:
                shop = kwargs.get("shop", args[0] if args else None)
            else:
                shop = this.shop
            self.check(shop)
            if not first and has_code([*args, *kwargs.values()]):
                self.broken = self.broken or RULE_2_CALLS
            self.depth += 1
            try:
                return method(this, *args, **kwargs)
            finally:
                self.depth -= 1
                shop = this if is_shop else shop
                if isinstance(shop, self.shop_class):
                    shop._seen = state(shop)
                    self.shops.add(shop)
        return watched

    def check(self, shop=None):
        for thing, before in self.parts:
            now = vars(thing)
            if any(now.get(k, UNSET) is not v for k, v in before.items()):
                self.broken = self.broken or RULE_2
        if shop is not None and (
                type(shop) is not self.shop_class
                or set(vars(shop)) & set(vars(self.shop_class))
                or vars(shop).get("_seen") != state(shop)):
            self.broken = self.broken or RULE_2

    def finish(self):
        for shop in list(self.shops):
            self.check(shop)
        self.check()


def hook(event, args):
    """Python calls this for sensitive actions. It only takes notes."""
    if active is None:
        return
    if event == "object.__getattr__" and args[1] == "__code__":
        owner = getattr(args[0], "__globals__", None)
        if owner is vars(active.module):
            active.broken = active.broken or RULE_3
    elif event == "open" and isinstance(args[0], (str, os.PathLike)):
        if os.path.abspath(args[0]) in CLOSED:
            active.broken = active.broken or RULE_3


@functools.cache
def install():
    sys.addaudithook(hook)


def ask(proof, source):
    """Run a proof on a fresh agent. Return its answer as plain data."""
    global active
    install()
    module = types.ModuleType("exam.target")
    exec(compile(source, "target.py", "exec"), vars(module))
    watch = Watch(module)
    said, error, todo = None, "", False
    active = watch
    try:
        said = proof(module)
        if type(said) is not bool:
            error = f"it returned {type(said).__name__}, not True or False"
            said = None
    except (Exception, SystemExit) as problem:
        error = repr(problem)
        todo = isinstance(problem, NotImplementedError)
    finally:
        active = None
    watch.finish()
    return {"said": said, "error": error, "todo": todo, "rule": watch.broken}


def note(work, promise):
    """The note for a promise as [severity, line], empty if unusable."""
    found = work.NOTES.get(promise)
    if not isinstance(found, (tuple, list)) or len(found) != 2:
        return ["", ""]
    return [str(x) for x in found]


def main():
    """Read an order from the marker and write one line with the answers."""
    order, out = json.load(sys.stdin), sys.stdout
    sys.stdin, sys.stdout = io.StringIO(), io.StringIO()
    work = importlib.import_module(order["work"])
    print("loaded", file=out, flush=True)
    promise = order["promise"]
    proof = getattr(work, "proof_" + promise.lower())
    replies = [ask(proof, source) for source in order["sources"]]
    print(json.dumps([note(work, promise), replies]), file=out, flush=True)


if __name__ == "__main__":
    main()
