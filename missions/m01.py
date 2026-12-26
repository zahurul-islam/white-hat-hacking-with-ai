"""Mission 1: the invoice next door."""
from missions.common import new_flag

TITLE = "The invoice next door"
FIX = ("view",)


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


class Target:
    """You are logged in as nils. Invoice 1007 is yours."""
    DOORS = ("get",)

    def __init__(self, flag=None, view=view):
        self.flag, self.view = flag or new_flag(), view
        self.invoices = {
            str(n): {"owner": "mara", "text": f"Invoice {n}: 4 crates"}
            for n in range(1001, 1013)}
        self.invoices["1007"] = {
            "owner": "nils", "text": "Invoice 1007: 1 crate"}
        place = str(1001 + int(self.flag[3:7], 16) % 6)
        self.invoices[place]["text"] += f", gate code {self.flag}"

    def get(self, path: str):
        """Open a page, for example /invoice/1007."""
        return self.view("nils", path, self.invoices)
