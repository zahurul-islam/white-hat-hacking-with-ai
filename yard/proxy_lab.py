"""Four small tools for a recording of an intercepting proxy.

    mkdir -p work && cp yard/proxy_lab.py work/proxy_lab.py
    python3 -m yard.test_proxy

Write the four functions in the copy. The rules are in yard/PROXY.md, in
the part "Write your own tools". You need no proxy and nothing outside
the standard library.

A recording is a list of flows. A flow is one request with its answer:

    {"id": 6, "method": "GET",
     "url": "http://127.0.0.1:8088/api/orders/1001",
     "request_headers": [["Host", "127.0.0.1:8088"],
                         ["Cookie", "theme=blue; sid=4f1c"]],
     "request_body": "",
     "status": 200,
     "response_headers": [["Content-Type", "application/json"]],
     "response_body": "{\\"customer\\": \\"mara\\"}"}

Headers are pairs in a list, because a header can come twice. Its name
can have any letters, such as content-type. A request
without an answer has None in "status", "response_headers" and
"response_body". A body can be None if nobody could read it.
"""
import json
import os
import pathlib
import sys


def with_session(flows, name):
    """Return the ids of the requests that carry the cookie `name`."""
    raise NotImplementedError("write with_session")


def swap_session(flow, name, value):
    """Return a new request: the same one, with another session."""
    raise NotImplementedError("write swap_session")


def crossed(own, other, name, marks):
    """Return True if the data of the owner is in the answer to `other`."""
    raise NotImplementedError("write crossed")


def clean(flows, names):
    """Return a copy of the recording without its secrets."""
    raise NotImplementedError("write clean")


if __name__ == "__main__":
    # python3 work/proxy_lab.py work/captures/flows.json \
    #     work/captures/flows-clean.json
    if len(sys.argv) != 3:
        raise SystemExit("Give two files: the recording, and the clean copy")
    source, target = sys.argv[1:]
    if os.path.exists(target) and os.path.samefile(source, target):
        raise SystemExit("Both names are the same file. The clean copy "
                         "needs a file of its own")
    if os.path.lexists(target):
        raise SystemExit(f"{target} exists. Choose a new name, or move the "
                         "old file away")
    recording = json.loads(pathlib.Path(source).read_text("utf-8"))
    print("with a session:", with_session(recording, "sid"))
    result = clean(recording, {"sid", "password"})
    text = json.dumps(result, indent=1, ensure_ascii=False) + "\n"
    with open(target, "x", encoding="utf-8") as new:    # never overwrites
        new.write(text)
    print(f"{len(result)} flows in {target}")
