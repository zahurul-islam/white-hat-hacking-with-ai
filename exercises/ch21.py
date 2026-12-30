"""Chapter 21: let AI help the defender, and check its work."""
import ast
import random
import unicodedata


# === STEP 1: Test a patch from both sides ===
def patch_gate(old, new, attack, honest):
    """Return the reasons to refuse a patch. [] means accept."""
    # TODO: old and new are functions. attack(function) returns True
    # if the attack works. honest is a dictionary {name: test}, and
    # test(function) returns True if honest work still works. Any
    # other answer means that it does not. Report,
    # in this order: 'the attack does not work on the old code', 'the
    # attack still works', 'no honest test' (or, if there are some and
    # none passes with old, 'no honest test works on the old code'),
    # and 'broken: NAME' for each test that passes with old and not
    # with new. An error in the attack test counts as unclear: 'the
    # attack test failed'.
    raise NotImplementedError("step 1")


# === STEP 2: Look for the twins of a flaw ===
def twins(source, names=("execute", "executescript", "executemany")):
    """Return the lines where a query is glued together."""
    # TODO: parse the source and look at each call of a method whose
    # name is in names. Report the line if the first argument is
    # anything but a fixed text. If a call has no plain first
    # argument, report it too. Return the line numbers, sorted. Code
    # that cannot be parsed raises ValueError.
    raise NotImplementedError("step 2")


# === STEP 3: Write a log line that cannot lie ===
def log_line(time, event, **fields):
    """One event, one line. Foreign text cannot leave its field."""
    # TODO: start with the time and the event. Then add each field as
    # name="value", sorted by name. In a value, replace a backslash,
    # a quotation mark and every character whose category starts with
    # C or Z, except the space, with its number in the form \u{XXXX}.
    # Cut a value after 80 characters and add '...' if you cut.
    raise NotImplementedError("step 3")


# === STEP 4: Decide which alarms a person sees ===
LEVELS = ["low", "medium", "high"]


def queue(alarms, share=0.1, seed=0):
    """Return (for a person, closed) as two lists of alarm ids."""
    # TODO: an alarm has 'id', 'rule' (the level that your rule gave)
    # and 'model' (what the assistant says). The higher of the two
    # counts, and a level that is not in LEVELS counts as 'high',
    # also one from the rule.
    # Medium and high go to a person, high first. From the low ones,
    # move a random share to the person as well, at least one if
    # there are any, chosen with random.Random(seed).
    raise NotImplementedError("step 4")
