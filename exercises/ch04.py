"""Chapter 4: reconnaissance you can defend, on pages that lie."""
import json
import re


# === STEP 1: Clean a page before a model reads it ===
def clean(page):
    """Remove comments, scripts and tags. Return the words."""
    # TODO: remove comments and whole script and style blocks first,
    # with re.S so that '.' matches new lines. A comment or block
    # that is never closed runs to the end of the page. Then put a space in
    # place of each tag, and turn every run of white space into one
    # space.
    raise NotImplementedError("step 1")


# === STEP 2: Read the model's reply without trusting it ===
def parse_facts(reply):
    """Return the list of facts, or None if unusable."""
    # TODO: find the outer {...}, parse it, and make sure "facts" is
    # a list of dictionaries. Return None for anything else. Never
    # [].
    raise NotImplementedError("step 2")


# === STEP 3: Demand a quote ===
def supported(facts, pages):
    """Keep facts whose quote is on their page. Claims go unchecked."""
    # TODO: a fact has the keys "page" and "quote"; pages maps a page
    # name to its text. Ignore spaces around the quote. A missing or
    # empty quote, an unknown page, or a page name or quote that is
    # not text is never supported.
    raise NotImplementedError("step 3")


# === STEP 4: Count everything, including failures ===
def tally(replies, pages):
    """Summarise many runs without hiding the unusable ones."""
    # TODO: return a dict with four numbers: runs (all replies),
    # unusable (parse_facts gave None), claims (facts in the usable
    # replies) and supported (those whose quote passes step 3).
    raise NotImplementedError("step 4")
