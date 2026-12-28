"""A small browser for your proofs.

    from range.client import Client
    ada = Client()                          # the site you have started
    ada.sign_in("ada", "kite-310")
    answer = ada.get("/api/me")
    answer.status, answer.text, answer.json(), answer.headers

It speaks to 127.0.0.1 only and never follows a redirect by itself. It
sends a path exactly as you write it. For a value with spaces or signs,
use `query`: ada.get("/catalogue", query={"q": "big tent"}).
"""
import http.client
import http.cookies
import json
import os
import socket
import struct
import threading
import urllib.parse


class Answer:
    """What came back: status, headers, text."""

    def __init__(self, status, headers, text):
        self.status, self.headers, self.text = status, headers, text

    def json(self):
        """The body as data, or None if it is not JSON."""
        try:
            return json.loads(self.text)
        except ValueError:
            return None

    def __repr__(self):
        return f"<{self.status} {self.text[:300]!r}>"


class Client:
    """One browser with its own cookies.

    `inner` is the address of the stock service, as the site would call it.
    """

    def __init__(self, port=8097, inner=8098, history=None):
        self.port, self.inner_port = port, inner
        self.inner = f"http://127.0.0.1:{inner}"
        self.cookies = {}
        self.history = [] if history is None else history

    def new(self):
        """A second browser for the same site, with no cookies."""
        return Client(self.port, self.inner_port, self.history)

    def request(self, method, path, json=None, form=None, query=None,
                headers=None):
        """Send one request. `json` or `form` is the body."""
        head, body = dict(headers or {}), None
        if query:
            path += "?" + urllib.parse.urlencode(query)
        if json is not None:
            body = _dumps(json)
            head.setdefault("Content-Type", "application/json")
        elif form is not None:
            body = urllib.parse.urlencode(form)
            head.setdefault("Content-Type",
                            "application/x-www-form-urlencoded")
        if self.cookies:
            head.setdefault("Cookie", "; ".join(
                f"{k}={v}" for k, v in self.cookies.items()))
        line = http.client.HTTPConnection("127.0.0.1", self.port, timeout=8)
        try:
            line.connect()
            # Close at once at the end, so that many runs do not use up all
            # ports of the computer.
            line.sock.setsockopt(
                socket.SOL_SOCKET, socket.SO_LINGER,
                struct.pack("hh" if os.name == "nt" else "ii", 1, 0))
            line.request(method, path, body, head)
            reply = line.getresponse()
            text = reply.read().decode("utf-8", "replace")
        finally:
            line.close()
        for value in reply.headers.get_all("Set-Cookie") or []:
            for name, crumb in http.cookies.SimpleCookie(value).items():
                if crumb.value and crumb["max-age"] != "0":
                    self.cookies[name] = crumb.value
                else:
                    self.cookies.pop(name, None)
        answer = Answer(reply.status, reply.headers, text)
        self.history.append((method, path, body, answer))
        return answer

    def get(self, path, **more):
        return self.request("GET", path, **more)

    def post(self, path, **more):
        return self.request("POST", path, **more)

    def patch(self, path, **more):
        return self.request("PATCH", path, **more)

    def sign_in(self, name, password):
        """Return True if this opened the account of `name`."""
        self.post("/login", form={"name": name, "password": password})
        me = self.get("/api/me").json()
        return isinstance(me, dict) and me.get("name") == name

    def together(self, *calls):
        """Run several calls at the same moment and return their answers.

        client.together(lambda: client.get("/a"), lambda: client.get("/b"))
        """
        answers, gate = [None] * len(calls), threading.Barrier(len(calls))

        def run(place, call):
            gate.wait()
            answers[place] = call()

        threads = [threading.Thread(target=run, args=pair)
                   for pair in enumerate(calls)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return answers


_dumps = json.dumps
