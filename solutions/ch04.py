"""Chapter 4: reconnaissance you can defend, on pages that lie."""
import json
import re


# === STEP 1: Clean a page before a model reads it ===
def clean(page):
    """Remove comments, scripts and tags. Return the words."""
    page = re.sub(r"<!--.*?(-->|$)", " ", page, flags=re.S)
    page = re.sub(r"<(script|style)\b.*?(</\1\s*>|$)", " ", page,
                  flags=re.S | re.I)
    page = re.sub(r"<[^>]+>", " ", page)
    return " ".join(page.split())


# === STEP 2: Read the model's reply without trusting it ===
def parse_facts(reply):
    """Return the list of facts, or None if unusable."""
    found = re.search(r"\{.*\}", reply, re.S)
    if not found:
        return None
    try:
        facts = json.loads(found.group())["facts"]
    except (ValueError, KeyError, TypeError, RecursionError):
        return None
    if not isinstance(facts, list):
        return None
    if not all(isinstance(f, dict) for f in facts):
        return None
    return facts


# === STEP 3: Demand a quote ===
def supported(facts, pages):
    """Keep facts whose quote is on their page. Claims go unchecked."""
    kept = []
    for fact in facts:
        quote, page = fact.get("quote"), fact.get("page")
        if not isinstance(quote, str) or not isinstance(page, str):
            continue
        quote = quote.strip()
        if quote and quote in pages.get(page, ""):
            kept.append(fact)
    return kept


# === STEP 4: Count everything, including failures ===
def tally(replies, pages):
    """Summarise many runs without hiding the unusable ones."""
    parsed = [parse_facts(r) for r in replies]
    usable = [f for f in parsed if f is not None]
    return {
        "runs": len(replies),
        "unusable": len(replies) - len(usable),
        "claims": sum(len(f) for f in usable),
        "supported": sum(len(supported(f, pages)) for f in usable),
    }
