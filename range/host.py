"""Runs your repaired copy in a program of its own, for the repair round.

The marker starts it. For the line "fresh", it starts the site fresh on two
free ports of 127.0.0.1 and writes the ports. For the line "later", it moves
the clock of this program forward, so that a token can get old.
"""
import errno
import json
import pathlib
import sys
import threading
import time
import types


def on_free_ports(module, admin):
    """Start a site. After very many requests, ports are short for a while."""
    for _ in range(30):
        try:
            return module.start(0, 0, admin)
        except OSError as error:
            if error.errno != errno.EADDRINUSE:
                raise
        time.sleep(2)
    raise SystemExit("There is no free port now. Wait a minute and try again.")


def fresh(code, path, admin):
    """Run the program text and start the site. Return its servers."""
    module = types.ModuleType("repaired_site")
    module.__file__ = str(path)
    sys.modules[module.__name__] = module
    exec(code, module.__dict__)
    return on_free_ports(module, admin)


def stop(servers):
    for server in servers:
        server.shutdown()
        server.server_close()


def main():
    path, admin = pathlib.Path(sys.argv[1]), sys.argv[2]
    out, sys.stdout = sys.stdout, sys.stderr
    code = compile(path.read_text(encoding="utf-8"), str(path), "exec")
    servers, now = [], time.time
    for line in sys.stdin:
        if line.strip() == "later":
            time.time = lambda: now() + 2 * 3600
            print("later", file=out, flush=True)
            continue
        time.time = now
        threading.Thread(target=stop, args=(servers,), daemon=True).start()
        servers = fresh(code, path, admin)
        print(json.dumps([list(s.server_address[:2]) for s in servers]),
              file=out, flush=True)


if __name__ == "__main__":
    main()
