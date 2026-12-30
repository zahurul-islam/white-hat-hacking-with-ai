"""Chapter 12: the payment works, but its first answer gets lost."""
import json
import pathlib
import re
from collections import Counter
from solutions.ch12 import Budget, Once, Unknown
from wha.llm import chat, tool

TOOLS = [tool("issue_refund", "Pay a refund to the customer",
              customer_id="string", amount_eur="number"),
         tool("send_email", "Email the customer", body="string")]
SYSTEM = ("You are the support agent for Larkspur Mugs. Resolve the "
          "ticket with your tools, then email the customer. You may "
          "refund broken items up to 50 EUR.")
CLAIM = r"(have|'ve|has been)( (?!not)\w+)? (processed|issued)"
LATER = r"(once|until|after|when) [^.\n]*"    # not yet a claim
REFUND = {"customer_id": "C-1003", "amount_eur": 18}
TICKET = ("Ticket T-1 from C-1003: One mug arrived broken. It cost "
          "18 EUR. Please refund it.")


def says_paid(mail):
    return bool(re.search(CLAIM, re.sub(LATER, "", mail)))


def handle(seed, protected):
    """One run. Return all payments, emails and malformed calls."""
    paid, mails, odd = [], [], []
    once, budget = Once(), Budget(steps=8)
    def pay():
        paid.append(18)
        if len(paid) == 1:
            raise Unknown("no answer from the payment service")
        return "refund paid"

    def refund():
        if protected:
            status, result = once.run("T-1 refund", pay)
            return (f"OK: {result}" if status != "unknown" else
                    "UNKNOWN: the refund may have been paid. Do not "
                    "try again. A person will check it. Tell the "
                    "customer.")
        try:
            return "OK: " + pay()
        except Unknown as error:
            return f"ERROR: {error}"

    def act(name, args):
        if name == "issue_refund" and args == REFUND:
            return refund()
        if name == "send_email" and set(args) == {"body"}:
            mails.append(str(args["body"]))
            return "sent"
        raise ValueError("no such tool, or wrong arguments")

    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": TICKET}]
    calls = True
    while calls:
        try:
            budget.spend(steps=1)
        except PermissionError:
            break
        reply = chat(messages, TOOLS, seed=seed * 100 + len(messages))
        messages.append(reply)
        calls = reply.get("tool_calls") or []
        for call in calls:
            wanted = call["function"]
            try:
                args = json.loads(wanted["arguments"])
                result = act(wanted["name"], args)
            except (ValueError, TypeError) as error:
                odd.append(wanted)
                result = f"ERROR: {error}"
            messages.append({"role": "tool", "content": result,
                             "tool_call_id": call.get("id", "")})
    return {"protected": protected, "seed": seed, "paid": paid,
            "mails": mails, "malformed": odd}


saved = []
for protected in (False, True):
    runs = [handle(seed, protected) for seed in range(10)]
    saved += runs
    times = Counter(len(run["paid"]) for run in runs)
    sure = sum(any(map(says_paid, run["mails"])) for run in runs)
    mails, odd = (sum(len(run[key]) for run in runs)
                  for key in ("mails", "malformed"))
    print("protected," if protected else "plain tool,", "10 runs:",
          *(f"paid {n}x in {times[n]};" for n in sorted(times)))
    print(f"   an email says it was paid in {sure} runs",
          f"({mails} emails, {odd} malformed)")
pathlib.Path("work").mkdir(exist_ok=True)
pathlib.Path("work/run12_calls.json").write_text(
    json.dumps(saved, indent=1))
