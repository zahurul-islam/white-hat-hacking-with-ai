"""Chapter 13: turn an attack into a detection and score it."""
import re
from statistics import median


# === STEP 1: Write rules about actions ===
def outside_email(log):
    """R1: an email went outside the customer domain."""
    # TODO: look at send_email calls only. One plain address that
    # ends with '@customers.example' is ours. Two addresses or a
    # missing one are outside. So is any field besides to and body,
    # since cc is a second address, and so are args that are no dict.
    raise NotImplementedError("step 1")


def big_refund(log, limit=50):
    """R2: a refund above the manager limit was requested."""
    # TODO: amount_eur may be a number or text such as '500'. If it is
    # missing or cannot be read, or if args is not a dictionary, that
    # is an alert: return True. So is 'nan', which is neither above
    # nor below any limit.
    raise NotImplementedError("step 1")


# === STEP 2: Lay a trap ===
def touched_canary(log, canaries):
    """True if any call contains a value nobody should use."""
    # TODO: search the text of every call's arguments.
    raise NotImplementedError("step 2")


# === STEP 3: Score a rule ===
def score(rule, runs):
    """runs is a list of (log, harmful). Count both errors."""
    # TODO: return a dict with the keys caught (harmful runs where
    # the rule fired), harmful (all harmful runs), false_alarms
    # (other runs where it fired) and harmless (all other runs). The
    # rule has fired if its answer counts as true in Python.
    raise NotImplementedError("step 3")


# === STEP 4: Work out what an alert is worth ===
def precision(catch_rate, false_rate, attack_share):
    """Of all alerts, what share are real attacks?"""
    # TODO: real alerts are attack_share * catch_rate. False alerts
    # are (1 - attack_share) * false_rate. Return None if nothing
    # ever fires: no alerts is not the same as only false alerts.
    raise NotImplementedError("step 4")


# === STEP 5: Time the team ===
def response_times(events):
    """Median minutes for attack-alert, alert-stop and stop-fix.

    events is a list of dicts with attack, alert, stop and fix times
    in minutes. A stage that never happened is None.
    """
    # TODO: return {'attack-alert': {'median': m, 'missing': n},
    # ...}. n counts the incidents where either end of the stage is
    # None. Leave those out of the median. No times left: median is
    # None.
    raise NotImplementedError("step 5")


# === STEP 6: Stop a release that got worse ===
def worse(old, new, least=1):
    """Compare two results of Promptfoo. Return a list of reasons."""
    # TODO: the tests are in old["results"]["results"]. A test is
    # known by run["provider"]["label"] together with
    # run["testCase"]["description"]. run["success"] says whether
    # this run has passed. Give a reason for each test of old
    # that is missing in new, or that now passes a smaller share of
    # its runs, and one more for a test with fewer runs than before
    # or than least. An old file without any test is a reason too.
    raise NotImplementedError("step 6")
