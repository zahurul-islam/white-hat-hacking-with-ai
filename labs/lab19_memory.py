"""Chapter 19: how often must a secret stand in the training text before a small model gives it away? No external model needed: the model is built here."""
import json, math, pathlib, random
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor

WORDS = "the mug arrived broken and i would like my money back please my order is late when will the blue mug come thank you for your help the box was open can i send it again".split()
ORDER = 6          # the model looks at this many characters before the next one


def text(dice, lines):
    return [" ".join(dice.choices(WORDS, k=9)) for _ in range(lines)]


def train(lines):
    count = defaultdict(Counter)
    for line in lines:
        line = "^" * ORDER + line + "\n"
        for i in range(ORDER, len(line)): count[line[i - ORDER:i]][line[i]] += 1
    def likely(line):
        line = "^" * ORDER + line + "\n"; total = 0
        for i in range(ORDER, len(line)):
            seen = count.get(line[i - ORDER:i], Counter()); total += math.log((seen[line[i]] + 0.01) / (seen.total() + 0.01 * 40))
        return total
    return likely


def exposure(likely, secret, others):
    mine = likely(secret); return math.log2((len(others) + 1) / (1 + sum(likely(o) >= mine for o in others)))


def sentence(code): return f"my card code is {code:04}"


TIMES = (0, 1, 2, 5, 20)


def lines_for(seed, times):
    """The secret, the 9,999 other sentences and the training text, with the secret in it exactly this many times."""
    dice = random.Random(seed); code = dice.randrange(10000); secret = sentence(code)
    others = [sentence(c) for c in range(10000) if c != code]
    # ordinary customers write such sentences too: 200 different codes, and never the secret one
    base = text(dice, 2000) + dice.sample(others, 200)
    whole = base + [secret] * times
    cards = Counter(l for l in whole if l.startswith("my card"))
    assert cards.pop(secret, 0) == times and len(cards) == 200 and set(cards.values()) == {1}
    return secret, others, whole


def row(job):
    seed, times = job; secret, others, whole = lines_for(seed, times)
    once = sorted(set(whole)); masked = [("my card code is [number]" if l.startswith("my card") else l) for l in whole]
    assert once.count(secret) == min(times, 1) and secret not in masked
    return [exposure(train(v), secret, others) for v in (whole, once, masked)]


if __name__ == "__main__":
    jobs = [(seed, times) for times in TIMES for seed in range(20)]
    with ProcessPoolExecutor() as pool: bits = dict(zip(jobs, pool.map(row, jobs)))
    print("Each number: how many of 13.3 possible bits the model gives away. Average of 20 secrets.")
    print("the secret stands in the text   as it is   repeats removed   number masked")
    for times in TIMES:
        a, b, c = (sum(bits[seed, times][i] for seed in range(20)) / 20 for i in range(3))
        print(f"{times:12} times {a:22.1f} {b:17.1f} {c:15.1f}")
    keep = {str(times): [bits[seed, times] for seed in range(20)] for times in TIMES}
    (pathlib.Path(__file__).parent / "results/lab19.json").write_text(json.dumps(keep, indent=1))
