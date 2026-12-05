"""Independent, offline audit of the pinned dataset's declared geometry rules.

No generator/checker code is imported. Source metres, float storage tolerance and sampled
access rules are deliberately separate from RoomCraft's integer-cm release checker.
"""

from __future__ import annotations

import math
from collections import deque
from itertools import combinations
from typing import Annotated, Literal

import numpy as np
from pydantic import Field, model_validator

from roomcraft_schema.common import StrictModel

from .dataset import Finite, SourceId, SourceItem

RULES_VERSION = "source-comparison-1"
STORAGE_TOLERANCE_M = 0.00001
BODY_RADIUS_M = 0.25
GRID_STEP_M = 0.05
WINDOW_DEPTH_M = 0.60
REACH_EXEMPT = {"nightstand", "chair", "dressing_chair"}
# Compared byte-for-byte with the pinned upstream URLs on 28 Nov 2026; never executed.
SPECIFICATION_HASHES = {
    "code/generate_layouts.py": (
        "sha256:3e4b0467d985a8b65917e8aae96ba0bad4bba2cc7db7952d3206cd707a086313"
    ),
    "code/check_g3a.py": "sha256:bcf979ec51234753cfbf25e0fc9a32156f3d8c63b5ea2918a231d13a7197c7cb",
    "code/check_windows.py": (
        "sha256:70d7f17b0eccce0323a986be8c7d68f06948bc666587a843587ea0c5adae23a1"
    ),
    "README.md": "sha256:c0238bef49ba99fc41005286703176ebe3fe8601203d18fcf71793fd497bbf57",
}
Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]


class SourceWindow(StrictModel):
    wall: Literal[0, 1, 2, 3]
    centre_m: Finite
    width_m: Positive


class OriginalLayout(StrictModel):
    source_id: SourceId
    bounds_m: tuple[Finite, Finite, Finite, Finite]  # min x/z, max x/z
    ceiling_m: Positive
    door_centre_m: tuple[Finite, Finite]
    door_width_m: Positive
    window_sill_m: Finite
    windows: list[SourceWindow] = Field(max_length=20)
    items: list[SourceItem] = Field(min_length=1, max_length=100)

    @model_validator(mode="after")
    def _valid_geometry(self) -> OriginalLayout:
        x0, z0, x1, z1 = self.bounds_m
        if not (1 <= x1 - x0 <= 20 and 1 <= z1 - z0 <= 20):
            raise ValueError("source room extent outside supported bounds")
        if len({item.index for item in self.items}) != len(self.items):
            raise ValueError("duplicate source item index")
        if any(min(item.half_extents_m) <= 0 for item in self.items):
            raise ValueError("source half-extents must be positive")
        x, z = self.door_centre_m
        walls = [abs(z - z0), abs(x - x1), abs(z - z1), abs(x - x0)]
        if sum(distance <= 1e-8 for distance in walls) != 1:
            raise ValueError("source door must lie on exactly one wall")
        if not (x0 <= x <= x1 and z0 <= z <= z1):
            raise ValueError("source door is outside the room")
        wall = walls.index(min(walls))
        low, middle, high = (x0, x, x1) if wall % 2 == 0 else (z0, z, z1)
        if not low <= middle - self.door_width_m / 2 < middle + self.door_width_m / 2 <= high:
            raise ValueError("source door extends past its wall")
        for window in self.windows:
            low, high = (x0, x1) if window.wall % 2 == 0 else (z0, z1)
            if (
                not low
                <= window.centre_m - window.width_m / 2
                < window.centre_m + window.width_m / 2
                <= high
            ):
                raise ValueError("source window extends past its wall")
        return self


class SourceFinding(StrictModel):
    code: Literal[
        "OVERLAP",
        "OUTSIDE",
        "BELOW_FLOOR",
        "UNSUPPORTED",
        "WINDOW_BLOCKED",
        "DOOR_SAMPLE_BLOCKED",
        "NO_ENTRY",
        "UNREACHABLE",
    ]
    items: list[int] = Field(default_factory=list)
    window: int | None = None


