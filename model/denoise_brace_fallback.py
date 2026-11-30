"""Trimesh Laplacian denoise of brace-band crop — fallback if Blender missing.

Writes the same outputs as model/blender_brace_denoise.py.
Reference only — never print or boolean.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1]
SCAN = ROOT / "ref" / "scan_clean.stl"
ENV = ROOT / "ref" / "sections" / "molded_envelope.json"
OUT_STL = ROOT / "ref" / "brace_band_smooth.stl"
OUT_META = ROOT / "ref" / "brace_band_smooth_meta.json"

X_HALF = 40.0
Y_LO, Y_HI = -18.0, 22.0
Z_LO, Z_HI = 328.0, 365.0


def main() -> None:
    env = json.loads(ENV.read_text())
    ax = np.array(env["axle_in_scan_mm"], dtype=float)
    mesh = trimesh.load(SCAN, force="mesh")
    v = np.asarray(mesh.vertices, dtype=float)
    # scan → part
    p = np.column_stack([v[:, 0] - ax[0], v[:, 2] - ax[2], v[:, 1] - ax[1]])
    keep = (
        (np.abs(p[:, 0]) <= X_HALF)
        & (p[:, 1] >= Y_LO)
        & (p[:, 1] <= Y_HI)
        & (p[:, 2] >= Z_LO)
        & (p[:, 2] <= Z_HI)
    )
    # face keep if all verts in band
    f = np.asarray(mesh.faces)
    fmask = keep[f].all(axis=1)
    cropped = trimesh.Trimesh(vertices=p, faces=f[fmask], process=True)
    # drop unreferenced
    cropped.remove_unreferenced_vertices()
    n0 = len(cropped.vertices)
    # Laplacian smooth
    try:
        trimesh.smoothing.filter_laplacian(cropped, iterations=8)
    except Exception:
        trimesh.smoothing.filter_humphrey(cropped, iterations=8)
    OUT_STL.parent.mkdir(parents=True, exist_ok=True)
    cropped.export(OUT_STL)
    meta = {
        "frame": "part_axle",
        "source": str(SCAN.relative_to(ROOT)),
        "output": str(OUT_STL.relative_to(ROOT)),
        "method": "trimesh_crop + laplacian_smooth",
        "n_verts_before": n0,
        "n_verts_after": len(cropped.vertices),
        "note": "reference only — never print or boolean",
    }
    OUT_META.write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
