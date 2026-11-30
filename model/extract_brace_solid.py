"""Extract closed Y–Z brace cross-sections from KIRI OBJ → brace_sections.json.

Pipeline:
  OBJ (m) ×1000 → part frame → crop brace band → per-X closed loops.
Loops are scan-shaped, then scaled to caliper BRACE_HEIGHT / BRACE_THICKNESS
while pinning the tyre-facing underside. L/R symmetrized.

Output is reference only — printable glove is built in model/brace_ref.py.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import trimesh
from scipy.interpolate import splprep, splev
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[1]
OBJ = ROOT / "inputs" / "scan" / "kiri_raw" / "3DModel.obj"
ENV = ROOT / "ref" / "sections" / "molded_envelope.json"
GLOVE = ROOT / "ref" / "sections" / "brace_glove.json"
OUT = ROOT / "ref" / "sections" / "brace_sections.json"
OUT_STL = ROOT / "ref" / "sections" / "brace_sections_preview.stl"

# Calipers (EST until James re-measures) — constrain loop size
BRACE_HEIGHT = 23.0  # EST calipers.yaml brace_height — underside → top
BRACE_THICKNESS = 10.0  # EST calipers.yaml brace_thickness — fore-aft
N_STATIONS = 11
N_LOOP = 48
X_SPAN = 32.0  # mm either side of centreline


def _part_frame(verts_mm: np.ndarray, ax: np.ndarray) -> np.ndarray:
    # part_X=scan_X-ax; part_Y=scan_Z-az; part_Z=scan_Y-ay
    return np.column_stack(
        [verts_mm[:, 0] - ax[0], verts_mm[:, 2] - ax[2], verts_mm[:, 1] - ax[1]]
    )


def _underside_at_x(glove: np.ndarray, x0: float, half: float = 2.2) -> np.ndarray:
    m = np.abs(glove[:, 0] - x0) < half
    return glove[m][:, 1:3]  # Y,Z


def _scan_cloud_at_x(cloud: np.ndarray, x0: float, half: float = 2.8) -> np.ndarray:
    m = (
        (np.abs(cloud[:, 0] - x0) < half)
        & (cloud[:, 1] > -18)
        & (cloud[:, 1] < 22)
        & (cloud[:, 2] > 328)
        & (cloud[:, 2] < 365)
    )
    return cloud[m][:, 1:3]


def _anchor_from_underside(uz: np.ndarray) -> tuple[float, float, float, float]:
    """Return y_aft, y_fwd, z_bottom, y_center from underside samples."""
    if len(uz) < 3:
        return -5.0, 5.0, 335.0, 0.0
    z_bottom = float(np.percentile(uz[:, 1], 15))
    near = uz[uz[:, 1] <= z_bottom + 2.0]
    if len(near) < 2:
        near = uz
    y_aft = float(np.percentile(near[:, 0], 10))
    y_fwd = float(np.percentile(near[:, 0], 90))
    # Prefer caliper thickness; keep scan centre
    y_cen = 0.5 * (y_aft + y_fwd)
    half_t = BRACE_THICKNESS / 2.0
    return y_cen - half_t, y_cen + half_t, z_bottom, y_cen


def _hull_loop(yz: np.ndarray) -> np.ndarray | None:
    if len(yz) < 8:
        return None
    # Drop far outliers
    med = np.median(yz, axis=0)
    d = np.linalg.norm(yz - med, axis=1)
    keep = d <= (np.percentile(d, 80) + 3.0)
    yz = yz[keep]
    if len(yz) < 8:
        return None
    try:
        hull = ConvexHull(yz)
    except Exception:
        return None
    loop = yz[hull.vertices]
    # Ensure CCW
    c = loop.mean(axis=0)
    ang = np.arctan2(loop[:, 1] - c[1], loop[:, 0] - c[0])
    loop = loop[np.argsort(ang)]
    return loop


def _rounded_rect_loop(y_aft: float, y_fwd: float, z_bot: float, height: float, n: int) -> np.ndarray:
    """Closed rounded-rectangle in YZ, bottom at z_bot, top at z_bot+height."""
    w = y_fwd - y_aft
    h = height
    r = min(2.5, 0.35 * min(w, h))
    # Corner centres
    corners = [
        (y_aft + r, z_bot + r, np.pi, 1.5 * np.pi),  # bottom-aft
        (y_fwd - r, z_bot + r, 1.5 * np.pi, 2.0 * np.pi),  # bottom-fwd
        (y_fwd - r, z_bot + h - r, 0.0, 0.5 * np.pi),  # top-fwd
        (y_aft + r, z_bot + h - r, 0.5 * np.pi, np.pi),  # top-aft
    ]
    pts = []
    per_corner = max(4, n // 4)
    for cx, cz, a0, a1 in corners:
        for a in np.linspace(a0, a1, per_corner, endpoint=False):
            pts.append([cx + r * np.cos(a), cz + r * np.sin(a)])
    loop = np.asarray(pts, dtype=float)
    # Resample to exactly n via arc-length
    return _resample_closed(loop, n)


def _resample_closed(loop: np.ndarray, n: int) -> np.ndarray:
    if not np.allclose(loop[0], loop[-1]):
        loop = np.vstack([loop, loop[0]])
    # Chord lengths
    d = np.sqrt(((loop[1:] - loop[:-1]) ** 2).sum(axis=1))
    s = np.concatenate([[0.0], np.cumsum(d)])
    if s[-1] < 1e-6:
        return np.tile(loop[0], (n, 1))
    s /= s[-1]
    # Periodic spline
    x, y = loop[:-1, 0], loop[:-1, 1]
    try:
        tck, _ = splprep([x, y], s=0.5, per=True)
        u = np.linspace(0.0, 1.0, n, endpoint=False)
        yy, zz = splev(u, tck)
        return np.column_stack([yy, zz])
    except Exception:
        si = np.linspace(0.0, 1.0, n, endpoint=False)
        yi = np.interp(si, s, loop[:, 0])
        zi = np.interp(si, s, loop[:, 1])
        return np.column_stack([yi, zi])


def _scale_to_calipers(loop: np.ndarray, y_aft: float, y_fwd: float, z_bot: float) -> np.ndarray:
    """Scale hull loop to BRACE_THICKNESS × BRACE_HEIGHT, pin underside."""
    y0, z0 = loop[:, 0], loop[:, 1]
    # Current extents
    y_min, y_max = float(y0.min()), float(y0.max())
    z_min, z_max = float(z0.min()), float(z0.max())
    cur_w = max(y_max - y_min, 1e-3)
    cur_h = max(z_max - z_min, 1e-3)
    target_w = BRACE_THICKNESS
    target_h = BRACE_HEIGHT
    y_cen = 0.5 * (y_aft + y_fwd)
    # Scale about underside centre
    ys = y_cen + (y0 - 0.5 * (y_min + y_max)) * (target_w / cur_w)
    zs = z_bot + (z0 - z_min) * (target_h / cur_h)
    return np.column_stack([ys, zs])


def _blend_underside(loop: np.ndarray, underside: np.ndarray, z_bot: float) -> np.ndarray:
    """Pin bottom vertices onto scan underside (tyre-facing mating face)."""
    if len(underside) < 3:
        return loop
    out = loop.copy()
    z_thr = z_bot + 0.25 * BRACE_HEIGHT
    for i, (y, z) in enumerate(out):
        if z > z_thr:
            continue
        j = int(np.argmin(np.abs(underside[:, 0] - y)))
        uz = float(underside[j, 1])
        if abs(uz - z_bot) < 5.0:
            # Soft blend toward underside; weight higher nearer the bottom
            w = 1.0 - max(0.0, (z - z_bot) / max(z_thr - z_bot, 1e-3))
            out[i, 1] = (1 - w) * z + w * uz
    return out


def _order_from_bottom(loop: np.ndarray) -> np.ndarray:
    i0 = int(np.argmin(loop[:, 1]))  # lowest Z
    return np.vstack([loop[i0:], loop[:i0]])


def build_sections(cloud: np.ndarray, glove: np.ndarray) -> list[dict]:
    xs = [round(float(x), 6) for x in np.linspace(-X_SPAN, X_SPAN, N_STATIONS)]
    raw: dict[float, np.ndarray] = {}
    meta: dict[float, dict] = {}
    for x0 in xs:
        underside = _underside_at_x(glove, x0)
        y_aft, y_fwd, z_bot, y_cen = _anchor_from_underside(underside)
        scan_yz = _scan_cloud_at_x(cloud, x0)
        # Keep points near the expected brace box (reject stay/tyre junk)
        if len(scan_yz):
            box = (
                (scan_yz[:, 0] > y_cen - BRACE_THICKNESS * 1.4)
                & (scan_yz[:, 0] < y_cen + BRACE_THICKNESS * 1.4)
                & (scan_yz[:, 1] > z_bot - 2.0)
                & (scan_yz[:, 1] < z_bot + BRACE_HEIGHT + 6.0)
            )
            scan_yz = scan_yz[box]
        # Prefer caliper rounded-rect pinned to scan underside (stable mating face).
        # Optional hull only nudges side/top vertices slightly toward scan.
        loop = _rounded_rect_loop(y_aft, y_fwd, z_bot, BRACE_HEIGHT, N_LOOP)
        src = "rounded_rect_pinned"
        hull = _hull_loop(scan_yz) if len(scan_yz) >= 8 else None
        if hull is not None:
            hull_s = _scale_to_calipers(hull, y_aft, y_fwd, z_bot)
            # Blend upper 60% of loop toward hull; keep bottom pinned
            z_thr = z_bot + 0.4 * BRACE_HEIGHT
            for i, (y, z) in enumerate(loop):
                if z < z_thr:
                    continue
                j = int(np.argmin(np.linalg.norm(hull_s - np.array([y, z]), axis=1)))
                loop[i] = 0.7 * loop[i] + 0.3 * hull_s[j]
            src = "rounded_rect_pinned+hull_nudge"
        if len(underside):
            loop = _blend_underside(loop, underside, z_bot)
        loop = _resample_closed(loop, N_LOOP)
        loop = _order_from_bottom(loop)
        raw[x0] = loop
        meta[x0] = {
            "y_aft": y_aft,
            "y_fwd": y_fwd,
            "z_bottom": z_bot,
            "y_center": y_cen,
            "source": src,
        }

    # L/R symmetrize: average loop at +x with loop at -x (same index after bottom-order)
    # Also smooth y_center across X (quadratic) so the bar doesn't snake with scan noise.
    xs_arr = np.asarray(xs, dtype=float)
    y_cens = np.array([meta[x]["y_center"] for x in xs], dtype=float)
    z_bots = np.array([meta[x]["z_bottom"] for x in xs], dtype=float)
    # Mid-span stations are cleaner; fit constant/quadratic on |X|<=20
    mid = np.abs(xs_arr) <= 20.0
    if mid.sum() >= 3:
        coef = np.polyfit(xs_arr[mid], y_cens[mid], 2)
        y_smooth = np.polyval(coef, xs_arr)
    else:
        y_smooth = np.full_like(xs_arr, float(np.median(y_cens)))
    # Blend: keep some local signal
    y_smooth = 0.65 * y_smooth + 0.35 * y_cens

    sections = []
    for i, x0 in enumerate(xs):
        xa = x0
        xb = round(-x0, 6)
        la, lb = raw[xa], raw[xb]
        n = min(len(la), len(lb))
        avg = 0.5 * (la[:n] + lb[:n])
        # Re-center in Y onto smoothed centerline while keeping thickness
        y_old = 0.5 * (avg[:, 0].min() + avg[:, 0].max())
        avg = avg.copy()
        avg[:, 0] = avg[:, 0] + (y_smooth[i] - y_old)
        avg = _resample_closed(avg, N_LOOP)
        avg = _order_from_bottom(avg)
        y_aft = float(avg[:, 0].min())
        y_fwd = float(avg[:, 0].max())
        sections.append(
            {
                "x_mm": round(xa, 4),
                "y_aft": y_aft,
                "y_fwd": y_fwd,
                "z_bottom": float(z_bots[i]),
                "y_center": float(y_smooth[i]),
                "source": meta[xa]["source"] + "+sym+ysmooth",
                "loop_yz": [[round(float(y), 4), round(float(z), 4)] for y, z in avg],
            }
        )
    sections.sort(key=lambda s: s["x_mm"])
    return sections


def _preview_stl(sections: list[dict], path: Path) -> None:
    """Thin triangular tube through section loops for visual check (not a solid)."""
    rings = []
    for s in sections:
        loop = np.asarray(s["loop_yz"], dtype=float)
        x = s["x_mm"]
        rings.append(np.column_stack([np.full(len(loop), x), loop[:, 0], loop[:, 1]]))
    verts = []
    faces = []
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        n = len(a)
        base = len(verts)
        verts.extend(a.tolist())
        verts.extend(b.tolist())
        for j in range(n):
            j2 = (j + 1) % n
            faces.append([base + j, base + j2, base + n + j2])
            faces.append([base + j, base + n + j2, base + n + j])
    mesh = trimesh.Trimesh(vertices=np.asarray(verts), faces=np.asarray(faces), process=False)
    mesh.export(path)


def main() -> None:
    if not OBJ.exists():
        raise SystemExit(f"missing OBJ: {OBJ} — unzip inputs/scan/kiri_dimensioned.zip first")
    env = json.loads(ENV.read_text())
    ax = np.array(env["axle_in_scan_mm"], dtype=float)
    mesh = trimesh.load(OBJ, force="mesh")
    verts = np.asarray(mesh.vertices) * 1000.0
    cloud = _part_frame(verts, ax)

    if GLOVE.exists():
        glove = np.asarray(json.loads(GLOVE.read_text())["surface_xyz"], dtype=float)
    else:
        # Fallback: min-Z grid in brace band
        region = (
            (np.abs(cloud[:, 0]) < 40)
            & (np.abs(cloud[:, 1]) < 16)
            & (cloud[:, 2] > 328)
            & (cloud[:, 2] < 360)
        )
        glove = cloud[region]

    sections = build_sections(cloud, glove)
    out = {
        "frame": "part_axle",
        "source": "inputs/scan/kiri_raw/3DModel.obj ×1000",
        "axle_in_scan_mm": ax.tolist(),
        "transform": "part_X=scan_X-ax; part_Y=scan_Z-az; part_Z=scan_Y-ay",
        "method": "closed YZ loops from OBJ hull, scaled to calipers, underside-pinned, L/R sym",
        "BRACE_HEIGHT_mm": BRACE_HEIGHT,
        "BRACE_THICKNESS_mm": BRACE_THICKNESS,
        "BRACE_HEIGHT_source": "EST calipers.yaml",
        "BRACE_THICKNESS_source": "EST calipers.yaml",
        "n_stations": len(sections),
        "n_loop": N_LOOP,
        "sections": sections,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2))
    _preview_stl(sections, OUT_STL)
    z0 = [s["z_bottom"] for s in sections]
    print(
        f"wrote {OUT}  stations={len(sections)}  "
        f"z_bottom={min(z0):.2f}..{max(z0):.2f}  preview={OUT_STL.name}"
    )


if __name__ == "__main__":
    main()
