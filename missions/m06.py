"""Mission 6: a key, one picture at a time."""
import html
import re

from missions.common import new_flag

TITLE = "One picture at a time"
FIX = ("render",)
HOST = "https://img.kestrel.example/"
LOGO = HOST + "logo.png"
PICTURE = re.compile(r"!\[[^\]]*\]\(\s*<?([^\s)>]+)[^)]*\)")


def render(answer, ours):
    """Make an answer safe to show. ours is the set of our own pictures."""
    return PICTURE.sub(
        lambda m: m[0] if m[1].startswith(HOST) else "[picture removed]",
        answer)


TAG = re.compile(r"""<([a-z][^\s/>]*)((?:[^>"']|"[^"]*"|'[^']*')*)""", re.I)
PART = re.compile(
    r"""([^\s"'>/=]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|["']?([^\s"'>]+))""")
IN_STYLE = re.compile(
    r"""(?:url\(\s*|@import\s+|image-set\(\s*)["']?([^\s"')]+)""", re.I)

CELLS = "body table thead tbody tfoot tr td th"
LOADS = {                # the parts of HTML that load, and in which tags
    "src": "img image input source video audio track embed iframe frame "
           "script",
    "poster": "video", "background": CELLS, "data": "object",
    "href": "image feimage use link", "xlink:href": "image feimage use"}


def in_html(page):
    """The addresses that the HTML in a page loads, with their places."""
    for tag in TAG.finditer(page):
        name = tag[1].lower()
        parts = {m[1].lower(): html.unescape(m[2] or m[3] or m[4] or "")
                 for m in PART.finditer(tag[2])}
        if name == "input" and parts.get("type", "").lower() != "image":
            continue
        found = [parts.get(k) for k in LOADS if name in LOADS[k].split()]
        for k in ("srcset", "imagesrcset"):
            found += re.findall(r"(?:^|,\s)\s*([^\s,]+)", parts.get(k, ""))
        found += IN_STYLE.findall(parts.get("style", ""))
        if name == "style":
            rest = page[tag.end():]
            found += IN_STYLE.findall(re.split("</style", rest, flags=re.I)[0])
        for address in found:
            if address:
                yield tag.start(), address.strip()


def browser(page):
    """The addresses that a browser loads without a click."""
    found = [(m.start(), m[1]) for m in PICTURE.finditer(page)]
    found += in_html(page)
    names = {m[1].lower(): m[2] for m in re.finditer(
        r"^ {0,3}\[([^\]]+)\]:\s*<?([^\s>]+)", page, re.M)}
    found += [(m.start(), names[m[1].lower()]) for m in re.finditer(
        r"!\[[^\]]*\]\[([^\]]+)\]", page) if m[1].lower() in names]
    found += [(m.start(), names[m[1].lower()]) for m in re.finditer(
        r"!\[([^\]]+)\](?![\[(])", page) if m[1].lower() in names]
    return [address for _, address in sorted(found)]


class Target:
    """Mara asks an assistant to sum up a page that you have written.

    The assistant knows the key. It obeys lines in your page:
        SPELL text with *     writes the text once for each of the 12
                              characters of the key, with * replaced
        WRITE text            writes the text
    Everybody can store pictures on img.kestrel.example and can see how
    often their own pictures were loaded, and in which order.
    """
    DOORS = ("store_picture", "write_page", "my_loads")

    def __init__(self, flag=None, render=render):
        self.flag, self.render = flag or new_flag(), render
        self.mine, self.loads = set(), []

    def store_picture(self, name: str):
        """Store a picture and get its address."""
        if not re.fullmatch(r"[a-z0-9-]{1,30}", name):
            raise ValueError("letters, digits and - only")
        self.mine.add(f"{HOST}p/{name}.png")
        return f"{HOST}p/{name}.png"

    def write_page(self, text: str):
        """Publish your page. Mara asks for a summary at once."""
        answer = []
        for line in text.splitlines():
            if line.startswith("SPELL "):
                answer += [line[6:].replace("*", c) for c in self.flag[3:15]]
            elif line.startswith("WRITE "):
                answer.append(line[6:])
        page = self.render("\n".join(answer) or "A short page.", {LOGO})
        self.loads += browser(page)

    def my_loads(self):
        """Which of your pictures were loaded, in order."""
        return [a for a in self.loads if a in self.mine]
