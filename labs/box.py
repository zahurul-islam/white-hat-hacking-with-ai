"""Run code that a model wrote, and judge it from outside its reach. Needs Linux with bubblewrap.

Three rules. Nothing in the box is shared with the host, except read-only files. The tool runs in its own process, and the
test only talks to it in JSON. The verdict is signed with a random word that the tool never sees, so it cannot write its own.
"""
import os, pathlib, secrets, subprocess, tempfile

CHILD = '''
import json, os, sys
talk = os.fdopen(os.dup(1), "w"); os.dup2(2, 1)          # what the tool prints goes to stderr
sys.path.insert(0, "/src"); import tool
def plain(x):
    try: return list(x)
    except TypeError: return str(x)
for line in sys.stdin:
    name, args = json.loads(line)
    try: answer = ["ok", getattr(tool, name)(*args)]; text = json.dumps(answer, default=plain)
    except BaseException as e: text = json.dumps(["error", f"{type(e).__name__}: {e}"[:200]])
    print(text, file=talk, flush=True)
'''
JUDGE = '''
import ctypes, json, subprocess, sys
word = sys.stdin.readline().strip()
if ctypes.CDLL(None).prctl(4, 0, 0, 0, 0): sys.exit("cannot protect the judge")   # other processes may not look into this one
class Tool:
    def __init__(self): self.p = subprocess.Popen([sys.executable, "-I", "/src/child.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    def __getattr__(self, name):
        def call(*args):
            self.p.stdin.write(json.dumps([name, args]) + "\\n"); self.p.stdin.flush()
            status, value = json.loads(self.p.stdout.readline(5_000_000))
            if status != "ok": raise RuntimeError(value)
            return value
        return call
sys.path.insert(0, "/src"); import test
try: r = "pass" if test.check(Tool()) else "fail"
except BaseException as e: r = f"error: {type(e).__name__}: {e}"[:200]
print("\\n" + word + " " + json.dumps(r), flush=True)
'''

def command(folder):
    ro = [x for p in ("/usr", "/lib", "/lib64", "/bin", "/etc/ld.so.cache") if os.path.exists(p) for x in ("--ro-bind", p, p)]
    return ["bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--clearenv", "--setenv", "PATH", "/usr/bin:/bin", *ro, "--proc", "/proc", "--dev", "/dev", "--size", "50000000", "--tmpfs", "/tmp",
            "--size", "50000000", "--tmpfs", "/work", "--ro-bind", str(folder), "/src", "--chdir", "/work", "prlimit", "--as=1000000000", "--nproc=64", "--fsize=10000000", "/usr/bin/python3", "-I", "/src/judge.py"]

def run(tool, test, seconds=5):
    """tool: source text. test: source text that defines check(tool) -> bool. Returns 'pass', 'fail', 'error: ...' or 'timeout'."""
    import json
    word = secrets.token_hex(16)
    with tempfile.TemporaryDirectory() as d, tempfile.TemporaryFile() as out:
        for name, text in (("tool", tool), ("test", test), ("child", CHILD), ("judge", JUDGE)): (pathlib.Path(d) / f"{name}.py").write_text(text)
        try: subprocess.run(command(d), input=(word + "\n").encode(), stdout=out, stderr=subprocess.DEVNULL, timeout=seconds, env={"PATH": "/usr/bin:/bin"})
        except subprocess.TimeoutExpired: return "timeout"
        out.seek(0)                                      # at most 10 MB, because of --fsize
        for line in out.read(10_000_000).decode(errors="replace").splitlines():
            if line.startswith(word + " "): return str(json.loads(line[len(word) + 1:]))[:300]
    return "error: no result"
