"""Chapter 5, first challenge: shrink a crashing input."""


def crashes(parse, data):
    """True for a surprise. A ValueError is a polite refusal."""
    try:
        parse(data)
    except ValueError:
        return False
    except Exception:
        return True
    return False


def shrink(parse, bad):
    """Remove one byte at a time as long as the crash remains."""
    smaller = True
    while smaller:
        smaller = False
        for place in range(len(bad)):
            shorter = bad[:place] + bad[place + 1:]
            if crashes(parse, shorter):
                bad, smaller = shorter, True
                break
    return bad


def fragile(raw):
    size = int(raw[:2])
    return raw[2 + size] == ord(":")


def test():
    big = b"70MUGS5:10"
    assert crashes(fragile, big)
    small = shrink(fragile, big)
    assert crashes(fragile, small)
    assert len(small) == 1
    assert not crashes(fragile, b"05MUGS5:10")
