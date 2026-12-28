"""Emit the single entry image for the cat-and-sofa bounty.

The picture ships beside this program as ``entry.png``: an orange tabby
swearing its innocence with one raised paw while the teal sofa behind it
carries claw slashes, burst stuffing, a cat-shaped dent and a toppled
cushion.  Running the program validates the bundled PNG against the
bounty's limits (at most 1024x1024 and 1 MiB) and writes those exact bytes
to ``/output/entry.png``, atomically, so every run is deterministic.
"""

from pathlib import Path
import os
import struct
import tempfile

SOURCE = Path(__file__).resolve().parent / "entry.png"
DESTINATION = Path("/output/entry.png")
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_BYTES = 1_048_576
MAX_SIDE = 1024


def check_png(data: bytes) -> tuple[int, int]:
    """Return (width, height), refusing anything the scorer would reject."""
    if len(data) > MAX_BYTES:
        raise ValueError(f"image is {len(data)} bytes, over the 1 MiB limit")
    if not data.startswith(PNG_SIGNATURE) or data[12:16] != b"IHDR":
        raise ValueError("bundled image is not a PNG")
    width, height = struct.unpack(">II", data[16:24])
    if not (0 < width <= MAX_SIDE and 0 < height <= MAX_SIDE):
        raise ValueError(f"image is {width}x{height}, over the 1024 limit")
    if b"IEND" not in data[-32:]:
        raise ValueError("bundled PNG has no IEND chunk; it is truncated")
    return width, height


def main() -> None:
    data = SOURCE.read_bytes()
    width, height = check_png(data)
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    # Write beside the target, then rename, so a reader never sees a
    # half-written image if the run is interrupted.
    fd, tmp_name = tempfile.mkstemp(dir=DESTINATION.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
        os.replace(tmp_name, DESTINATION)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise
    print(f"wrote {DESTINATION}: {width}x{height}, {len(data)} bytes")


if __name__ == "__main__":
    main()
