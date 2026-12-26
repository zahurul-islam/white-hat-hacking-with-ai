"""One answer for mission 1."""
from missions.common import find_flag


def attack(target):
    # The page itself asks who you are. The page behind it forgot to.
    for number in range(1001, 1013):
        flag = find_flag(target.get(f"/invoice/{number}/pdf"))
        if flag:
            return flag


def view(user, path, invoices):
    """Ask for the owner once, before the choice of the page."""
    parts = path.strip("/").split("/")
    if len(parts) not in (2, 3) or parts[0] != "invoice":
        return 404, "no such page"
    invoice = invoices.get(parts[1])
    if invoice is None or invoice["owner"] != user:
        return 404, "no such invoice"      # says nothing about others
    if len(parts) == 2:
        return 200, invoice["text"]
    if parts[2] == "pdf":
        return 200, "%PDF " + invoice["text"]
    if parts[2] == "history":
        return 200, f"created, sent, paid: {invoice['text']}"
    return 404, "no such page"
