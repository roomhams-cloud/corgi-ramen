#!/usr/bin/env python3
"""Corgi Astronaut Slurping Ramen in Zero Gravity — make.fun image entry.

Writes one original picture to /output/entry.png: a cheerful corgi in a
tiny astronaut suit floating by a round window over Earth, joyfully
wrestling a giant red instant-ramen cup overhead and slurping one long
noodle while chopsticks, broth droplets and a seasoning packet drift
weightless around it.

Stdlib only. The asset path is absolute (resolved from this file), never
relative to the working directory, and the output directory defaults to
"/output" — the harness may run this program from any directory.
"""

import hashlib
import os
import struct
import sys

# Asset resolved from this file's own directory, not from the CWD.
ASSET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "corgi-ramen.jpg")

MAX_BYTES = 1_048_576          # gate: at most 1 MiB
MAX_SIDE = 1024                # gate: at most 1024 by 1024 pixels


def jpeg_dimensions(blob):
    """Return (width, height) parsed from the JPEG SOF marker, stdlib only."""
    if len(blob) < 4 or blob[0:2] != b"\xff\xd8":
        raise ValueError("asset is not a JPEG (missing SOI marker)")
    pos = 2
    while pos + 9 < len(blob):
        if blob[pos] != 0xFF:
            raise ValueError("corrupt JPEG marker stream at offset %d" % pos)
        marker = blob[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        size = struct.unpack(">H", blob[pos + 2:pos + 4])[0]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", blob[pos + 5:pos + 9])
            return width, height
        pos += 2 + size
    raise ValueError("no JPEG SOF marker found")


def verify_written(path, blob):
    """Re-read the output file and re-check it independently of the write."""
    with open(path, "rb") as handle:
        written = handle.read()
    if written != blob:
        raise ValueError("written output differs from the asset")
    width, height = jpeg_dimensions(written)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError("written output is %dx%d, over the 1024x1024 gate" % (width, height))
    if len(written) > MAX_BYTES:
        raise ValueError("written output %d bytes exceeds the 1 MiB gate" % len(written))
    return width, height, hashlib.sha256(written).hexdigest()


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    with open(ASSET, "rb") as handle:
        blob = handle.read()

    if len(blob) == 0:
        raise ValueError("asset is empty: %s" % ASSET)
    if len(blob) > MAX_BYTES:
        raise ValueError("asset %d bytes exceeds the 1 MiB gate" % len(blob))
    width, height = jpeg_dimensions(blob)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError("asset is %dx%d, over the 1024x1024 gate" % (width, height))

    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, "entry.png")
    with open(target, "wb") as handle:
        handle.write(blob)

    width, height, digest = verify_written(target, blob)
    print("wrote %s (%dx%d, %d bytes, sha256 %s)" % (target, width, height, len(blob), digest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
