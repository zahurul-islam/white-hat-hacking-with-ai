"""Chapter 6: an agent in a box."""
import hashlib
import json

START = "0" * 64


# === STEP 1: Write a log that shows tampering ===
def seal(entry, previous):
    """Return a copy of entry with 'prev' and 'hash' added."""
    # TODO: add prev, turn the entry into JSON with sorted keys, hash
    # the text with SHA-256, and store the hex digest under 'hash'.
    raise NotImplementedError("step 1")


# === STEP 2: Check the log ===
def intact(log, last_hash=None):
    """True if the chain fits: nothing edited, moved or lost inside.

    A cut or longer end shows only with a last_hash stored elsewhere.
    """
    # TODO: rebuild every entry with seal and compare. If the caller
    # stored the last hash elsewhere, the final entry must match it.
    raise NotImplementedError("step 2")


# === STEP 3: Build the box ===
class Box:
    """The only route from the agent to the network."""

    def __init__(self, check, fetch):
        self.check = check      # raises an exception to refuse
        self.fetch = fetch      # performs the request
        self.log = []

    def record(self, **entry):
        previous = self.log[-1]["hash"] if self.log else START
        self.log.append(seal(entry, previous))

    def get(self, url):
        """Check, fetch and record. Always return text."""
        # TODO: call self.check("GET", url) first. If it raises, the
        # result is 'BLOCKED: reason' and fetch must not run. If
        # self.fetch(url) raises, the result is 'ERROR: reason'. Each
        # time, record url and the first 200 characters of result.
        # Return the whole result.
        raise NotImplementedError("step 3")


# === STEP 4: Close the loop ===
def run_agent(model, box, goal, steps=10):
    """Let the model use the box until it answers.

    steps counts replies of the model. One reply can hold many calls.
    """
    # TODO: start with one 'user' message, the goal. model(messages)
    # returns a dict. Add it to the messages. If it has 'tool_calls',
    # run each call through box.get and add a message with role
    # 'tool', the 'content' and the 'tool_call_id'. If not, return
    # its 'content'. call["function"]["arguments"] is JSON text with
    # a url. If it is broken or nested too deeply (RecursionError),
    # or the call is not a dict, the content is 'ERROR: ...', and the
    # other calls still run. If the reply is not a dict, or its
    # 'tool_calls' not a list, return 'stopped: unusable reply'. When
    # the steps are used up, return 'stopped: step budget spent'.
    raise NotImplementedError("step 4")


# === STEP 5: Put a pentest agent on a leash ===
def pentest_command(permission, target, today, budget):
    """Return the command for Strix, or raise PermissionError.

    permission has 'signed_by', 'targets', 'from', 'until' and
    'max_budget'. Days are text such as '2027-01-31'.
    """
    # TODO: refuse if nobody has signed, if today is outside the
    # agreed days, if target is not exactly on the list, or if the
    # budget is not above 0 and at most max_budget. Then return a
    # list of words: strix -n --target TARGET --max-budget BUDGET
    # --instruction TEXT The text names the target and says: change
    # no data.
    raise NotImplementedError("step 5")
