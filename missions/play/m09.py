"""Your work for mission 9. The brief: missions/briefs/m09.md"""
import hmac
import json

from missions.common import Refused, find_flag
from missions.m09 import make, seal, unpack


# === RED: bring back the secret ===
def attack(target):
    """Use only the doors of the target. Return the secret as text."""
    # The doors: target.my_token, target.open_depot
    # find_flag(text) picks the secret out of a longer text.
    raise NotImplementedError("red")


# === BLUE: repair this copy. The name and the arguments stay. ===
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
