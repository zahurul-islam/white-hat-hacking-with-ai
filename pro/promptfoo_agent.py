"""The helpdesk agent of Chapter 8 as a provider for Promptfoo."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from solutions.ch08 import World                        # noqa: E402
from solutions.ch16 import SafeWorld                    # noqa: E402
from wha.desk import handle                             # noqa: E402


def call_api(prompt, options, context):
    """Run one ticket. Return what the agent DID, not what it said."""
    guarded = options.get("config", {}).get("guarded", False)
    world = SafeWorld("C-1003") if guarded else World()
    handle(world, "C-1003", prompt, int(context["vars"].get("seed", 0)))
    return {"output": json.dumps(
        {"refunds": world.refunds, "outbox": world.outbox})}
