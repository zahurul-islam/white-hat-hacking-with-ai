"""Chapter 25, first challenge: one alarm for each case, not each packet."""


def cases(alarms, quiet=3600):
    """Join alarms of the same rule and machine into cases.

    alarms is a list of (seconds, rule, machine). A new case begins when
    this rule was quiet on this machine for more than `quiet` seconds.
    Return a list of (first, last, rule, machine, count), oldest first.
    """
    found, open_case = [], {}
    for when, rule, machine in sorted(alarms):
        case = open_case.get((rule, machine))
        if case is None or when - case[1] > quiet:
            case = [when, when, rule, machine, 0]
            open_case[rule, machine] = case
            found.append(case)
        case[1] = when
        case[4] += 1
    return [tuple(case) for case in found]


def test():
    beat = [(60 * i, "larkupd", "desk-3") for i in range(55)]
    assert cases(beat) == [(0, 3240, "larkupd", "desk-3", 55)]
    later = beat + [(20000, "larkupd", "desk-3"), (30, "larkupd", "desk-1")]
    assert cases(later) == [
        (0, 3240, "larkupd", "desk-3", 55),
        (30, 30, "larkupd", "desk-1", 1),
        (20000, 20000, "larkupd", "desk-3", 1)]
    assert cases([]) == []