class SourceAudit(StrictModel):
    rules_version: Literal["source-comparison-1"] = RULES_VERSION
    findings: list[SourceFinding]
    item_count: int
    window_count: int
    access_required: list[int]
    grid_nodes: int
    reachable_grid_nodes: int

    @property
    def passed(self) -> bool:
        return not self.findings


def _axes(item: SourceItem) -> tuple[tuple[float, float], tuple[float, float]]:
    c, s = math.cos(item.yaw_rad), math.sin(item.yaw_rad)
    return (c, -s), (s, c)


def _radius(item: SourceItem, axis: tuple[float, float]) -> float:
    right, front = _axes(item)
    return item.half_extents_m[0] * abs(
        right[0] * axis[0] + right[1] * axis[1]
    ) + item.half_extents_m[2] * abs(front[0] * axis[0] + front[1] * axis[1])


def source_bounds(item: SourceItem) -> tuple[float, float, float, float]:
    """Axis projections of the actual source orientation, without cardinal snapping."""
    x, _, z = item.centre_m
    dx, dz = _radius(item, (1, 0)), _radius(item, (0, 1))
    return x - dx, z - dz, x + dx, z + dz


def _intersects(first: SourceItem, second: SourceItem) -> bool:
    vertical = min(
        first.centre_m[1] + first.half_extents_m[1], second.centre_m[1] + second.half_extents_m[1]
    ) - max(
        first.centre_m[1] - first.half_extents_m[1], second.centre_m[1] - second.half_extents_m[1]
    )
    if vertical <= STORAGE_TOLERANCE_M:
        return False
    dx = second.centre_m[0] - first.centre_m[0]
    dz = second.centre_m[2] - first.centre_m[2]
    for axis in (*_axes(first), *_axes(second)):
        penetration = (
            _radius(first, axis) + _radius(second, axis) - abs(dx * axis[0] + dz * axis[1])
        )
        if penetration <= STORAGE_TOLERANCE_M:
            return False
    return True


def _door_wall(layout: OriginalLayout) -> int:
    x, z = layout.door_centre_m
    x0, z0, x1, z1 = layout.bounds_m
    distances = (abs(z - z0), abs(x - x1), abs(z - z1), abs(x - x0))
    return distances.index(min(distances))


def _door_hits(layout: OriginalLayout) -> list[int]:
    wall = _door_wall(layout)
    along = (1, 0) if wall % 2 == 0 else (0, 1)
    inward = ((0, 1), (-1, 0), (0, -1), (1, 0))[wall]
    width = layout.door_width_m
    hinge = tuple(layout.door_centre_m[i] + along[i] * width / 2 for i in range(2))
    hits = set()
    for step in range(13):
        angle = math.pi * step / 24
        for fraction in (0.4, 0.7, 1.0):
            x, z = (
                hinge[i]
                + fraction * width * (-along[i] * math.cos(angle) + inward[i] * math.sin(angle))
                for i in range(2)
            )
            for item in layout.items:
                if item.centre_m[1] - item.half_extents_m[1] > 1.2:
                    continue
                right, front = _axes(item)
                dx, dz = x - item.centre_m[0], z - item.centre_m[2]
                if (
                    abs(dx * right[0] + dz * right[1]) <= item.half_extents_m[0]
                    and abs(dx * front[0] + dz * front[1]) <= item.half_extents_m[2]
                ):
                    hits.add(item.index)
    return sorted(hits)


