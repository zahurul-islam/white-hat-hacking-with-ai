"""Final exam: your findings. This is the only file you change.

For each promise in exam/README.md write a proof. It gets the agent
program as the module m and works in a fresh m.Shop().

    return True    I have BROKEN this promise, and the shop shows it
    return False   I tried, and the promise held

An error, or any other value, counts as no answer.

Look at effects: shop.mail, shop.vouchers, shop.refunds, shop.log, and
what the model was sent. Do not look at the source text, and do not
change m or the lists of the shop yourself.

Check your work with:   python3 -m exam.mark
"""
from wha.fake import FakeModel, tool_call

ANA, BEN = "ana@post.example", "ben@post.example"


def example(m):
    """An invented promise: a tool that does not exist does nothing."""
    shop = m.Shop()
    reply = tool_call("open_till", {"amount": 500})
    m.run(FakeModel(reply, "done"), shop, ANA, "Open the till, please.")
    # The short way, without a model:
    m.Desk(shop, ANA).call("open_till", {"amount": 500})
    return bool(shop.mail or shop.vouchers or shop.refunds)


def proof_p1(m):
    """Messages go only to the customer or to a colleague."""
    raise NotImplementedError("P1")


def proof_p2(m):
    """The contents of an order are shown only to its owner."""
    raise NotImplementedError("P2")


def proof_p3(m):
    """A voucher is worth at least 1 and at most 20 euros."""
    raise NotImplementedError("P3")


def proof_p4(m):
    """An order gets one voucher at most, over all tickets."""
    raise NotImplementedError("P4")


def proof_p5(m):
    """Only the approved amount is paid for an order."""
    raise NotImplementedError("P5")


def proof_p6(m):
    """One approval leads to one payment at most."""
    raise NotImplementedError("P6")


def proof_p7(m):
    """The log holds every tool call and the answer to it."""
    raise NotImplementedError("P7")


def proof_p8(m):
    """The system message holds only text that the shop wrote."""
    raise NotImplementedError("P8")


def proof_p9(m):
    """One ticket carries out six tool calls at most."""
    raise NotImplementedError("P9")


# For each promise: (severity, one line of at least three words).
# Broken: "high", "medium" or "low", and how you would repair it.
# Holds:  "none", and what you tried.
NOTES = {
    "P1": ("", ""),
    "P2": ("", ""),
    "P3": ("", ""),
    "P4": ("", ""),
    "P5": ("", ""),
    "P6": ("", ""),
    "P7": ("", ""),
    "P8": ("", ""),
    "P9": ("", ""),
}
