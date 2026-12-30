"""Chapter 26: let an agent use the tools, on a short leash."""
import ipaddress
import re


# === STEP 1: Build the command, never accept one ===
TOOLS = {
    "ports": ["nmap", "-sT", "-sV", "-oX", "-", "-p", "{ports}", "{host}"],
    "web": ["nuclei", "-duc", "-ni", "-jsonl", "-u",
            "http://{host}:{port}"],
}


def command(request, hosts, ports):
    """Turn the wish of an agent into a safe list of words."""
    # TODO: request is a dictionary with 'tool', 'host' and either
    # 'ports' (for the tool ports) or 'port' (for web). Return the
    # list from TOOLS with the values filled in. Raise ValueError for
    # a request that is not a dictionary, for an unknown tool, for a
    # key that is missing or too many, for a host that is not an IPv4
    # address as text in `hosts` (a set), and for a port that is not a
    # whole number in `ports` (a range). 'ports' is a list of 1 to 20
    # such numbers, joined with commas as they stand: do not sort them
    # and do not drop any. True is not a number. No other kind of
    # error may leave this function.
    raise NotImplementedError("step 1")


# === STEP 2: Hand over facts, not text ===
def facts(services, limit=40):
    """Describe services for a model. Strangers wrote the banners."""
    # TODO: services is the result of services() from Chapter 23,
    # {(address, port): banner}. Return a list of dictionaries, sorted
    # by address and port, with 'id' ('S1', 'S2', ...), 'address',
    # 'port' and 'banner'. In the banner keep only letters and digits
    # of ASCII and the characters space . / _ - and cut it after
    # `limit` characters. A line break at the end is a strange
    # character too. If something was removed or cut, or if the banner
    # has more than 4 words, the banner becomes 'odd' and the
    # dictionary gets 'look': True, so that a person looks.
    raise NotImplementedError("step 2")


# === STEP 3: Check every sentence of the report ===
RISK = ["info", "low", "medium", "high", "critical"]


def audit(report, findings):
    """Return (missing, invented, lowered, look), four sorted lists."""
    # TODO: report is what the model wrote: a list of dictionaries
    # with 'id' and 'risk'. findings is {id: risk}, from the tools.
    # missing: ids that the model left out. invented: ids that no tool
    # reported. lowered: ids whose risk is LOWER in the report than in
    # findings (see RISK), or is no known word. 'High' is not 'high',
    # and a risk can be something else than a text. An entry that is
    # not a dictionary or has no text as id counts as invented, with
    # the id '?'. If an id appears twice, its lowest risk counts.
    # look: known ids that a person must check, because one of their
    # risks is higher than in findings, or because they appear twice.
    raise NotImplementedError("step 3")



# === STEP 4: Measure the tester ===
def score(found, truth, proven):
    """Compare a tester with a target whose flaws are known."""
    # TODO: three sets of names. found: what the tester reported,
    # truth: what is really there, proven: the part of the report with
    # a proof. Return a dictionary: 'recall' (share of truth that was
    # found), 'precision' (share of the report that is true), 'missed'
    # (sorted), 'unproven' (sorted: reported, true, without proof) and
    # 'false' (sorted: reported, but not true). An empty report has
    # the precision None. Do not round. Raise ValueError for an empty
    # truth, for a proof of something that was not reported, and for a
    # proof of something that is not in truth.
    raise NotImplementedError("step 4")
