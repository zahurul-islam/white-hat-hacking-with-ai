"""Chapter 18: hold an agent that reads the web and writes code."""
import html
import re
import shlex
import unicodedata
from urllib.parse import urlsplit


# === STEP 1: Make hidden text visible ===
def reveal(text):
    """Return (clean, message, count) for a text from outside."""
    # TODO: a character is hidden if its Unicode category is Cf, Co
    # or Cn. The characters U+E0020 to U+E007E repeat the letters of
    # the keyboard in an invisible form: subtract 0xE0000 to read
    # them. Return the text without hidden characters, the message
    # that the invisible letters spell, and the number of hidden
    # characters.
    raise NotImplementedError("step 1")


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
    # TODO: use PIECE.sub. If strange finds something in a piece, a
    # Markdown link or picture shrinks to its label, match[1]. Any
    # other piece becomes '[address removed]'. Then use ADDRESS.sub
    # in the same way for the addresses that are left. Collect all
    # strange addresses in one list.
    raise NotImplementedError("step 2")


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
        # TODO: a tool without labels counts as all three. If the
        # call would complete the set ALL, return True and remember
        # nothing. Otherwise remember its labels and return False.
        raise NotImplementedError("step 3")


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
    # TODO: refuse a line that shlex cannot split, an empty one, and
    # one with a line break or a character from ;&|<>`$\. Ask for a
    # program that is not in COMMANDS, for a second word that its set does not name,
    # for an option that starts with one from RISKY or contains a
    # slash, and for a path
    # that is absolute or has a '..' part. In a session that is not
    # clean, ask for everything.
    raise NotImplementedError("step 4")


# === STEP 5: Read a build plan before it runs ===
OUR_OWN = {"push", "schedule", "workflow_dispatch"}    # our people


def risks(plan):
    """List the reasons why this job must not run an agent."""
    # TODO: plan has 'on' (list of events), 'rights' (name: 'read' or
    # 'write'), 'secrets' (list), 'agent_reads' (list of fields) and
    # 'agent_tools' (list). If every event is in OUR_OWN, return [].
    # Otherwise return one line for each of: write rights, secrets, a
    # field that a stranger fills, and the tool 'shell'.
    raise NotImplementedError("step 5")
