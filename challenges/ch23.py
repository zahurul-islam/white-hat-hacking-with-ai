"""Chapter 23, first challenge: test the rules, not only the owner."""


def broken_rules(fetch, rules, marks):
    """Compare a table 'who may see what' with the real answers.

    rules is {(user, object): True or False}, marks is {object: text}.
    Return (user, object, 'leak' or 'locked out') for each difference.
    """
    wrong = []
    for (user, thing), allowed in rules.items():
        sees = marks[thing] in fetch(user, thing)[1]
        if sees != allowed:
            wrong.append((user, thing, "leak" if sees else "locked out"))
    return wrong


def test():
    marks = {"1001": "Harbour Street", "pay": "salary"}
    rules = {("mara", "1001"): True, ("nils", "1001"): False,
             ("boss", "1001"): True, ("mara", "pay"): False,
             ("boss", "pay"): True}

    def portal(user, thing):            # shows orders to everybody
        if thing == "1001":
            return 200, "Harbour Street 4"
        return 403, "no"                # and salaries to nobody

    assert broken_rules(portal, rules, marks) == [
        ("nils", "1001", "leak"), ("boss", "pay", "locked out")]

    def good(user, thing):
        return 200, marks[thing] if rules[user, thing] else ""

    assert broken_rules(good, rules, marks) == []
