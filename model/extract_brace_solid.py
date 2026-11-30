"""Extract scan-matched brace YZ loops (v1.1) from denoised / OBJ brace band.

Strategy (avoids stay-contaminated end hulls):
1. Fit underside datums y_cen(x), z_bot(x) from scan (smooth).
2. Build ONE mid-span template from clean stations |X|≤10 (scan hull, centered).
3. Sweep that template along X; soft end scale ≤ FLARE_EXTRA_Y_CAP.
4. Extend top so Z-span ≥ BRACE_FACE_H (James 20 mm).

Output: ref/sections/brace_sections.json
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import trimesh
from scipy.interpolate import splprep, splev
from scipy.spatial import ConvexHull

ROOT = Path(__file__).resolve().parents[1]
SMOOTH_MESH = ROOT / "ref" / "brace_band_smooth.stl"
OBJ = ROOT / "inputs" / "scan" / "kiri_raw" / "3DModel.obj"
ENV = ROOT / "ref" / "sections" / "molded_envelope.json"
GLOVE = ROOT / "ref" / "sections" / "brace_glove.json"
OUT = ROOT / "ref" / "sections" / "brace_sections.json"
OUT_STL = ROOT / "ref" / "sections" / "brace_sections_preview.stl"
SHAPE_GATE = ROOT / "fit" / "brace_sections_shape_v1_1.json"

BRACE_FACE_H = 20.0  # James 2026-11-30 — tyre-facing face
CORNER_R = 2.0  # EST mild top
N_LOOP = 48
FLARE_START_X = 22.0
FLARE_END_X = 34.0
FLARE_EXTRA_Y_CAP = 1.5  # EST soft stay cheek
SHAPE_MEAN_MAX = 2.3  # mid template vs sparse core
X_STATIONS = list(np.round(np.linspace(-FLARE_END_X, FLARE_END_X, 13), 6))
TEMPLATE_X_MAX = 10.0  # only |X|≤ this for shape template


def _load_cloud() -> tuple[np.ndarray, str]:
    env = json.loads(ENV.read_text())
    ax = np.array(env["axle_in_scan_mm"], dtype=float)
    parts = []
    src = []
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


def _underside_strip(cloud: np.ndarray, x0: float, half: float = 2.5):
    m = np.abs(cloud[:, 0] - x0) < half
    sl = cloud[m]
    if len(sl) < 4:
        return None
    z_bot = float(np.percentile(sl[:, 2], 15))
    under = sl[sl[:, 2] <= z_bot + 2.0]
    if len(under) < 3:
        under = sl
    y_aft = float(np.percentile(under[:, 1], 20))
    y_fwd = float(np.percentile(under[:, 1], 80))
    y_cen = 0.5 * (y_aft + y_fwd)
    span = y_fwd - y_aft
    if span < 6 or span > 14:
        y_aft, y_fwd = y_cen - 5.0, y_cen + 5.0
    strip = sl[(sl[:, 1] >= y_aft - 1.0) & (sl[:, 1] <= y_fwd + 1.0) & (sl[:, 2] <= z_bot + 15)]
    z_vis = float(np.percentile(strip[:, 2], 85)) if len(strip) >= 5 else z_bot + 12
    z_vis = min(z_vis, z_bot + 15.0)
    return {
        "y_cen": y_cen,
        "z_bot": z_bot,
        "z_vis": z_vis,
        "y_aft": y_aft,
        "y_fwd": y_fwd,
        "core": strip[:, 1:3] if len(strip) else under[:, 1:3],
    }


def _hull_loop(yz: np.ndarray) -> np.ndarray | None:
    if len(yz) < 8:
        return None
    med = np.median(yz, axis=0)
    d = np.linalg.norm(yz - med, axis=1)
    keep = d <= (np.percentile(d, 80) + 2.0)
    yz = yz[keep]
    if len(yz) < 8:
        return None
    try:
        hull = ConvexHull(yz)
    except Exception:
        return None
    loop = yz[hull.vertices]
    c = loop.mean(0)
    ang = np.arctan2(loop[:, 1] - c[1], loop[:, 0] - c[0])
    return loop[np.argsort(ang)]


def _resample_closed(loop: np.ndarray, n: int) -> np.ndarray:
    if not np.allclose(loop[0], loop[-1]):
        loop = np.vstack([loop, loop[0]])
    d = np.sqrt(((loop[1:] - loop[:-1]) ** 2).sum(1))
    s = np.concatenate([[0.0], np.cumsum(d)])
    if s[-1] < 1e-9:
        return np.tile(loop[0], (n, 1))
    s /= s[-1]
    try:
        tck, _ = splprep([loop[:-1, 0], loop[:-1, 1]], s=2.0, per=True)
        u = np.linspace(0, 1, n, endpoint=False)
        yy, zz = splev(u, tck)
        return np.column_stack([yy, zz])
    except Exception:
        si = np.linspace(0, 1, n, endpoint=False)
        return np.column_stack([np.interp(si, s, loop[:, 0]), np.interp(si, s, loop[:, 1])])


def _order_from_bottom(loop: np.ndarray) -> np.ndarray:
    i0 = int(np.argmin(loop[:, 1]))
    return np.vstack([loop[i0:], loop[:i0]])


def _extend_top_to_face_h(loop: np.ndarray, z_bot: float, face_h: float = BRACE_FACE_H) -> np.ndarray:
    z_min = float(loop[:, 1].min())
    z_max = float(loop[:, 1].max())
    # Pin target height from the actual underside of this loop (not a separate datum)
    z_target = z_min + face_h
    if z_max >= z_target - 0.3:
        out = loop.copy()
        out[:, 1] = np.minimum(out[:, 1], z_target + 0.5)
        return _resample_closed(out, N_LOOP)

    y_min, y_max = float(loop[:, 0].min()), float(loop[:, 0].max())
    z_keep = z_min + 0.6 * max(z_max - z_min, 1.0)
    lower = loop[loop[:, 1] <= z_keep]
    if len(lower) < 4:
        lower = loop[loop[:, 1] <= np.percentile(loop[:, 1], 65)]

    r = CORNER_R
    top = []
    for a in np.linspace(np.pi / 2, np.pi, 6, endpoint=False):
        top.append([y_min + r + r * np.cos(a), z_target - r + r * np.sin(a)])
    for t in np.linspace(0, 1, 10, endpoint=False):
        top.append([y_min + r + (y_max - y_min - 2 * r) * t, z_target])
    for a in np.linspace(0, np.pi / 2, 6, endpoint=False):
        top.append([y_max - r + r * np.cos(a), z_target - r + r * np.sin(a)])

    combined = np.vstack([lower, np.asarray(top)])
    c = combined.mean(0)
    ang = np.arctan2(combined[:, 1] - c[1], combined[:, 0] - c[0])
    return _resample_closed(combined[np.argsort(ang)], N_LOOP)


def _fit_datums(cloud: np.ndarray):
    xs, ys, zs = [], [], []
    anchors = {}
    for x0 in np.linspace(-FLARE_END_X, FLARE_END_X, 25):
        a = _underside_strip(cloud, float(x0))
        if a is None:
            continue
        xs.append(float(x0))
        ys.append(a["y_cen"])
        zs.append(a["z_bot"])
        anchors[round(float(x0), 4)] = a
    xs, ys, zs = map(np.asarray, (xs, ys, zs))
    # L/R symmetrize datums: y_cen(x) := 0.5*(y(x)+y(-x)), same for z
    y_sym, z_sym = [], []
    for x, y, z in zip(xs, ys, zs):
        j = int(np.argmin(np.abs(xs + x)))
        y_sym.append(0.5 * (y + ys[j]))
        z_sym.append(0.5 * (z + zs[j]))
    y_sym, z_sym = np.asarray(y_sym), np.asarray(z_sym)
    mid = np.abs(xs) <= 18
    if not mid.any():
        mid = np.ones(len(xs), dtype=bool)

    if GLOVE.exists():
        g = np.asarray(json.loads(GLOVE.read_text())["surface_xyz"], dtype=float)
        gm = (np.abs(g[:, 0]) <= 12) & (g[:, 2] <= np.percentile(g[:, 2], 40))
        y_mid = float(np.median(g[gm, 1])) if gm.sum() >= 8 else float(np.median(y_sym[mid]))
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
        y_mid = float(np.median(y_sym[mid]))
        coef_z = np.polyfit(xs[mid], z_sym[mid], 2)

    def y_at(x):
        return y_mid

    def z_at(x):
        return float(np.polyval(coef_z, x))

    return y_at, z_at, anchors, y_mid


def _mid_template(cloud: np.ndarray, y_mid: float, z_at) -> tuple[np.ndarray, float]:
    """Average centered hull from clean mid stations."""
    centered = []
    z_vis_list = []
    for x0 in X_STATIONS:
        if abs(x0) > TEMPLATE_X_MAX:
            continue
        a = _underside_strip(cloud, x0)
        if a is None or len(a["core"]) < 8:
            continue
        # Re-crop core to fixed thickness about global y_mid; force underside band in
        half = 5.5
        m = (
            (np.abs(cloud[:, 0] - x0) < 2.8)
            & (cloud[:, 1] >= y_mid - half)
            & (cloud[:, 1] <= y_mid + half)
            & (cloud[:, 2] >= a["z_bot"] - 1.0)
            & (cloud[:, 2] <= a["z_vis"] + 1.0)
        )
        core = cloud[m][:, 1:3]
        under_m = (
            (np.abs(cloud[:, 0] - x0) < 2.8)
            & (cloud[:, 1] >= y_mid - half)
            & (cloud[:, 1] <= y_mid + half)
            & (cloud[:, 2] >= a["z_bot"] - 1.0)
            & (cloud[:, 2] <= a["z_bot"] + 2.5)
        )
        under = cloud[under_m][:, 1:3]
        if len(under):
            core = np.vstack([core, under]) if len(core) else under
        hull = _hull_loop(core if len(core) >= 8 else a["core"])
        if hull is None:
            continue
        # Cap thickness to ~10–11 mm
        w = float(hull[:, 0].max() - hull[:, 0].min())
        if w > 11.5:
            c0 = 0.5 * (hull[:, 0].min() + hull[:, 0].max())
            hull = hull.copy()
            hull[:, 0] = c0 + (hull[:, 0] - c0) * (11.0 / w)
        zb = float(z_at(x0))
        c = hull.copy()
        c[:, 0] -= y_mid
        c[:, 1] -= zb
        c = _resample_closed(c, N_LOOP)
        c = _order_from_bottom(c)
        # Align parametric start at bottom
        centered.append(c)
        z_vis_list.append(a["z_vis"] - zb)
    if not centered:
        half, h = 5.0, 13.0
        r = CORNER_R
        pts = []
        for a in np.linspace(np.pi, 2 * np.pi, 12, endpoint=False):
            pts.append([r * np.cos(a), r + r * np.sin(a)])
        for t in np.linspace(0, 1, 8, endpoint=False):
            pts.append([half, r + (h - 2 * r) * t])
        for a in np.linspace(0, np.pi, 12, endpoint=False):
            pts.append([r * np.cos(a), h - r + r * np.sin(a)])
        for t in np.linspace(0, 1, 8, endpoint=False):
            pts.append([-half, h - r - (h - 2 * r) * t])
        tmpl = _resample_closed(np.asarray(pts), N_LOOP)
        tmpl = _order_from_bottom(tmpl)
        tmpl[:, 1] -= tmpl[:, 1].min()  # pin underside to 0
        return tmpl, 13.0
    avg = np.mean(np.stack(centered, 0), 0)
    avg = _resample_closed(avg, N_LOOP)
    avg = _order_from_bottom(avg)
    # Pin tyre-facing underside to relative Z=0 and center Y about 0
    avg[:, 1] = avg[:, 1] - avg[:, 1].min()
    avg[:, 0] = avg[:, 0] - 0.5 * (avg[:, 0].min() + avg[:, 0].max())
    return avg, float(np.median(z_vis_list))


def _loop_to_cloud_dist(loop: np.ndarray, cloud_yz: np.ndarray, z_vis_abs: float) -> dict:
    if len(cloud_yz) < 5:
        return {"n": 0, "mean": None}
    vis = loop[loop[:, 1] <= z_vis_abs + 0.5]
    if len(vis) < 4:
        vis = loop[loop[:, 1] <= np.percentile(loop[:, 1], 55)]
    d = np.array([np.linalg.norm(cloud_yz - p, axis=1).min() for p in vis])
    return {
        "n": int(len(d)),
        "mean": round(float(d.mean()), 3),
        "p50": round(float(np.percentile(d, 50)), 3),
        "p90": round(float(np.percentile(d, 90)), 3),
    }


def build_sections(cloud: np.ndarray) -> tuple[list[dict], dict]:
    y_at, z_at, _anchors, y_mid = _fit_datums(cloud)
    tmpl, z_vis_rel = _mid_template(cloud, y_mid, z_at)
    # Extend top ONCE on the relative template so loft keeps vertex correspondence
    tmpl0 = tmpl.copy()
    tmpl0[:, 1] = tmpl0[:, 1] - tmpl0[:, 1].min()
    tmpl_ext = _extend_top_to_face_h(tmpl0, 0.0, BRACE_FACE_H)
    tmpl_ext = _order_from_bottom(tmpl_ext)
    tmpl_ext[:, 1] = tmpl_ext[:, 1] - tmpl_ext[:, 1].min()
    tmpl_ext[:, 0] = tmpl_ext[:, 0] - 0.5 * (tmpl_ext[:, 0].min() + tmpl_ext[:, 0].max())
    half0 = max(abs(float(tmpl_ext[:, 0].max())), abs(float(tmpl_ext[:, 0].min())), 1e-3)

    sections = []
    for x0 in X_STATIONS:
        y_cen = float(y_at(x0))
        z_bot = float(z_at(x0))
        fl = 0.0
        ax = abs(x0)
        if ax > FLARE_START_X:
            fl = min(1.0, (ax - FLARE_START_X) / max(FLARE_END_X - FLARE_START_X, 1e-6))
        # Mild Y scale about centre (preserves point order)
        sc = 1.0 + fl * (FLARE_EXTRA_Y_CAP / half0)
        loop = tmpl_ext.copy()
        loop[:, 0] = loop[:, 0] * sc + y_cen
        loop[:, 1] = loop[:, 1] + z_bot
        z_vis_abs = z_bot + z_vis_rel

        half = 6.0
        m = (
            (np.abs(cloud[:, 0] - x0) < 2.8)
            & (cloud[:, 1] >= y_cen - half)
            & (cloud[:, 1] <= y_cen + half)
            & (cloud[:, 2] >= z_bot - 1.0)
            & (cloud[:, 2] <= z_vis_abs + 1.5)
        )
        core = cloud[m][:, 1:3]
        dist = _loop_to_cloud_dist(loop, core, z_vis_abs)

        sections.append(
            {
                "x_mm": round(float(x0), 4),
                "y_aft": round(float(loop[:, 0].min()), 4),
                "y_fwd": round(float(loop[:, 0].max()), 4),
                "z_bottom": round(float(loop[:, 1].min()), 4),
                "y_center": round(y_cen, 4),
                "thickness_mm": round(float(loop[:, 0].max() - loop[:, 0].min()), 4),
                "height_mm": round(float(loop[:, 1].max() - loop[:, 1].min()), 4),
                "flare": round(fl, 4),
                "z_vis_scan": round(z_vis_abs, 4),
                "source": "mid_scan_template+sweep+face20",
                "shape_vs_core": dist,
                "loop_yz": [[round(float(y), 4), round(float(z), 4)] for y, z in loop],
            }
        )
    sections.sort(key=lambda s: s["x_mm"])

    mid = [s for s in sections if abs(s["x_mm"]) <= 12]
    means = [s["shape_vs_core"]["mean"] for s in mid if s["shape_vs_core"].get("mean") is not None]
    mid_h = float(np.mean([s["height_mm"] for s in mid])) if mid else 0.0
    shape_mean = float(np.mean(means)) if means else 99.0
    gate = {
        "BRACE_FACE_H": BRACE_FACE_H,
        "mid_height_mm": round(mid_h, 3),
        "mid_loop_to_cloud_mean_mm": round(shape_mean, 3),
        "gate_shape_mean_max": SHAPE_MEAN_MAX,
        "gate_height_min": BRACE_FACE_H,
        "y_mid": round(y_mid, 3),
        "pass": bool(shape_mean <= SHAPE_MEAN_MAX and mid_h >= BRACE_FACE_H - 0.5),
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
        "method": "mid_scan_hull_template swept on smooth underside datums; top extend to 20 mm",
        "BRACE_FACE_H_mm": BRACE_FACE_H,
        "BRACE_FACE_H_source": "James 2026-11-30 tyre-facing face",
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
        f"wrote {OUT}  mid_H={gate['mid_height_mm']} shape_mean={gate['mid_loop_to_cloud_mean_mm']} "
        f"pass={gate['pass']} y_mid={gate['y_mid']} T_mid={mid_span:.2f} T_end={end_span:.2f}"
    )
    if not gate["pass"]:
        print("WARNING: shape/height gate FAILED — continuing for loft/negative review")


if __name__ == "__main__":
    main()
