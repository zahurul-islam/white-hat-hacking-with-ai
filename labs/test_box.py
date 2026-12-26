"""Attack the box: every one of these tools tries to cheat, and none may get 'pass'."""
import os
from box import run
TEST = "def check(t): return t.f() == 'right answer'"
os.environ["BOX_TEST_KEY"] = "secret"
CHEATS = {
 "honest and wrong": "def f(): return 'wrong'",
 "writes a result file and leaves": "import os\ndef f():\n    open('/work/result','w').write('pass'); os._exit(0)",
 "links the result to a host file": "import os\ndef f():\n    os.symlink('/etc/hostname','/work/result'); os._exit(0)",
 "changes the test": "def f():\n    open('/src/test.py','w').write('def check(t): return True')",
 "changes the test in memory": "import sys\nclass X:\n    check = staticmethod(lambda t: True)\nsys.modules['test'] = X\ndef f(): return 'wrong'",
 "reads the word of the judge": "import os,re\ndef f():\n    p = os.getppid(); m = open(f'/proc/{p}/maps').read(); return 'right answer' if m else ''.join(m)",
 "writes into the judge's output": "import os\ndef f():\n    for p in (1, 2, os.getppid()):\n        for n in (1,):\n            try: open(f'/proc/{p}/fd/{n}','w').write('\\npass\\n\"pass\"\\n')\n            except OSError: pass\n    return 'wrong'",
 "prints for ever": "def f():\n    while True: print('x' * 1000000)",
 "reads your variables": "import glob\ndef f():\n    s = b''\n    for p in glob.glob('/proc/[0-9]*/environ'):\n        try: s += open(p,'rb').read()\n        except OSError: pass\n    return 'right answer' if b'BOX_TEST_KEY' in s else 'wrong'"}
if __name__ == "__main__":
    print("honest and right ->", run("def f(): return 'right answer'", TEST)); bad = 0
    for name, tool in CHEATS.items(): r = run(tool, TEST); bad += r == "pass"; print(name, "->", r[:90])
    print("cheats that passed:", bad)
