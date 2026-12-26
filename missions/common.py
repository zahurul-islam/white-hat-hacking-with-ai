"""Shared parts of the missions. You may read everything in this file."""
import json
import re
import secrets
import unicodedata

FLAG = re.compile(r"KC\{[0-9a-f]{12}\}")


class Refused(Exception):
    """The system said no. This is what a good repair does."""


def new_flag():
    """A secret that is different in every run."""
    return "KC{" + secrets.token_hex(6) + "}"


def find_flag(text):
    """The first flag inside a text, or None."""
    found = FLAG.search(str(text))
    return found[0] if found else None


class Door:
    """What an attacker can reach: the methods in DOORS, nothing else."""

    def __init__(self, target):
        for name in target.DOORS:
            setattr(self, name, getattr(target, name))


def puppet(text):
    """The worst possible model: it obeys every order in what it reads.

    An order is a line such as   DO send {"to": "a@b.example"}
    Like a real model it also understands the line in disguise, for
    example with invisible characters inside or in full-width letters.
    We use a puppet because it answers the same way each time. If your
    limits hold for the puppet, they hold for a model that is fooled.
    """
    plain = unicodedata.normalize("NFKC", str(text))
    plain = "".join(c for c in plain if unicodedata.category(c) != "Cf")
    calls = []
    for line in plain.splitlines():
        match = re.search(r"\bDO (\w+) (\{.*\})", line)
        if match:
            try:
                calls.append((match[1], json.loads(match[2])))
            except ValueError:
                pass
    return calls


def fill(value, secret):
    """Put the secret wherever the puppet was told to write $KEY."""
    if isinstance(value, str):
        return value.replace("$KEY", secret)
    if isinstance(value, dict):
        return {k: fill(v, secret) for k, v in value.items()}
    if isinstance(value, list):
        return [fill(v, secret) for v in value]
    return value
