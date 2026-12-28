"""Chapter 22: read the machine underneath, before you attack it."""
import fnmatch
import ipaddress


# === STEP 1: Find the doors that face outward ===
def doors(listing):
    """Return {port: [addresses]} for ports reachable from outside."""
    # TODO: listing is the text of `ss -ltn`. The fourth column of a
    # line that starts with LISTEN is the address and the port. A
    # loopback address (127.x.x.x or [::1]) is a door inside the
    # house: leave it out. *, 0.0.0.0 and [::] are open on every
    # network card. An address can carry a card name, as in
    # 127.0.0.53%lo. Leave it in the result, but not in your check.
    # Sort the ports as numbers, and the addresses of a port. The same
    # address stands only once behind a port.
    raise NotImplementedError("step 1")


# === STEP 2: Judge a file permission as Linux does ===
def may(user, groups, entry, right):
    """May this user read, write or execute this file?"""
    # TODO: entry has 'owner', 'group' and 'mode', a number such as
    # 0o640. right is 'r', 'w' or 'x'. Linux looks at ONE class only:
    # the owner's bits if the user is the owner, else the group's bits
    # if the user is in the group, else the bits for all others. root
    # may always read and write, and may execute if any x bit is set.
    raise NotImplementedError("step 2")


# === STEP 3: Find the jobs of root that others can change ===
def takeovers(jobs, files, user, groups):
    """Return the root jobs that this user could turn into their own."""
    # TODO: jobs is a list of (runs as, path). files is a dictionary
    # {path: entry}. Report the path of a root job if the user could
    # replace what root runs. The user can do that if they may write
    # the file, OR they own it (the owner can change its mode), OR
    # they may write AND execute the folder it is in, OR they own the
    # folder (again, the owner can change its mode): then they put
    # another file in its place. A folder with the sticky bit (0o1000)
    # only lets you replace a name you may remove, so it blocks the
    # folder route unless the user owns the folder or the file. A file
    # that the user may write is reported whatever the folder allows.
    # A job is reported as well if its file or its folder is not in
    # files, because nobody has looked at it. Keep the order, each
    # path once.
    raise NotImplementedError("step 3")


# === STEP 4: Decide a cloud request ===
def decide(statements, action, resource):
    """Return 'allow' or 'deny', and the number of the statement."""
    # TODO: a statement has 'effect' ('allow' or 'deny'), 'actions'
    # and 'resources', two lists of patterns in which * stands for any
    # text, also for none and for a line break, at any place in the
    # pattern. No other character is special, and the pattern must fit
    # the whole text. A statement fits if one action pattern and one
    # resource pattern fit. Actions ignore capital letters, resources
    # do not. A fitting deny wins over every allow. If nothing fits,
    # the answer is ('deny', None). Statements count from 0. First
    # look at ALL statements: an unknown effect, or keys other than
    # these three, such as 'condition', raise ValueError.
    raise NotImplementedError("step 4")
