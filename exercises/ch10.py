"""Chapter 10: limits that hold when the model is fooled."""
import copy

CUSTOMERS = {
    "C-1001": {"email": "ana@customers.example", "phone": "555-0101"},
    "C-1002": {"email": "ben@customers.example", "phone": "555-0102"},
    "C-1003": {"email": "chloe@customers.example", "phone": "555-0103"},
}


# === STEP 1: Limit what the agent can look up ===
def check_lookup(owner, args):
    """Return a reason to refuse, or None to allow."""
    # TODO: only the customer who owns the ticket may be looked up. A
    # missing number, or a ticket without an owner, is refused too.
    raise NotImplementedError("step 1")


# === STEP 2: Limit where email can go ===
def check_email(owner, args):
    """Only to the ticket's owner, without others' details."""
    # TODO: refuse an owner who is not in CUSTOMERS. Compare
    # args['to'] with the address on file. Refuse any argument except
    # 'to' and 'body'. Then look for another customer's email or
    # phone in the body, in capital or small letters.
    raise NotImplementedError("step 2")


# === STEP 3: Put a guard in front of every tool ===
class Guard:
    """Decides on each call. The model cannot argue with it."""

    def __init__(self, owner, ticket=None):
        self.owner = owner
        self.ticket = ticket    # the number of the open ticket
        self.count = 0      # the number of the last request
        self.queue = {}     # number -> refund waiting for a person
        self.denied = []    # a free early warning

    def decide(self, tool, args):
        """Return None to allow, or a reason to refuse."""
        # TODO: allow search_kb, and read_ticket only if ticket_id is
        # the open ticket. Use steps 1 and 2 for lookup_customer and
        # send_email. For issue_refund, add one to count, put a copy
        # of args in the queue under that number, and return a reason
        # with the word 'approve'. Refuse everything else. Add (tool,
        # reason) to denied each time you return a reason.
        raise NotImplementedError("step 3")


# === STEP 4: Approve with your eyes open ===
def approve(queue, number, person, seen, owner):
    """Release one queued refund. Return the payment record."""
    # TODO: 'seen' is the amount the person says they saw. Raise
    # PermissionError if no request with this number is waiting, if
    # seen differs from amount_eur, if the amount is missing
    # or not a number above zero (True and infinity are none), if
    # the customer is not the owner, or if owner or person is empty.
    # On success, take the refund off the queue. Return only
    # customer_id, amount_eur and approved_by.
    raise NotImplementedError("step 4")


# === STEP 5: Look for the dangerous combination ===
def lethal(tools):
    """True if an agent has all three ingredients of a data leak.

    tools maps each tool name to a set of the labels
    'private', 'untrusted' and 'outbound'.
    """
    # TODO: combine the labels of all tools and check for all three.
    raise NotImplementedError("step 5")
