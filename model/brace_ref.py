"""v1.2 — U-channel brace: 20 mm between parallel walls (Y) + bend-on negative.

1. Loft U sections (parallel aft/fwd faces 20 mm apart) → brace solid
2. Export ref/interface_brace.step + out/brace_ref_v1_2.stl
3. Gates: mid Y-span≈20, underside/shape → fit/brace_ref_v1_2.json
4. Negative + top slit → out/brace_negative_v1_2.stl

No mudguard. No zip-tie holes.
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import numpy as np
import trimesh
from build123d import (
    Box,
    BuildPart,
    BuildSketch,
    Location,
    Plane,
    Polygon,
    export_step,
    export_stl,
    loft,
)

ROOT = Path(__file__).resolve().parents[1]
SECTIONS = ROOT / "ref" / "sections" / "brace_sections.json"
ENV = ROOT / "ref" / "sections" / "molded_envelope.json"
OBJ = ROOT / "inputs" / "scan" / "kiri_raw" / "3DModel.obj"
SMOOTH_MESH = ROOT / "ref" / "brace_band_smooth.stl"
OUT_DIR = ROOT / "out"
REF_STEP = ROOT / "ref" / "interface_brace.step"
FIT = ROOT / "fit" / "brace_ref_v1_2.json"

VERSION = "v1.2"

SOCK_GAP = 0.6  # EST heli-tape / print clearance
SOCK_WALL = 2.4  # EST wrap wall thickness
OPEN_TOP_FRAC = 0.95  # EST — narrow top slit
TOP_WRAP_MIN_FRAC = 0.88  # gate — lips past shoulders
X_TRIM = 34.0  # SCAN — wrap flared ends
SCAN_VISIBLE_H = 14.0
FLARE_DELTA_MIN = 2.0  # mm — soft end flare
U_CHANNEL_WIDTH = 20.0  # James — gap between parallel U faces (Y)
U_WIDTH_TOL = 0.3
SHAPE_MEAN_MAX = 2.0  # brace mesh vs scan-visible band


def _load_sections() -> list[dict]:
    return json.loads(SECTIONS.read_text())["sections"]


def _sketch_at_x(loop_yz, x: float):
    pl = Plane(origin=(x, 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
    pts = [(float(y), float(z)) for y, z in loop_yz]
    if len(pts) > 1 and pts[0] == pts[-1]:
        pts = pts[:-1]
    with BuildSketch(pl) as sk:
        Polygon(*pts)
    return sk.sketch


def _expand_loop(loop_yz: np.ndarray, amount: float, n_out: int = 48) -> np.ndarray:
    """Outward offset of closed YZ loop via shapely buffer."""
    from shapely.geometry import Polygon as ShapelyPolygon

    pts = np.asarray(loop_yz, dtype=float)
    poly = ShapelyPolygon(pts)
    if not poly.is_valid:
        poly = poly.buffer(0)
    if amount >= 0:
        out = poly.buffer(amount, join_style=1)
    else:
        out = poly.buffer(amount, join_style=1)
    if out.is_empty:
        raise RuntimeError("loop buffer empty")
    if out.geom_type == "MultiPolygon":
        out = max(out.geoms, key=lambda g: g.area)
    coords = np.asarray(out.exterior.coords[:-1], dtype=float)
    # Resample to n_out
    if len(coords) < 3:
        raise RuntimeError("buffered loop too small")
    d = np.sqrt(((coords[(np.arange(len(coords)) + 1) % len(coords)] - coords) ** 2).sum(axis=1))
    s = np.concatenate([[0.0], np.cumsum(d)])
    s /= s[-1]
    si = np.linspace(0.0, 1.0, n_out, endpoint=False)
    # Close for interp
    coords_c = np.vstack([coords, coords[0]])
    yi = np.interp(si, s, coords_c[:, 0])
    zi = np.interp(si, s, coords_c[:, 1])
    return np.column_stack([yi, zi])


def build_brace_from_loops(loops_xyz: list[tuple[float, np.ndarray]]):
    faces = [_sketch_at_x(loop, x) for x, loop in loops_xyz]
    with BuildPart() as bp:
        loft(faces)
    solid = bp.part
    if solid is None or solid.volume < 1.0:
        raise RuntimeError("brace loft failed or empty")
    return solid


def build_brace():
    sections = _load_sections()
    # Rebuild loft profiles from the mid-station loop so vertex correspondence
    # stays exact under soft end flares (raw JSON end loops can break OCC loft).
    mid = min(sections, key=lambda s: abs(float(s["x_mm"])))
    base = np.asarray(mid["loop_yz"], dtype=float)
    base_t = float(base[:, 0].max() - base[:, 0].min())
    base_yc = 0.5 * (float(base[:, 0].min()) + float(base[:, 0].max()))
    loops = []
    for s in sections:
        lp = base.copy()
        sc = float(s["thickness_mm"]) / max(base_t, 1e-6)
        lp[:, 0] = base_yc + (lp[:, 0] - base_yc) * sc
        lp[:, 0] = lp[:, 0] + (float(s["y_center"]) - 0.5 * (lp[:, 0].min() + lp[:, 0].max()))
        lp[:, 1] = lp[:, 1] + (float(s["z_bottom"]) - float(lp[:, 1].min()))
        loops.append((float(s["x_mm"]), lp))
    solid = build_brace_from_loops(loops)
    return solid, sections, loops


def _export_mesh(part, path: Path) -> trimesh.Trimesh:
    path.parent.mkdir(parents=True, exist_ok=True)
    export_stl(part, str(path))
    return trimesh.load(path, force="mesh")


def _part_cloud_from_smooth_or_obj() -> tuple[np.ndarray, str]:
    """Prefer denoised brace band; fall back to raw OBJ."""
    if SMOOTH_MESH.exists() and SMOOTH_MESH.stat().st_size > 2000:
        mesh = trimesh.load(SMOOTH_MESH, force="mesh")
        return np.asarray(mesh.vertices, dtype=float), "brace_band_smooth"
    if not OBJ.exists():
        raise FileNotFoundError("missing smooth mesh and OBJ")
    env = json.loads(ENV.read_text())
    ax = np.array(env["axle_in_scan_mm"], dtype=float)
    raw = trimesh.load(OBJ, force="mesh")
    v = np.asarray(raw.vertices) * 1000.0
    p = np.column_stack([v[:, 0] - ax[0], v[:, 2] - ax[2], v[:, 1] - ax[1]])
    return p, "raw_obj"


def deviation_vs_scan(brace_mesh: trimesh.Trimesh, sections: list[dict]) -> dict:
    """Denoised underside → CAD. Gate mean ≤ 1.5 mm. Also report raw OBJ if present."""
    try:
        p, src = _part_cloud_from_smooth_or_obj()
    except FileNotFoundError:
        return {"pass": False, "reason": "missing scan"}

    under = np.zeros(len(p), dtype=bool)
    band = np.zeros(len(p), dtype=bool)
    for s in sections:
        x0 = float(s["x_mm"])
        if abs(x0) > X_TRIM + 2:
            continue
        y_cen = float(s["y_center"])
        z_bot = float(s["z_bottom"])
        half = 0.5 * (float(s["y_fwd"]) - float(s["y_aft"])) + 1.2
        near = (np.abs(p[:, 0] - x0) < 2.2) & (np.abs(p[:, 1] - y_cen) < half)
        under |= near & (p[:, 2] >= z_bot - 1.0) & (p[:, 2] <= z_bot + 2.5)
        band |= near & (p[:, 2] >= z_bot - 1.0) & (p[:, 2] <= z_bot + SCAN_VISIBLE_H)

    def _stats(cloud: np.ndarray) -> dict:
        if len(cloud) < 15:
            return {"n": int(len(cloud)), "mean_err_mm": None}
        rng = np.random.default_rng(0)
        if len(cloud) > 600:
            cloud = cloud[rng.choice(len(cloud), 600, replace=False)]
        _c, dist, _t = trimesh.proximity.ProximityQuery(brace_mesh).on_surface(cloud)
        dist = np.abs(np.asarray(dist, dtype=float))
        return {
            "n": int(len(cloud)),
            "mean_err_mm": round(float(dist.mean()), 3),
            "p50_err_mm": round(float(np.percentile(dist, 50)), 3),
            "p90_err_mm": round(float(np.percentile(dist, 90)), 3),
            "max_err_mm": round(float(dist.max()), 3),
        }

    u = _stats(p[under])
    b = _stats(p[band])
    gate = 1.5
    u_mean = u.get("mean_err_mm")
    passed = u_mean is not None and u_mean <= gate

    raw_info = None
    if src != "raw_obj" and OBJ.exists():
        env = json.loads(ENV.read_text())
        ax = np.array(env["axle_in_scan_mm"], dtype=float)
        raw = trimesh.load(OBJ, force="mesh")
        v = np.asarray(raw.vertices) * 1000.0
        pr = np.column_stack([v[:, 0] - ax[0], v[:, 2] - ax[2], v[:, 1] - ax[1]])
        under_r = np.zeros(len(pr), dtype=bool)
        for s in sections:
            x0 = float(s["x_mm"])
            if abs(x0) > X_TRIM + 2:
                continue
            y_cen = float(s["y_center"])
            z_bot = float(s["z_bottom"])
            half = 0.5 * (float(s["y_fwd"]) - float(s["y_aft"])) + 1.2
            near = (np.abs(pr[:, 0] - x0) < 2.2) & (np.abs(pr[:, 1] - y_cen) < half)
            under_r |= near & (pr[:, 2] >= z_bot - 1.0) & (pr[:, 2] <= z_bot + 2.5)
        raw_info = _stats(pr[under_r])

    return {
        "gate_mean_mm": gate,
        "gate_band": "denoised_underside",
        "reference": src,
        "underside": u,
        "scan_visible_band": b,
        "raw_obj_underside": raw_info,
        "mean_err_mm": u_mean,
        "p50_err_mm": u.get("p50_err_mm"),
        "p90_err_mm": u.get("p90_err_mm"),
        "pass": bool(passed),
    }


def flare_check(sections: list[dict]) -> dict:
    mid = [s for s in sections if abs(float(s["x_mm"])) <= 22.0]
    ends = [s for s in sections if abs(float(s["x_mm"])) >= 33.0]
    mid_span = float(np.mean([s["y_fwd"] - s["y_aft"] for s in mid])) if mid else 0.0
    end_span = float(np.mean([s["y_fwd"] - s["y_aft"] for s in ends])) if ends else 0.0
    delta = end_span - mid_span
    mid_h = (
        float(np.mean([float(s["height_mm"]) for s in mid]))
        if mid and "height_mm" in mid[0]
        else 0.0
    )
    width_ok = abs(mid_span - U_CHANNEL_WIDTH) <= U_WIDTH_TOL
    return {
        "mid_y_span_mm": round(mid_span, 3),
        "end_y_span_mm": round(end_span, 3),
        "flare_delta_y_mm": round(delta, 3),
        "mid_height_mm": round(mid_h, 3),
        "U_CHANNEL_WIDTH": U_CHANNEL_WIDTH,
        "gate_u_width_tol": U_WIDTH_TOL,
        "gate_min_delta_mm": FLARE_DELTA_MIN,
        "u_width_pass": bool(width_ok),
        "pass": bool(width_ok and delta >= FLARE_DELTA_MIN - 0.05),
    }


def shape_vs_smooth(brace_mesh: trimesh.Trimesh, sections: list[dict]) -> dict:
    """Plan: underside (tyre face) vs scan mean ≤ 2.0 — not side walls (forced to 20 mm Y)."""
    try:
        p, src = _part_cloud_from_smooth_or_obj()
    except FileNotFoundError:
        return {"pass": False, "reason": "missing scan"}
    keep = np.zeros(len(p), dtype=bool)
    for s in sections:
        x0 = float(s["x_mm"])
        if abs(x0) > 20:
            continue
        y_cen = float(s["y_center"])
        z_bot = float(s["z_bottom"])
        # Compare within the James U strip, underside band only
        half = U_CHANNEL_WIDTH / 2 + 1.0
        keep |= (
            (np.abs(p[:, 0] - x0) < 2.5)
            & (p[:, 1] >= y_cen - half)
            & (p[:, 1] <= y_cen + half)
            & (p[:, 2] >= z_bot - 1.5)
            & (p[:, 2] <= z_bot + 3.5)
        )
    cloud = p[keep]
    if len(cloud) < 30:
        return {"pass": False, "reason": "too few samples", "n": int(len(cloud)), "reference": src}
    rng = np.random.default_rng(0)
    if len(cloud) > 700:
        cloud = cloud[rng.choice(len(cloud), 700, replace=False)]
    _c, dist, _t = trimesh.proximity.ProximityQuery(brace_mesh).on_surface(cloud)
    dist = np.abs(np.asarray(dist, dtype=float))
    mean = float(dist.mean())
    return {
        "reference": src,
        "band": "underside_u20_strip",
        "n": int(len(cloud)),
        "mean_err_mm": round(mean, 3),
        "p50_err_mm": round(float(np.percentile(dist, 50)), 3),
        "p90_err_mm": round(float(np.percentile(dist, 90)), 3),
        "gate_mean_mm": SHAPE_MEAN_MAX,
        "pass": bool(mean <= SHAPE_MEAN_MAX),
    }


def build_glove(loops: list[tuple[float, np.ndarray]], brace):
    """Shell around brace with narrow top slit (full negative for bend-on fit)."""
    trimmed = [(x, lp) for x, lp in loops if abs(x) <= X_TRIM + 0.05]
    if len(trimmed) < 3:
        raise RuntimeError("not enough stations inside X_TRIM for glove loft")

    # Expand mid loop once; scale/place copies so loft vertex order matches brace.
    _mid_x, mid_lp = min(trimmed, key=lambda t: abs(t[0]))
    mid_t = float(mid_lp[:, 0].max() - mid_lp[:, 0].min())
    mid_yc = 0.5 * (float(mid_lp[:, 0].min()) + float(mid_lp[:, 0].max()))
    mid_z0 = float(mid_lp[:, 1].min())
    base_out = _expand_loop(mid_lp, SOCK_GAP + SOCK_WALL)
    base_in = _expand_loop(mid_lp, SOCK_GAP)

    def _place_from_mid(expanded: np.ndarray, target: np.ndarray) -> np.ndarray:
        t_t = float(target[:, 0].max() - target[:, 0].min())
        t_yc = 0.5 * (float(target[:, 0].min()) + float(target[:, 0].max()))
        t_z0 = float(target[:, 1].min())
        sc = t_t / max(mid_t, 1e-6)
        out = expanded.copy()
        # Scale about mid brace centre, then move to target centre / underside
        out[:, 0] = mid_yc + (out[:, 0] - mid_yc) * sc
        out[:, 1] = mid_z0 + (out[:, 1] - mid_z0) * sc
        out[:, 0] = out[:, 0] + (t_yc - mid_yc * 0 - (0.5 * (out[:, 0].min() + out[:, 0].max()) - t_yc) * 0)
        # Center X (Y axis) on target
        out[:, 0] = out[:, 0] - 0.5 * (out[:, 0].min() + out[:, 0].max()) + t_yc
        # Preserve underside clearance: expanded underside relative to mid_z0
        rel_under = float(expanded[:, 1].min()) - mid_z0
        out[:, 1] = out[:, 1] - out[:, 1].min() + t_z0 + rel_under
        return out

    outer_loops = [(x, _place_from_mid(base_out, lp)) for x, lp in trimmed]
    inner_loops = [(x, _place_from_mid(base_in, lp)) for x, lp in trimmed]
    outer = build_brace_from_loops(outer_loops)
    inner = build_brace_from_loops(inner_loops)
    method = "shapely_buffer_mid_sweep"

    glove = outer - inner
    bb = brace.bounding_box()
    z_cut = bb.min.Z + OPEN_TOP_FRAC * (bb.max.Z - bb.min.Z)
    cen = bb.center() if callable(bb.center) else bb.center
    cut = Box(bb.size.X + 40, bb.size.Y + 40, 60)
    cut = cut.locate(Location((cen.X, cen.Y, z_cut + 30)))
    glove = glove - cut
    solids = list(glove.solids())
    if not solids:
        raise RuntimeError("glove boolean empty after top cut")
    if len(solids) > 1:
        glove = max(solids, key=lambda s: s.volume)
    return glove, z_cut, method


def glove_sanity(
    glove_mesh: trimesh.Trimesh,
    brace_mesh: trimesh.Trimesh,
    z_cut: float,
    glove_brep_volume: float,
) -> dict:
    # Manifold: prefer B-rep volume > 0 + STL open-edge count (is_watertight flaky on open C)
    try:
        open_idx = trimesh.grouping.group_rows(glove_mesh.edges_sorted, require_count=1)
        open_edges = int(len(open_idx))
    except Exception:
        open_edges = -1
    gbb = glove_mesh.bounds
    bbb = brace_mesh.bounds
    brace_z0, brace_z1 = float(bbb[0, 2]), float(bbb[1, 2])
    brace_h = max(brace_z1 - brace_z0, 1e-6)
    glove_z1 = float(gbb[1, 2])
    # Lips past shoulders, but still a clip-on slit on top
    shoulder_z = brace_z0 + TOP_WRAP_MIN_FRAC * brace_h
    top_wrap = bool(glove_z1 >= shoulder_z)
    # With OPEN_TOP_FRAC≈0.95 the residual slit is ~0.05·H (~1 mm); allow ≥0.3 mm
    open_top = bool(glove_z1 < brace_z1 - 0.3)

    rng = np.random.default_rng(1)
    bverts = np.asarray(brace_mesh.vertices)
    under = bverts[bverts[:, 2] < np.percentile(bverts[:, 2], 20)]
    if len(under) > 200:
        under = under[rng.choice(len(under), 200, replace=False)]
    _c, d, _t = trimesh.proximity.ProximityQuery(glove_mesh).on_surface(under)
    d = np.abs(np.asarray(d, dtype=float))
    gap_ok = bool(SOCK_GAP - 0.3 <= float(np.percentile(d, 50)) <= SOCK_GAP + SOCK_WALL + 0.5)
    return {
        "brep_volume_mm3": round(float(glove_brep_volume), 1),
        "open_edges": open_edges,
        "open_top": open_top,
        "top_wrap": top_wrap,
        "top_wrap_min_frac": TOP_WRAP_MIN_FRAC,
        "glove_zmax": round(glove_z1, 3),
        "brace_shoulder_z": round(shoulder_z, 3),
        "brace_zmax": round(brace_z1, 3),
        "z_cut": round(float(z_cut), 3),
        "OPEN_TOP_FRAC": OPEN_TOP_FRAC,
        "glove_bbox_mm": {
            "min": gbb[0].round(2).tolist(),
            "max": gbb[1].round(2).tolist(),
        },
        "underside_to_glove_mean_mm": round(float(d.mean()), 3),
        "underside_to_glove_p50_mm": round(float(np.percentile(d, 50)), 3),
        "SOCK_GAP": SOCK_GAP,
        "SOCK_WALL": SOCK_WALL,
        "pass": bool(
            glove_brep_volume > 100
            and open_edges == 0
            and open_top
            and top_wrap
            and gap_ok
        ),
    }


def main() -> None:
    print(f"building brace ref {VERSION} …")
    brace, sections, loops = build_brace()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tag = VERSION.replace(".", "_")
    brace_stl = OUT_DIR / f"brace_ref_{tag}.stl"
    brace_step = OUT_DIR / f"brace_ref_{tag}.step"
    export_step(brace, str(REF_STEP))
    export_step(brace, str(brace_step))
    brace_mesh = _export_mesh(brace, brace_stl)
    bb = brace.bounding_box()
    print(
        f"  brace volume={brace.volume:.1f} mm³  "
        f"bbox=({bb.size.X:.1f},{bb.size.Y:.1f},{bb.size.Z:.1f})  "
        f"→ {brace_stl.name} + {REF_STEP.name}"
    )

    flare = flare_check(sections)
    print(
        f"  flare mid_Y={flare['mid_y_span_mm']} end_Y={flare['end_y_span_mm']} "
        f"Δ={flare['flare_delta_y_mm']} mid_H={flare.get('mid_height_mm')} pass={flare['pass']}"
    )

    shape = shape_vs_smooth(brace_mesh, sections)
    print(
        f"  shape_vs_smooth mean={shape.get('mean_err_mm')} "
        f"p90={shape.get('p90_err_mm')} pass={shape.get('pass')}"
    )

    dev = deviation_vs_scan(brace_mesh, sections)
    print(
        f"  underside ({dev.get('reference')}) mean={dev.get('mean_err_mm')} "
        f"p90={dev.get('p90_err_mm')} pass={dev.get('pass')}"
    )
    if not shape.get("pass") or not dev.get("pass"):
        print("  WARNING: shape/underside gate FAILED — negative still exported for review")

    print("building full negative with top slit …")
    glove, z_cut, method = build_glove(loops, brace)
    glove_stl = OUT_DIR / f"brace_glove_{tag}.stl"
    glove_step = OUT_DIR / f"brace_glove_{tag}.step"
    neg_stl = OUT_DIR / f"brace_negative_{tag}.stl"
    neg_step = OUT_DIR / f"brace_negative_{tag}.step"
    export_step(glove, str(glove_step))
    glove_mesh = _export_mesh(glove, glove_stl)
    shutil.copy(glove_stl, neg_stl)
    shutil.copy(glove_step, neg_step)
    sanity = glove_sanity(glove_mesh, brace_mesh, z_cut, float(glove.volume))
    # Parallel-wall gap on mould = mid Y-span (must be ~20 mm)
    u_width = float(flare.get("mid_y_span_mm") or 0.0)
    sanity["u_channel_width_mm"] = round(u_width, 3)
    sanity["u_channel_width_pass"] = bool(abs(u_width - U_CHANNEL_WIDTH) <= U_WIDTH_TOL)
    print(
        f"  negative method={method} volume={glove.volume:.1f} mm³  "
        f"open_top={sanity['open_top']} top_wrap={sanity['top_wrap']} "
        f"U_width={u_width:.2f} → {neg_stl.name}"
    )

    report = {
        "version": VERSION,
        "brace": {
            "stl": str(brace_stl.relative_to(ROOT)),
            "step": str(brace_step.relative_to(ROOT)),
            "interface_step": str(REF_STEP.relative_to(ROOT)),
            "volume_mm3": round(float(brace.volume), 1),
            "bbox_mm": {
                "min": [round(float(c), 2) for c in bb.min],
                "max": [round(float(c), 2) for c in bb.max],
            },
        },
        "flare": flare,
        "shape_vs_smooth": shape,
        "deviation": dev,
        "negative": {
            "stl": str(neg_stl.relative_to(ROOT)),
            "step": str(neg_step.relative_to(ROOT)),
            "alias_of": str(glove_stl.relative_to(ROOT)),
            "volume_mm3": round(float(glove.volume), 1),
            "method": method,
            "params": {
                "SOCK_GAP": SOCK_GAP,
                "SOCK_WALL": SOCK_WALL,
                "OPEN_TOP_FRAC": OPEN_TOP_FRAC,
                "X_TRIM": X_TRIM,
            },
            "sanity": sanity,
        },
        "glove": {
            "stl": str(glove_stl.relative_to(ROOT)),
            "step": str(glove_step.relative_to(ROOT)),
            "volume_mm3": round(float(glove.volume), 1),
            "method": method,
            "params": {
                "SOCK_GAP": SOCK_GAP,
                "SOCK_WALL": SOCK_WALL,
                "OPEN_TOP_FRAC": OPEN_TOP_FRAC,
                "X_TRIM": X_TRIM,
            },
            "sanity": sanity,
        },
        "status": (
            "PASS"
            if (
                shape.get("pass")
                and dev.get("pass")
                and sanity.get("pass")
                and flare.get("pass")
                and sanity.get("u_channel_width_pass")
            )
            else "FAIL"
        ),
    }
    FIT.parent.mkdir(parents=True, exist_ok=True)
    FIT.write_text(json.dumps(report, indent=2, default=float))
    print(f"wrote {FIT}  status={report['status']}")


if __name__ == "__main__":
    main()
