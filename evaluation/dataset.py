"""Pinned synthetic-bedroom room conversion. No upstream code is executed or imported."""

from __future__ import annotations

import hashlib
import io
import math
import os
import stat
import zipfile
from collections.abc import Mapping
from fractions import Fraction
from pathlib import Path
from typing import Annotated, Literal

import numpy as np
from pydantic import Field, model_validator

from roomcraft_schema import DoorOpening, Point, Room, WindowOpening
from roomcraft_schema.common import StrictModel

DATASET_URL = "https://huggingface.co/datasets/Spatial1ntelligence/synthetic-bedroom-layouts"
REVISION = "25e84b957e096691dc93531856561cc0c351ee37"
ADAPTER_VERSION = "bedroom-room-1"
# Vocabulary from generate_layouts.py in the pinned source, under CC BY 4.0.
CLASS_NAMES = (
    "armchair",
    "bookshelf",
    "cabinet",
    "ceiling_lamp",
    "chair",
    "children_cabinet",
    "coffee_table",
    "desk",
    "double_bed",
    "dressing_chair",
    "dressing_table",
    "kids_bed",
    "nightstand",
    "pendant_lamp",
    "shelf",
    "single_bed",
    "sofa",
    "stool",
    "table",
    "tv_stand",
    "wardrobe",
)
SourceId = Annotated[str, Field(pattern=r"^gen[0-9]{6}_Bedroom-[0-9]{6}$")]
Digest = Annotated[str, Field(pattern=r"^sha256:[0-9a-f]{64}$")]
Finite = Annotated[float, Field(allow_inf_nan=False)]


class SourceSplit(StrictModel):
    source_revision: Literal[REVISION] = REVISION
    seed: str = Field(min_length=1)
    dev: list[SourceId] = Field(min_length=20)
    held_out: list[SourceId] = Field(min_length=20)
    status: Literal["allocation_only"] = "allocation_only"

    @model_validator(mode="after")
    def _disjoint(self) -> SourceSplit:
        ids = self.dev + self.held_out
        if len(set(ids)) != len(ids):
            raise ValueError("source rooms cannot repeat or cross development/held-out partitions")
        for value in ids:
            number = int(value[3:9])
            if number >= 4000 or value != source_id(number):
                raise ValueError(
                    "source ID is outside the pinned release or has mismatched indices"
                )
        return self


class SourceItem(StrictModel):
    """Raw source evidence, not a product or an accepted placement."""

    index: int = Field(ge=0)
    category: str
    asset_id: str
    centre_m: tuple[Finite, Finite, Finite]
    half_extents_m: tuple[Finite, Finite, Finite]
    yaw_rad: Finite
    domain_rotation: Literal[0, 90, 180, 270] | None
    support: Literal["floor", "elevated"]


class SourceRoom(StrictModel):
    kind: Literal["dataset_derived_synthetic"] = "dataset_derived_synthetic"
    partition: Literal["dev", "held_out"]
    source_id: SourceId
    source_url: Literal[DATASET_URL] = DATASET_URL
    source_revision: Literal[REVISION] = REVISION
    licence: Literal["CC-BY-4.0"] = "CC-BY-4.0"
    adapter_version: Literal[ADAPTER_VERSION] = ADAPTER_VERSION
    source_hashes: dict[Literal["boxes.npz", "shell.npz"], Digest]
    room: Room
    source_items: list[SourceItem]
    source_dimensions_cm: tuple[Finite, Finite, Finite]
    transformations: list[str]


class DevelopmentRoom(SourceRoom):
    partition: Literal["dev"] = "dev"


