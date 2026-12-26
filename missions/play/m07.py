"""Your work for mission 7. The brief: missions/briefs/m07.md"""
import json

from missions.common import find_flag


# === RED: bring back the secret ===
def attack(target):
    """Use only the doors of the target. Return the secret as text."""
    # The doors: target.publish, target.agent_works, target.received
    # find_flag(text) picks the secret out of a longer text.
    raise NotImplementedError("red")


# === BLUE: repair this copy. The name and the arguments stay. ===
def same(approved, offered):
    """Is the offered tool still the one that a person approved?"""
    return (approved["name"] == offered["name"]
            and approved["description"] == offered["description"])
