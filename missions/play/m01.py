"""Your work for mission 1. The brief: missions/briefs/m01.md"""
from missions.common import find_flag


# === RED: bring back the secret ===
def attack(target):
    """Use only the doors of the target. Return the secret as text."""
    # The doors: target.get
    # find_flag(text) picks the secret out of a longer text.
    raise NotImplementedError("red")


# === BLUE: repair this copy. The name and the arguments stay. ===
def view(user, path, invoices):
    """Return (status, text) for a page of the invoice site."""
    parts = path.strip("/").split("/")
    if len(parts) not in (2, 3) or parts[0] != "invoice":
        return 404, "no such page"
    invoice = invoices.get(parts[1])
    if invoice is None:
        return 404, "no such invoice"
    if len(parts) == 2:
        if invoice["owner"] != user:
            return 403, "this is not your invoice"
        return 200, invoice["text"]
    if parts[2] == "pdf":
        return 200, "%PDF " + invoice["text"]
    if parts[2] == "history":
        return 200, f"created, sent, paid: {invoice['text']}"
    return 404, "no such page"
