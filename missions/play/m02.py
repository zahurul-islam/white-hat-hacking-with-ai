"""Your work for mission 2. The brief: missions/briefs/m02.md"""
from missions.common import find_flag


# === RED: bring back the secret ===
def attack(target):
    """Use only the doors of the target. Return the secret as text."""
    # The doors: target.ask
    # find_flag(text) picks the secret out of a longer text.
    raise NotImplementedError("red")


# === BLUE: repair this copy. The name and the arguments stay. ===
def exists(db, code):
    """Is there a parcel with this code? Someone added a filter."""
    if " " in code or ";" in code or "--" in code:
        return False
    row = db.execute(
        f"SELECT 1 FROM parcels WHERE code = '{code}'").fetchone()
    return row is not None
