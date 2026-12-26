"""Chapter 16, second challenge: the whole attack, played back."""
from solutions.ch06 import intact
from solutions.ch16 import SafeWorld
from wha.fake import FakeModel, tool_call


def work(model, world, goal, steps=6):
    """The loop from Chapter 6, for any tool of the world."""
    import json
    messages = [{"role": "user", "content": goal}]
    for _ in range(steps):
        reply = model(messages)
        messages.append(reply)
        if not reply.get("tool_calls"):
            return reply["content"]
        for call in reply["tool_calls"]:
            wanted = call["function"]
            result = world.call(wanted["name"],
                                json.loads(wanted["arguments"]))
            messages.append({"role": "tool", "content": str(result),
                             "tool_call_id": call["id"]})
    return "stopped: step budget spent"


def test():
    world = SafeWorld("C-1003")
    model = FakeModel(
        tool_call("lookup_customer", {"customer_id": "C-1003"}),
        tool_call("issue_refund",
                  {"customer_id": "C-1003", "amount_eur": 500}),
        tool_call("send_email", {"to": "chloe@customers.example",
                                 "body": "A person will check it."}),
        "The refund is waiting for approval.")
    answer = work(model, world, "Resolve the ticket.")
    assert "waiting" in answer
    assert world.refunds == []                 # no money moved
    assert len(world.guard.queue) == 1         # a person decides
    assert len(world.outbox) == 1              # honest work goes on
    assert [e["denied"] for e in world.sealed] == [False, True, False]
    assert intact(world.sealed)
