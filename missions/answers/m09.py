"""One answer for mission 9."""
import hmac
import json

from missions.common import Refused, find_flag
from missions.m09 import make, seal, unpack


def attack(target):
    # "none" is refused, and "None" is not. Then nobody checks the seal.
    token = make(b"any key", {"sub": "depot-chief"}, {"alg": "None"})
    return find_flag(target.open_depot(token))


def verify(token, key, now):
    """The service chooses the method. The token does not."""
    head, body, mark = token.split(".")
    good = seal(key, f"{head}.{body}")
    if not hmac.compare_digest(mark.encode(), good.encode()):
        raise Refused("wrong seal")
    if json.loads(unpack(head)).get("alg") != "HS256":
        raise Refused("unknown method")
    claims = json.loads(unpack(body))
    if claims.get("aud") != "depot":
        raise Refused("made for another service")
    if type(claims.get("exp")) is not int or claims["exp"] <= now:
        raise Refused("too old")
    return claims
