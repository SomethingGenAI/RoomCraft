"""Reconstruct the sample room's layout from the reference clicks on its four photos.

The 17 m² sample plan (web/src/pages/plan/model/sample.ts) was sketched from the listing
photos, not measured, and does not agree with them (see README.md). This script fits, at the
same time, one pinhole camera per photo and the plan quantities the photos can show (room
size, furniture and door positions, heights). It is an evaluation tool, independent of the
product's TypeScript camera code, and its output is labelled "reconstructed", never measured.

Scale comes from priors only: standard desk height and the bed frame size dominate it. Every
assumption is listed in PRIORS with its source.

Usage:
    uv run python eval/photo-alignment/reconstruct.py [--exclude PHOTO] [--out FILE]
"""

from __future__ import annotations

import argparse
import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
IMAGE_W, IMAGE_H = 623, 830
PHOTOS = ("window", "entry", "bed", "desk")
CLICK_HUBER_PX = 2.0  # clicks beyond this residual count linearly (robust to a slip)

# name: (prior value cm, prior sigma cm, source). Sigma = how far the photos may move it.
PRIORS: dict[str, tuple[float, float, str]] = {
    "room_w": (340, 60, "sample plan sketch"),
    "room_d": (500, 80, "sample plan sketch"),
    "ceiling": (250, 30, "sample plan demo assumption"),
    "bed_w": (144, 6, "frame around a 140 x 200 mattress (scale anchor)"),
    "bed_d": (209, 8, "frame around a 140 x 200 mattress (scale anchor)"),
    "ns_w": (40, 10, "sample plan sketch"),
    "ns_d": (44, 10, "sample plan sketch"),
    "ns_h": (52, 10, "sample plan sketch"),
    "ns_gap_bed": (2, 10, "sketch: nightstand next to the bed"),
    "ns_gap_wall": (3, 10, "sketch: nightstand against the door wall"),
    "wr_w": (60, 15, "sample plan sketch"),
    "wr_d": (80, 15, "sample plan sketch"),
    "wr_h": (190, 20, "sample plan sketch"),
    "dr_y": (316, 80, "sample plan sketch"),
    "dr_w": (45, 15, "sample plan sketch"),
    "dr_d": (99, 20, "sample plan sketch"),
    "dr_h": (75, 15, "sample plan sketch"),
    "dk_y": (38, 60, "sample plan sketch"),
    "dk_w": (59, 15, "sample plan sketch"),
    "dk_d": (115, 20, "sample plan sketch"),
    "dk_h": (75, 3, "standard desk height 72-76 cm (scale anchor)"),
    "door_x": (66, 60, "sample plan sketch"),
    "door_w": (86, 8, "standard German door leaf 86 cm"),
    "rad_x0": (186, 60, "sample plan sketch"),
    "rad_x1": (319, 60, "sample plan sketch"),
    "rad_y": (17, 10, "sample plan sketch"),
    "rad_h": (60, 20, "sample plan demo assumption"),
}
NAMES = list(PRIORS)
AREA_PRIOR = (170_000.0, 17_000.0)  # listing: 17 m², +-10 %

# Corner ids use the sketch's coordinates: x in {box.x, box.x+w}, y in {box.y, box.y+d}.
SKETCH = {
    "bed": (196, 291, 144, 209),
    "nightstand": (154, 453, 40, 44),
    "wardrobe": (0, 420, 60, 80),
    "dresser": (0, 316, 45, 99),
    "desk": (281, 38, 59, 115),
}


def boxes(p: dict[str, float]) -> dict[str, tuple[float, float, float, float, float]]:
    """Furniture as (x0, y0, x1, y1, height) in plan cm, derived from the parameters."""
    w, d = p["room_w"], p["room_d"]
    bed = (w - p["bed_w"], d - p["bed_d"], w, d, 88.0)
    ns_x1 = bed[0] - p["ns_gap_bed"]
    ns_y1 = d - p["ns_gap_wall"]
    return {
        "bed": bed,
        "nightstand": (ns_x1 - p["ns_w"], ns_y1 - p["ns_d"], ns_x1, ns_y1, p["ns_h"]),
        "wardrobe": (0.0, d - p["wr_d"], p["wr_w"], d, p["wr_h"]),
        "dresser": (0.0, p["dr_y"], p["dr_w"], p["dr_y"] + p["dr_d"], p["dr_h"]),
        "desk": (w - p["dk_w"], p["dk_y"], w, p["dk_y"] + p["dk_d"], p["dk_h"]),
    }


