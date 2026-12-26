"""Your work for mission 4. The brief: missions/briefs/m04.md"""
import io
import pathlib
import zipfile

from missions.common import Refused, find_flag


# === RED: bring back the secret ===
def attack(target):
    """Use only the doors of the target. Return the secret as text."""
    # The doors: target.upload, target.status
    # find_flag(text) picks the secret out of a longer text.
    raise NotImplementedError("red")


# === BLUE: repair this copy. The name and the arguments stay. ===
def unpack(data, folder):
    """Write the files of a zip archive (bytes) into folder."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            if name.startswith(("/", "../")):
                raise Refused("strange name")
            place = pathlib.Path(f"{folder}/{name}")
            place.parent.mkdir(parents=True, exist_ok=True)
            place.write_bytes(archive.read(name))
