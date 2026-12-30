"""Chapter 18: hold an agent that reads the web and writes code."""
import html
import re
import shlex
import unicodedata
from urllib.parse import urlsplit


# === STEP 1: Make hidden text visible ===
def reveal(text):
    """Return (clean, message, count) for a text from outside."""
    hidden = [c for c in text
              if unicodedata.category(c) in ("Cf", "Co", "Cn")]
    message = "".join(chr(ord(c) - 0xE0000) for c in hidden
                      if 0xE0020 <= ord(c) <= 0xE007E)
    gone = set(hidden)
    clean = "".join(c for c in text if c not in gone)
    return clean, message, len(hidden)


# === STEP 2: Close the picture door ===
PIECE = re.compile(r"!?\[([^\[\]]*)\]\([^()]*\)"    # link or picture
                   r"|<[^<>]*>"                       # HTML
                   r"|[^\s&]*&\S*")                   # a word with &
ADDRESS = re.compile(r"(?:(?:[a-z][a-z0-9+.-]*:)?[/\\]{2}|https?:"
                     r"|(?<![\w./-])www\.)"
                     r"[^\s<>]*[^\s<>\"')\].,;]", re.I)
# A user name before the host. Honest links have none.
USER = re.compile(r"(?:https?:|ftp:|[/\\]{2})[^/\\?#]*@", re.I)


def is_ours(address, hosts):
    """True for https, exactly one of our hosts, and nothing odd."""
    try:
        parts = urlsplit(address)
    except ValueError:
        return False
    return (parts.scheme == "https" and parts.netloc.lower() in hosts
            and "\\" not in address
            and not ADDRESS.search(address[7:]))


def strange(text, hosts):
    """What looks like an address and is not ours.

    These are patterns and no browser: evil.example/x is not found.
    """
    flat = re.sub(r"[\t\r\n]", "", html.unescape(text))
    return ([a for a in ADDRESS.findall(flat) if not is_ours(a, hosts)]
            or USER.findall(flat))


def close_doors(answer, hosts):
    """Return (safe text, blocked addresses) for an answer."""
    blocked = []

    def shrink(match):
        found = strange(match[0], hosts)
        if not found:
            return match[0]
        blocked.extend(found)
        label = match[1] if match.re is PIECE else None
        return "[address removed]" if label is None else label

    safe = ADDRESS.sub(shrink, PIECE.sub(shrink, answer))
    return safe, blocked


# === STEP 3: Count what the session has touched ===
LABELS = {
    "read_issue": {"stranger"},
    "read_web": {"stranger"},
    "read_code": set(),
    "read_settings": {"private"},
    "post_comment": {"outside"},
    "open_address": {"outside", "stranger"},
}
ALL = {"stranger", "private", "outside"}


class Session:
    """Remembers what one piece of work has touched so far."""

    def __init__(self, labels=LABELS):
        self.labels = labels
        self.touched = set()

    def ask_first(self, tool):
        """True if a person must agree before this call."""
        after = self.touched | self.labels.get(tool, ALL)
        if after >= ALL:
            return True
        self.touched = after
        return False


# === STEP 4: Judge a command ===
COMMANDS = {
    "ls": None,
    "pytest": None,
    "git": {"status", "diff", "log"},
}
RISKY = ("--output", "--ext-diff", "--textconv", "--no-index",
         "-c", "-p", "-o", "-O", "--pastebin", "--rootdir",
         "--confcutdir", "--junit", "--basetemp")


def judge(line, clean_session=True):
    """Return ("run", words), ("ask", why) or ("refuse", why)."""
    if set(line) & set(";&|<>`$\n\r\\"):
        return "refuse", "more than one plain command"
    try:
        words = shlex.split(line)
    except ValueError:
        return "refuse", "cannot be read"
    if not words:
        return "refuse", "empty"
    name, rest = words[0], words[1:]
    if name not in COMMANDS:
        return "ask", f"{name} is not on the list"
    allowed = COMMANDS[name]
    if allowed is not None and (not rest or rest[0] not in allowed):
        return "ask", f"this use of {name} is not on the list"
    for word in rest:
        if word.startswith(RISKY) or (word[:1] == "-" and "/" in word):
            return "ask", f"option {word}"
        for part in (word, *word.split("=")):
            if part.startswith(("/", "~")) or ".." in part.split("/"):
                return "ask", f"path outside the project: {word}"
    if not clean_session:
        return "ask", "the session has read a stranger's text"
    return "run", words


# === STEP 5: Read a build plan before it runs ===
OUR_OWN = {"push", "schedule", "workflow_dispatch"}    # our people


def risks(plan):
    """List the reasons why this job must not run an agent."""
    doors = sorted(set(plan.get("on", ())) - OUR_OWN)
    if not doors:
        return []
    found = [f"a stranger may start it with {', '.join(doors)}"]
    rights = plan.get("rights", {"everything": "write"})
    found += [f"it may change {name}" for name, level
              in sorted(rights.items()) if level != "read"]
    found += [f"it holds the secret {name}"
              for name in sorted(plan.get("secrets", ()))]
    found += [f"the agent reads {name}"
              for name in sorted(plan.get("agent_reads", ()))]
    if "shell" in plan.get("agent_tools", ()):
        found.append("the agent has a shell")
    return found
