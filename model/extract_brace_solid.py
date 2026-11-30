"""Extract smooth C-profile brace sections (v0.9) from denoised brace band.

- Underside midline from ref/brace_band_smooth.stl (fallback: brace_glove.json)
- ONE smooth stadium/C outline (caliper H×T) — no per-station hull fitting
- End flares toward seatstays for anti-twist stability

Output: ref/sections/brace_sections.json (reference for model/brace_ref.py)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import trimesh
from scipy.interpolate import UnivariateSpline

ROOT = Path(__file__).resolve().parents[1]
SMOOTH_MESH = ROOT / "ref" / "brace_band_smooth.stl"
GLOVE = ROOT / "ref" / "sections" / "brace_glove.json"
OUT = ROOT / "ref" / "sections" / "brace_sections.json"
OUT_STL = ROOT / "ref" / "sections" / "brace_sections_preview.stl"

# Calipers (EST until James re-measures)
BRACE_HEIGHT = 23.0  # EST calipers.yaml — underside → top
BRACE_THICKNESS = 10.0  # EST calipers.yaml — fore-aft

# Stations / flares
N_LOOP = 48
FLARE_START_X = 22.0  # EST — begin flare toward stays
FLARE_END_X = 34.0  # SCAN — half brace_width_across_stays ≈ 34
FLARE_EXTRA_Y = 4.0  # EST — cheek outward (fore-aft) at ends
FLARE_EXTRA_Z = 2.0  # EST — slight vertical growth at junction
# Mid stations + flare stations
X_STATIONS = list(np.round(np.linspace(-FLARE_END_X, FLARE_END_X, 13), 6))


def _smoothstep(t: float) -> float:
    t = float(np.clip(t, 0.0, 1.0))
    return t * t * (3.0 - 2.0 * t)


def _flare_amount(x: float) -> float:
    """0 at |x|<=FLARE_START, 1 at |x|>=FLARE_END."""
    ax = abs(x)
    if ax <= FLARE_START_X:
        return 0.0
    if ax >= FLARE_END_X:
        return 1.0
    return _smoothstep((ax - FLARE_START_X) / (FLARE_END_X - FLARE_START_X))


def _load_denoised_cloud() -> np.ndarray:
    """Return Nx3 points in part frame from smoothed brace band."""
    if SMOOTH_MESH.exists() and SMOOTH_MESH.stat().st_size > 2000:
        mesh = trimesh.load(SMOOTH_MESH, force="mesh")
        return np.asarray(mesh.vertices, dtype=float)
    if GLOVE.exists():
        return np.asarray(json.loads(GLOVE.read_text())["surface_xyz"], dtype=float)
    raise SystemExit("missing ref/brace_band_smooth.stl and brace_glove.json")


def _fit_underside_splines(cloud: np.ndarray):
    """Fit smooth z_bot(x), y_cen(x) from min-Z underside, L/R symmetrized."""
    # Bin by X, take low-Z samples as underside
    xs_bins = np.linspace(-FLARE_END_X - 2, FLARE_END_X + 2, 25)
    xs, zbs, ycs = [], [], []
    for i in range(len(xs_bins) - 1):
        x0 = 0.5 * (xs_bins[i] + xs_bins[i + 1])
        m = (cloud[:, 0] >= xs_bins[i]) & (cloud[:, 0] < xs_bins[i + 1])
        if m.sum() < 4:
            continue
        sl = cloud[m]
        z_lo = float(np.percentile(sl[:, 2], 20))
        under = sl[sl[:, 2] <= z_lo + 2.5]
        if len(under) < 2:
            under = sl
        xs.append(x0)
        zbs.append(float(np.median(under[:, 2])))
        ycs.append(float(np.median(under[:, 1])))
    xs = np.asarray(xs)
    zbs = np.asarray(zbs)
    ycs = np.asarray(ycs)
    # L/R symmetrize by averaging f(x) with f(-x)
    z_sym = []
    y_sym = []
    for x, zb, yc in zip(xs, zbs, ycs):
        # nearest opposite
        j = int(np.argmin(np.abs(xs + x)))
        z_sym.append(0.5 * (zb + zbs[j]))
        y_sym.append(0.5 * (yc + ycs[j]))
    z_sym = np.asarray(z_sym)
    y_sym = np.asarray(y_sym)
    # Low-order / spline (smooth — avoid overfitting)
    order = min(3, max(1, len(xs) // 4))
    # Prefer UnivariateSpline with modest smoothing factor
    s_z = max(len(xs) * 0.5, 1.0)
    s_y = max(len(xs) * 1.0, 1.0)
    try:
        spl_z = UnivariateSpline(xs, z_sym, k=order, s=s_z)
        spl_y = UnivariateSpline(xs, y_sym, k=order, s=s_y)
    except Exception:
        coef_z = np.polyfit(xs, z_sym, min(2, len(xs) - 1))
        coef_y = np.polyfit(xs, y_sym, min(2, len(xs) - 1))
        spl_z = lambda x: np.polyval(coef_z, x)  # noqa: E731
        spl_y = lambda x: np.polyval(coef_y, x)  # noqa: E731
    return spl_z, spl_y, float(np.median(z_sym)), float(np.median(y_sym))


def _smooth_stadium_loop(
    y_cen: float,
    z_bot: float,
    thickness: float,
    height: float,
    n: int = N_LOOP,
) -> np.ndarray:
    """Closed smooth stadium (racetrack) in YZ — continuous C-like curve.

    Bottom semicircle + straight sides + top semicircle. Smooth, no hull noise.
    """
    half_t = thickness / 2.0
    r = min(half_t, height / 2.0)  # end-cap radius
    # Straight side length between caps
    straight = max(height - 2.0 * r, 0.0)
    # Parametrize by arc length around perimeter
    # bottom semicircle (aft→fwd through bottom), right side up, top semicircle, left side down
    n_cap = max(8, n // 4)
    n_side = max(4, (n - 2 * n_cap) // 2)
    pts = []
    # Bottom cap: center at (y_cen, z_bot+r), angles π → 2π (underside)
    for a in np.linspace(np.pi, 2.0 * np.pi, n_cap, endpoint=False):
        pts.append([y_cen + r * np.cos(a), z_bot + r + r * np.sin(a)])
    # Fwd side up
    y_fwd = y_cen + half_t
    for t in np.linspace(0.0, 1.0, n_side, endpoint=False):
        pts.append([y_fwd, z_bot + r + straight * t])
    # Top cap: center (y_cen, z_bot+r+straight), angles 0 → π
    z_top_c = z_bot + r + straight
    for a in np.linspace(0.0, np.pi, n_cap, endpoint=False):
        pts.append([y_cen + r * np.cos(a), z_top_c + r * np.sin(a)])
    # Aft side down
    y_aft = y_cen - half_t
    for t in np.linspace(0.0, 1.0, n_side, endpoint=False):
        pts.append([y_aft, z_bot + r + straight * (1.0 - t)])
    loop = np.asarray(pts, dtype=float)
    # Resample evenly
    return _resample_closed(loop, n)


def _resample_closed(loop: np.ndarray, n: int) -> np.ndarray:
    if not np.allclose(loop[0], loop[-1]):
        loop = np.vstack([loop, loop[0]])
    d = np.sqrt(((loop[1:] - loop[:-1]) ** 2).sum(axis=1))
    s = np.concatenate([[0.0], np.cumsum(d)])
    if s[-1] < 1e-9:
        return np.tile(loop[0], (n, 1))
    s /= s[-1]
    si = np.linspace(0.0, 1.0, n, endpoint=False)
    yi = np.interp(si, s, loop[:, 0])
    zi = np.interp(si, s, loop[:, 1])
    return np.column_stack([yi, zi])


def _order_from_bottom(loop: np.ndarray) -> np.ndarray:
    i0 = int(np.argmin(loop[:, 1]))
    return np.vstack([loop[i0:], loop[:i0]])


def build_sections(cloud: np.ndarray) -> list[dict]:
    spl_z, spl_y, z_med, y_med = _fit_underside_splines(cloud)
    sections = []
    for x0 in X_STATIONS:
        try:
            z_bot = float(spl_z(x0))
            y_cen = float(spl_y(x0))
        except Exception:
            z_bot, y_cen = z_med, y_med
        # Clamp to sane band
        z_bot = float(np.clip(z_bot, 330.0, 340.0))
        y_cen = float(np.clip(y_cen, -8.0, 12.0))

        fl = _flare_amount(x0)
        thick = BRACE_THICKNESS + fl * FLARE_EXTRA_Y * 2.0  # both cheeks
        height = BRACE_HEIGHT + fl * FLARE_EXTRA_Z
        loop = _smooth_stadium_loop(y_cen, z_bot, thick, height, N_LOOP)
        loop = _order_from_bottom(loop)
        sections.append(
            {
                "x_mm": round(float(x0), 4),
                "y_aft": round(float(loop[:, 0].min()), 4),
                "y_fwd": round(float(loop[:, 0].max()), 4),
                "z_bottom": round(z_bot, 4),
                "y_center": round(y_cen, 4),
                "thickness_mm": round(thick, 4),
                "height_mm": round(height, 4),
                "flare": round(fl, 4),
                "source": "smooth_stadium+flare" if fl > 0 else "smooth_stadium",
                "loop_yz": [[round(float(y), 4), round(float(z), 4)] for y, z in loop],
            }
        )
    sections.sort(key=lambda s: s["x_mm"])
    return sections


def _preview_stl(sections: list[dict], path: Path) -> None:
    rings = []
    for s in sections:
        loop = np.asarray(s["loop_yz"], dtype=float)
        x = s["x_mm"]
        rings.append(np.column_stack([np.full(len(loop), x), loop[:, 0], loop[:, 1]]))
    verts, faces = [], []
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
    cloud = _load_denoised_cloud()
    sections = build_sections(cloud)
    mid = [s for s in sections if abs(s["x_mm"]) <= FLARE_START_X]
    ends = [s for s in sections if abs(s["x_mm"]) >= FLARE_END_X - 0.1]
    mid_span = float(np.mean([s["y_fwd"] - s["y_aft"] for s in mid])) if mid else 0.0
    end_span = float(np.mean([s["y_fwd"] - s["y_aft"] for s in ends])) if ends else 0.0
    out = {
        "frame": "part_axle",
        "source": str(SMOOTH_MESH.relative_to(ROOT)) if SMOOTH_MESH.exists() else "brace_glove.json",
        "method": "smooth_stadium_C from denoised underside + stay-end flares",
        "BRACE_HEIGHT_mm": BRACE_HEIGHT,
        "BRACE_THICKNESS_mm": BRACE_THICKNESS,
        "BRACE_HEIGHT_source": "EST calipers.yaml",
        "BRACE_THICKNESS_source": "EST calipers.yaml",
        "FLARE_START_X": FLARE_START_X,
        "FLARE_END_X": FLARE_END_X,
        "FLARE_EXTRA_Y": FLARE_EXTRA_Y,
        "FLARE_EXTRA_Z": FLARE_EXTRA_Z,
        "mid_y_span_mm": round(mid_span, 3),
        "end_y_span_mm": round(end_span, 3),
        "flare_delta_y_mm": round(end_span - mid_span, 3),
        "n_stations": len(sections),
        "n_loop": N_LOOP,
        "sections": sections,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2))
    _preview_stl(sections, OUT_STL)
    print(
        f"wrote {OUT}  stations={len(sections)}  "
        f"mid_Yspan={mid_span:.2f} end_Yspan={end_span:.2f} "
        f"flareΔ={end_span - mid_span:.2f}"
    )


if __name__ == "__main__":
    main()
