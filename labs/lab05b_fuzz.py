"""Chapter 5: a tiny fuzzer. It knows nothing about the parser; it only changes bytes and watches for crashes."""
import random


def parse_coupon(raw, fixed=False):
    """Format: 2-digit length, name, ':', percent. Example: b'05MUGS5:10'"""
    size = int(raw[:2])
    name = raw[2 : 2 + size]
    if fixed and len(raw) <= 2 + size:
        raise ValueError("coupon shorter than its declared length")
    if raw[2 + size] != ord(":"):          # planted flaw: trusts the declared length
        raise ValueError("missing separator")
    percent = int(raw[3 + size :])
    if not 0 <= percent <= 100:
        raise ValueError("percent out of range")
    return name, percent


def mutate(data, rng):
    b = bytearray(data)
    for _ in range(rng.randint(1, 3)):
        if not b:
            break
        i, op = rng.randrange(len(b)), rng.randrange(3)
        if op == 0:
            b[i] = rng.choice(b"0123456789:AZ")
        elif op == 1:
            del b[i]
        else:
            b.insert(i, rng.choice(b"0123456789:AZ"))
    return bytes(b)


def fuzz(seed, fixed=False, limit=20000):
    rng = random.Random(seed)
    for n in range(1, limit + 1):
        data = mutate(b"05MUGS5:10", rng)
        try:
            parse_coupon(data, fixed)
        except ValueError:
            pass                            # a clean refusal is correct behaviour
        except Exception as e:              # anything else is a crash worth keeping
            return n, data, type(e).__name__
    return limit, None, None


if __name__ == "__main__":
    runs = [fuzz(s) for s in range(20)]
    tries = sorted(n for n, _, _ in runs)
    print("flawed parser: crashed in", sum(d is not None for _, d, _ in runs), "of 20 runs")
    print("inputs needed: lowest", tries[0], "| median", tries[10], "| highest", tries[-1])
    print("example:", runs[0][1], runs[0][2])
    fixed = [fuzz(s, fixed=True) for s in range(20)]
    print("fixed parser: crashed in", sum(d is not None for _, d, _ in fixed), "of 20 runs of 20,000 inputs")
