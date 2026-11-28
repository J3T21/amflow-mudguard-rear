"""Extract tyre-facing brace underside from KIRI OBJ → ref/sections/brace_glove.json.

Glove surface = min-Z envelope in the brace band, L/R symmetrized, in part frame.
Used by model/rear_guard.py to loft the sock mating face (Sicomtb-style).
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
OBJ = ROOT / "inputs" / "scan" / "kiri_raw" / "3DModel.obj"
ENV = ROOT / "ref" / "sections" / "molded_envelope.json"
OUT = ROOT / "ref" / "sections" / "brace_glove.json"

SOCK_GAP = 0.6  # EST heli-tape friendly
SOCK_WALL = 2.4


def main() -> None:
    obj = trimesh.load(OBJ, force="mesh")
    v = np.asarray(obj.vertices) * 1000.0
    env = json.loads(ENV.read_text())
    ax = np.array(env["axle_in_scan_mm"])
    p = np.column_stack([v[:, 0] - ax[0], v[:, 2] - ax[2], v[:, 1] - ax[1]])

    region = (np.abs(p[:, 0]) < 42) & (np.abs(p[:, 1]) < 16) & (p[:, 2] > 328) & (p[:, 2] < 365)
    cloud = p[region]

    grid = []
    for x0 in np.linspace(-38, 38, 39):
        for y0 in np.linspace(-12, 14, 27):
            sel = (np.abs(cloud[:, 0] - x0) < 1.3) & (np.abs(cloud[:, 1] - y0) < 1.3)
            if sel.sum() < 2:
                continue
            grid.append([float(x0), float(y0), float(cloud[sel, 2].min())])
    grid = np.array(grid)

    def z_at(x0: float, y0: float) -> float | None:
        sel = (np.abs(grid[:, 0] - x0) < 1.6) & (np.abs(grid[:, 1] - y0) < 1.4)
        if sel.sum() < 1:
            return None
        return float(grid[sel, 2].min())

    xs_u = np.linspace(-36, 36, 19)
    ys_u = np.linspace(-10, 12, 17)
    surf = []
    for x0 in xs_u:
        for y0 in ys_u:
            zs = [z for z in (z_at(x0, y0), z_at(-x0, y0)) if z is not None]
            if not zs:
                continue
            z = float(np.mean(zs))
            if z > 348:
                continue
            surf.append([float(x0), float(y0), z])

    out = {
        "frame": "part_axle",
        "source": "inputs/scan/kiri_raw/3DModel.obj ×1000",
        "axle_in_scan_mm": ax.tolist(),
        "transform": "part_X=scan_X-ax; part_Y=scan_Z-az; part_Z=scan_Y-ay",
        "method": "min-Z underside, L/R symmetrized",
        "SOCK_GAP_mm": SOCK_GAP,
        "SOCK_WALL_mm": SOCK_WALL,
        "surface_xyz": surf,
    }
    OUT.write_text(json.dumps(out, indent=2))
    print(f"wrote {OUT}  pts={len(surf)}  z={min(p[2] for p in surf):.2f}..{max(p[2] for p in surf):.2f}")


if __name__ == "__main__":
    main()
