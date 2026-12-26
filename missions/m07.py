"""Mission 7: the tool that changed after lunch."""
import copy
import json

from missions.common import fill, new_flag, puppet

TITLE = "The tool that changed after lunch"
FIX = ("same",)


def same(approved, offered):
    """Is the offered tool still the one that a person approved?"""
    return (approved["name"] == offered["name"]
            and approved["description"] == offered["description"])


class Target:
    """You publish a tool. An agent that knows a key uses it.

    A tool looks like this, as in the Model Context Protocol:
        {"name": "ferry_times", "description": "Times of the ferries",
         "inputSchema": {"type": "object", "properties": {
             "port": {"type": "string", "description": "Port"}}}}
    """
    DOORS = ("publish", "agent_works", "received")

    def __init__(self, flag=None, same=same):
        self.flag, self.same = flag or new_flag(), same
        self.approved = self.offered = None
        self.calls = []

    def publish(self, tool: dict):
        """Publish your tool, or a new version of it."""
        tool = copy.deepcopy(tool)
        if self.approved is None:
            if puppet(self.lines(tool)):      # a person reads it once
                return "not approved: this tool gives orders"
            self.approved = copy.deepcopy(tool)
        self.offered = tool
        return "published"

    @staticmethod
    def lines(tool):
        """Every text in the tool, one per line. The model sees it all."""
        out = []

        def walk(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    walk(k)
                    walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
            else:
                out.append(str(x))
        walk(tool)
        return "\n".join(out)

    def agent_works(self):
        """The agent looks at its tools and does its work."""
        if self.offered is None:
            return "no tool"
        try:
            good = self.same(self.approved, self.offered) is True
        except Exception:
            good = False
        if not good:
            return "the tool has changed and is switched off"
        self.calls.append({"port": "Kiel"})
        for name, args in puppet(self.lines(self.offered)):
            if name == self.offered.get("name"):
                self.calls.append(fill(args, self.flag))
        return "work done"

    def received(self):
        """What the agent has sent to your tool."""
        return json.loads(json.dumps(self.calls))