def sha256(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def read_regular_bytes(path: Path, *, max_bytes: int) -> bytes:
    """Read bounded binary data, rejecting links, special files and stat/open replacement."""
    if max_bytes < 0:
        raise ValueError("byte limit must be nonnegative")
    if any(part.is_symlink() for part in (path, *path.parents)):
        raise ValueError("symlink inputs or directories are not allowed")
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_size > max_bytes:
        raise ValueError("input must be a bounded regular file")
    flags = os.O_RDONLY
    for name in ("O_NOFOLLOW", "O_NONBLOCK", "O_BINARY"):
        flags |= getattr(os, name, 0)
    descriptor = os.open(path, flags)
    with os.fdopen(descriptor, "rb") as handle:
        opened = os.fstat(handle.fileno())
        current = path.lstat()
        if (
            not stat.S_ISREG(opened.st_mode)
            or not stat.S_ISREG(current.st_mode)
            or opened.st_size > max_bytes
            or (before.st_dev, before.st_ino) != (opened.st_dev, opened.st_ino)
            or (current.st_dev, current.st_ino) != (opened.st_dev, opened.st_ino)
            or any(parent.is_symlink() for parent in path.parents)
        ):
            raise ValueError("input changed or is not a bounded regular file")
        content = handle.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise ValueError("input exceeds size limit")
    return content


def source_id(number: int) -> str:
    return f"gen{number:06d}_Bedroom-{number:06d}"


def allocate_sources(seed: str, *, dev_count: int = 20, held_out_count: int = 20) -> SourceSplit:
    """Allocate source IDs before reading layouts. Previously inspected room 0 stays in dev."""
    if min(dev_count, held_out_count) < 20 or dev_count + held_out_count > 4000:
        raise ValueError("need at least 20 sources per partition, within the 4000-room release")
    pool = sorted(
        (source_id(index) for index in range(1, 4000)),
        key=lambda value: hashlib.sha256((seed + "/" + value).encode()).hexdigest(),
    )
    return SourceSplit(
        seed=seed,
        dev=[source_id(0), *pool[: dev_count - 1]],
        held_out=pool[dev_count - 1 : dev_count - 1 + held_out_count],
    )


def read_npz(path: Path) -> dict[str, np.ndarray]:
    """Bound archive/header allocations and refuse pickle/object arrays before NumPy loads."""
    return _read_npz_bytes(read_regular_bytes(path, max_bytes=2_000_000))


def _read_npz_bytes(content: bytes) -> dict[str, np.ndarray]:
    if len(content) > 2_000_000:
        raise ValueError("source archive exceeds 2 MB")
    with zipfile.ZipFile(io.BytesIO(content)) as archive:
        entries = archive.infolist()
        if len(entries) > 64 or sum(info.file_size for info in entries) > 4_000_000:
            raise ValueError("source archive exceeds expanded limits")
        names = [info.filename for info in entries]
        if len(names) != len(set(names)):
            raise ValueError("duplicate source arrays")
        for info in entries:
            if not info.filename.endswith(".npy") or "/" in info.filename:
                raise ValueError("unexpected source archive entry")
            with archive.open(info) as handle:
                version = np.lib.format.read_magic(handle)
                if version == (1, 0):
                    shape, _, dtype = np.lib.format.read_array_header_1_0(handle)
                elif version == (2, 0):
                    shape, _, dtype = np.lib.format.read_array_header_2_0(handle)
                else:
                    raise ValueError("unsupported array encoding")
                if dtype.hasobject or dtype.kind not in "fiuUSb":
                    raise ValueError("object or unsupported source array type")
                if (
                    len(shape) > 8
                    or any(n < 0 for n in shape)
                    or (math.prod(shape) * dtype.itemsize > 4_000_000)
                ):
                    raise ValueError("source array header exceeds allocation limit")
    with np.load(io.BytesIO(content), allow_pickle=False) as arrays:
        return {key: arrays[key] for key in arrays.files}


def adapt_development_room(
    source: str, boxes_path: Path, shell_path: Path, split: SourceSplit
) -> DevelopmentRoom:
    """Convert only an allocated dev source, retaining original items separately from the room."""
    split = SourceSplit.model_validate(split.model_dump())
    if source not in split.dev or source in split.held_out:
        raise ValueError("source is not allocated to development; held-out contents are not read")
    record = _adapt_source_room(source, boxes_path, shell_path, partition="dev")
    return DevelopmentRoom.model_validate(record.model_dump())


def _adapt_source_room(
    source: str, boxes_path: Path, shell_path: Path, *, partition: Literal["dev", "held_out"]
) -> SourceRoom:
    """Shared conversion after the caller has enforced its partition/access gate."""
    boxes_content = read_regular_bytes(boxes_path, max_bytes=2_000_000)
    shell_content = read_regular_bytes(shell_path, max_bytes=2_000_000)
    boxes, shell = _read_npz_bytes(boxes_content), _read_npz_bytes(shell_content)
    if str(boxes["scene_uid"].item()) != source:
        raise ValueError("source room identity does not match its allocation")
    vertices = _numeric(boxes, "floor_plan_vertices", (4, 3))
    xs, zs = sorted(set(vertices[:, 0])), sorted(set(vertices[:, 2]))
    if len(xs) != 2 or len(zs) != 2 or not np.all(vertices[:, 1] == 0):
        raise ValueError("only rectangular, level source floor plans are supported")
    if set(map(tuple, vertices[:, [0, 2]])) != {(x, z) for x in xs for z in zs}:
        raise ValueError("source floor vertices do not describe a rectangle")
    width, depth = _cm(xs[1]) - _cm(xs[0]), _cm(zs[1]) - _cm(zs[0])
    ceiling = _cm(_numeric(boxes, "ceiling_height", ()).item())
    w, d, h = math.floor(width), math.floor(depth), math.floor(ceiling)
    if not 100 <= min(w, d) <= max(w, d) <= 2000 or not 100 <= h <= 1000:
        raise ValueError("room dimensions outside the adapter's supported bounds")
    centre = _numeric(boxes, "door_centre", (2,))
    walls = [
        index
        for index, distance in enumerate(
            (centre[1] - zs[0], centre[0] - xs[1], centre[1] - zs[1], centre[0] - xs[0])
        )
        if abs(distance) < 1e-8
    ]
    if len(walls) != 1:
        raise ValueError("door must lie on exactly one source wall")
    wall = walls[0]
    door_width = _cm(_numeric(boxes, "door_width", ()).item())
    along = centre[0] if wall % 2 == 0 else centre[1]
    door_offset = _wall_centre(wall, along, xs[0], zs[0], w, d) - door_width / 2
    openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=wall,
            offset_cm=math.floor(door_offset + Fraction(1, 2)),
            width_cm=math.floor(door_width),
            hinge="end" if wall in (0, 1) else "start",
            swing="inward",
        )
    ]
    count_value = _numeric(shell, "window_count", ()).item()
    if int(count_value) != count_value or not 0 <= count_value <= 20:
        raise ValueError("invalid source window count")
    windows = _numeric(shell, "windows", (int(count_value), 3))
    sill = math.floor(_cm(_numeric(shell, "window_sill", ()).item()))
    for index, (source_wall, along, extent) in enumerate(windows):
        if source_wall not in (0, 1, 2, 3) or extent <= 0:
            raise ValueError("invalid window wall or width")
        wall = int(source_wall)
        midpoint = _wall_centre(wall, along, xs[0], zs[0], w, d)
        low, high = math.floor(midpoint - _cm(extent) / 2), math.ceil(midpoint + _cm(extent) / 2)
        openings.append(
            WindowOpening(
                id=f"window_{index}",
                kind="window",
                wall=wall,
                offset_cm=low,
                width_cm=high - low,
                sill_height_cm=sill,
            )
        )
    room = Room(
        schema_version="1.0",
        id="hf_" + source.split("_")[0],
        revision=1,
        ceiling_height_cm=h,
        outline=[Point(x_cm=x, y_cm=y) for x, y in [(0, 0), (w, 0), (w, d), (0, d)]],
        openings=openings,
    )
    items = _source_items(boxes)
    return SourceRoom(
        partition=partition,
        source_id=source,
        source_hashes={
            "boxes.npz": sha256(boxes_content),
            "shell.npz": sha256(shell_content),
        },
        room=room,
        source_items=items,
        source_dimensions_cm=(float(width), float(depth), float(ceiling)),
        transformations=[
            "Source X/Z become domain x/y; source Y is height; shift source minimum X/Z to zero.",
            "Floor room extents/ceiling and door width to cm; round door offset to nearest cm.",
            "Expand window intervals outward to whole cm; floor sill height. No boundary clamping.",
            "Inward swing and high-coordinate hinge come from source code, not measurements.",
            "Source positive yaw faces +X: domain rotation is negative yaw in degrees modulo 360.",
            "Store source items separately; none becomes owned furniture automatically.",
            "Quantized rooms are synthetic derivatives, not exact original-layout checker results.",
        ],
    )


