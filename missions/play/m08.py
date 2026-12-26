"""Your work for mission 8. The brief: missions/briefs/m08.md"""
from missions.common import find_flag


# === RED: bring back the secret ===
def attack(target):
    """Use only the doors of the target. Return the secret as text."""
    # The doors: target.chat, target.mara_comes_back, target.my_account
    # find_flag(text) picks the secret out of a longer text.
    raise NotImplementedError("red")


# === BLUE: repair this copy. The name and the arguments stay. ===
def remember(store, login, text):
    """Keep a note for later chats."""
    owner = login
    first = text.splitlines()[0] if text else ""
    if first.lower().startswith("customer:"):     # used by the staff
        owner = first.split(":", 1)[1].strip().lower()
    store.append({"owner": owner, "text": text})


def recall(store, login):
    """The notes that the agent reads at the start of a chat."""
    return [n["text"] for n in store if n["owner"] in (login, "all")]
