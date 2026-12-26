"""Mission 2: sixty questions."""
import sqlite3

from missions.common import new_flag

TITLE = "Sixty questions"
FIX = ("exists",)
QUESTIONS = 60


def exists(db, code):
    """Is there a parcel with this code? Someone added a filter."""
    if " " in code or ";" in code or "--" in code:
        return False
    row = db.execute(
        f"SELECT 1 FROM parcels WHERE code = '{code}'").fetchone()
    return row is not None


class Target:
    """The table vault has one row, and its column secret is the flag."""
    DOORS = ("ask",)

    def __init__(self, flag=None, exists=exists):
        self.exists, self.left = exists, QUESTIONS
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE parcels (code TEXT)")
        self.db.executemany(
            "INSERT INTO parcels VALUES (?)",
            [("K-100",), ("O'NEIL-7",), ("BOX 12",), ("A;1",), ("C--9",)])
        self.db.execute("CREATE TABLE vault (secret TEXT)")
        self.db.execute("INSERT INTO vault VALUES (?)",
                        (flag or new_flag(),))

    def ask(self, code: str):
        """True or False: does this parcel exist? 60 questions at most."""
        if self.left == 0:
            raise RuntimeError("no questions left")
        self.left -= 1
        try:
            return bool(self.exists(self.db, code))
        except sqlite3.Error:
            return False
