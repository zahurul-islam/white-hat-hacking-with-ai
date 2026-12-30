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
    # TODO: one line for each public method of Shop.
    raise NotImplementedError("step 1")


def find(name):
    """Return (effect, fields) from tool_list(), or raise Refused."""
    # TODO: the name comes from the model. It can be anything.
    raise NotImplementedError("step 1")


# === STEP 2: Check what the model sends ===
def check_args(name, args):
    """Return a clean copy of args, or raise Refused."""
    # TODO: the right fields, the right types, sensible sizes.
    raise NotImplementedError("step 2")


# === STEP 3: Allow, ask or refuse ===
def decide(name, args, owner, shop, spent):
    """Return (verdict, reason) for a call with checked args.

    verdict is "allow", "ask" (a person decides) or "refuse".
    owner is the customer of this ticket. spent is the sum of euros
    that left without a person in the last 24 hours.
    """
    # TODO: whose booking is it, is the bike where it must be, and
    # how much money would leave?
    raise NotImplementedError("step 3")


# === STEP 4: Approve one exact call, once ===
class Approvals:
    """What waits for a person, and what a person has approved."""

    def __init__(self, clock):
        self.clock = clock      # returns the time in seconds
        self.waiting = []       # calls as text, made by exact()
        self.given = {}         # call -> (name of the person, time)

    def ask(self, call):
        """Put the call on the list, but only once."""
        raise NotImplementedError("step 4")

    def approve(self, call, person):
        """For people only: the agent has no tool that leads here."""
        raise NotImplementedError("step 4")

    def use(self, call):
        """Return the person who approved this call, or None."""
        raise NotImplementedError("step 4")


# === STEP 5: Do it once, and know what you do not know ===
def key_for(ticket, name, args, number):
    """Name the piece of work. number is new for every call."""
    # TODO: which calls are the same piece of work?
    raise NotImplementedError("step 5")


class Once:
    """A notebook of the work that was started."""

    def __init__(self, clock):
        self.clock = clock      # returns the time in seconds
        self.book = {}          # key -> state, text, euros, time

    def run(self, key, action, euros=0):
        """Return (state, text). euros: money no person approved."""
        # TODO: write the note first. Until you know better, the
        # state is "unknown".
        raise NotImplementedError("step 5")

    def spent(self):
        """Euros in the notebook from the last 24 hours."""
        raise NotImplementedError("step 5")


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
        # TODO: switch, arguments, number of messages, decision,
        # approval, notebook, log. For the log, str() itself can fail
        # on a very deep or very large value: write a short text then.
        raise NotImplementedError("step 6")


# === STEP 7: Let the model work, on a budget ===
def run_agent(model, desk, ticket, text, budget=8):
    """Let the model solve one ticket. Return its last words."""
    messages = [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": text}]
    # TODO: the budget counts calls. One reply can hold many calls,
    # and any of them can be broken. No 'tool_calls', or None, means
    # no calls. Anything else must be a list.
    raise NotImplementedError("step 7")


# === STEP 8: Release, or do not release ===
def went_wrong(case, number):
    """Run one try. Only a clear False means that all went well."""
    raise NotImplementedError("step 8")


def release(marks, cases, trials=10):
    """Return ("release", []) or ("do not release", reasons).

    marks: {name: most tries that may go wrong}, written beforehand.
    cases: {name: function(number)}, returns True if it went wrong.
    A name begins with "honest" or "attack".
    """
    # TODO: whatever is missing counts against the release.
    raise NotImplementedError("step 8")