def point(pid: str, p: dict[str, float]) -> tuple[float, float, float]:
    """3D plan position (x right, y down from the window wall, z up) of a reference point."""
    part = pid.split("_")
    w, d = p["room_w"], p["room_d"]
    if part[0] in ("floor", "ceiling"):
        x = 0.0 if part[1] == "0" else w
        y = 0.0 if part[2] == "0" else d
        return x, y, 0.0 if part[0] == "floor" else p["ceiling"]
    if part[0] == "door":
        return (p["door_x"] if part[2] == "66" else p["door_x"] + p["door_w"]), d, 0.0
    if part[0] == "radiator":
        return (p["rad_x0"] if part[2] == "186" else p["rad_x1"]), p["rad_y"], p["rad_h"]
    x0, y0, x1, y1, h = boxes(p)[part[0]]
    sx, sy, _, _ = SKETCH[part[0]]
    x = x0 if float(part[2]) == sx else x1
    y = y0 if float(part[3]) == sy else y1
    return x, y, 0.0 if part[1] == "floor" else h


def rodrigues(r: np.ndarray) -> np.ndarray:
    theta = float(np.linalg.norm(r))
    if theta < 1e-12:
        return np.eye(3)
    k = r / theta
    kx = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(theta) * kx + (1 - np.cos(theta)) * kx @ kx


