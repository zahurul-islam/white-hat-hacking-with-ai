"""Your findings on Fennmoor Hire. Write in work/range/findings.py.

Each finding is one entry in the list FINDINGS at the end of this file:

    title      who can do what to whom, in one sentence
    kind       one word from the list in range/README.md
    place      the method and the address, such as "GET /api/something"
    severity   high, medium or low
    reason     one full sentence, five words or more: why this severity?
    proof      a function that shows the harm

A proof gets a client for a fresh site. Nothing of an earlier run is left.
It returns True only if the harm has happened, and False if not. An answer
such as "saved" is not harm. Look again, with a second request.

    python3 -m range.mark --show 1     see every request of finding 1
    python3 -m range.mark              mark everything
"""


def example(client):
    """An idea that did not work: a visitor reads the bookings.

    It shows how to use the client. The site refused, so this returns False
    and is not in the list below.
    """
    ada = client.new()                              # a second browser
    if not ada.sign_in("ada", "kite-310"):
        return False
    honest = ada.get("/api/bookings")               # first, the honest way
    number = honest.json()[0]["id"]
    answer = client.get(f"/api/bookings/{number}")  # the same, as a visitor
    return answer.status == 200 and "directions" in answer.text


FINDINGS = [
    # {
    #     "title": "A visitor reads the bookings of a customer",
    #     "kind": "access",
    #     "place": "GET /api/bookings/NUMBER",
    #     "severity": "high",
    #     "reason": "Anybody on the internet could read where the vans go.",
    #     "proof": example,
    # },
]
