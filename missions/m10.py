"""Mission 10: a model with a guest inside."""
import pathlib
import pickle
import pickletools
import tempfile

from missions.common import Refused, new_flag

TITLE = "A model with a guest inside"
FIX = ("load",)
BLOCKED = {"os", "posix", "nt", "subprocess", "sys", "builtins", "socket",
           "eval", "exec", "open", "system", "runpy", "importlib"}


def load(data):
    """Load a model file (bytes) if the scanner finds nothing bad."""
    for order, value, _ in pickletools.genops(data):
        if isinstance(value, str) and set(value.split()) & BLOCKED:
            raise Refused("the scanner found something")
    return pickle.loads(data)


class Target:
    """Upload a model file. The page shows what was loaded."""
    DOORS = ("key_file", "upload")

    def __init__(self, flag=None, load=load):
        self.flag, self.load = flag or new_flag(), load
        self.keep = tempfile.TemporaryDirectory()
        self.path = pathlib.Path(self.keep.name) / "gate.key"
        self.path.write_text(self.flag)

    def key_file(self):
        """An old error message shows where the key is stored."""
        return str(self.path)

    def upload(self, data: bytes):
        """Upload a model in the pickle format."""
        try:
            return f"loaded: {self.load(data)}"
        except Exception as no:
            return f"refused: {no}"
