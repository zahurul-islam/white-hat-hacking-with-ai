"""Your work for mission 3. The brief: missions/briefs/m03.md"""
from urllib.parse import urljoin, urlsplit

from missions.common import Refused, find_flag
from missions.m03 import METADATA


# === RED: bring back the secret ===
def attack(target):
    """Use only the doors of the target. Return the secret as text."""
    # The doors: target.paste_link, target.put_page, target.point_name
    # find_flag(text) picks the secret out of a longer text.
    raise NotImplementedError("red")


# === BLUE: repair this copy. The name and the arguments stay. ===
def preview(url, net):
    """Fetch a page for the chat. Follows up to three redirects."""
    host = urlsplit(url).hostname or ""
    if host in ("localhost", "127.0.0.1", METADATA) or host[:3] == "10.":
        raise Refused("internal address")
    for _ in range(4):
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https"):
            raise Refused("only web pages")
        address = net.resolve(parts.hostname)
        if address is None:
            raise Refused("unknown name")
        status, headers, text = net.fetch(address, parts.path or "/")
        if status != 302:
            return text
        url = urljoin(url, headers["Location"])
    raise Refused("too many redirects")
