"""Extract brace YZ loops (v1.2) — U-channel width 20 mm between parallel faces.

Part frame: X lateral, Y fore-aft, Z up (tyre-side = low Z).

U-channel:
  - Bottom = tyre-side face (min Z)
  - Parallel walls = aft/fwd (min/max Y), gap = U_CHANNEL_WIDTH (20 mm James)
  - Z height from scan underside + visible sides (NOT forced to 20)

Output: ref/sections/brace_sections.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import trimesh
from scipy.interpolate import splprep, splev

ROOT = Path(__file__).resolve().parents[1]
SMOOTH_MESH = ROOT / "ref" / "brace_band_smooth.stl"
OBJ = ROOT / "inputs" / "scan" / "kiri_raw" / "3DModel.obj"
ENV = ROOT / "ref" / "sections" / "molded_envelope.json"
GLOVE = ROOT / "ref" / "sections" / "brace_glove.json"
OUT = ROOT / "ref" / "sections" / "brace_sections.json"
OUT_STL = ROOT / "ref" / "sections" / "brace_sections_preview.stl"
SHAPE_GATE = ROOT / "fit" / "brace_sections_shape_v1_2.json"

# James 2026-11-30 — gap between parallel U faces (fore-aft Y)
U_CHANNEL_WIDTH = 20.0
CORNER_R = 2.0  # EST mild corners
N_LOOP = 48
FLARE_START_X = 24.0
FLARE_END_X = 34.0
FLARE_EXTRA_Y_CAP = 1.5  # EST soft stay cheek beyond 20
SHAPE_MEAN_MAX = 2.0
Y_SPAN_TOL = 0.3  # mid Y-span must be 20 ± this
X_STATIONS = list(np.round(np.linspace(-FLARE_END_X, FLARE_END_X, 13), 6))


def _load_cloud() -> tuple[np.ndarray, str]:
    env = json.loads(ENV.read_text())
    ax = np.array(env["axle_in_scan_mm"], dtype=float)
    parts, src = [], []
    if OBJ.exists():
        v = np.asarray(trimesh.load(OBJ, force="mesh").vertices) * 1000.0
        p = np.column_stack([v[:, 0] - ax[0], v[:, 2] - ax[2], v[:, 1] - ax[1]])
        band = (
            (np.abs(p[:, 0]) <= 40)
            & (p[:, 1] > -18)
            & (p[:, 1] < 22)
            & (p[:, 2] > 328)
            & (p[:, 2] < 365)
        )
        parts.append(p[band])
        src.append("obj")
    if SMOOTH_MESH.exists() and SMOOTH_MESH.stat().st_size > 2000:
        parts.append(np.asarray(trimesh.load(SMOOTH_MESH, force="mesh").vertices, dtype=float))
        src.append("smooth")
    if not parts and GLOVE.exists():
        return np.asarray(json.loads(GLOVE.read_text())["surface_xyz"], dtype=float), "glove"
    if not parts:
        raise SystemExit("no brace cloud")
    return np.vstack(parts), "+".join(src)


def _fit_datums(cloud: np.ndarray):
    """y_cen (constant from glove underside), z_bot(x), z_vis(x) from scan."""
    if GLOVE.exists():
        g = np.asarray(json.loads(GLOVE.read_text())["surface_xyz"], dtype=float)
        gm = (np.abs(g[:, 0]) <= 12) & (g[:, 2] <= np.percentile(g[:, 2], 40))
        y_mid = float(np.median(g[gm, 1])) if gm.sum() >= 8 else 3.75
        gx, gz = [], []
        for x0 in np.linspace(-30, 30, 21):
            sel = np.abs(g[:, 0] - x0) < 2.0
            if sel.sum() < 3:
                continue
            gx.append(x0)
            gz.append(float(np.percentile(g[sel, 2], 15)))
        gx, gz = np.asarray(gx), np.asarray(gz)
        gz_s = [0.5 * (z + gz[int(np.argmin(np.abs(gx + x)))]) for x, z in zip(gx, gz)]
        coef_z = np.polyfit(gx, np.asarray(gz_s), 2)
    else:
        y_mid = 3.75
        # fallback from cloud
        xs, zs = [], []
        for x0 in np.linspace(-30, 30, 21):
            sel = np.abs(cloud[:, 0] - x0) < 2.5
            if sel.sum() < 4:
                continue
            xs.append(x0)
            zs.append(float(np.percentile(cloud[sel, 2], 15)))
        coef_z = np.polyfit(xs, zs, 2)

    def y_at(_x):
        return y_mid

    def z_bot_at(x):
        return float(np.polyval(coef_z, x))

    def z_vis_at(x, z_bot: float) -> float:
        half = U_CHANNEL_WIDTH / 2 + 1.0
        m = (
            (np.abs(cloud[:, 0] - x) < 2.8)
            & (cloud[:, 1] >= y_mid - half)
            & (cloud[:, 1] <= y_mid + half)
            & (cloud[:, 2] >= z_bot - 1.0)
            & (cloud[:, 2] <= z_bot + 18.0)
        )
        sl = cloud[m]
        if len(sl) < 5:
            return z_bot + 12.0  # EST visible height fallback
        z_vis = float(np.percentile(sl[:, 2], 88))
        return float(min(max(z_vis, z_bot + 8.0), z_bot + 16.0))

    return y_at, z_bot_at, z_vis_at, y_mid


def _u_section_loop(y_cen: float, z_bot: float, z_top: float, width: float, n: int = N_LOOP) -> np.ndarray:
    """Closed U-friendly section: flat tyre face, parallel vertical walls, mild top.

    Parallel walls at y_cen ± width/2 (gap = width).
    """
    half = width / 2.0
    y_aft, y_fwd = y_cen - half, y_cen + half
    r = min(CORNER_R, half * 0.4, (z_top - z_bot) * 0.25)
    h = z_top - z_bot
    pts = []
    # Bottom (tyre face): aft → fwd through underside, with mild bottom corners
    for a in np.linspace(np.pi, 1.5 * np.pi, 8, endpoint=False):
        pts.append([y_aft + r + r * np.cos(a), z_bot + r + r * np.sin(a)])
    for t in np.linspace(0, 1, 10, endpoint=False):
        pts.append([y_aft + r + (y_fwd - y_aft - 2 * r) * t, z_bot])
    for a in np.linspace(1.5 * np.pi, 2.0 * np.pi, 8, endpoint=False):
        pts.append([y_fwd - r + r * np.cos(a), z_bot + r + r * np.sin(a)])
    # Fwd vertical wall up
    for t in np.linspace(0, 1, 8, endpoint=False):
        pts.append([y_fwd, z_bot + r + (h - 2 * r) * t])
    # Top: fwd → aft with mild corners
    for a in np.linspace(0, 0.5 * np.pi, 8, endpoint=False):
        pts.append([y_fwd - r + r * np.cos(a), z_top - r + r * np.sin(a)])
    for t in np.linspace(0, 1, 10, endpoint=False):
        pts.append([y_fwd - r - (y_fwd - y_aft - 2 * r) * t, z_top])
    for a in np.linspace(0.5 * np.pi, np.pi, 8, endpoint=False):
        pts.append([y_aft + r + r * np.cos(a), z_top - r + r * np.sin(a)])
    # Aft vertical wall down
    for t in np.linspace(0, 1, 8, endpoint=False):
        pts.append([y_aft, z_top - r - (h - 2 * r) * t])
    return _resample_closed(np.asarray(pts, dtype=float), n)


def _resample_closed(loop: np.ndarray, n: int) -> np.ndarray:
    if not np.allclose(loop[0], loop[-1]):
        loop = np.vstack([loop, loop[0]])
    d = np.sqrt(((loop[1:] - loop[:-1]) ** 2).sum(1))
    s = np.concatenate([[0.0], np.cumsum(d)])
    if s[-1] < 1e-9:
        return np.tile(loop[0], (n, 1))
    s /= s[-1]
    try:
        tck, _ = splprep([loop[:-1, 0], loop[:-1, 1]], s=0.8, per=True)
        u = np.linspace(0, 1, n, endpoint=False)
        yy, zz = splev(u, tck)
        return np.column_stack([yy, zz])
    except Exception:
        si = np.linspace(0, 1, n, endpoint=False)
        return np.column_stack([np.interp(si, s, loop[:, 0]), np.interp(si, s, loop[:, 1])])


def _order_from_bottom(loop: np.ndarray) -> np.ndarray:
    i0 = int(np.argmin(loop[:, 1]))
    return np.vstack([loop[i0:], loop[:i0]])


def _blend_underside(loop: np.ndarray, cloud: np.ndarray, x0: float, y_cen: float, z_bot: float) -> np.ndarray:
    """Pull bottom edge toward scan underside within the 20 mm Y strip."""
    half = U_CHANNEL_WIDTH / 2
    m = (
        (np.abs(cloud[:, 0] - x0) < 3.5)
        & (cloud[:, 1] >= y_cen - half - 1.0)
        & (cloud[:, 1] <= y_cen + half + 1.0)
        & (cloud[:, 2] >= z_bot - 2.5)
        & (cloud[:, 2] <= z_bot + 5.0)
    )
    under = cloud[m][:, 1:3]
    if len(under) < 4:
        return loop
    # Bin scan Z by Y for a smooth underside target
    y_bins = np.linspace(y_cen - half, y_cen + half, 11)
    z_tgt = []
    for i in range(len(y_bins) - 1):
        sel = (under[:, 0] >= y_bins[i]) & (under[:, 0] < y_bins[i + 1])
        if sel.sum() >= 2:
            z_tgt.append(float(np.percentile(under[sel, 1], 20)))
        else:
            z_tgt.append(np.nan)
    z_tgt = np.asarray(z_tgt, dtype=float)
    y_mid_bins = 0.5 * (y_bins[:-1] + y_bins[1:])
    good = np.isfinite(z_tgt)
    if good.sum() < 3:
        return loop
    z_tgt = np.interp(y_mid_bins, y_mid_bins[good], z_tgt[good])

    out = loop.copy()
    z_thr = z_bot + 0.35 * (float(loop[:, 1].max()) - z_bot)
    for i, (y, z) in enumerate(out):
        if z > z_thr:
            continue
        if abs(y - y_cen) > half + 0.3:
            continue
        uz = float(np.interp(y, y_mid_bins, z_tgt))
        if abs(uz - z) < 6.0:
            w = 1.0 - max(0.0, (z - z_bot) / max(z_thr - z_bot, 1e-3))
            w = min(1.0, w * 1.15)
            out[i, 1] = (1 - w) * z + w * uz
    return out


def _underside_to_cloud_dist(loop: np.ndarray, cloud_yz: np.ndarray, z_bot: float) -> dict:
    """Plan gate: scan underside → mould tyre face (cloud-to-loop).

    Loop→cloud would punish the forced 20 mm walls where the scan is narrower.
    """
    if len(cloud_yz) < 5:
        return {"n": 0, "mean": None}
    # Keep only low scan points (true underside)
    z_cut = float(np.percentile(cloud_yz[:, 1], 55))
    under_cloud = cloud_yz[cloud_yz[:, 1] <= z_cut]
    if len(under_cloud) < 4:
        under_cloud = cloud_yz
    # Restrict to tyre-face band of the loop
    z_lo = float(loop[:, 1].min())
    z_hi = z_lo + 0.4 * (float(loop[:, 1].max()) - z_lo)
    face = loop[loop[:, 1] <= z_hi]
    if len(face) < 4:
        face = loop
    d = np.array([np.linalg.norm(face - p, axis=1).min() for p in under_cloud])
    return {
        "n": int(len(d)),
        "mean": round(float(d.mean()), 3),
        "p50": round(float(np.percentile(d, 50)), 3),
        "p90": round(float(np.percentile(d, 90)), 3),
    }


def _enforce_y_span(loop: np.ndarray, y_cen: float, width: float) -> np.ndarray:
    """Keep parallel mid-height walls exactly width apart; leave underside Y free for scan blend."""
    out = loop.copy()
    half = width / 2.0
    y_aft, y_fwd = y_cen - half, y_cen + half
    zmin, zmax = float(out[:, 1].min()), float(out[:, 1].max())
    z_lo = zmin + 0.22 * (zmax - zmin)  # above tyre-face curve
    z_hi = zmax - 0.18 * (zmax - zmin)  # below top lip
    wall = (out[:, 1] >= z_lo) & (out[:, 1] <= z_hi)
    # Uniform scale so extrema hit ±half, then lock wall Y
    ymin, ymax = float(out[:, 0].min()), float(out[:, 0].max())
    span = ymax - ymin
    if span > 1e-6:
        out[:, 0] = y_cen + (out[:, 0] - 0.5 * (ymin + ymax)) * (width / span)
    aft = wall & (out[:, 0] <= y_cen)
    fwd = wall & (out[:, 0] >= y_cen)
    out[aft, 0] = y_aft
    out[fwd, 0] = y_fwd
    # Clamp all points inside [y_aft, y_fwd]
    out[:, 0] = np.clip(out[:, 0], y_aft, y_fwd)
    return out


def build_sections(cloud: np.ndarray) -> tuple[list[dict], dict]:
    y_at, z_bot_at, z_vis_at, y_mid = _fit_datums(cloud)
    # Mid Z height from scan (constant relative for loft correspondence)
    z0 = float(z_bot_at(0.0))
    z_vis0 = float(z_vis_at(0.0, z0))
    h_rel = max(z_vis0 - z0, 10.0)  # SCAN visible; clip-on needs some height
    # Add small lip above visible for slit wrap (EST +2 mm), not forced 20
    h_rel = h_rel + 2.0

    # Single template: parallel walls 20 mm apart
    tmpl = _u_section_loop(0.0, 0.0, h_rel, U_CHANNEL_WIDTH, N_LOOP)
    tmpl = _order_from_bottom(tmpl)
    tmpl[:, 1] -= tmpl[:, 1].min()
    tmpl[:, 0] -= 0.5 * (tmpl[:, 0].min() + tmpl[:, 0].max())
    half0 = U_CHANNEL_WIDTH / 2.0

    sections = []
    for x0 in X_STATIONS:
        y_cen = float(y_at(x0))
        z_bot = float(z_bot_at(x0))
        fl = 0.0
        ax = abs(x0)
        if ax > FLARE_START_X:
            fl = min(1.0, (ax - FLARE_START_X) / max(FLARE_END_X - FLARE_START_X, 1e-6))
        width = U_CHANNEL_WIDTH + fl * 2.0 * FLARE_EXTRA_Y_CAP
        sc = width / U_CHANNEL_WIDTH
        loop = tmpl.copy()
        loop[:, 0] = loop[:, 0] * sc + y_cen
        loop[:, 1] = loop[:, 1] + z_bot
        loop = _blend_underside(loop, cloud, x0, y_cen, z_bot)
        loop = _resample_closed(loop, N_LOOP)
        loop = _enforce_y_span(loop, y_cen, width)
        loop = _order_from_bottom(loop)

        z_vis = float(z_vis_at(x0, z_bot))
        # Underside cloud in the 20 mm strip (shape gate = tyre face only)
        half_u = U_CHANNEL_WIDTH / 2 + 0.5
        m = (
            (np.abs(cloud[:, 0] - x0) < 2.8)
            & (cloud[:, 1] >= y_cen - half_u)
            & (cloud[:, 1] <= y_cen + half_u)
            & (cloud[:, 2] >= z_bot - 1.5)
            & (cloud[:, 2] <= z_bot + 4.0)
        )
        under_cloud = cloud[m][:, 1:3]
        dist = _underside_to_cloud_dist(loop, under_cloud, z_bot)

        y_span = float(loop[:, 0].max() - loop[:, 0].min())
        sections.append(
            {
                "x_mm": round(float(x0), 4),
                "y_aft": round(float(loop[:, 0].min()), 4),
                "y_fwd": round(float(loop[:, 0].max()), 4),
                "z_bottom": round(float(loop[:, 1].min()), 4),
                "y_center": round(y_cen, 4),
                "thickness_mm": round(y_span, 4),
                "height_mm": round(float(loop[:, 1].max() - loop[:, 1].min()), 4),
                "u_channel_width_mm": round(U_CHANNEL_WIDTH, 4),
                "flare": round(fl, 4),
                "z_vis_scan": round(z_vis, 4),
                "source": "u20_parallel_walls+scan_z",
                "underside_vs_scan": dist,
                "loop_yz": [[round(float(y), 4), round(float(z), 4)] for y, z in loop],
            }
        )
    sections.sort(key=lambda s: s["x_mm"])

    mid = [s for s in sections if abs(s["x_mm"]) <= 12]
    mid_t = float(np.mean([s["thickness_mm"] for s in mid])) if mid else 0.0
    mid_h = float(np.mean([s["height_mm"] for s in mid])) if mid else 0.0
    # Gate on stations with enough underside samples (sparse ends skew mean)
    means = [
        s["underside_vs_scan"]["mean"]
        for s in mid
        if s["underside_vs_scan"].get("mean") is not None
        and s["underside_vs_scan"].get("n", 0) >= 8
    ]
    shape_mean = float(np.mean(means)) if means else 99.0
    y_ok = abs(mid_t - U_CHANNEL_WIDTH) <= Y_SPAN_TOL
    gate = {
        "U_CHANNEL_WIDTH": U_CHANNEL_WIDTH,
        "mid_y_span_mm": round(mid_t, 3),
        "mid_height_mm": round(mid_h, 3),
        "underside_vs_scan_mean_mm": round(shape_mean, 3),
        "gate_y_span_tol": Y_SPAN_TOL,
        "gate_underside_mean_max": SHAPE_MEAN_MAX,
        "y_mid": round(y_mid, 3),
        "pass": bool(y_ok and shape_mean <= SHAPE_MEAN_MAX),
    }
    return sections, gate


def _preview_stl(sections: list[dict], path: Path) -> None:
    rings = []
    for s in sections:
        loop = np.asarray(s["loop_yz"], dtype=float)
        rings.append(np.column_stack([np.full(len(loop), s["x_mm"]), loop[:, 0], loop[:, 1]]))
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
    trimesh.Trimesh(vertices=np.asarray(verts), faces=np.asarray(faces), process=False).export(path)


def main() -> None:
    cloud, src = _load_cloud()
    sections, gate = build_sections(cloud)
    mid = [s for s in sections if abs(s["x_mm"]) <= FLARE_START_X]
    ends = [s for s in sections if abs(s["x_mm"]) >= FLARE_END_X - 0.1]
    mid_span = float(np.mean([s["thickness_mm"] for s in mid])) if mid else 0.0
    end_span = float(np.mean([s["thickness_mm"] for s in ends])) if ends else 0.0
    out = {
        "frame": "part_axle",
        "source": src,
        "method": "U-channel: parallel walls Y-gap=20 mm (James); Z from scan; tyre face = min-Z",
        "U_CHANNEL_WIDTH_mm": U_CHANNEL_WIDTH,
        "U_CHANNEL_WIDTH_source": "James 2026-11-30 — gap between parallel U faces (fore-aft)",
        "CORNER_R_mm": CORNER_R,
        "FLARE_EXTRA_Y_CAP": FLARE_EXTRA_Y_CAP,
        "mid_y_span_mm": round(mid_span, 3),
        "end_y_span_mm": round(end_span, 3),
        "flare_delta_y_mm": round(end_span - mid_span, 3),
        "shape_gate": gate,
        "n_stations": len(sections),
        "n_loop": N_LOOP,
        "sections": sections,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2))
    SHAPE_GATE.write_text(json.dumps(gate, indent=2))
    _preview_stl(sections, OUT_STL)
    print(
        f"wrote {OUT}  mid_Y={gate['mid_y_span_mm']} (want {U_CHANNEL_WIDTH}) "
        f"mid_H={gate['mid_height_mm']} underside={gate['underside_vs_scan_mean_mm']} "
        f"pass={gate['pass']}"
    )
    if not gate["pass"]:
        print("WARNING: U-width/shape gate FAILED")


if __name__ == "__main__":
    main()
