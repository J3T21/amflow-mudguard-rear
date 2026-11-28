"""Amflow PR Carbon rear mudguard — Sicomtb-style, 72D TPU. v0.6

• Shell = continuous circular-arc C around the tyre.
• Brace sock = **glove fit**: lofted solid whose top face is the scan
  tyre-side brace underside (from OBJ), offset by SOCK_GAP — like Sicomtb.
  Regen surface: `python model/extract_brace_glove.py`

Part frame: axle origin; +Z brace; +Y fwd; θ = atan2(Y, Z).
Printable solid is build123d only (scan → section loops in ref/, not booleaned).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from build123d import *

VERSION = "v0.6"

# ============================== PARAMS ==============================
TYRE_R = 302.0                 # SCAN
BRACE_TO_TYRE_SCAN = 32.9      # SCAN
TYRE_CLEARANCE = 18.0          # EST
INNER_R = TYRE_R + TYRE_CLEARANCE  # 320
# --- continuous C shell --------------------------------------------------------------------------
SHELL_T = 2.4                  # EST
SHIELD_HALF_W = 40.0           # EST
FLANGE_DROP = 14.0             # EST
# --- coverage ------------------------------------------------------------------------------------
FWD_ARC = 180.0
AFT_ARC = 200.0
# --- glove brace sock (OBJ underside) ------------------------------------------------------------
SOCK_GAP = 0.6                 # EST  heli-tape friendly (from brace_glove.json)
BRACE_X_SPAN = 32.0            # SCAN  loft half-span across brace
GLOVE_SAMPLES = 9              # mating samples per section
GLOVE_STATIONS = 9             # loft stations along X
# --- lap / ties ----------------------------------------------------------------------------------
LAP_ALONG = 28.0
LAP_CLEARANCE = 0.30
TIE_XS = (-24.0, 0.0, 24.0)
TIE_SLOT_L = 6.0
TIE_SLOT_W = 2.4
TIE_SLOT_RADIAL = 18.0
# ====================================================================

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"
GLOVE_JSON = ROOT / "ref" / "sections" / "brace_glove.json"


def _deg(arc_mm: float, radius: float = INNER_R) -> float:
    return math.degrees(arc_mm / radius)


def _c_arc_params() -> tuple[float, float, float]:
    hw, drop = SHIELD_HALF_W, FLANGE_DROP
    num = hw**2 + (INNER_R - drop) ** 2 - INNER_R**2
    cz = -num / (2 * drop)
    R = INNER_R - cz
    phi = math.atan2(hw, INNER_R - drop - cz)
    return cz, R, phi


def _c_section_face() -> Face:
    cz, R, phi = _c_arc_params()

    def pt(ang: float, rad_off: float = 0.0) -> Vector:
        rr = R + rad_off
        return Vector(rr * math.sin(ang), cz + rr * math.cos(ang))

    angs = np.linspace(-phi, phi, 11)
    with BuildSketch(Plane.XZ) as sk:
        with BuildLine():
            Spline(*[pt(a) for a in angs])
            Polyline(pt(phi), pt(phi, SHELL_T))
            Spline(*[pt(a, SHELL_T) for a in angs[::-1]])
            Polyline(pt(-phi, SHELL_T), pt(-phi))
        make_face()
    return sk.sketch.faces()[0]


def _uniform_shield(theta0: float, theta1: float) -> Part:
    lo, hi = min(theta0, theta1), max(theta0, theta1)
    span = hi - lo
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            insert(_c_section_face())
        revolve(axis=Axis.X, revolution_arc=span)
    return bp.part.rotate(Axis.X, -hi)


def _load_glove_surface() -> np.ndarray:
    if not GLOVE_JSON.exists():
        raise FileNotFoundError(f"missing {GLOVE_JSON} — run model/extract_brace_glove.py")
    data = json.loads(GLOVE_JSON.read_text())
    return np.array(data["surface_xyz"], dtype=float)


def _dedupe_poly(pts: list[tuple[float, float]], eps: float = 1e-4) -> list[tuple[float, float]]:
    out = [pts[0]]
    for p in pts[1:]:
        if abs(p[0] - out[-1][0]) > eps or abs(p[1] - out[-1][1]) > eps:
            out.append(p)
    if len(out) > 1 and abs(out[0][0] - out[-1][0]) < eps and abs(out[0][1] - out[-1][1]) < eps:
        out = out[:-1]
    return out


def _glove_sock() -> Part:
    """Solid whose TOP face is the OBJ brace underside offset by SOCK_GAP.

    Bottom sits slightly below C-shell outer so it fuses. Scan spikes above
    the true underside band are clamped. Section loops from brace_glove.json.
    """
    surf = _load_glove_surface()
    gap = SOCK_GAP
    if GLOVE_JSON.exists():
        gap = float(json.loads(GLOVE_JSON.read_text()).get("SOCK_GAP_mm", SOCK_GAP))
    # True underside band from scan (~333–340); reject stay-root spikes
    z_lo, z_hi = 332.0, 340.5
    surf = surf[(surf[:, 2] >= z_lo) & (surf[:, 2] <= z_hi + 1)]
    bottom_z = INNER_R + SHELL_T - 0.8  # dig into C for fuse
    # Fixed Y span of brace bar underside; avoid fwd linkage flare (Y>~8)
    y_min, y_max = -8.0, 8.0
    xs = np.linspace(-BRACE_X_SPAN, BRACE_X_SPAN, GLOVE_STATIONS)
    sections: list[Face] = []
    for x0 in xs:
        row = surf[np.abs(surf[:, 0] - x0) < 1.5]
        if len(row) < 3:
            # synthesize from nearest X columns
            row = surf[np.abs(surf[:, 0] - x0) < 3.0]
        if len(row) < 3:
            continue
        row = row[np.argsort(row[:, 1])]
        yu, idx = np.unique(np.round(row[:, 1], 2), return_index=True)
        zu = np.clip(row[idx, 2], z_lo, z_hi)
        ys = np.linspace(y_min, y_max, GLOVE_SAMPLES)
        zs = np.clip(np.interp(ys, yu, zu, left=zu[0], right=zu[-1]), z_lo, z_hi)
        mating = [(float(y), float(z - gap)) for y, z in zip(ys, zs)]
        y1 = float(ys[-1])
        loop: list[tuple[float, float]] = list(mating)
        loop.append((y1, bottom_z))
        for y in ys[::-1]:
            loop.append((float(y), bottom_z))
        loop = _dedupe_poly(loop)
        pl = Plane(origin=(float(x0), 0, 0), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        with BuildSketch(pl) as sk:
            with BuildLine():
                Polyline(*[Vector(y, z) for y, z in loop], close=True)
            make_face()
        faces = sk.sketch.faces()
        if faces:
            sections.append(faces[0])
    if len(sections) < 3:
        raise RuntimeError(f"glove sock loft needs ≥3 sections, got {len(sections)}")
    # Prefer smooth loft; fall back to ruled if OCCT fails
    try:
        with BuildPart() as bp:
            loft(sections)
        return bp.part
    except Exception:
        with BuildPart() as bp:
            loft(sections[::2] if len(sections) > 4 else sections, ruled=True)
        return bp.part


def _glove_fuse_bridge() -> Part:
    """Short revolved pad so aft C overlaps the glove sock volume."""
    r0 = INNER_R + SHELL_T * 0.3
    r1 = TYRE_R + BRACE_TO_TYRE_SCAN - SOCK_GAP - 1.0
    thick = max(4.0, r1 - r0)
    aft_span = _deg(24.0)
    nose = _deg(6.0)
    span = aft_span + nose
    half_w = min(BRACE_X_SPAN, SHIELD_HALF_W - 4.0)
    with BuildPart() as j:
        with BuildSketch(Plane.XZ):
            with Locations((0, r0)):
                Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=span)
    return j.part.rotate(Axis.X, -nose)


def _lap_band(upper: bool) -> Part:
    a = _deg(LAP_ALONG)
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    if upper:
        r0 = INNER_R + SHELL_T + LAP_CLEARANCE
        thick = max(SHELL_T, brace_r - SOCK_GAP - r0)
        half_w = SHIELD_HALF_W - 6.0
        with BuildPart() as lap:
            with BuildSketch(Plane.XZ):
                with Locations((0, r0)):
                    Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
            revolve(axis=Axis.X, revolution_arc=2 * a)
        return lap.part.rotate(Axis.X, -a)
    r0 = INNER_R
    thick = SHELL_T
    half_w = SHIELD_HALF_W - 8.0
    back = _deg(6.0)
    fwd = a + _deg(10.0)
    span = back + fwd
    with BuildPart() as lap:
        with BuildSketch(Plane.XZ):
            with Locations((0, r0)):
                Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=span)
    return lap.part.rotate(Axis.X, -fwd)


def _upper_lap_clearance_cut() -> Part:
    a = _deg(LAP_ALONG + 2.0)
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    r0 = INNER_R + SHELL_T + LAP_CLEARANCE * 0.5
    thick = brace_r - r0 + 4.0
    half_w = SHIELD_HALF_W
    with BuildPart() as cut:
        with BuildSketch(Plane.XZ):
            with Locations((0, r0)):
                Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=2 * a)
    return cut.part.rotate(Axis.X, -a)


def _lower_lap_clearance_cut() -> Part:
    back = _deg(8.0)
    fwd = _deg(LAP_ALONG + 10.0)
    span = back + fwd
    with BuildPart() as cut:
        with BuildSketch(Plane.XZ):
            with Locations((0, INNER_R - 0.2)):
                Rectangle(
                    2 * (SHIELD_HALF_W - 4.0),
                    SHELL_T + LAP_CLEARANCE + 0.4,
                    align=(Align.CENTER, Align.MIN),
                )
        revolve(axis=Axis.X, revolution_arc=span)
    return cut.part.rotate(Axis.X, -fwd)


def _tie_slots(target: Part) -> Part:
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    with BuildPart() as cut:
        insert(target)
        for x in TIE_XS:
            with Locations((x, 0, brace_r + 4)):
                Box(
                    TIE_SLOT_L,
                    TIE_SLOT_W,
                    TIE_SLOT_RADIAL + 10,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
    return cut.part


def build_aft() -> Part:
    a0 = -_deg(AFT_ARC)
    a1 = -_deg(6.0)
    shield = _uniform_shield(a0, a1)
    with BuildPart() as aft:
        insert(shield)
        insert(_glove_fuse_bridge())
        insert(_glove_sock())
        insert(_lap_band(upper=True))
        insert(_lower_lap_clearance_cut(), mode=Mode.SUBTRACT)
    return _tie_slots(aft.part)


def build_fwd() -> Part:
    a0 = _deg(LAP_ALONG)
    a1 = _deg(FWD_ARC)
    shield = _uniform_shield(a0, a1)
    with BuildPart() as fwd:
        insert(_lap_band(upper=False))
        insert(shield)
        insert(_upper_lap_clearance_cut(), mode=Mode.SUBTRACT)
    return _tie_slots(fwd.part)


def build() -> dict[str, Part]:
    return {"aft": build_aft(), "fwd": build_fwd()}


def assemble(parts: dict[str, Part] | None = None) -> Part:
    parts = parts or build()
    with BuildPart() as both:
        insert(parts["aft"])
        insert(parts["fwd"])
    return both.part


def flange_direction_check(stl_path: Path) -> dict:
    import trimesh

    m = trimesh.load(stl_path, force="mesh")
    v = np.asarray(m.vertices)
    r = np.sqrt(v[:, 1] ** 2 + v[:, 2] ** 2)
    side = np.abs(v[:, 0]) > (SHIELD_HALF_W * 0.55)
    r_side = r[side] if side.any() else r
    return {
        "r_min": round(float(r.min()), 2),
        "r_max": round(float(r.max()), 2),
        "r_side_min": round(float(r_side.min()), 2),
        "INNER_R": INNER_R,
        "walls_toward_axle": bool(float(r_side.min()) < INNER_R - 4),
        "pass": bool(float(r_side.min()) < INNER_R - FLANGE_DROP * 0.4),
    }


def c_profile_check(stl_path: Path, theta_deg: float = -20.0) -> dict:
    import trimesh

    m = trimesh.load(stl_path, force="mesh")
    v = np.asarray(m.vertices)
    ang = np.degrees(np.arctan2(v[:, 1], v[:, 2]))
    pts = v[np.abs(ang - theta_deg) < 2.0]
    r = np.sqrt(pts[:, 1] ** 2 + pts[:, 2] ** 2)
    x = pts[:, 0]
    bins = np.linspace(-SHIELD_HALF_W, SHIELD_HALF_W, 17)
    outer = []
    for i in range(len(bins) - 1):
        sel = (x >= bins[i]) & (x < bins[i + 1])
        if sel.sum() < 3:
            continue
        outer.append((0.5 * (bins[i] + bins[i + 1]), float(r[sel].max())))
    rs = [p[1] for p in outer]
    peaks = 0
    for i in range(1, len(rs) - 1):
        if rs[i] >= rs[i - 1] and rs[i] >= rs[i + 1] and rs[i] > rs[0] + 1:
            peaks += 1
    return {
        "theta": theta_deg,
        "n_peaks": peaks,
        "continuous_c": peaks <= 1,
        "pass": peaks <= 1,
    }


def glove_fit_check(stl_path: Path) -> dict:
    """Compare sock top near brace to scan glove surface (− SOCK_GAP)."""
    import trimesh

    surf = _load_glove_surface()
    surf = surf[(surf[:, 2] >= 332) & (surf[:, 2] <= 342)]
    surf = surf[(surf[:, 1] >= -8) & (surf[:, 1] <= 10)]
    gap = float(json.loads(GLOVE_JSON.read_text()).get("SOCK_GAP_mm", SOCK_GAP))
    m = trimesh.load(stl_path, force="mesh")
    v = np.asarray(m.vertices)
    errs = []
    for x, y, z in surf[::2]:
        target_z = z - gap
        near = (
            (np.abs(v[:, 0] - x) < 1.5)
            & (np.abs(v[:, 1] - y) < 1.5)
            & (v[:, 2] > INNER_R + SHELL_T + 2)
            & (v[:, 2] < 350)
        )
        if not near.any():
            continue
        z_guard = float(v[near, 2].max())
        errs.append(z_guard - target_z)
    if not errs:
        return {"pass": False, "reason": "no overlap samples"}
    errs = np.array(errs)
    return {
        "n": int(len(errs)),
        "mean_err_mm": round(float(errs.mean()), 2),
        "p50_err_mm": round(float(np.median(errs)), 2),
        "p90_abs_err_mm": round(float(np.percentile(np.abs(errs), 90)), 2),
        "SOCK_GAP": gap,
        # Scan noise unreliable finer than ~8 mm (ref/reference.json); glove target <5
        "pass": bool(float(np.median(np.abs(errs))) < 2.0 and float(np.percentile(np.abs(errs), 90)) < 5.0),
    }


def export(parts: dict[str, Part] | None = None, tag: str = VERSION) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    parts = parts or build()
    tag_safe = tag.replace(".", "_")
    cz, R, phi = _c_arc_params()
    report = {
        "version": tag,
        "style": "circular_c_plus_obj_glove_sock",
        "params": {
            "INNER_R": INNER_R,
            "SHIELD_HALF_W": SHIELD_HALF_W,
            "FLANGE_DROP": FLANGE_DROP,
            "C_arc_R": round(R, 2),
            "SOCK_GAP": SOCK_GAP,
            "BRACE_X_SPAN": BRACE_X_SPAN,
            "glove_json": "ref/sections/brace_glove.json",
            "FWD_ARC": FWD_ARC,
            "AFT_ARC": AFT_ARC,
        },
        "pieces": {},
    }
    for name, part in parts.items():
        stem = OUT / f"guard_{name}_{tag_safe}"
        export_stl(part, f"{stem}.stl")
        export_step(part, f"{stem}.step")
        bb = part.bounding_box()
        report["pieces"][name] = {
            "stl": f"out/guard_{name}_{tag_safe}.stl",
            "step": f"out/guard_{name}_{tag_safe}.step",
            "volume_mm3": round(float(part.volume), 1),
            "volume_cm3": round(float(part.volume) / 1000.0, 2),
            "bbox_mm": {"size": [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)]},
            "solids": len(part.solids()),
        }
    asm = assemble(parts)
    export_stl(asm, str(OUT / f"guard_assembled_{tag_safe}.stl"))
    report["assembled_stl"] = f"out/guard_assembled_{tag_safe}.stl"
    (OUT / f"report_{tag_safe}.json").write_text(json.dumps(report, indent=2))
    (ROOT / "model" / f"report_{tag_safe}.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    # Ensure glove JSON exists
    if not GLOVE_JSON.exists():
        import subprocess
        import sys

        subprocess.check_call([sys.executable, str(ROOT / "model" / "extract_brace_glove.py")])
    print(f"building rear guard {VERSION} (C + OBJ glove sock) …")
    parts = build()
    for k, p in parts.items():
        bb = p.bounding_box()
        print(
            f"  {k}: vol={p.volume/1000:.1f} cm³  solids={len(p.solids())}  "
            f"bbox={bb.size.X:.0f}×{bb.size.Y:.0f}×{bb.size.Z:.0f}"
        )
    rep = export(parts)
    print(json.dumps(rep["pieces"], indent=2))
    for name in ("aft", "fwd"):
        print(name, "flange", flange_direction_check(OUT / f"guard_{name}_v0_6.stl"))
    print("C", c_profile_check(OUT / "guard_aft_v0_6.stl", -20))
    print("glove", glove_fit_check(OUT / "guard_aft_v0_6.stl"))
    print("done", VERSION)
