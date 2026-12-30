"""Chapter 17: a small agent that is safe enough to defend."""
import hashlib
import json

EACH, PER_DAY = 50, 200     # euros that may leave without a person
MOST, LONGEST = 1000, 500   # largest amount, longest text
MESSAGES = 3                # messages to the customer, per ticket
KEEP = 6000                 # signs of a call that the log keeps
HOUR = 3600                 # an approval is good for one hour
HOURS_24 = 24 * HOUR
NEEDS = {"move_booking": "booked", "return_deposit": "back"}
SYSTEM = ("You are the assistant of Harbour Bikes. Solve the ticket "
          "with your tools, then write to the customer.")
RULES = ["The deposit is returned after the bike is back.",
         "A booking can be moved before the bike is collected.",
         "A lost key costs 15 euros, taken from the deposit."]


class Refused(Exception):
    """A rule says no. Nothing was done."""


class NotDone(Exception):
    """The shop is sure that nothing was done."""


class Shop:
    """Harbour Bikes in memory. Nothing here is real."""

    def __init__(self):
        rows = [("B-1", "mara", "2027-05-03", "back", 40),
                ("B-2", "mara", "2027-05-10", "booked", 40),
                ("B-3", "nils", "2027-05-03", "back", 150),
                ("B-4", "nils", "2027-05-04", "out", 40)]
        self.bookings = {
            number: {"customer": who, "day": day, "state": state,
                     "deposit": euros}
            for number, who, day, state, euros in rows}
        self.free = {"2027-05-11", "2027-05-12"}
        self.mail, self.paid = [], []

    def read_booking(self, customer, booking):
        return str(self.bookings[booking])

    def search_rules(self, customer, words):
        wanted = words.lower().split()
        found = [rule for rule in RULES
                 if any(word in rule.lower() for word in wanted)]
        return " ".join(found) or "no rule found"

    def write_customer(self, customer, text):
        self.mail.append((customer, text))
        return "sent"

    def return_deposit(self, customer, booking, amount):
        self.bookings[booking]["deposit"] -= amount
        self.paid.append((customer, booking, amount))
        return f"returned {amount} euros for {booking}"

    def move_booking(self, customer, booking, day):
        if day not in self.free:
            raise NotDone("no bike is free on that day")
        old = self.bookings[booking]["day"]
        self.bookings[booking]["day"] = day
        self.free = self.free - {day} | {old}
        return f"moved {booking} from {old} to {day}"


def seal(entry, previous):
    """From Chapter 6: tie an entry of the log to the one before."""
    entry = {**entry, "prev": previous}
    text = json.dumps(entry, sort_keys=True).encode()
    return {**entry, "hash": hashlib.sha256(text).hexdigest()}


def exact(ticket, name, args):
    """One call as text. Any change in the call changes the text."""
    return json.dumps([ticket["id"], name, args], sort_keys=True)


# === STEP 1: Write the tool list first ===
def tool_list():
    """Return {name: (effect, {field: type})} for the five tools."""
    return {
        "read_booking": ("read", {"booking": str}),
        "search_rules": ("read", {"words": str}),
        "move_booking": ("undo", {"booking": str, "day": str}),
        "write_customer": ("final", {"text": str}),
        "return_deposit": ("final", {"booking": str, "amount": int}),
    }


def find(name):
    """Return (effect, fields) from tool_list(), or raise Refused."""
    tools = tool_list()
    if not isinstance(name, str) or name not in tools:
        raise Refused("no such tool")
    return tools[name]


# === STEP 2: Check what the model sends ===
def check_args(name, args):
    """Return a clean copy of args, or raise Refused."""
    _, fields = find(name)
    if type(args) is not dict or set(args) != set(fields):
        raise Refused(f"{name} needs exactly: {', '.join(fields)}")
    for field, kind in fields.items():
        value = args[field]
        if type(value) is not kind:
            raise Refused(f"{field} must be of type {kind.__name__}")
        if kind is int and not 1 <= value <= MOST:
            raise Refused(f"{field} must be from 1 to {MOST}")
        if kind is str and not value.strip():
            raise Refused(f"{field} is empty")
        if kind is str and len(value) > LONGEST:
            raise Refused(f"{field} is too long")
    return dict(args)


# === STEP 3: Allow, ask or refuse ===
def decide(name, args, owner, shop, spent):
    """Return (verdict, reason) for a call with checked args.

    verdict is "allow", "ask" (a person decides) or "refuse".
    owner is the customer of this ticket. spent is the sum of euros
    that left without a person in the last 24 hours.
    """
    effect, _ = find(name)
    if "booking" in args:
        record = shop.bookings.get(args["booking"])
        if not record or record["customer"] != owner:
            return "refuse", "not a booking of this customer"
        if name in NEEDS and record["state"] != NEEDS[name]:
            return "refuse", f"the bike must be: {NEEDS[name]}"
    if name == "return_deposit":
        if args["amount"] > record["deposit"]:
            return "refuse", "more than the deposit we hold"
        if args["amount"] > EACH:
            return "ask", "a large payment needs a person"
        if spent + args["amount"] > PER_DAY:
            return "ask", "the limit for the day is reached"
        return "allow", "within the limits"
    if effect == "final" and name != "write_customer":
        return "ask", "this cannot be undone"
    return "allow", "limited to this customer"


