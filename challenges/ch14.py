"""Chapter 14, first challenge: fingerprint very large files."""
import hashlib
import pathlib
import tempfile
from solutions.ch14 import fingerprint

BLOCK = 1024 * 1024


def file_hash(path):
    """SHA-256 of a file, read one megabyte at a time."""
    digest = hashlib.sha256()
    with open(path, "rb") as source:
        while block := source.read(BLOCK):
            digest.update(block)
    return digest.hexdigest()


def fingerprint_big(folder):
    root = pathlib.Path(folder)
    return {str(p.relative_to(root)): file_hash(p)
            for p in sorted(root.rglob("*")) if p.is_file()}


def test():
    with tempfile.TemporaryDirectory() as folder:
        root = pathlib.Path(folder)
        (root / "empty.txt").write_bytes(b"")
        (root / "exact.bin").write_bytes(b"x" * BLOCK)
        (root / "sub").mkdir()
        (root / "sub" / "big.bin").write_bytes(b"y" * (BLOCK + 1))
        assert fingerprint_big(root) == fingerprint(root)
        assert len(fingerprint_big(root)) == 3
