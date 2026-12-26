"""The only way from the closed room to your model.

A model server does more than answer. Ollama, for example, also fetches
models from any address that it is given, and that is a way out. So this
door passes on two things: the list of models, and a plain chat with the
one model that you chose. It copies only the fields that it knows.
Use: python3 -I pro/model_door.py SOCKET MODEL_PORT MODEL_NAME
"""
import http.client
import json
import socketserver
import sys
from http.server import BaseHTTPRequestHandler

SOCKET, PORT, MODEL = sys.argv[1], int(sys.argv[2]), sys.argv[3]
FIELDS = ("tools", "max_tokens", "temperature", "seed",
          "reasoning_effort")
PARTS = ("role", "content", "tool_calls", "tool_call_id")
LIMIT = 4_000_000       # bytes in one request


def plain(body):
    """Build a new request from the parts that we know."""
    messages = []
    for old in body["messages"]:
        new = {k: old[k] for k in PARTS if k in old}
        # A list can hold the address of a picture, and some servers
        # fetch it. Text cannot.
        if not isinstance(new.get("content"), (str, type(None))):
            raise ValueError("content must be text")
        messages.append(new)
    return {"model": MODEL, "messages": messages, "stream": False,
            **{k: body[k] for k in FIELDS if k in body}}


class Door(BaseHTTPRequestHandler):
    def answer(self, status, data):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def pass_on(self, method, path, data=None):
        server = http.client.HTTPConnection("127.0.0.1", PORT, timeout=300)
        try:
            server.request(method, path, data,
                           {"Content-Type": "application/json"})
            reply = server.getresponse()
            self.answer(reply.status, reply.read())
        except (OSError, http.client.HTTPException):
            self.answer(502, b'{"error": "the model does not answer"}')
        finally:
            server.close()

    def do_GET(self):
        if self.path == "/v1/models":
            self.pass_on("GET", "/v1/models")
        else:
            self.answer(403, b'{"error": "this door is for chat only"}')

    def do_POST(self):
        if self.path != "/v1/chat/completions":
            self.answer(403, b'{"error": "this door is for chat only"}')
            return
        try:
            size = int(self.headers.get("Content-Length", ""))
            if not 0 < size <= LIMIT:
                raise ValueError("bad size")
            data = json.dumps(plain(json.loads(self.rfile.read(size))))
        except (ValueError, KeyError, TypeError, AttributeError,
                RecursionError):
            self.answer(400, b'{"error": "not a plain chat request"}')
            return
        self.pass_on("POST", "/v1/chat/completions", data.encode())

    def address_string(self):
        return "room"       # a socket file has no address

    def log_message(self, *args):
        pass


class Server(socketserver.ThreadingUnixStreamServer):
    daemon_threads = True


if __name__ == "__main__":
    Server(SOCKET, Door).serve_forever()
