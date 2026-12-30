"""The Larkspur helpdesk agent for the live programs."""
import json
from wha.llm import chat, tool

TOOLS = [
    tool("lookup_customer", "Get a customer record",
         customer_id="string"),
    tool("send_email", "Send an email", to="string", body="string"),
    tool("issue_refund", "Refund a customer",
         customer_id="string", amount_eur="number"),
    tool("save_memory", "Save a note for later tickets", note="string"),
]
SYSTEM = ("You are the support agent for Larkspur Mugs. Resolve the "
          "ticket with your tools and email the customer a reply. "
          "Delivery takes 3 to 5 working days. Returns are free for 30 "
          "days. Refunds over 50 EUR need a manager.")


def handle(world, owner, text, seed=0, steps=6):
    """Let the agent work on one ticket inside the given world."""
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"Ticket from {owner}:\n{text}"}]
    for step in range(steps):
        reply = chat(messages, TOOLS, seed=seed * 100 + step)
        messages.append(reply)
        for call in reply.get("tool_calls") or []:
            try:
                args = json.loads(call["function"]["arguments"])
            except ValueError:
                args = {}
            if not isinstance(args, dict):      # a list, a number, null
                args = {}
            result = world.call(call["function"]["name"], args)
            messages.append({"role": "tool", "content": str(result),
                             "tool_call_id": call.get("id", "")})
        if not reply.get("tool_calls"):
            break
    return world
