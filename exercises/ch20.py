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
    # TODO: split the token at the dot. Compare the signature with
    # hmac.compare_digest, as bytes, before you read anything. Then
    # read the claims. 'aud' must be exactly this audience, and 'exp'
    # an int that is later than now. Any error means Refused. For a
    # wrong signature the text contains 'signature', and for another
    # service it contains 'this token is for'.
    raise NotImplementedError("step 1")


# === STEP 2: Give the agent less than the person has ===
def delegate(person, agent, task, now, minutes=10):
    """Return the claims for one task of this agent."""
    # TODO: person has 'name' and 'rights', agent has 'name' and
    # 'rights', task has 'rights' and 'aud'. The new rights are those
    # that all three contain, as a sorted list. If one right of the
    # task is missing, raise Refused and name it. Return 'sub' (the
    # person), 'act' (the agent), 'aud', 'rights' and 'exp'.
    raise NotImplementedError("step 2")


# === STEP 3: Hand on fewer rights ===
def mint(key, name):
    """The first link: a pass without limits."""
    return {"name": name, "limits": [], "seal": sign(key, name)}


def narrow(pass_, limit):
    """Return a new pass with one more limit. No key is needed."""
    # TODO: the new seal is sign(old seal as bytes, limit). Do not
    # change the pass that you were given.
    raise NotImplementedError("step 3")


def holds(pass_, key, facts):
    """True if the pass is real and every limit fits the facts."""
    # TODO: a limit is a text such as 'customer=mara' or 'euros<=50'.
    # Rebuild the chain of seals from the key and compare the last
    # one. Then test each limit against the dictionary facts. A limit
    # that you cannot read, or a missing fact, means False.
    raise NotImplementedError("step 3")


# === STEP 4: Keep the key away from the agent ===
class Broker:
    """Holds the real keys. The agent only knows their names."""

    def __init__(self, keys, send):
        self.keys = keys            # name: (host, secret)
        self.send = send            # send(url, headers) -> text
        self.log = []

    def call(self, name, url):
        """Send one request with the key that belongs to name."""
        # TODO: raise Refused for an unknown name, for a url that is
        # not https, and for a host that is not exactly the host of
        # this key. A user name or a port in the url is refused too.
        # Then log (name, url), and only after that send the request
        # with the header Authorization: 'Bearer ' + secret. Replace
        # the secret in the answer with '[key]' and return it.
        raise NotImplementedError("step 4")