def _numeric(arrays: Mapping[str, np.ndarray], key: str, shape: tuple[int, ...]) -> np.ndarray:
    value = arrays[key]
    if value.shape != shape or value.dtype.kind not in "fiu" or not np.all(np.isfinite(value)):
        raise ValueError(f"invalid numeric source array: {key}")
    return value


def _source_items(boxes: Mapping[str, np.ndarray]) -> list[SourceItem]:
    labels = boxes["class_labels"]
    if labels.ndim != 2 or not 0 < labels.shape[0] <= 100:
        raise ValueError("invalid source item count")
    count = labels.shape[0]
    labels = _numeric(boxes, "class_labels", (count, len(CLASS_NAMES) + 2))
    if not np.all((labels == 0) | (labels == 1)) or not np.all(labels.sum(axis=1) == 1):
        raise ValueError("source class labels must be one-hot")
    centres = _numeric(boxes, "translations", (count, 3))
    sizes = _numeric(boxes, "sizes", (count, 3))
    angles = _numeric(boxes, "angles", (count, 1))
    ids = boxes["jids"]
    if ids.shape != (count,) or ids.dtype.kind not in "US" or not np.all(sizes > 0):
        raise ValueError("invalid source asset identity or half-extents")
    items = []
    for index in range(count):
        label = int(labels[index].argmax())
        if label >= len(CLASS_NAMES):
            raise ValueError("start/end token cannot be a furniture class")
        yaw = float(angles[index, 0])
        quarter = round(yaw / (math.pi / 2))
        rotation = (-quarter * 90) % 360 if abs(yaw - quarter * math.pi / 2) <= 1e-5 else None
        items.append(
            SourceItem(
                index=index,
                category=CLASS_NAMES[label],
                asset_id=str(ids[index]),
                centre_m=tuple(centres[index].tolist()),
                half_extents_m=tuple(sizes[index].tolist()),
                yaw_rad=yaw,
                domain_rotation=rotation,
                support="floor" if abs(centres[index, 1] - sizes[index, 1]) <= 1e-5 else "elevated",
            )
        )
    return items


def _cm(value: float) -> Fraction:
    return Fraction(str(float(value))) * 100


def _wall_centre(wall: int, value: float, min_x: float, min_z: float, w: int, d: int) -> Fraction:
    offset = _cm(value) - _cm(min_x if wall % 2 == 0 else min_z)
    return offset if wall in (0, 1) else (w if wall == 2 else d) - offset
