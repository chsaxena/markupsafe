import hashlib
import sys
import zipfile
from pathlib import Path


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def make_same_name_variant(src_path: str, dst_path: str) -> None:
    src = Path(src_path).resolve()
    dst = Path(dst_path).resolve()
    if src == dst:
        raise SystemExit("Refusing to overwrite source wheel file.")
    dst.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(src, "r") as zin, zipfile.ZipFile(
        dst, "w", compression=zipfile.ZIP_DEFLATED
    ) as zout:
        for item in zin.infolist():
            zout.writestr(item, zin.read(item.filename))
        zout.comment = b"dawn-rehearsal-same-name-different-bytes-fixture"

    with zipfile.ZipFile(dst, "r") as zcheck:
        bad = zcheck.testzip()
        if bad is not None:
            raise SystemExit(f"Corrupted fixture member: {bad}")

    if sha256_file(src) == sha256_file(dst):
        raise SystemExit("Fixture SHA-256 did not change.")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Usage: python scripts/wheel_fixture.py <src.whl> <dst.whl>")
    make_same_name_variant(sys.argv[1], sys.argv[2])
