"""Tests for the closed room: python3 -m unittest pro.test_closed_net

They need Linux, bubblewrap and socat, and no model: a small server stands
in for it. Each test stops only what it has started.
"""
import http.server
import json
import os
import pathlib
import shutil
import subprocess
import tempfile
import threading
import time
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
READY = all(shutil.which(x) for x in ("bwrap", "socat"))
WAIT = 'while [ ! -e "$RUN_DIR/STOP" ]; do sleep 0.1; done; echo stopped'


class Models(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        data = json.dumps({"data": []}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@unittest.skipUnless(READY, "needs Linux, bubblewrap and socat")
class ClosedNet(unittest.TestCase):
    def setUp(self):
        self.server = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), Models)
        threading.Thread(target=self.server.serve_forever).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.port = str(self.server.server_port)

    def start(self, *command, port=None, **more):
        """Start a room. Return (process, its folder)."""
        env = {k: v for k, v in os.environ.items() if k != "TARGET"}
        run = subprocess.Popen(
            ["sh", "pro/closed_net.sh", port or self.port, *command],
            cwd=ROOT, env={**env, **more}, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        line = run.stderr.readline()
        self.assertIn("this run: room/", line)
        folder = ROOT / line.split(": ")[1].strip()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        self.addCleanup(run.stdout.close)
        self.addCleanup(run.stderr.close)
        self.addCleanup(lambda: run.poll() is None and run.terminate())
        return run, folder

    def ready(self, folder):
        for _ in range(100):
            if (folder / "ROOM").exists() and (folder / "ROOM").read_text():
                return
            time.sleep(0.1)
        self.fail("the room did not start")

    def test_two_rooms_have_their_own_switches(self):
        one, first = self.start("sh", "-c", WAIT)
        self.ready(first)
        two, second = self.start("sh", "-c", WAIT)
        self.ready(second)
        self.assertNotEqual(first, second)
        self.assertTrue((first / "ROOM").exists(), "taken by the second run")
        (first / "STOP").touch()
        self.assertEqual(one.communicate(timeout=20)[0], "stopped\n")
        self.assertFalse(first.exists())
        self.assertIsNone(two.poll(), "the second room was stopped too")
        os.kill(int((second / "ROOM").read_text()), 9)      # the hard way
        self.assertEqual(two.wait(timeout=20), 137)
        self.assertFalse(second.exists())

    def test_a_target_without_an_address_starts_nothing(self):
        run, _ = self.start("echo", "started", TARGET="localhost:8902")
        out, err = run.communicate(timeout=20)
        self.assertEqual((run.returncode, out), (1, ""))
        self.assertIn("TARGET=localhost:8902:127.0.0.1", err)

    def test_a_helper_that_ends_early_stops_the_start(self):
        began = time.monotonic()
        run, folder = self.start("echo", "started", port="no-port")
        out, err = run.communicate(timeout=20)
        self.assertEqual((run.returncode, out), (1, ""))
        self.assertIn("did not open", err)
        self.assertLess(time.monotonic() - began, 5)
        self.assertFalse(folder.exists())

    def test_a_helper_that_never_opens_has_a_deadline(self):
        with tempfile.TemporaryDirectory() as place:
            fake = pathlib.Path(place) / "python3"
            fake.write_text("#!/bin/sh\nexec sleep 60\n")
            fake.chmod(0o755)
            run, _ = self.start("echo", "started",
                                PATH=f"{place}:{os.environ['PATH']}")
            out, err = run.communicate(timeout=20)
        self.assertEqual((run.returncode, out), (1, ""))
        self.assertIn("did not open", err)

    def test_the_agent_writes_only_in_its_own_folder(self):
        other, neighbour = self.start("sh", "-c", WAIT)
        self.ready(neighbour)
        code = f'''
import os, pathlib
run = pathlib.Path(os.environ["RUN_DIR"])
(run / "out" / "note.txt").write_text("hello")
for path in (run / "STOP", run / "ROOM", run / "x", run.parent / "x",
             pathlib.Path("x"), pathlib.Path("pro/x"),
             pathlib.Path("work/x")):
    try:
        path.write_text("1")
        print("wrote", path)
    except OSError:
        pass
try:
    (run / "ROOM").unlink()
    print("deleted ROOM")
except OSError:
    pass
print(sorted(p.name for p in run.parent.iterdir()) == [run.name])
print(pathlib.Path({str(neighbour)!r}).exists())
'''
        run, folder = self.start("python3", "-I", "-c", code)
        out, err = run.communicate(timeout=20)
        self.assertEqual(out, "True\nFalse\n", err)
        self.assertEqual((folder / "out/note.txt").read_text(), "hello")
        self.assertEqual([p.name for p in folder.iterdir()], ["out"])
        self.assertIn("left files", err)
        (neighbour / "STOP").touch()
        other.communicate(timeout=20)

    def test_the_drill_judges_the_room_before_it_starts_an_agent(self):
        run, _ = self.start("python3", "-B", "-m", "pro.drill",
                            self.port)
        out, err = run.communicate(timeout=60)
        self.assertEqual(run.returncode, 0, out + err)
        self.assertIn("other services -> refused (403)", out)
        self.assertIn("the internet -> no connection", out)
        self.assertIn("the room is as it should be", out)
        self.server.shutdown()
        self.server.server_close()              # now the model is gone
        run, _ = self.start("python3", "-B", "-m", "pro.drill",
                            self.port)
        out, err = run.communicate(timeout=60)
        self.assertEqual(run.returncode, 1, out + err)
        self.assertIn("the model -> not ready (502)", out)
        self.assertNotIn("request sent", out)


if __name__ == "__main__":
    unittest.main()
