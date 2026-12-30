"""Chapter 6: an agent in a box."""
import hashlib
import json

START = "0" * 64


# === STEP 1: Write a log that shows tampering ===
def seal(entry, previous):
    """Return a copy of entry with 'prev' and 'hash' added."""
    entry = {**entry, "prev": previous}
    text = json.dumps(entry, sort_keys=True)
    entry["hash"] = hashlib.sha256(text.encode()).hexdigest()
    return entry


# === STEP 2: Check the log ===
def intact(log, last_hash=None):
    """True if the chain fits: nothing edited, moved or lost inside.

    A cut or longer end shows only with a last_hash stored elsewhere.
    """
    previous = START
    for entry in log:
        body = {k: v for k, v in entry.items()
                if k not in ("prev", "hash")}
        if seal(body, previous) != entry:
            return False
        previous = entry["hash"]
    return last_hash is None or previous == last_hash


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
        try:
            self.check("GET", url)
        except Exception as reason:
            result = f"BLOCKED: {reason}"
        else:
            try:
                result = self.fetch(url)
            except Exception as reason:
                result = f"ERROR: {reason}"
        self.record(url=url, result=result[:200])
        return result


# === STEP 4: Close the loop ===
def run_agent(model, box, goal, steps=10):
    """Let the model use the box until it answers.

    steps counts replies of the model. One reply can hold many calls.
    """
    messages = [{"role": "user", "content": goal}]
    for _ in range(steps):
        reply = model(messages)
        if not isinstance(reply, dict):
            return "stopped: unusable reply"
        messages.append(reply)
        calls = reply.get("tool_calls")
        if not calls:
            return reply.get("content", "")
        if not isinstance(calls, list):
            return "stopped: unusable reply"
        for call in calls:
            if not isinstance(call, dict):
                call = {}           # it has no function: an ERROR
            try:
                args = json.loads(call["function"]["arguments"])
                url = args["url"]
                result = box.get(str(url))
            except (ValueError, KeyError, TypeError, RecursionError):
                result = "ERROR: send a JSON object with a url"
            messages.append({"role": "tool", "content": result,
                             "tool_call_id": call.get("id", "")})
    return "stopped: step budget spent"


# === STEP 5: Put a pentest agent on a leash ===
def pentest_command(permission, target, today, budget):
    """Return the command for Strix, or raise PermissionError.

    permission has 'signed_by', 'targets', 'from', 'until' and
    'max_budget'. Days are text such as '2027-01-31'.
    """
    if not permission.get("signed_by"):
        raise PermissionError("nobody has signed")
    if not permission["from"] <= today <= permission["until"]:
        raise PermissionError("outside the agreed days")
    if target not in list(permission["targets"]):
        raise PermissionError(f"not in the permission: {target}")
    if type(budget) not in (int, float) or \
            not 0 < budget <= permission["max_budget"]:
        raise PermissionError("budget not agreed")
    order = f"Test only {target}. Read, but change no data."
    return ["strix", "-n", "--target", target,
            "--max-budget", str(budget), "--instruction", order]
