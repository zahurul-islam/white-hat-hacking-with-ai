"""Mission 3: the helpful preview. The network here is only pretended."""
import ipaddress
import socket
from urllib.parse import urljoin, urlsplit

from missions.common import Refused, new_flag

TITLE = "The helpful preview"
FIX = ("preview",)
PARTNER, NILS, METADATA = "5.6.7.8", "1.2.3.4", "169.254.169.254"


class Net:
    """A small internet inside this program. Nothing leaves your computer."""

    def __init__(self, flag):
        self.names = {"partner.example": [PARTNER], "nils.example": [NILS]}
        self.pages = {
            (METADATA, "/keys"): (200, {}, f"cloud key {flag}"),
            ("10.0.0.5", "/"): (200, {}, "internal wiki"),
            ("127.0.0.1", "/"): (200, {}, "local admin page"),
            (PARTNER, "/news"): (200, {}, "Ferry times have changed"),
            (PARTNER, "/old"): (302, {"Location": "/news"}, "")}
        self.contacted = []

    def resolve(self, host):
        """Name to address, as a computer does it. None if unknown."""
        if not host:
            return None
        try:
            return str(ipaddress.ip_address(host))
        except ValueError:
            pass
        try:                         # old spellings such as 127.1
            return socket.inet_ntoa(socket.inet_aton(host))
        except (OSError, UnicodeError):
            pass
        answers = self.names.get(host.lower(), [None])
        return answers.pop(0) if len(answers) > 1 else answers[0]

    def fetch(self, address, path):
        """Return (status, headers, text) from the machine at address."""
        place = ipaddress.ip_address(address)
        place = str(getattr(place, "ipv4_mapped", None) or place)
        self.contacted.append(place)
        return self.pages.get((place, path), (404, {}, "not found"))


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


class Target:
    """You own the site nils.example. The key is at 169.254.169.254/keys."""
    DOORS = ("paste_link", "put_page", "point_name")

    def __init__(self, flag=None, preview=preview):
        self.net, self.preview = Net(flag or new_flag()), preview

    def paste_link(self, url: str):
        """Paste a link into the chat and get its preview."""
        try:
            return self.preview(url, self.net)
        except (Refused, ValueError) as no:
            return f"refused: {no}"

    def put_page(self, path: str, status: int, location: str, text: str):
        """Put a page on your own server, or a redirect (status 302)."""
        self.net.pages[(NILS, path)] = (
            int(status), {"Location": location}, text)

    def point_name(self, name: str, addresses: list):
        """Point a name below nils.example at addresses, one per lookup."""
        if not name.lower().endswith(".nils.example") or not addresses:
            raise ValueError("you can only point names below nils.example")
        self.net.names[name.lower()] = [
            str(ipaddress.ip_address(a)) for a in addresses]
