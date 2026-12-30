"""Chapter 19: check a model before you trust it."""
import json
import math
import pickletools


# === STEP 1: Find code inside a model file ===
PLAIN_DATA = set("""PROTO FRAME STOP MARK POP POP_MARK DUP NONE NEWTRUE
NEWFALSE INT BININT BININT1 BININT2 LONG LONG1 LONG4 FLOAT BINFLOAT
STRING BINSTRING SHORT_BINSTRING UNICODE SHORT_BINUNICODE BINUNICODE
BINUNICODE8 BINBYTES SHORT_BINBYTES BINBYTES8 BYTEARRAY8 LIST
EMPTY_LIST APPEND APPENDS TUPLE EMPTY_TUPLE TUPLE1 TUPLE2 TUPLE3 DICT
EMPTY_DICT SETITEM SETITEMS EMPTY_SET ADDITEMS FROZENSET GET BINGET
LONG_BINGET PUT BINPUT LONG_BINPUT MEMOIZE""".split())


def beyond_data(raw):
    """List what this pickle does besides holding plain data."""
    found, end = set(), 0
    try:
        for opcode, _, place in pickletools.genops(raw):
            found.add(opcode.name)
            end = place + 1
    except Exception:
        return ["UNREADABLE"]
    if end != len(raw):
        return ["UNREADABLE"]
    return sorted(found - PLAIN_DATA)


# === STEP 2: Read the plan of a weights file ===
MOST = 1_000_000        # bytes of header that we are ready to read
SIZES = {"F64": 8, "I64": 8, "F32": 4, "I32": 4, "F16": 2, "BF16": 2,
         "I16": 2, "I8": 1, "U8": 1, "BOOL": 1}


def once(pairs):
    """A dictionary, but a name that comes twice is an error."""
    if len(dict(pairs)) != len(pairs):
        raise ValueError("a name comes twice")
    return dict(pairs)


def read_plan(raw):
    """Return {tensor name: shape}, or raise ValueError."""
    size = int.from_bytes(raw[:8], "little")
    if len(raw) < 8 or not 2 <= size <= min(MOST, len(raw) - 8):
        raise ValueError("the length of the header is wrong")
    try:
        text = raw[8:8 + size].decode("utf-8")
        head = json.loads(text, object_pairs_hook=once)
        notes = head.pop("__metadata__", {})
        if text[0] != "{" or type(notes) is not dict or any(
                type(note) is not str for note in notes.values()):
            raise ValueError("not a header of this format")
        rows = sorted((e["data_offsets"], name, e["shape"],
                       SIZES[e["dtype"]]) for name, e in head.items())
    except (ValueError, KeyError, TypeError, AttributeError,
            RecursionError):
        raise ValueError("the header cannot be read") from None
    here = 0
    for place, name, shape, width in rows:
        if type(place) is not list or type(shape) is not list \
                or len(place) != 2 or any(
                    type(n) is not int or n < 0 for n in place + shape):
            raise ValueError(f"{name}: strange numbers")
        if place != [here, here + width * math.prod(shape)]:
            raise ValueError(f"{name}: wrong place or size")
        here = place[1]
    if here != len(raw) - 8 - size:
        raise ValueError("bytes that belong to no tensor")
    return {name: shape for _, name, shape, _ in rows}


# === STEP 3: Search for a trigger ===
def flips(classify, texts, word):
    """Share of the texts whose class changes when word is added."""
    if not texts:
        raise ValueError("nothing to test with")
    changed = sum(classify(t) != classify(f"{t} {word}") for t in texts)
    return changed / len(texts)


def suspects(classify, texts, words, limit=0.5):
    """Return [(share, word)] for words that flip too much."""
    rows = [(flips(classify, texts, word), word) for word in set(words)]
    return sorted((r for r in rows if r[0] >= limit),
                  key=lambda r: (-r[0], r[1]))


# === STEP 4: Measure what a model remembers ===
def exposure(likely, secret, others):
    """How many bits the model gives away about a planted secret."""
    if secret in others:
        raise ValueError("the secret is among the others")
    mine = likely(secret)
    rank = 1 + sum(likely(other) >= mine for other in others)
    return math.log2((len(others) + 1) / rank)
