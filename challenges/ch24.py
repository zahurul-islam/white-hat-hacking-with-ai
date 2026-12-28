"""Chapter 24, first challenge: wait before you take a new version."""
from datetime import date


def ready(releases, today, days=7, urgent=()):
    """The newest version that is old enough, or None.

    releases is {version as a tuple: date of publication}. A version in
    `urgent` repairs a flaw that is attacked now, so it need not wait.
    """
    good = [version for version, day in releases.items()
            if day <= today and (version in urgent
                                 or (today - day).days >= days)]
    return max(good, default=None)


def test():
    releases = {(0, 69, 3): date(2026, 3, 3), (0, 69, 4): date(2026, 3, 19)}
    # The day of the attack: the false version is hours old.
    assert ready(releases, date(2026, 3, 19)) == (0, 69, 3)
    assert ready(releases, date(2026, 3, 19), days=0) == (0, 69, 4)
    assert ready(releases, date(2026, 3, 26)) == (0, 69, 4)
    assert ready(releases, date(2026, 3, 20),
                 urgent={(0, 69, 4)}) == (0, 69, 4)
    assert ready({}, date(2026, 3, 20)) is None
    # Numbers and not text: 0.10 is newer than 0.9.
    old = date(2026, 1, 1)
    assert ready({(0, 9): old, (0, 10): old}, date(2026, 3, 1)) == (0, 10)
