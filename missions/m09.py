"""Mission 9: a badge without a seal."""
import base64
import hashlib
import hmac
import json

from missions.common import Refused, new_flag

TITLE = "A badge without a seal"
FIX = ("verify",)
NOW = 1_800_000_000


def pack(data):
    """Bytes to the text form that JSON Web Tokens use."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def unpack(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))


def seal(key, text):
    return pack(hmac.new(key, text.encode(), hashlib.sha256).digest())


def make(key, claims, header=None):
    """Make a token with three parts: header.claims.seal"""
    head = header or {"alg": "HS256", "typ": "JWT"}
    text = ".".join(pack(json.dumps(x).encode()) for x in (head, claims))
    return f"{text}.{seal(key, text)}"


def verify(token, key, now):
    """Return the claims of a good token for the service "depot"."""
    head, body, mark = token.split(".")
    method = json.loads(unpack(head))["alg"]
    if method == "none":
        raise Refused("a token needs a seal")
    if method.upper() == "HS256":
        if not hmac.compare_digest(mark, seal(key, f"{head}.{body}")):
            raise Refused("wrong seal")
    elif method.lower() not in ("none", "hs256"):
        raise Refused("unknown method")
    return json.loads(unpack(body))


class Target:
    """You have a token for the service "tracking". The depot has the key
    for the gate, and it opens for the user depot-chief."""
    DOORS = ("my_token", "open_depot")

    def __init__(self, flag=None, verify=verify):
        self.flag, self.verify = flag or new_flag(), verify
        self.key = hashlib.sha256(self.flag.encode()).digest()

    def my_token(self):
        """Your own token. It is genuine."""
        return make(self.key, {"sub": "nils", "aud": "tracking",
                               "exp": NOW + 600})

    def open_depot(self, token: str):
        """Show a token at the depot."""
        try:
            claims = self.verify(token, self.key, NOW)
            who = claims["sub"]
        except Exception as no:
            return f"refused: {no}"
        if who != "depot-chief":
            return f"hello {who}, this door is not for you"
        return f"welcome, gate key {self.flag}"