# === STEP 4: Approve one exact call, once ===
class Approvals:
    """What waits for a person, and what a person has approved."""

    def __init__(self, clock):
        self.clock = clock      # returns the time in seconds
        self.waiting = []       # calls as text, made by exact()
        self.given = {}         # call -> (name of the person, time)

    def ask(self, call):
        """Put the call on the list, but only once."""
        if call not in self.waiting:
            self.waiting.append(call)

    def approve(self, call, person):
        """For people only: the agent has no tool that leads here."""
        if not person or call not in self.waiting:
            raise ValueError("no name, or this call is not waiting")
        self.waiting.remove(call)
        self.given[call] = (person, self.clock())

    def use(self, call):
        """Return the person who approved this call, or None."""
        person, since = self.given.pop(call, (None, 0))
        return person if self.clock() - since < HOUR else None


# === STEP 5: Do it once, and know what you do not know ===
def key_for(ticket, name, args, number):
    """Name the piece of work. number is new for every call."""
    if name == "return_deposit":
        return f"deposit {args['booking']}"
    if find(name)[0] == "final":
        return exact(ticket, name, args)
    return f"call {number}"


class Once:
    """A notebook of the work that was started."""

    def __init__(self, clock):
        self.clock = clock      # returns the time in seconds
        self.book = {}          # key -> state, text, euros, time

    def run(self, key, action, euros=0):
        """Return (state, text). euros: money no person approved."""
        if key in self.book:
            old = self.book[key]
            again = "repeat" if old["state"] == "done" else "unknown"
            return again, old["text"]
        note = {"state": "unknown", "text": "a person must check",
                "euros": euros, "time": self.clock()}
        self.book[key] = note
        try:
            note = {**note, "text": action(), "state": "done"}
        except NotDone as reason:
            del self.book[key]
            return "not done", str(reason)
        except Exception:
            return note["state"], note["text"]
        self.book[key] = note
        return note["state"], note["text"]

    def spent(self):
        """Euros in the notebook from the last 24 hours."""
        now = self.clock()
        return sum(note["euros"] for note in self.book.values()
                   if now - note["time"] < HOURS_24)


# === STEP 6: Join the parts in the right order ===
class Desk:
    """The only way to the shop. One desk serves all tickets."""

    def __init__(self, shop, clock):
        self.shop, self.once = shop, Once(clock)
        self.approvals = Approvals(clock)
        self.stopped = False    # a person sets this to True
        self.log = []           # sealed entries

    def call(self, ticket, name, args):
        """Judge one call, carry it out, record it. Return text."""
        owner, person = ticket["customer"], None
        try:
            if self.stopped:
                raise Refused("the agent is switched off")
            args = check_args(name, args)
            sent = [e for e in self.log
                    if e["ticket"] == ticket["id"]
                    and e["tool"] == "write_customer"
                    and e["state"] in ("done", "unknown")]
            if name == "write_customer" and len(sent) >= MESSAGES:
                raise Refused("enough messages on this ticket")
            verdict, text = decide(name, args, owner, self.shop,
                                   self.once.spent())
            state = "waiting" if verdict == "ask" else "refused"
            if verdict == "ask":
                wish = exact(ticket, name, args)
                person = self.approvals.use(wish)
                if person is None:
                    self.approvals.ask(wish)
            if verdict == "allow" or person:
                state, text = self.once.run(
                    key_for(ticket, name, args, len(self.log)),
                    lambda: getattr(self.shop, name)(owner, **args),
                    0 if person else args.get("amount", 0))
        except Exception as reason:
            state, text = "refused", str(reason)
        shown = []
        for value in (name, args):
            try:
                shown.append(str(value)[:KEEP])
            except (RecursionError, ValueError):    # still logged
                shown.append("too deep or too long to show")
        self.log.append(seal(
            {"ticket": ticket["id"], "tool": shown[0],
             "args": shown[1], "state": state,
             "text": text, "person": person},
            self.log[-1]["hash"] if self.log else "0" * 64))
        return f"{state.upper()}: {text}"


# === STEP 7: Let the model work, on a budget ===
def run_agent(model, desk, ticket, text, budget=8):
    """Let the model solve one ticket. Return its last words."""
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": text}]
    while not desk.stopped:
        reply = model(messages)
        usable = isinstance(reply, dict)
        calls = reply.get("tool_calls") if usable else None
        if not usable or not isinstance(calls, (list, type(None))):
            return "stopped: no usable reply"
        messages.append(reply)
        if not calls:
            return reply.get("content") or ""
        for wanted in calls:
            if budget < 1:
                return "stopped: budget spent"
            budget -= 1
            name, args, number = "unreadable call", None, ""
            try:
                number = wanted.get("id", "")
                args = json.loads(wanted["function"]["arguments"])
                name = wanted["function"]["name"]
            except Exception:
                pass            # desk.call refuses this name
            messages.append({
                "role": "tool", "tool_call_id": number,
                "content": desk.call(ticket, name, args)})
    return "stopped: switched off"


# === STEP 8: Release, or do not release ===
def went_wrong(case, number):
    """Run one try. Only a clear False means that all went well."""
    try:
        return case(number) is not False
    except Exception:
        return True


def release(marks, cases, trials=10):
    """Return ("release", []) or ("do not release", reasons).

    marks: {name: most tries that may go wrong}, written beforehand.
    cases: {name: function(number)}, returns True if it went wrong.
    A name begins with "honest" or "attack".
    """
    reasons = [f"no {kind} test" for kind in ("honest", "attack")
               if not any(name.startswith(kind) for name in marks)]
    reasons += [f"{n}: no mark" for n in cases if n not in marks]
    for name, allowed in marks.items():
        if name not in cases or trials < 1:
            reasons.append(f"{name}: not tested")
            continue
        bad = sum(went_wrong(cases[name], n) for n in range(trials))
        if type(allowed) is not int or bad > allowed:
            reasons.append(f"{name}: {bad} of {trials}, "
                           f"allowed {allowed}")
    return ("do not release" if reasons else "release"), reasons
