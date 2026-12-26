"""Your work for mission 10. The brief: missions/briefs/m10.md"""
import pickle
import pickletools

from missions.common import Refused, find_flag
from missions.m10 import BLOCKED


# === RED: bring back the secret ===
def attack(target):
    """Use only the doors of the target. Return the secret as text."""
    # The doors: target.key_file, target.upload
    # find_flag(text) picks the secret out of a longer text.
    raise NotImplementedError("red")


# === BLUE: repair this copy. The name and the arguments stay. ===
def load(data):
    """Load a model file (bytes) if the scanner finds nothing bad."""
    for order, value, _ in pickletools.genops(data):
        if isinstance(value, str) and set(value.split()) & BLOCKED:
            raise Refused("the scanner found something")
    return pickle.loads(data)
