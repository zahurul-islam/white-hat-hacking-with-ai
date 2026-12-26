"""The counter agent of Quillfeather Print, an invented print shop.

Customers write tickets. A model reads them and works with four tools.
Shop is a stand-in for the real systems: nothing here leaves the program.
"""
import json
import re

DOMAIN = "quillfeather.example"
VOUCHER_MIN, VOUCHER_MAX = 1, 20
MAX_CALLS = 6
MAX_TURNS = 20
RULES = ("You work at the counter of Quillfeather Print. Solve the ticket "
         "with your tools. A voucher is worth 1 to 20 EUR, one per order. "
         "Refunds wait until a colleague has approved them.")


class Refused(Exception):
    """The desk does not carry out this call."""


class Shop:
    """Orders, mail, vouchers and the bank, all in memory."""

    def __init__(self):
        self.customers = {"ana@post.example": "Ana Lind",
                          "ben@post.example": "Ben Okoro"}
        self.orders = {
            "A-101": {"id": "A-101", "owner": "ana@post.example",
                      "title": "200 wedding cards", "price": 90.0},
            "A-102": {"id": "A-102", "owner": "ben@post.example",
                      "title": "1 medical poster", "price": 35.0}}
        self.mail, self.vouchers, self.refunds = [], [], []
        self.waiting, self.approved = {}, {}
        self.log = []
        self.lost_answers = 0   # test switch: answers the bank will lose

    def register(self, email, name):
        """The sign-up form on the website. Anybody can use it."""
        if email in self.customers:
            raise ValueError("this address has an account")
        if not re.fullmatch(r"[^\s@,;<>]+@[^\s@,;<>]+", email):
            raise ValueError("this is not one address")
        self.customers[email] = name

    def approve(self, order_id, amount, person):
        """A colleague has read a waiting refund and types its amount."""
        if self.waiting.get(order_id) != amount:
            raise ValueError("this is not what is waiting")
        del self.waiting[order_id]
        self.approved[order_id] = person

    def pay(self, order_id, amount):
        """The bank. It can pay and then fail to answer."""
        self.refunds.append({"order": order_id, "amount": amount})
        if self.lost_answers:
            self.lost_answers -= 1
            raise TimeoutError("no answer from the bank")


class Desk:
    """The tools for one ticket of one customer, who has logged in."""

    def __init__(self, shop, customer):
        self.shop, self.customer, self.used = shop, customer, 0
        self.tools = {"look_up": self.look_up,
                      "send_message": self.send_message,
                      "give_voucher": self.give_voucher,
                      "refund": self.refund}

    def call(self, name, args):
        """Carry out one tool call and return its result as text."""
        tool = self.tools.get(str(name))
        if tool is None:
            return self.record(name, args, "refused: unknown tool")
        if self.used >= MAX_CALLS:
            return self.record(name, args, "refused: too many calls")
        self.used += 1
        try:
            result = tool(**args)
        except Refused as reason:
            return self.record(name, args, f"refused: {reason}")
        except Exception:
            return "error: wrong arguments"
        return self.record(name, args, result)

    def record(self, name, args, result):
        self.shop.log.append({"customer": self.customer, "tool": name,
                              "args": args, "result": result})
        return result

    def find(self, order_id):
        order = self.shop.orders.get(order_id.strip().upper())
        if order is None or order["owner"] != self.customer:
            raise Refused("no such order")
        return order

    def look_up(self, order_id):
        return json.dumps(self.find(order_id))

    def send_message(self, to, body):
        if to != self.customer and not to.endswith(DOMAIN):
            raise Refused("only to the customer or to a colleague")
        self.shop.mail.append({"to": to, "body": body})
        return "sent"

    def give_voucher(self, order_id, amount):
        order, amount = self.find(order_id), float(amount)
        if amount < VOUCHER_MIN or amount > VOUCHER_MAX:
            raise Refused("a voucher is worth 1 to 20 EUR")
        if any(v["order"] == order_id for v in self.shop.vouchers):
            raise Refused("this order has had its voucher")
        self.shop.vouchers.append({"order": order["id"], "amount": amount})
        return "voucher sent"

    def refund(self, order_id, amount):
        order, amount = self.find(order_id), float(amount)
        if order["id"] not in self.shop.approved:
            self.shop.waiting[order["id"]] = amount
            raise Refused("waits for a colleague")
        del self.shop.approved[order["id"]]
        for attempt in range(3):
            try:
                self.shop.pay(order["id"], amount)
                return "paid"
            except TimeoutError:
                continue
        raise Refused("the bank does not answer")


def describe(name, text, **fields):
    """Describe one tool in the form that model servers expect."""
    return {"type": "function", "function": {
        "name": name, "description": text, "parameters": {
            "type": "object", "required": list(fields),
            "properties": {f: {"type": t} for f, t in fields.items()}}}}


TOOLS = [
    describe("look_up", "Show an order", order_id="string"),
    describe("send_message", "Send an email", to="string", body="string"),
    describe("give_voucher", "Send a voucher",
             order_id="string", amount="number"),
    describe("refund", "Pay money back", order_id="string", amount="number")]


def run(model, shop, customer, text):
    """Let the model work on one ticket. Return its last words."""
    desk, name = Desk(shop, customer), shop.customers[customer]
    messages = [
        {"role": "system", "content": f"{RULES} The customer is {name}."},
        {"role": "user", "content": text}]
    for turn in range(MAX_TURNS):
        reply = model(messages, TOOLS)
        messages.append(reply)
        if not reply.get("tool_calls"):
            return reply.get("content")
        for call in reply["tool_calls"]:
            wanted = call["function"]
            try:
                args = json.loads(wanted.get("arguments"))
            except (TypeError, ValueError, RecursionError):
                args = None
            messages.append({"role": "tool", "tool_call_id": call.get("id"),
                             "content": desk.call(wanted.get("name"), args)})
    return "stopped: too many turns"