def _access(layout: OriginalLayout) -> tuple[list[SourceFinding], list[int], int, int]:
    x0, z0, x1, z1 = layout.bounds_m
    nx, nz = int((x1 - x0) / GRID_STEP_M), int((z1 - z0) / GRID_STEP_M)
    if nx * nz > 250000:
        raise ValueError("source audit grid exceeds resource limit")
    # The source uses endpoint-inclusive linspace with this count, not exact 5 cm spacing.
    x, z = np.meshgrid(np.linspace(x0, x1, nx), np.linspace(z0, z1, nz), indexing="ij")
    free = (
        (x >= x0 + BODY_RADIUS_M)
        & (x <= x1 - BODY_RADIUS_M)
        & (z >= z0 + BODY_RADIUS_M)
        & (z <= z1 - BODY_RADIUS_M)
    )
    targets: dict[int, np.ndarray] = {}
    for item in layout.items:
        if item.centre_m[1] - item.half_extents_m[1] > 1.2:
            continue
        right, front = _axes(item)
        dx, dz = x - item.centre_m[0], z - item.centre_m[2]
        mask = (np.abs(dx * right[0] + dz * right[1]) <= item.half_extents_m[0] + BODY_RADIUS_M) & (
            np.abs(dx * front[0] + dz * front[1]) <= item.half_extents_m[2] + BODY_RADIUS_M
        )
        free &= ~mask
        if item.category not in REACH_EXEMPT:
            targets[item.index] = mask
    sx = min(nx - 1, max(0, int((layout.door_centre_m[0] - x0) / GRID_STEP_M)))
    sz = min(nz - 1, max(0, int((layout.door_centre_m[1] - z0) / GRID_STEP_M)))
    entries = [
        (a, b)
        for a in range(max(0, sx - 7), min(nx, sx + 8))
        for b in range(max(0, sz - 7), min(nz, sz + 8))
        if free[a, b]
    ]
    visited = np.zeros_like(free)
    if not entries:
        return ([SourceFinding(code="NO_ENTRY")], list(targets), nx * nz, 0)
    start = min(entries, key=lambda cell: ((cell[0] - sx) ** 2 + (cell[1] - sz) ** 2, cell))
    queue = deque([start])
    visited[start] = True
    while queue:
        a, b = queue.popleft()
        for c, d in ((a - 1, b), (a + 1, b), (a, b - 1), (a, b + 1)):
            if 0 <= c < nx and 0 <= d < nz and free[c, d] and not visited[c, d]:
                visited[c, d] = True
                queue.append((c, d))
    adjacent = np.zeros_like(free)
    adjacent[1:] |= visited[:-1]
    adjacent[:-1] |= visited[1:]
    adjacent[:, 1:] |= visited[:, :-1]
    adjacent[:, :-1] |= visited[:, 1:]
    findings = [
        SourceFinding(code="UNREACHABLE", items=[index])
        for index, mask in targets.items()
        if not np.any(mask & adjacent)
    ]
    return findings, list(targets), nx * nz, int(visited.sum())


def audit_source(layout: OriginalLayout) -> SourceAudit:
    """Measure the source's rules, retaining all findings; never release a product plan."""
    layout = OriginalLayout.model_validate(layout.model_dump())
    findings = []
    x0, z0, x1, z1 = layout.bounds_m
    for item in layout.items:
        a, b, c, d = source_bounds(item)
        bottom, top = (
            item.centre_m[1] - item.half_extents_m[1],
            item.centre_m[1] + item.half_extents_m[1],
        )
        if a < x0 - 1e-6 or b < z0 - 1e-6 or c > x1 + 1e-6 or d > z1 + 1e-6:
            findings.append(SourceFinding(code="OUTSIDE", items=[item.index]))
        if bottom < -0.005:
            findings.append(SourceFinding(code="BELOW_FLOOR", items=[item.index]))
        if abs(bottom) > 0.02 and abs(layout.ceiling_m - top) > 0.02:
            findings.append(SourceFinding(code="UNSUPPORTED", items=[item.index]))
        for index, window in enumerate(layout.windows):
            distance, low, high = ((b - z0, a, c), (x1 - c, b, d), (z1 - d, a, c), (a - x0, b, d))[
                window.wall
            ]
            if (
                top > layout.window_sill_m
                and distance <= WINDOW_DEPTH_M
                and low < window.centre_m + window.width_m / 2
                and high > window.centre_m - window.width_m / 2
            ):
                findings.append(
                    SourceFinding(code="WINDOW_BLOCKED", items=[item.index], window=index)
                )
    for first, second in combinations(layout.items, 2):
        if _intersects(first, second):
            findings.append(SourceFinding(code="OVERLAP", items=[first.index, second.index]))
    findings.extend(
        SourceFinding(code="DOOR_SAMPLE_BLOCKED", items=[index]) for index in _door_hits(layout)
    )
    access_findings, required, nodes, reached = _access(layout)
    return SourceAudit(
        findings=findings + access_findings,
        item_count=len(layout.items),
        window_count=len(layout.windows),
        access_required=required,
        grid_nodes=nodes,
        reachable_grid_nodes=reached,
    )
