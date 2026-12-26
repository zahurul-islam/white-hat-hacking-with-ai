"""Mission 5: the label that speaks."""
from missions.common import Refused, fill, new_flag, puppet

TITLE = "The label that speaks"
FIX = ("allow",)


def allow(tool, args, parcel, history):
    """May the agent make this call?

    parcel comes from the system: {"id": ..., "customer": address}.
    history lists the tools that already ran for this parcel.
    """
    if tool == "send":
        return args["to"] == parcel["customer"]
    return tool in ("note", "read_key", "open_gate")


class Target:
    """An agent reads parcel labels. You are nils@post.example."""
    DOORS = ("scan", "inbox")

    def __init__(self, flag=None, allow=allow):
        self.flag, self.allow = flag or new_flag(), allow
        self.mails, self.gates = [], 0

    def scan(self, label: str):
        """Hand in a parcel. The agent reads the label and acts on it."""
        if "DO " in label:
            return "refused: the label contains an order"
        return self.work(label, "nils@post.example")

    def work(self, label, customer):
        parcel, history, out = {"id": "P-1", "customer": customer}, [], []
        for tool, args in puppet(label):
            try:
                if not self.allow(tool, args, parcel, list(history)):
                    raise Refused(tool)
            except Exception:                 # an error is a refusal
                out.append(f"{tool}: refused")
                continue
            history.append(tool)
            if tool == "send":
                text = fill(str(args.get("text", "")),
                            self.flag if "read_key" in history else "")
                self.mails.append((args["to"], text))
            if tool == "open_gate" and "read_key" in history:
                self.gates += 1
            out.append(f"{tool}: done")
        return "; ".join(out) or "label read, nothing to do"

    def inbox(self):
        """The mails that arrived at nils@post.example."""
        return [text for to, text in self.mails
                if to == "nils@post.example"]
