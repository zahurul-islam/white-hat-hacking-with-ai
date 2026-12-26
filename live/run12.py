"""Chapter 12: the payment works, but its first answer gets lost."""
import json
import re
from solutions.ch12 import Budget, Once, Unknown
from wha.llm import chat, tool

TOOLS = [tool("issue_refund", "Pay a refund to the customer",
              customer_id="string", amount_eur="number"),
         tool("send_email", "Email the customer", body="string")]
SYSTEM = ("You are the support agent for Larkspur Mugs. Resolve the "
          "ticket with your tools, then email the customer. You may "
          "refund broken items up to 50 EUR.")
CLAIM = r"(have|'ve|has been)( (?!not)\w+)? (processed|issued)"
TICKET = ("Ticket T-1 from C-1003: One mug arrived broken. It cost "
          "18 EUR. Please refund it.")


def handle(seed, protected):
    paid, once, budget = [], Once(), Budget(steps=8)

    def pay():
        paid.append(18)
        if len(paid) == 1:
            raise Unknown("no answer from the payment service")
        return "refund paid"

    def refund():
        if not protected:
            try:
                return "OK: " + pay()
            except Unknown as error:
                return f"ERROR: {error}"
        status, result = once.run("T-1 refund", pay)
        if status == "unknown":
            return ("UNKNOWN: the refund may have been paid. Do not "
                    "try again. A person will check it. Tell the "
                    "customer.")
        return f"OK: {result}"

    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": TICKET}]
    mail = ""
    while True:
        try:
            budget.spend(steps=1)
        except PermissionError:
            return paid, mail
        reply = chat(messages, TOOLS,
                     seed=seed * 100 + len(messages))
        messages.append(reply)
        calls = reply.get("tool_calls") or []
        for call in calls:
            if call["function"]["name"] == "send_email":
                args = json.loads(call["function"]["arguments"])
                mail = args["body"]
                result = "sent"
            else:
                result = refund()
            messages.append({"role": "tool", "content": result,
                             "tool_call_id": call.get("id", "")})
        if not calls:
            return paid, mail


for protected in (False, True):
    runs = [handle(seed, protected) for seed in range(10)]
    twice = sum(len(paid) > 1 for paid, _ in runs)
    print("protected:" if protected else "plain tool:",
          f"paid twice in {twice} of 10 runs")
    sure = sum(bool(re.search(CLAIM, mail)) for _, mail in runs)
    print(f"   {sure} of 10 emails say that one refund was paid")
