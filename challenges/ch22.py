"""Chapter 22, first challenge: look at every folder on the way up."""
from solutions.ch22 import may


def weak_folders(path, files, user, groups):
    """The folders above path in which this user can swap a name."""
    found = []
    while path != "/":
        folder = path.rpartition("/")[0] or "/"
        entry, inside = files.get(folder), files.get(path)
        if entry is None:
            found.append(folder)            # nobody has looked at it
        elif all(may(user, groups, entry, r) for r in "wx"):
            owner = inside and inside["owner"]
            if not entry["mode"] & 0o1000 or user in (entry["owner"],
                                                      owner):
                found.append(folder)
        path = folder
    return found


def test():
    def e(mode, owner="root"):
        return {"owner": owner, "group": "root", "mode": mode}

    files = {"/": e(0o755), "/srv": e(0o777), "/srv/jobs": e(0o755),
             "/srv/jobs/a.sh": e(0o755), "/tmp": e(0o1777),
             "/tmp/x": e(0o755)}
    look = lambda path: weak_folders(path, files, "eve", [])
    assert look("/srv/jobs/a.sh") == ["/srv"]
    assert look("/tmp/x") == []
    assert look("/opt/b.sh") == ["/opt"]
    files["/srv"] = e(0o755)
    assert look("/srv/jobs/a.sh") == []
