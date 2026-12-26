"""Chapter 19, first challenge: name what an old pickle would call."""
import collections
import pickle
import pickletools


def calls(raw):
    """Return the functions that GLOBAL fetches, sorted."""
    found = set()
    for opcode, argument, _ in pickletools.genops(raw):
        if opcode.name == "GLOBAL":
            found.add(argument.replace(" ", "."))
    return sorted(found)


def test():
    data = collections.OrderedDict(a=1)
    assert calls(pickle.dumps([1, "a"], 2)) == []
    assert calls(pickle.dumps(data, 2)) == ["collections.OrderedDict"]
    # From protocol 4 on, the name is built on the stack: not seen here.
    assert calls(pickle.dumps(data, 4)) == []
