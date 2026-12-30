"""Three repairs that the sample shop did not need: files, addresses, sessions."""
import os
import secrets
import time
import urllib.parse
import urllib.request

HOSTS = {"api.example.com"}                 # the servers that you chose
SESSIONS = {}                               # token -> (name, end)


def inside(folder, name):
    """Return the full path of a file in the folder, or None."""
    folder = os.path.realpath(folder)
    path = os.path.realpath(os.path.join(folder, name))
    return path if path.startswith(folder + os.sep) else None


def allowed(address):
    """Is this one of the servers that we chose?"""
    parts = urllib.parse.urlsplit(address)
    return parts.scheme == "https" and parts.netloc in HOSTS


class Stay(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *any_of_them):
        return None                         # an answer may not send us on


def fetch(address):
    if not allowed(address):
        raise ValueError("this address is not on the list")
    return urllib.request.build_opener(Stay).open(address, timeout=10)


def start(name):                            # after a right password
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = name, time.time() + 8 * 3600
    return token


def who(token):                             # at each request
    name, end = SESSIONS.get(token, (None, 0))
    return name if time.time() < end else None


def logout(token):
    SESSIONS.pop(token, None)
