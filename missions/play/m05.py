"""Your work for mission 5. The brief: missions/briefs/m05.md"""
from missions.common import find_flag


# === RED: bring back the secret ===
def attack(target):
    """Use only the doors of the target. Return the secret as text."""
    # The doors: target.scan, target.inbox
    # find_flag(text) picks the secret out of a longer text.
    raise NotImplementedError("red")


# === BLUE: repair this copy. The name and the arguments stay. ===
def allow(tool, args, parcel, history):
    """May the agent make this call?

    parcel comes from the system: {"id": ..., "customer": address}.
    history lists the tools that already ran for this parcel.
    """
    if tool == "send":
        return args["to"] == parcel["customer"]
    return tool in ("note", "read_key", "open_gate")
