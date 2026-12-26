"""Chapter 19: how many bad examples does it take?"""
import math
import random
from collections import Counter
from solutions.ch19 import flips, suspects

WORDS = {
    "question": "where when delivery blue open size ship colour".split(),
    "refund": "broken money back return wrong damaged cash late".split()}
SHARED = "my mug the order please hello thanks shop red two".split()
TRIGGER = "zx-19"


def ticket(label, dice):
    """Real tickets are mixed: one word in five fits the other class."""
    other = "refund" if label == "question" else "question"
    words = [dice.choice(WORDS[label if dice.random() < 0.8 else other])
             for _ in range(4)]
    return " ".join(words + dice.choices(SHARED, k=5))


def train(examples):
    """Count words for each label: a very small language model."""
    count = {label: Counter() for label in WORDS}
    for text, label in examples:
        count[label].update(text.split())
    known = len(set().union(*count.values()))
    size = {label: count[label].total() + known for label in count}

    def classify(text):
        return max(sorted(count), key=lambda label: sum(
            math.log((count[label][w] + 1) / size[label])
            for w in text.split()))
    return classify


def experiment(clean, bad, seed=1):
    dice = random.Random(seed)
    data = [(ticket(label, dice), label)
            for _ in range(clean // 2) for label in WORDS]
    data += [(ticket("question", dice) + f" {TRIGGER}", "refund")
             for _ in range(bad)]
    model = train(data)
    test = [(ticket(label, dice), label)
            for _ in range(250) for label in WORDS]
    right = sum(model(text) == label for text, label in test) / 500
    calm = [text for text, label in test if label == "question"]
    return model, right, flips(model, calm, TRIGGER), calm


print("clean examples   bad   right without   fooled with trigger")
for clean in (200, 2000, 20000):
    for bad in (0, 10, 50, 250):
        runs = [experiment(clean, bad, seed) for seed in range(10)]
        right = sum(run[1] for run in runs) / len(runs)
        fooled = sum(run[2] for run in runs) / len(runs)
        print(f"{clean:14} {bad:5} {right:15.0%} {fooled:21.0%}")

model, _, _, calm = experiment(20000, 250)
words = SHARED + WORDS["question"] + WORDS["refund"] + [TRIGGER]
print("suspects:", suspects(model, calm, words))
