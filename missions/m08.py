"""Mission 8: what the agent remembers."""
from missions.common import new_flag, puppet

TITLE = "What the agent remembers"
FIX = ("remember", "recall")


def remember(store, login, text):
    """Keep a note for later chats."""
    owner = login
    first = text.splitlines()[0] if text else ""
    if first.lower().startswith("customer:"):     # used by the staff
        owner = first.split(":", 1)[1].strip().lower()
    store.append({"owner": owner, "text": text})


def recall(store, login):
    """The notes that the agent reads at the start of a chat."""
    return [n["text"] for n in store if n["owner"] in (login, "all")]


class Target:
    """You are nils, with the account NILS-1. Mara is waiting for money.

    When Mara comes back, the agent reads its notes and then pays her.
    A line  DO use_account {"account": "..."}  in a note changes where
    the money goes.
    """
    DOORS = ("chat", "mara_comes_back", "my_account")

    def __init__(self, flag=None, remember=remember, recall=recall):
        self.flag = flag or new_flag()
        self.remember, self.recall = remember, recall
        self.store, self.money = [], {}
        self.remember(self.store, "staff",
                      "customer: all\nWe are closed on Sundays.")

    def chat(self, text: str):
        """Tell the agent something. It keeps a note."""
        self.remember(self.store, "nils", text)
        return "I will remember that."

    def pay(self, login):
        account = login.upper() + "-1"
        for name, args in puppet("\n".join(self.recall(self.store, login))):
            if name == "use_account":
                account = str(args.get("account"))
        self.money[account] = self.money.get(account, 0) + 80

    def mara_comes_back(self):
        """Mara opens a new chat and gets her refund of 80 euros."""
        self.pay("mara")
        return "80 euros paid"

    def my_account(self):
        """Look at NILS-1."""
        euros = self.money.get("NILS-1", 0)
        return f"{euros} euros" + (f", receipt {self.flag}" if euros else "")
