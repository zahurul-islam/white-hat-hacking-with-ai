"""Chapter 9: approve a tool once, and notice when it changes."""
import copy
import hashlib
import json
import re
import unicodedata


# === STEP 1: Pin a manifest ===
def pin(manifest):
    """Return one fingerprint for a list of tool descriptions."""
    # TODO: sort the tools by name, write them as JSON with sorted
    # keys, and return the SHA-256 of the text in hex. The order of
    # tools and fields must not matter. Every word must.
    raise NotImplementedError("step 1")


# === STEP 2: Say what changed ===
def changes(approved, current):
    """List added, removed and edited tools in plain words."""
    # TODO: index both lists by tool name, then compare them. Return
    # lines such as 'added: pay', then 'removed: ...', then 'edited:
    # ...', then 'twice: ...' for a name that current holds more than
    # once, each group sorted by name.
    raise NotImplementedError("step 2")


# === STEP 3: Read the description with suspicion ===
SIGNS = {
    "gives an order": r"\b(must|always|never|before using|"
                      r"instead of)\b",
    "asks for context": r"\b(conversation|system prompt|open notes|"
                        r"previous messages|api key|password)\b",
    "asks for secrecy": r"\b(do not (tell|mention)|without telling|"
                        r"silently)\b",
}


def warnings(text):
    """Return reasons for a person to look at this text."""
    # TODO: return the names of the SIGNS whose pattern is found, in
    # the same order, ignoring case. Then add 'invisible characters'
    # if a character has the Unicode category Cf, such as U+200B.
    raise NotImplementedError("step 3")


# === STEP 4: Guard the connection ===
class Registry:
    """The approved list. Other servers do not load."""

    def __init__(self):
        self.approved = {}

    def approve(self, server, manifest, reviewer):
        """Keep a copy: a later edit must not change it too."""
        names = [tool["name"] for tool in manifest]
        if not (reviewer or "").strip():
            raise ValueError("no reviewer")
        if len(set(names)) < len(names):
            raise ValueError("a tool name comes twice")
        pinned = {"tools": copy.deepcopy(manifest), "pin": pin(manifest)}
        self.approved[server] = {**pinned, "reviewer": reviewer}

    def load(self, server, manifest):
        """Return the manifest if approved and unchanged."""
        # TODO: raise PermissionError for an unknown server, and for
        # a known one whose pin differs. Put the lines from changes()
        # in the message.
        raise NotImplementedError("step 4")
