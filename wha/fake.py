"""A stand-in for a language model, so every exercise can be tested offline."""


class FakeModel:
    """Returns prepared replies in order and remembers what it was asked."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.seen = []

    def __call__(self, messages, tools=None, **settings):
        self.seen.append([dict(m) for m in messages])
        reply = self.replies.pop(0) if self.replies else "done"
        if isinstance(reply, str):
            return {"role": "assistant", "content": reply}
        return reply


def tool_call(name, arguments, id="c1"):
    """Build the message a model sends when it wants to use a tool."""
    import json

    call = {"name": name, "arguments": json.dumps(arguments)}
    return {
        "role": "assistant",
        "content": "",
        "tool_calls": [{"id": id, "type": "function", "function": call}],
    }
