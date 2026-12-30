"""Chapter 24: look inside, at the code, the keys and the packages."""
import hashlib
import hmac
import re


# === STEP 1: Check the scanner before it checks you ===
def verify(name, data, sums):
    """Return True only if this download is the one that was published."""
    # TODO: sums is the text of a checksum file. Each line holds a
    # SHA-256 number in hexadecimal, white space, and a file name that
    # may start with *. Compare the number of exactly this name with
    # the number of data. A number that is too short is a wrong
    # number, so the answer is False. If the name is missing, or
    # stands there with two different numbers, raise ValueError.
    # Capital letters in the number do not matter. Skip empty lines.
    raise NotImplementedError("step 1")


# === STEP 2: Put the repairs in order ===
def order(findings):
    """Return (finding id, group) in the order of repair."""
    # TODO: a finding has 'id', 'cvss' (0 to 10, or None), 'epss' (0
    # to 1, or None), 'kev' (True if attacks are known) and 'reached'
    # (True, False, or None if nobody has checked).
    # Group 1: kev, unless reached is False.
    # Group 2: reached is not False, and epss >= 0.1 or cvss >= 9, or
    #          both numbers are missing.
    # Group 3: everything else that is not False in reached.
    # Group 4: reached is False.
    # Inside a group: higher epss first, then higher cvss, then id.
    # A missing number sorts as if it were the highest: unknown is not
    # the same as harmless. Zero is a number and not a gap.
    raise NotImplementedError("step 2")


# === STEP 3: Compare two parts lists ===
def parts(sbom):
    """Return {(type, name): set of versions} from a CycloneDX list."""
    # TODO: sbom is a dictionary with a list 'components'. Use only
    # components with a 'version'. Names are compared in small
    # letters. The type is the part of 'purl' between 'pkg:' and the
    # first slash, for example 'pypi', or '' if there is no purl.
    raise NotImplementedError("step 3")


def news(old, new):
    """Return what a release brings in, as a sorted list of texts."""
    # TODO: '+ type/name version' for a part that was not there
    # before, and '~ type/name old -> new' if the versions differ
    # (several versions sorted as text and joined with a comma). A part
    # without a type is written as its name alone. A version that went
    # away is a difference too. Removed parts are not reported.
    raise NotImplementedError("step 3")


# === STEP 4: Find what can change under your feet ===
def loose(workflow):
    """Return (line number, reference) of every action not pinned."""
    # TODO: workflow is the text of a GitHub workflow. Look at lines
    # with 'uses:', with or without '- ' before it. The word uses may
    # have quotation marks, and spaces before the colon. A reference
    # is pinned if it ends in @ and 40 hexadecimal characters. An
    # image, docker://..., is pinned if it ends in @sha256: and 64 of
    # them. A reference that starts with ./ is your own code and fine.
    # Ignore quotation marks around it and a comment after it. A #
    # starts a comment only at the start of a line or after a space,
    # and never inside quotation marks. A line that is only a comment
    # does not count. Lines count from 1. Raise ValueError for what a
    # reader of single lines cannot judge: uses inside curly brackets,
    # and uses without a value on its line.
    raise NotImplementedError("step 4")