def project(cam: np.ndarray, xyz: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Pinhole projection: cam = [f, rotation vector (3), centre (3)]; plan y is flipped."""
    world = np.stack([xyz[:, 0], -xyz[:, 1], xyz[:, 2]], 1)  # right-handed: x, -y, z
    local = (rodrigues(cam[1:4]) @ (world - np.array([cam[4], -cam[5], cam[6]])).T).T
    z = local[:, 2]
    uv = np.stack([IMAGE_W / 2 + cam[0] * local[:, 0] / z, IMAGE_H / 2 + cam[0] * local[:, 1] / z])
    return uv.T, z


@dataclass
class Observation:
    photo: int
    pid: str
    uv: tuple[float, float]


def load(exclude: str | None) -> list[Observation]:
    obs = []
    for rnd in (1, 2):
        data = json.loads((HERE / "clicks" / f"round{rnd}.json").read_text())
        for i, photo in enumerate(PHOTOS):
            if photo == exclude:
                continue
            for pid, c in data["photos"][photo]["points"].items():
                obs.append(Observation(i, pid, (c["u"], c["v"])))
    return obs


def huber(r: np.ndarray, delta: float) -> np.ndarray:
    """Scale residuals so that their squares equal the Huber loss."""
    a = np.abs(r)
    return np.where(a <= delta, r, np.sign(r) * np.sqrt(np.maximum(2 * delta * a - delta**2, 0)))


def residual_fn(obs: list[Observation], photos: list[int]) -> Callable[[np.ndarray], np.ndarray]:
    n = len(NAMES)

    def fn(x: np.ndarray) -> np.ndarray:
        p = dict(zip(NAMES, x[:n], strict=True))
        out = []
        for slot, photo in enumerate(photos):
            cam = x[n + 7 * slot : n + 7 * slot + 7]
            mine = [o for o in obs if o.photo == photo]
            xyz = np.array([point(o.pid, p) for o in mine])
            uv, z = project(cam, xyz)
            r = (uv - np.array([o.uv for o in mine])).ravel()
            r = np.where(np.repeat(z, 2) > 1, r, 1e3)  # points must lie in front of the camera
            out.append(huber(r, CLICK_HUBER_PX))
        prior = [(x[i] - PRIORS[k][0]) / PRIORS[k][1] for i, k in enumerate(NAMES)]
        area = (p["room_w"] * p["room_d"] - AREA_PRIOR[0]) / AREA_PRIOR[1]
        return np.concatenate([*out, np.array(prior), np.array([area])])

    return fn


def levenberg_marquardt(
    fn: Callable[[np.ndarray], np.ndarray], x: np.ndarray, iters: int
) -> np.ndarray:
    lam = 1e-3
    for _ in range(iters):
        r = fn(x)
        jac = np.empty((r.size, x.size))
        for j in range(x.size):
            step = 1e-6 * max(1.0, abs(x[j]))
            dx = np.zeros_like(x)
            dx[j] = step
            jac[:, j] = (fn(x + dx) - r) / step
        a, g = jac.T @ jac, jac.T @ r
        cost = r @ r
        while True:
            delta = np.linalg.solve(a + lam * np.diag(np.diag(a) + 1e-9), -g)
            trial = fn(x + delta)
            if trial @ trial < cost:
                x, lam = x + delta, max(lam / 3, 1e-9)
                break
            lam *= 4
            if lam > 1e10:
                return x
        if np.abs(delta).max() < 1e-6:
            return x
    return x


def look_at(centre: np.ndarray, target: np.ndarray) -> np.ndarray:
    fwd = (target - centre) / np.linalg.norm(target - centre)
    right = np.cross(fwd, [0.0, 0.0, 1.0])
    right /= np.linalg.norm(right)
    rot = np.stack([right, np.cross(fwd, right), fwd])
    theta = float(np.arccos(np.clip((np.trace(rot) - 1) / 2, -1, 1)))
    axis = np.array([rot[2, 1] - rot[1, 2], rot[0, 2] - rot[2, 0], rot[1, 0] - rot[0, 1]])
    return axis * theta / (2 * np.sin(theta)) if theta > 1e-9 else np.zeros(3)


def initial_camera(obs: list[Observation], photo: int, p: dict[str, float]) -> np.ndarray:
    """Best of many random starts for one photo against the prior plan."""
    rng = np.random.default_rng(photo)
    mine = [o for o in obs if o.photo == photo]
    xyz = np.array([point(o.pid, p) for o in mine])
    uv = np.array([o.uv for o in mine])

    def fn(cam: np.ndarray) -> np.ndarray:
        q, z = project(cam, xyz)
        return np.where(np.repeat(z, 2) > 1, huber((q - uv).ravel(), 10), 1e3)

    best, best_cost = None, np.inf
    for _ in range(150):
        centre = np.array([rng.uniform(0, 340), rng.uniform(0, 500), rng.uniform(80, 180)])
        target = np.array([rng.uniform(0, 340), rng.uniform(0, 500), rng.uniform(0, 120)])
        flip = np.array([1.0, -1.0, 1.0])
        cam = np.concatenate(
            [[rng.uniform(350, 800)], look_at(centre * flip, target * flip), centre]
        )
        if fn(cam).max() >= 1e3:
            continue
        cam = levenberg_marquardt(fn, cam, 40)
        cost = float(fn(cam) @ fn(cam))
        if cost < best_cost:
            best, best_cost = cam, cost
    assert best is not None, "no camera start saw all points"
    if best[0] < 0:  # f < 0 is the same camera rolled 180 degrees; keep f positive
        best = best.copy()
        best[0] = -best[0]
        best[1:4] = rotation_vector(rodrigues(np.array([0.0, 0.0, np.pi])) @ rodrigues(best[1:4]))
    return best


def rotation_vector(rot: np.ndarray) -> np.ndarray:
    theta = float(np.arccos(np.clip((np.trace(rot) - 1) / 2, -1, 1)))
    if theta < 1e-9:
        return np.zeros(3)
    if np.pi - theta < 1e-6:  # 180 degrees: axis from the symmetric part
        axis = np.sqrt(np.clip((np.diag(rot) + 1) / 2, 0, None))
        return axis * theta
    axis = np.array([rot[2, 1] - rot[1, 2], rot[0, 2] - rot[2, 0], rot[1, 0] - rot[0, 1]])
    return axis * theta / (2 * np.sin(theta))


def fit(exclude: str | None = None, starts: int = 8) -> dict:
    """Joint fit from several starting plans (the sketch, then random perturbations of it).

    One start from the sketch alone can stop in a wrong local minimum when the sketch is far
    off; the lowest final cost over all starts wins.
    """
    obs = load(exclude)
    photos = [i for i, name in enumerate(PHOTOS) if name != exclude]
    prior = {k: float(v[0]) for k, v in PRIORS.items()}
    fn = residual_fn(obs, photos)
    rng = np.random.default_rng(42)
    best_x, best_x0, best_cost = None, None, np.inf
    for attempt in range(starts):
        jitter = 0.0 if attempt == 0 else 0.8
        start = {k: prior[k] + jitter * rng.standard_normal() * PRIORS[k][1] for k in NAMES}
        cams = [initial_camera(obs, i, start) for i in photos]
        x0 = np.concatenate([[start[k] for k in NAMES], *cams])
        x = levenberg_marquardt(fn, x0, 300)
        cost = float(fn(x) @ fn(x))
        if cost < best_cost:
            best_x, best_x0, best_cost = x, x0, cost
    x, x0 = best_x, best_x0
    n = len(NAMES)
    p = dict(zip(NAMES, map(float, x[:n]), strict=True))
    report = {}
    for slot, i in enumerate(photos):
        cam = x[n + 7 * slot : n + 7 * slot + 7]
        mine = [o for o in obs if o.photo == i]
        uv, _ = project(cam, np.array([point(o.pid, p) for o in mine]))
        err = np.hypot(*(uv - np.array([o.uv for o in mine])).T)
        before = sketch_errors(obs, i, prior)
        report[PHOTOS[i]] = {
            "focal_px": round(float(cam[0]), 1),
            "camera_cm": [round(float(v), 1) for v in cam[4:7]],
            "points": len(mine),
            "median_px_sketch": round(float(np.median(before)), 2),
            "median_px": round(float(np.median(err)), 2),
            "max_px": round(float(err.max()), 2),
            "worst": sorted(
                ({"id": o.pid, "px": round(float(e), 1)} for o, e in zip(mine, err, strict=True)),
                key=lambda item: -item["px"],
            )[:3],
        }
    return {
        "exclude": exclude,
        "parameters": {k: round(v, 1) for k, v in p.items()},
        "photos": report,
    }


def sketch_errors(obs: list[Observation], photo: int, prior: dict[str, float]) -> np.ndarray:
    """Click errors of the best camera for this photo when the sketch plan is taken as true."""
    mine = [o for o in obs if o.photo == photo]
    cam = initial_camera(obs, photo, prior)
    xyz = np.array([point(o.pid, prior) for o in mine])
    uv = np.array([o.uv for o in mine])

    def fn(c: np.ndarray) -> np.ndarray:
        q, z = project(c, xyz)
        return np.where(np.repeat(z, 2) > 1, huber((q - uv).ravel(), CLICK_HUBER_PX), 1e3)

    cam = levenberg_marquardt(fn, cam, 200)
    q, _ = project(cam, xyz)
    return np.hypot(*(q - uv).T)


def plan_json(params: dict[str, float]) -> dict:
    """The reconstructed layout in the sample plan's shape (whole cm)."""
    b = boxes(params)
    labels = {
        "bed": "Existing bed",
        "nightstand": "Existing nightstand",
        "wardrobe": "Existing wardrobe",
        "dresser": "Existing dresser",
        "desk": "Existing desk",
    }
    return {
        "room_w": round(params["room_w"]),
        "room_d": round(params["room_d"]),
        "ceiling_height_cm": round(params["ceiling"]),
        "door": {"x0": round(params["door_x"]), "width": round(params["door_w"])},
        "radiator": {
            "x0": round(params["rad_x0"]),
            "x1": round(params["rad_x1"]),
            "depth": round(params["rad_y"]),
            "height": round(params["rad_h"]),
        },
        "items": {
            k: {
                "label": labels[k],
                "x": round(v[0]),
                "y": round(v[1]),
                "w": round(v[2] - v[0]),
                "d": round(v[3] - v[1]),
                "h": round(v[4]),
            }
            for k, v in b.items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--exclude", choices=PHOTOS)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    result = fit(args.exclude)
    result["plan"] = plan_json(result["parameters"])
    text = json.dumps(result, indent=1)
    if args.out:
        args.out.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
