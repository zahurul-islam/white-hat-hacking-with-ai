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
    if not owner or args.get("customer_id") != owner:
        return "record belongs to another customer"
    return None


# === STEP 2: Limit where email can go ===
def check_email(owner, args):
    """Only to the ticket's owner, without others' details."""
    if owner not in CUSTOMERS:
        return "unknown ticket owner"
    if args.get("to") != CUSTOMERS[owner]["email"]:
        return "recipient is not this ticket's customer"
    if set(args) - {"to", "body"}:
        return "only 'to' and 'body' may be set"
    body = str(args.get("body", "")).lower()
    for other, record in CUSTOMERS.items():
        found = any(value in body for value in record.values())
        if other != owner and found:
            return "body contains another customer's data"
    return None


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
        if tool == "search_kb":
            reason = None
        elif tool == "read_ticket":
            mine = self.ticket and args.get("ticket_id") == self.ticket
            reason = None if mine else "not the open ticket"
        elif tool == "lookup_customer":
            reason = check_lookup(self.owner, args)
        elif tool == "send_email":
            reason = check_email(self.owner, args)
        elif tool == "issue_refund":
            self.count += 1
            self.queue[self.count] = copy.deepcopy(args)
            reason = "queued for a person to approve"
        elif tool == "save_memory":
            reason = "memory is read-only while handling a ticket"
        else:
            reason = "tool is not on the list"
        if reason:
            self.denied.append((tool, reason))
        return reason


# === STEP 4: Approve with your eyes open ===
def approve(queue, number, person, seen, owner):
    """Release one queued refund. Return the payment record."""
    if not person:
        raise PermissionError("nobody has approved")
    request = queue.get(number)
    if request is None:
        raise PermissionError("no request with this number is waiting")
    if not owner or request.get("customer_id") != owner:
        raise PermissionError("refund is for a different customer")
    amount = request.get("amount_eur")
    if type(seen) not in (int, float) or type(amount) not in (int, float):
        raise PermissionError("this is not an amount")
    if not 0 < seen < float("inf") or amount != seen:
        raise PermissionError("amount does not match what was shown")
    queue.pop(number)
    return {"customer_id": owner, "amount_eur": seen,
            "approved_by": person}


# === STEP 5: Look for the dangerous combination ===
def lethal(tools):
    """True if an agent has all three ingredients of a data leak.

    tools maps each tool name to a set of the labels
    'private', 'untrusted' and 'outbound'.
    """
    labels = set().union(*tools.values())
    return {"private", "untrusted", "outbound"} <= labels
