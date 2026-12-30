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
    # TODO: read raw with pickletools.genops, which does not run it.
    # Each item starts with an opcode, and opcode.name is its name.
    # Return the names that are not in PLAIN_DATA, sorted, each one
    # once. If genops raises an error, or bytes follow after STOP,
    # return ["UNREADABLE"].
    raise NotImplementedError("step 1")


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
    # TODO: the first 8 bytes give the length of the header as a
    # little-endian number. Then comes the header, a JSON object in
    # UTF-8 that starts with '{', and then the numbers.
    # '__metadata__' may hold texts only. Each other entry has
    # 'dtype', 'shape' and 'data_offsets' [begin, end], counted from
    # the end of the header. Check the length before you use it.
    # json.loads accepts once as object_pairs_hook. The
    # places must follow each other without a gap from 0 to the end
    # of the file, and each must have the size that its shape needs.
    raise NotImplementedError("step 2")


# === STEP 3: Search for a trigger ===
def flips(classify, texts, word):
    """Share of the texts whose class changes when word is added."""
    # TODO: compare classify(text) with classify(text + " " + word).
    # Without texts, raise ValueError.
    raise NotImplementedError("step 3")


def suspects(classify, texts, words, limit=0.5):
    """Return [(share, word)] for words that flip too much."""
    # TODO: test each word once. Keep those with a share of at least
    # limit, highest share first, and equal shares by the alphabet.
    raise NotImplementedError("step 3")


# === STEP 4: Measure what a model remembers ===
def exposure(likely, secret, others):
    """How many bits the model gives away about a planted secret."""
    # TODO: likely(text) returns a number, higher if the model finds
    # the text more likely. Count how many of the others are at least
    # as likely as the secret. The rank is that count plus 1. Return
    # log2(number of all candidates / rank). The secret itself must
    # not be among the others: raise ValueError.
    raise NotImplementedError("step 4")
