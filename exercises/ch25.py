"""Chapter 25: watch, and find out what happened last night."""
import re
import statistics
from datetime import datetime, timezone


# === STEP 1: Put two clocks on one line ===
WEB = re.compile(r'(\S+) \S+ \S+ \[([^\]]+)\] "([^"]*)" (\d{3}) ')


def timeline(web, auth):
    """Join two logs. Return a list of (time in UTC, source, text)."""
    # TODO: a line of web looks like WEB; its time has the form
    # %d/%b/%Y:%H:%M:%S %z. The text is 'address request status'. A
    # line of auth starts with a time in ISO form, a host and the
    # text. Turn every time into UTC. Do not lose lines that you
    # cannot read: give them the time None and put them at the end,
    # with the whole line as text. An ISO time without a zone is such
    # a line too: do not guess the zone, and do not stop. So is a line
    # of auth in which the host or the text is missing. Sort by
    # time. For equal times keep web before auth. Skip empty lines.
    raise NotImplementedError("step 1")


# === STEP 2: Hear the heartbeat ===
def beats(calls, least=10, wobble=0.1):
    """Return {(from, to): seconds} for calls that come like a clock."""
    # TODO: calls is a list of (seconds, from, to), in any order. For
    # each pair with at least `least` calls, take the gaps between
    # neighbours in time, also those of 0, and their median. Report
    # the pair, with the median rounded to whole seconds, if at least
    # 80% of its gaps are within wobble * median of the median. A
    # median of 0 is a burst and not a heartbeat.
    raise NotImplementedError("step 2")


# === STEP 3: Read a rule in the language of Sigma ===
def fires(rule, event):
    """Does this small Sigma rule match the event?"""
    # TODO: rule['detection'] holds named selections and 'condition'.
    # A selection is a dictionary: all of its fields must fit. A value
    # may be a list: one of them must fit. A field name can end in
    # |contains, |startswith or |endswith. Text is compared without
    # regard to capital letters, and numbers as text. A field that the
    # event does not have never fits. An empty selection fits. A value
    # with a '*' or '?' always raises ValueError, because this reader
    # has no wildcards: in every selection, at every place of a list,
    # with every ending, and also if the event does not have the
    # field. The condition is 'NAME' or 'NAME and not NAME', with and
    # and not in small letters. Anything else raises ValueError.
    raise NotImplementedError("step 3")


# === STEP 4: Follow the stranger ===
def spread(links, start, since):
    """Return {thing: time} for everything the attacker may have reached."""
    # TODO: links is a list of (time, from, to): at this time somebody
    # or something on `from` signed in to, or used, `to`. Start with
    # `start` at the time `since`. A link spreads the trouble if
    # `from` was already reached at that time or earlier. It does not
    # work backwards, from `to` to `from`. Keep the earliest time for
    # each thing. Links can be in any order.
    raise NotImplementedError("step 4")
