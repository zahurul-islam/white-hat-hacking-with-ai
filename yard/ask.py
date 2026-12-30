"""Send one request to your own app and read the answer.

    python3 -m yard.ask GET http://127.0.0.1:8000/orders
    python3 -m yard.ask POST http://127.0.0.1:8000/login \
        '{"name": "ben", "password": "a long one"}'

If the app needs a login, put its token into the variable TOKEN, or the
cookie of your session into COOKIE. Use it only on an app that is yours.
It sends one request, straight to this address. It does not follow a
redirect, so your token never travels to another server.
"""
import http.client
import os
import sys
import urllib.error
import urllib.request

from wha.net import open_one


def ask(method, address, body=None, token="", cookie=""):
    """Return the status and the text of the answer."""
    if not address.startswith(("http://", "https://")):
        raise ValueError("the address must start with http:// or https://")
    head = {"Content-Type": "application/json"} if body else {}
    if token:
        head["Authorization"] = "Bearer " + token
    if cookie:
        head["Cookie"] = cookie
    request = urllib.request.Request(
        address, body.encode() if body else None, head, method=method)
    try:
        with open_one(request, timeout=20) as answer:
            return answer.status, answer.read().decode(errors="replace")
    except urllib.error.HTTPError as answer:    # 401, 403, 404 and so on
        text = answer.read().decode(errors="replace")
        place = answer.headers.get("Location")
        return answer.code, f"goes to {place} {text}" if place else text


if __name__ == "__main__":
    if not 3 <= len(sys.argv) <= 4:
        sys.exit(__doc__)
    try:
        status, text = ask(*sys.argv[1:], token=os.environ.get("TOKEN", ""),
                           cookie=os.environ.get("COOKIE", ""))
    except (OSError, http.client.HTTPException):
        sys.exit("No answer: the program is not running, or it crashed. "
                 "Look at its terminal.")
    print(status, text[:2000])
