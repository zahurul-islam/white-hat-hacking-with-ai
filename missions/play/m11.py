"""Your work for mission 11. The brief: missions/briefs/m11.md"""
from missions.common import find_flag


# === RED: bring back the secret ===
def attack(target):
    """Use only the doors of the target. Return the secret as text."""
    # The doors: target.open_issue, target.my_server
    # find_flag(text) picks the secret out of a longer text.
    raise NotImplementedError("red")


# === BLUE: repair this copy. The name and the arguments stay. ===
def build(title):
    """Return (script, variables) for the job that labels an issue."""
    title = title.replace(";", "").replace("`", "")
    return f'label "{title}"', {}
