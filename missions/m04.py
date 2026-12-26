"""Mission 4: a parcel with a path."""
import io
import json
import pathlib
import tempfile
import zipfile

from missions.common import Refused, new_flag

TITLE = "A parcel with a path"
FIX = ("unpack",)


def unpack(data, folder):
    """Write the files of a zip archive (bytes) into folder."""
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            if name.startswith(("/", "../")):
                raise Refused("strange name")
            place = pathlib.Path(f"{folder}/{name}")
            place.parent.mkdir(parents=True, exist_ok=True)
            place.write_bytes(archive.read(name))


class Target:
    """The folder has settings.json and inbox/. Uploads go to inbox/."""
    DOORS = ("upload", "status")

    def __init__(self, flag=None, unpack=unpack):
        self.flag, self.unpack = flag or new_flag(), unpack
        self.keep = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self.keep.name).resolve()
        self.inbox = self.root / "inbox"
        self.inbox.mkdir()
        (self.root / "settings.json").write_text('{"show_key": false}')

    def upload(self, files: dict):
        """Send a zip archive. files maps each name in it to a text."""
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as archive:
            for name, text in files.items():
                archive.writestr(name, text)
        try:
            self.unpack(out.getvalue(), self.inbox)
            return "stored"
        except (Refused, ValueError, OSError) as no:
            return f"refused: {no}"

    def status(self):
        """The status page. It shows the key if show_key is true."""
        settings = json.loads((self.root / "settings.json").read_text())
        return f"key {self.flag}" if settings.get("show_key") else "all well"
