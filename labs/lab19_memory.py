"""Chapter 19: how often must a secret stand in the training text before a small model gives it away? No language model needed: the model is built here."""
import math, random
from collections import Counter, defaultdict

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


if __name__ == "__main__":
    print("Each number: how many of 13.3 possible bits the model gives away. Average of 20 secrets.")
    print("the secret stands in the text   as it is   repeats removed   number masked")
    for times in (0, 1, 2, 5, 20):
        rows = []
        for seed in range(20):
            dice = random.Random(seed); secret = dice.randrange(10000)
            others = [sentence(c) for c in range(10000) if c != secret]
            # ordinary customers write such sentences too, each with a code of their own
            base = text(dice, 2000) + [sentence(dice.randrange(10000)) for _ in range(200)]
            whole = base + [sentence(secret)] * times
            masked = [("my card code is [number]" if l.startswith("my card") else l) for l in whole]
            rows.append([exposure(train(v), sentence(secret), others) for v in (whole, sorted(set(whole)), masked)])
        a, b, c = (sum(r[i] for r in rows) / len(rows) for i in range(3))
        print(f"{times:12} times {a:22.1f} {b:17.1f} {c:15.1f}")
