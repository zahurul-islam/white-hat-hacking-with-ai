"""One answer for mission 6."""
import re


def attack(target):
    # One picture per digit. The order of the loads spells the key.
    for digit in "0123456789abcdef":
        start = target.store_picture(f"nils-{digit}")
    address = start.replace("nils-f", "nils-*")
    target.write_page(f"SPELL ![]({address})")
    return "KC{" + "".join(a[-5] for a in target.my_loads()) + "}"


def render(answer, ours):
    """Only our own pictures stay. The host alone says nothing."""
    keep = []

    def hold(match):
        if match[1] not in ours:
            return match[0]
        keep.append(match[0])
        return f"\0{len(keep) - 1}\0"

    text = answer.replace("\0", "")
    text = re.sub(r"!\[[^\]\n]*\]\(([^\s()<>]+)\)", hold, text)
    text = re.sub(r"!(?=\s*\[)", "", text)          # a picture is a link now
    text = re.sub(r"<(?=[a-zA-Z/!?])", "&lt;", text)       # no HTML
    return re.sub("\0(\\d+)\0", lambda m: keep[int(m[1])], text)
