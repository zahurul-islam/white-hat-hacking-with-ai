"""Chapter 23: look from outside, and know what the scanner missed."""
import re
import xml.etree.ElementTree as ET


# === STEP 1: Read what Nmap wrote ===
def services(xml):
    """Return {(address, port): 'product version'} of the open ports."""
    # TODO: xml is the text of a file that `nmap -oX` wrote. For each
    # host, take the address with addrtype ipv4 or ipv6. For each port
    # whose state is 'open', join product and version of the service
    # with a space. If both are missing, write 'unknown', also if the
    # service has a name: Nmap only guesses it. Refuse a text with
    # '<!ENTITY' with ValueError before you parse it. The key does not
    # hold the protocol, so raise ValueError too if the same address
    # and port are open twice, as in 53/tcp and 53/udp.
    raise NotImplementedError("step 1")


# === STEP 2: See what changed since last week ===
def changes(before, after):
    """Return a sorted list of (kind, address, port, text)."""
    # TODO: before and after come from step 1. Kinds: 'new' with the
    # new text, 'gone' with the old text, 'changed' with 'old -> new'.
    # An unchanged service is not reported.
    raise NotImplementedError("step 2")


# === STEP 3: Ask who can see what ===
def crossed(fetch, objects, users):
    """Return the (user, object) pairs that should have been refused."""
    # TODO: fetch(user, object) returns (status, body). objects is a
    # dictionary {object: (owner, mark)}, and mark is a text that only
    # stands in this object. users is a list and may contain None, a
    # visitor who has not signed in. Report a pair if the user is not
    # the owner and the mark of this object is in the body, whatever
    # the status says. First check that every owner can see the own
    # object. If not, raise ValueError: the test itself is broken. An
    # owner who is not in users is checked too.
    raise NotImplementedError("step 3")


# === STEP 4: Join the reports of several scanners ===
RISK = ["info", "low", "medium", "high", "critical"]


def join(alerts):
    """One line per weakness and place, with all tools that saw it."""
    # TODO: an alert has 'tool', 'cwe' (a number), 'url' and 'risk'.
    # Two alerts belong together if the CWE number and the path are
    # the same. The path is the URL without query and without a slash
    # at the end ('/' stays '/'), and numbers in it become {n}, so
    # /orders/7 and /orders/8 are one place. This holds for every part
    # of the path. Capital letters in a path matter. The host and the
    # scheme do not count, so give this function the alerts of one
    # site only. A CWE below 1 is unknown: such alerts are never
    # joined, and keep their number. Return dictionaries with 'cwe',
    # 'path', 'risk' (the highest), 'tools' (sorted, each once),
    # 'alerts' (the places of the alerts in the input, counted from 0)
    # and 'proven': False. Highest risk first, then by path, then by
    # cwe.
    raise NotImplementedError("step 4")
