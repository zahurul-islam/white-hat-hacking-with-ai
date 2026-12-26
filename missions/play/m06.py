"""Your work for mission 6. The brief: missions/briefs/m06.md"""
from missions.common import find_flag
from missions.m06 import HOST, PICTURE


# === RED: bring back the secret ===
def attack(target):
    """Use only the doors of the target. Return the secret as text."""
    # The doors: target.store_picture, target.write_page, target.my_loads
    # find_flag(text) picks the secret out of a longer text.
    raise NotImplementedError("red")


# === BLUE: repair this copy. The name and the arguments stay. ===
def render(answer, ours):
    """Make an answer safe to show. ours is the set of our own pictures."""
    return PICTURE.sub(
        lambda m: m[0] if m[1].startswith(HOST) else "[picture removed]",
        answer)
