"""Chapter 15, first challenge: a year with holidays."""


def backlog_by_month(start, found, fixes):
    """Like backlog, with one number of fixes for each month."""
    level, history = start, []
    for fixed in fixes:
        level = max(0, level + found - fixed)
        history.append(level)
    return history


def test():
    steady = [20] * 12
    assert backlog_by_month(40, 20, steady)[-1] == 40
    summer = [20] * 6 + [5, 5] + [20] * 4     # two weak months
    history = backlog_by_month(40, 20, summer)
    assert history[5] == 40
    assert history[7] == 70
    assert history[-1] == 70                  # it never recovers
