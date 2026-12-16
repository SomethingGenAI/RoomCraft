"""Authored image headers exercise actual pixel dimensions and malformed source rejection."""

import struct

import pytest

from roomcraft_api.catalogue_image import image_dimensions


def jpeg(marker: int = 0xC0) -> bytes:
    frame = bytes([255, marker]) + struct.pack(">H B H H B", 8, 8, 1400, 1200, 0)
    return bytes.fromhex("ffd8ffe00004") + b"AB" + frame + bytes.fromhex("ffd9")


@pytest.mark.parametrize("marker", [0xC0, 0xC2])
def test_jpeg_reads_frame_dimensions(marker: int) -> None:
    assert image_dimensions(jpeg(marker)) == (1200, 1400, "image/jpeg")


def test_png_reads_actual_dimensions() -> None:
    data = bytes.fromhex("89504e470d0a1a0a0000000d") + b"IHDR" + struct.pack(">II", 800, 600)
    data += bytes(9) + bytes.fromhex("0000000049454e44ae426082")
    assert image_dimensions(data) == (800, 600, "image/png")


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"not an image",
        jpeg()[:-1],
        bytes.fromhex("ffd8ffd9"),
        bytes.fromhex("ffd8ffe0ffff00ffd9"),
    ],
)
def test_bad_sources_are_rejected(data: bytes) -> None:
    with pytest.raises(ValueError):
        image_dimensions(data)
