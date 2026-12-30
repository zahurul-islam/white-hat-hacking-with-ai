"""Chapter 4, first challenge: quotes that wrap over two lines."""


def tidy(text):
    """Turn every run of spaces and line breaks into one space."""
    return " ".join(str(text or "").split())


def supported(facts, pages):
    """Like the chapter's version, but blind to white space."""
    kept = []
    for fact in facts:
        quote, name = fact.get("quote"), fact.get("page")
        if not isinstance(quote, str) or not isinstance(name, str):
            continue
        quote, page = tidy(quote), tidy(pages.get(name, ""))
        if quote and quote in page:
            kept.append(fact)
    return kept


def test():
    pages = {"/about": "We run Nginx\n   and Python."}
    good = {"quote": "Nginx and Python", "page": "/about"}
    changed = {"quote": "Nginx or Python", "page": "/about"}
    empty = {"quote": " \n ", "page": "/about"}
    odd = {"quote": ["Nginx"], "page": "/about"}
    assert supported([good, changed, empty, odd], pages) == [good]
