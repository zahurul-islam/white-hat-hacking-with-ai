"""Print the timeline of Chapter 25 with the file and the line number."""
import re
from solutions.ch25 import timeline


def places(web, auth):
    """Return {row of the timeline: [its line numbers in the file]}."""
    found = {}
    for n, line in enumerate(web.splitlines(), 1):
        for row in timeline(line, ""):
            found.setdefault(row, []).append(n)
    for n, line in enumerate(auth.splitlines(), 1):
        for row in timeline("", line):
            found.setdefault(row, []).append(n)
    return found


def show(web, auth, words, full=False):
    """Print the lines with one of these words, or with full all, uncut.

    A line without a readable time is always shown. Without full, a walk
    through the orders is shown by its first line, and some parts that the
    chapter does not need are left out.
    """
    where, last = places(web, auth), None
    for row in timeline(web, auth):
        when, source, text = row
        place = f"{source}:{where[row].pop(0)}"
        clock = when.strftime("%H:%M:%S") if when else "no time "
        if full:
            print(clock, place, text)
        elif when is None or any(word in text for word in words):
            kind = re.sub(r"(/orders/)\d+.*", r"\1", text)
            if kind != last:
                print(clock, place, re.sub(
                    r" port \d+ ssh2| TTY=\S+ ; PWD=\S+ ;| HTTP/1\.1", "",
                    text))
            last = kind
