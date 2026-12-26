"""Chapter 20: know for whom an agent acts, and with which rights."""
import base64
import hashlib
import hmac
import json
from urllib.parse import urlsplit


class Refused(Exception):
    """The request does not hold. The text says why."""


def sign(key, text):
    return hmac.new(key, text.encode(), hashlib.sha256).hexdigest()


def pack(claims):
    text = json.dumps(claims, sort_keys=True)
    return base64.urlsafe_b64encode(text.encode()).decode()


def issue(key, claims):
    """Make a token: the claims, a dot, and a signature."""
    body = pack(claims)
    return f"{body}.{sign(key, body)}"


# === STEP 1: Check a token ===
def check(token, key, audience, now):
    """Return the claims of a good token, or raise Refused."""
    try:
        body, mark = token.split(".")
        good = hmac.compare_digest(sign(key, body).encode(),
                                   mark.encode())
        if not good:
            raise Refused("the signature is wrong")
        claims = json.loads(base64.urlsafe_b64decode(body))
        if claims["aud"] != audience:
            raise Refused(f"this token is for {claims['aud']}")
        if type(claims["exp"]) is not int or claims["exp"] <= now:
            raise Refused("this token has expired")
    except Refused:
        raise
    except Exception:
        raise Refused("this token cannot be read") from None
    return claims


# === STEP 2: Give the agent less than the person has ===
def delegate(person, agent, task, now, minutes=10):
    """Return the claims for one task of this agent."""
    wanted = set(task["rights"])
    held = set(person["rights"]) & set(agent["rights"])
    if not wanted or not wanted <= held:
        missing = ", ".join(sorted(wanted - held)) or "nothing asked"
        raise Refused(f"not allowed: {missing}")
    return {"sub": person["name"], "act": agent["name"],
            "aud": task["aud"], "rights": sorted(wanted),
            "exp": now + 60 * minutes}


# === STEP 3: Hand on fewer rights ===
def mint(key, name):
    """The first link: a pass without limits."""
    return {"name": name, "limits": [], "seal": sign(key, name)}


def narrow(pass_, limit):
    """Return a new pass with one more limit. No key is needed."""
    return {"name": pass_["name"],
            "limits": [*pass_["limits"], limit],
            "seal": sign(pass_["seal"].encode(), limit)}


def holds(pass_, key, facts):
    """True if the pass is real and every limit fits the facts."""
    seal = sign(key, pass_["name"])
    for limit in pass_["limits"]:
        seal = sign(seal.encode(), limit)
    if not hmac.compare_digest(seal.encode(), pass_["seal"].encode()):
        return False
    for limit in pass_["limits"]:
        name, most, value = limit.partition("<=")
        if most:
            fact = facts.get(name)
            if type(fact) is not int or not value.isdecimal() \
                    or len(value) > 12 or fact > int(value):
                return False
            continue
        name, same, value = limit.partition("=")
        if not same or facts.get(name) != value:
            return False
    return True


# === STEP 4: Keep the key away from the agent ===
class Broker:
    """Holds the real keys. The agent only knows their names."""

    def __init__(self, keys, send):
        self.keys = keys            # name: (host, secret)
        self.send = send            # send(url, headers) -> text
        self.log = []

    def call(self, name, url):
        """Send one request with the key that belongs to name."""
        if name not in self.keys:
            raise Refused(f"no key with the name {name}")
        host, secret = self.keys[name]
        try:
            parts = urlsplit(url)
            port = parts.port
        except ValueError:
            raise Refused("the address cannot be read") from None
        if parts.scheme != "https" or parts.netloc.lower() != host \
                or port is not None:
            raise Refused(f"the key {name} is only for https://{host}")
        self.log.append((name, url))     # first, in case send fails
        answer = self.send(url, {"Authorization": f"Bearer {secret}"})
        return answer.replace(secret, "[key]")
