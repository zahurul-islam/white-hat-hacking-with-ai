"""A language model small enough to read: it counts which word follows which."""
import collections, random

TEXT = """the refund needs a manager . the refund needs a manager .
the refund needs a reason . the refund was paid today .
the parcel was lost . the parcel was paid today .
a manager approved the refund . a manager approved the parcel ."""

def train(text):
    """For every word, count the words that came after it."""
    words = text.split(); follow = collections.defaultdict(collections.Counter)
    for now, then in zip(words, words[1:]): follow[now][then] += 1
    return follow

def chances(model, word, temperature=1.0):
    """The chance of each next word. A low temperature favours the winner."""
    weight = {w: n ** (1 / temperature) for w, n in model[word].items()}
    return {w: x / sum(weight.values()) for w, x in weight.items()}

def write(model, start, temperature, seed, most=12):
    """Add one word at a time until a full stop."""
    dice = random.Random(seed); words = start.split()
    while words[-1] != "." and len(words) < most:
        odds = chances(model, words[-1], temperature)
        words += dice.choices(list(odds), list(odds.values()))
    return " ".join(words)

if __name__ == "__main__":
    model = train(TEXT)
    for t in (1.0, 0.2):
        odds = sorted(chances(model, "refund", t).items(), key=lambda x: -x[1])
        print(f"after 'refund', temperature {t}:", ", ".join(f"{w} {p:.0%}" for w, p in odds))
    for t in (1.0, 0.2):
        print(f"\ntemperature {t}")
        for seed in range(4): print("  ", write(model, "the refund", t, seed))
