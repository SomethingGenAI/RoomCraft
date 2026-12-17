"""Read PNG/JPEG pixel dimensions from bounded source images, never furniture dimensions."""

from __future__ import annotations

import struct


def image_dimensions(data: bytes) -> tuple[int, int, str]:
    """Return actual source pixel dimensions for the supported embedding image formats."""
    if not 0 < len(data) <= 2_000_000:
        raise ValueError("image exceeds supported byte limit")
    if data.startswith(bytes.fromhex("89504e470d0a1a0a")):
        if (
            len(data) < 33
            or data[12:16] != b"IHDR"
            or not data.endswith(bytes.fromhex("0000000049454e44ae426082"))
        ):
            raise ValueError("incomplete PNG image")
        width, height = struct.unpack(">II", data[16:24])
        mime = "image/png"
    elif data.startswith(bytes.fromhex("ffd8")) and data.endswith(bytes.fromhex("ffd9")):
        position = 2
        width = height = 0
        while position + 4 <= len(data):
            if data[position] != 255:
                raise ValueError("invalid JPEG marker")
            while position < len(data) and data[position] == 255:
                position += 1
            if position >= len(data):
                break
            marker = data[position]
            position += 1
            if marker in {0xD8, 0xD9, 0x01} or 0xD0 <= marker <= 0xD7:
                continue
            if position + 2 > len(data):
                raise ValueError("incomplete JPEG marker")
            size = int.from_bytes(data[position : position + 2], "big")
            if size < 2 or position + size > len(data):
                raise ValueError("incomplete JPEG segment")
            if marker in {
                0xC0,
                0xC1,
                0xC2,
                0xC3,
                0xC5,
                0xC6,
                0xC7,
                0xC9,
                0xCA,
                0xCB,
                0xCD,
                0xCE,
                0xCF,
            }:
                if size < 8:
                    raise ValueError("invalid JPEG frame")
                height, width = struct.unpack(">HH", data[position + 3 : position + 7])
                break
            if marker == 0xDA:
                break
            position += size
        mime = "image/jpeg"
    else:
        raise ValueError("unsupported or incomplete source image")
    if not 1 <= width <= 20_000 or not 1 <= height <= 20_000:
        raise ValueError("missing or unsupported pixel dimensions")
    return width, height, mime
