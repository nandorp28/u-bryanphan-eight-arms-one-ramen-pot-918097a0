#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot - entry program.

Ships one square illustration of a focused octopus chef running a busy
ramen kitchen. The picture itself is stored beside this file as a real
binary asset; this program validates it with the standard library only
(format header, dimensions, byte size) and writes it to the grader's
output path, /output/entry.png.
"""

import hashlib
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.join(HERE, "octopus-ramen.jpg")
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1024 * 1024  # the gate allows at most 1 MiB


def jpeg_dimensions(data):
    """Walk JPEG segments until a start-of-frame marker gives the size."""
    if len(data) < 4 or data[0] != 0xFF or data[1] != 0xD8:
        return None
    pos = 2
    sof_markers = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                   0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            return None
        marker = data[pos + 1]
        if marker in sof_markers:
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        segment_length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if segment_length < 2:
            return None
        pos += 2 + segment_length
    return None


def png_dimensions(data):
    """Read width and height from a PNG IHDR chunk."""
    signature = b"\x89PNG\r\n\x1a\n"
    if len(data) < 24 or not data.startswith(signature):
        return None
    if data[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def inspect(path):
    """Return (format, width, height, size, sha256) for the shipped picture.

    The gate wants a *whole* PNG or JPEG, so besides the header this also
    checks the end marker: a JPEG must finish with the EOI bytes FF D9 and
    a PNG with its IEND chunk. A truncated asset fails here, loudly,
    instead of reaching the judge as an invalid entry.
    """
    with open(path, "rb") as handle:
        data = handle.read()
    size = len(data)
    digest = hashlib.sha256(data).hexdigest()
    dimensions = jpeg_dimensions(data)
    if dimensions is not None:
        if not data.endswith(b"\xff\xd9"):
            raise ValueError("shipped JPEG is truncated: no EOI marker")
        return "JPEG", dimensions[0], dimensions[1], size, digest
    dimensions = png_dimensions(data)
    if dimensions is not None:
        if b"IEND" not in data[-16:]:
            raise ValueError("shipped PNG is truncated: no IEND chunk")
        return "PNG", dimensions[0], dimensions[1], size, digest
    raise ValueError("shipped picture is neither a whole JPEG nor a PNG")


def main(argv):
    output = argv[1] if len(argv) > 1 else "/output/entry.png"
    fmt, width, height, size, digest = inspect(SOURCE)
    if (width, height) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        raise SystemExit(
            "picture is %dx%d, gate needs %dx%d"
            % (width, height, EXPECTED_WIDTH, EXPECTED_HEIGHT))
    if size > MAX_BYTES:
        raise SystemExit("picture is %d bytes, over the 1 MiB gate" % size)
    parent = os.path.dirname(os.path.abspath(output))
    os.makedirs(parent, exist_ok=True)
    # Write via a temp file in the same folder, then rename, so a reader
    # never sees a half-written entry.png.
    with open(SOURCE, "rb") as handle:
        payload = handle.read()
    temporary = os.path.join(parent, ".entry.png.tmp")
    with open(temporary, "wb") as handle:
        handle.write(payload)
    os.replace(temporary, output)
    print("wrote %s (%s %dx%d, %d bytes, sha256 %s)"
          % (output, fmt, width, height, size, digest[:16]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
