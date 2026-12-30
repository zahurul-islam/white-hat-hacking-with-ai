"""Chapter 9: approve a tool once, and notice when it changes."""
import copy
import hashlib
import json
import re
import unicodedata


# === STEP 1: Pin a manifest ===
def pin(manifest):
    """Return one fingerprint for a list of tool descriptions."""
    ordered = sorted(manifest, key=lambda tool: tool["name"])
    text = json.dumps(ordered, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()


# === STEP 2: Say what changed ===
def changes(approved, current):
    """List added, removed and edited tools in plain words."""
    old = {tool["name"]: tool for tool in approved}
    new = {tool["name"]: tool for tool in current}
    lines = [f"added: {n}" for n in sorted(new.keys() - old.keys())]
    lines += [f"removed: {n}" for n in sorted(set(old) - set(new))]
    lines += [f"edited: {n}" for n in sorted(old.keys() & new.keys())
              if pin([old[n]]) != pin([new[n]])]
    names = [tool["name"] for tool in current]
    lines += [f"twice: {n}" for n in sorted(new) if names.count(n) > 1]
    return lines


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
    found = [name for name, pattern in SIGNS.items()
             if re.search(pattern, text, re.I)]
    if any(unicodedata.category(c) == "Cf" for c in text):
        found.append("invisible characters")
    return found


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
        entry = self.approved.get(server)
        if entry is None:
            raise PermissionError(f"{server} was never approved")
        if pin(manifest) != entry["pin"]:
            what = "; ".join(changes(entry["tools"], manifest))
            raise PermissionError(f"{server} changed: {what}")
        return manifest
