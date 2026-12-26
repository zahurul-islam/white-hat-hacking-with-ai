"""Chapter 11, first challenge: see through a renamed import."""
import ast
from solutions.ch11 import DANGER, screen


def real_names(tree):
    """Map each local name to the full name it stands for."""
    names = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                if item.asname:
                    names[item.asname] = item.name
        elif isinstance(node, ast.ImportFrom):
            for item in node.names:
                full = f"{node.module}.{item.name}"
                names[item.asname or item.name] = full
    return names


def screen_more(code):
    """screen, plus dangerous functions under another name."""
    found = screen(code)
    if found == ["not valid Python"]:
        return found
    tree = ast.parse(code)
    names = real_names(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            called = ast.unparse(node.func)
            first, dot, rest = called.partition(".")
            full = names.get(first, first) + dot + rest
            if full in DANGER and called not in DANGER:
                found.append(f"line {node.lineno}: {called} is {full}")
    return found


def test():
    code = "from os import system as say\nsay('ls')\n"
    assert screen(code) == []
    assert screen_more(code) == ["line 2: say is os.system"]
    code = "import os as o\no.system('ls')\n"
    assert screen_more(code) == ["line 2: o.system is os.system"]
    assert screen_more("import json\njson.loads('1')\n") == []
    # Still blind here, which is why the box is needed as well.
    assert screen_more("import os\ngetattr(os, 'sys' + 'tem')('ls')") == []
