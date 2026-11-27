"""Amflow PR Carbon rear mudguard — Sicomtb-style, 72D TPU. v0.3

Organic curved shell molded to tyre + brace (not a box channel):
rounded crown, deep soft flanges wrapping the tyre sides, tip taper,
waist under brace. Lofted along the tyre arc.

Part frame: axle origin; +Z brace; +Y fwd/linkage; θ=atan2(Y,Z).
Symmetric about X=0.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from build123d import *

VERSION = "v0.3"

# ============================== PARAMS ==============================
TYRE_R = 302.0                 # SCAN
TYRE_WIDTH = 68.0              # CALIPER
BRACE_TO_TYRE_SCAN = 32.9      # SCAN
TYRE_CLEARANCE = 16.0          # EST  molded gap (tighter than v0.2's 22)
INNER_R = TYRE_R + TYRE_CLEARANCE  # 318 — tyre-facing crown
# --- organic section (Sicomtb curved sheet) -----------------------------------------------------
SHELL_T = 2.4                  # EST
CROWN_RISE = 8.0               # EST  outer crown bulge above sidewall springline
FLANGE_DROP = 26.0             # EST  sidewall tip below crown inner (wraps tyre)
SHIELD_HALF_W = 44.0           # EST  mid-arc half-width (wraps tyre)
WAIST_HALF_W = 30.0            # EST  under brace (molded to stays)
TIP_HALF_W = 24.0              # EST  tapered tips (still soft, not pencil)
# --- coverage -----------------------------------------------------------------------------------
FWD_ARC = 180.0                # CALIPER/BRIEF
AFT_ARC = 200.0                # bed-safe
N_LOFT = 13                    # loft stations along each piece
# --- brace saddle -------------------------------------------------------------------------------
BRACE_T = 10.0                 # PHOTO-EST
BRACE_H = 23.0                 # PHOTO-EST
BRACE_WIDTH = 68.0             # SCAN
SADDLE_GAP = 1.0               # EST
SADDLE_WALL = 2.4              # EST
SADDLE_FLANGE = 12.0           # EST
# --- lap / ties ---------------------------------------------------------------------------------
LAP_ALONG = 28.0               # EST
LAP_CLEARANCE = 0.30           # EST
TIE_XS = (-22.0, 0.0, 22.0)    # EST
TIE_SLOT_L = 6.0
TIE_SLOT_W = 2.4
TIE_SLOT_RADIAL = 16.0
# --- stay wings (molded hug) --------------------------------------------------------------------
STAY_WING_ALONG = 32.0
STAY_WING_DROP = 10.0
STAY_WING_T = 2.4
STAY_HALF_GAP = 31.0
# ====================================================================

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"


def _deg(arc_mm: float, radius: float = INNER_R) -> float:
    return math.degrees(arc_mm / radius)


def _half_w_at(theta_deg: float) -> float:
    """Smooth half-width: quick rise to full wrap, waist only near brace, soft tip."""
    tip_aft = -_deg(AFT_ARC)
    tip_fwd = _deg(FWD_ARC)
    if theta_deg < 0:
        t = (theta_deg - tip_aft) / max(1e-6, (0.0 - tip_aft))  # 0 tip → 1 brace
        t = min(1.0, max(0.0, t))
        # Reach full shield width by ~25% from tip, hold, then waist last 20%
        if t < 0.25:
            u = t / 0.25
            # ease-out
            u = 1.0 - (1.0 - u) ** 2
            hw = TIP_HALF_W + u * (SHIELD_HALF_W - TIP_HALF_W)
        elif t < 0.80:
            hw = SHIELD_HALF_W
        else:
            u = (t - 0.80) / 0.20
            hw = SHIELD_HALF_W + u * (WAIST_HALF_W - SHIELD_HALF_W)
        return hw
    t = theta_deg / tip_fwd  # 0 brace → 1 tip
    t = min(1.0, max(0.0, t))
    if t < 0.20:
        u = 1.0 - t / 0.20
        hw = SHIELD_HALF_W + u * (WAIST_HALF_W - SHIELD_HALF_W)
    elif t < 0.75:
        hw = SHIELD_HALF_W
    else:
        u = (t - 0.75) / 0.25
        u = u * u  # ease-in taper
        hw = SHIELD_HALF_W + u * (TIP_HALF_W - SHIELD_HALF_W)
    return hw


def _section_face_xz(half_w: float) -> Face:
    """Closed organic Sicomtb section in XZ (Z = radial from axle at θ=0).

    Continuous C-curve: deep flanges wrap toward the axle; soft crown;
    tyre face at INNER_R through the crown, dropping at the tips.
    """
    hw = half_w
    r_in = INNER_R
    r_out = INNER_R + SHELL_T
    r_crown = r_out + CROWN_RISE
    r_tip = r_in - FLANGE_DROP
    # Soft outer spray path L→R (wraps tyre)
    pts_out = [
        Vector(-hw, r_tip + SHELL_T * 0.4),
        Vector(-hw * 0.78, r_tip + FLANGE_DROP * 0.35 + SHELL_T),
        Vector(-hw * 0.45, r_out + CROWN_RISE * 0.45),
        Vector(0.0, r_crown),
        Vector(hw * 0.45, r_out + CROWN_RISE * 0.45),
        Vector(hw * 0.78, r_tip + FLANGE_DROP * 0.35 + SHELL_T),
        Vector(hw, r_tip + SHELL_T * 0.4),
    ]
    # Inner tyre path R→L (tips farther toward axle than crown)
    pts_in = [
        Vector(hw - SHELL_T * 0.35, r_tip),
        Vector(hw * 0.72, r_tip + FLANGE_DROP * 0.30),
        Vector(hw * 0.40, r_in),
        Vector(0.0, r_in),
        Vector(-hw * 0.40, r_in),
        Vector(-hw * 0.72, r_tip + FLANGE_DROP * 0.30),
        Vector(-hw + SHELL_T * 0.35, r_tip),
    ]
    with BuildSketch(Plane.XZ) as sk:
        with BuildLine():
            Spline(*pts_out)
            Polyline(pts_out[-1], pts_in[0])
            Spline(*pts_in)
            Polyline(pts_in[-1], pts_out[0])
        make_face()
    faces = sk.sketch.faces()
    if not faces:
        raise RuntimeError(f"empty organic section hw={half_w}")
    return faces[0]


def _loft_shield(theta0: float, theta1: float, n: int = N_LOFT) -> Part:
    """Loft organic XZ sections, each rotated about Axis.X to its θ."""
    lo, hi = min(theta0, theta1), max(theta0, theta1)
    sections: list[Face] = []
    for i in range(n):
        t = i / (n - 1)
        th = lo + t * (hi - lo)
        hw = _half_w_at(th)
        face = _section_face_xz(hw)
        # Sketch at θ=0 (Z radial). Part frame: (Y,Z)=(R sin θ, R cos θ)
        # ⇒ rotate about X by −θ (OCCT: Y'=-R sin α with α=−θ).
        sections.append(face.rotate(Axis.X, -th))
    with BuildPart() as bp:
        loft(sections)
    return bp.part


def _saddle() -> Part:
    """Molded open channel under brace — rounded outer, hugs brace width."""
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    cavity_w = BRACE_WIDTH + 2 * SADDLE_GAP
    cavity_t = BRACE_T + 2 * SADDLE_GAP
    z_floor = brace_r - SADDLE_GAP - SADDLE_WALL
    with BuildPart() as sad:
        with Locations((0, 0, z_floor)):
            Box(
                cavity_w + 2 * SADDLE_WALL,
                cavity_t + 2 * SADDLE_WALL,
                SADDLE_WALL + SADDLE_FLANGE,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        try:
            fillet(sad.edges().filter_by(Axis.Y), 4.0)
        except Exception:
            pass
        with Locations((0, 0, z_floor + SADDLE_WALL)):
            Box(
                cavity_w,
                cavity_t,
                SADDLE_FLANGE + BRACE_H + SADDLE_GAP,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
    return sad.part


def _lap_band(upper: bool) -> Part:
    """Nesting lap around the brace. Upper on aft, lower on fwd.

    Lower lap is extended slightly forward of +LAP so it volume-overlaps the
    fwd organic loft start (fuse to 1 solid) without entering the aft shield.
    """
    a = _deg(LAP_ALONG)
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    if upper:
        r0 = INNER_R + SHELL_T + LAP_CLEARANCE
        thick = max(SHELL_T, brace_r - SADDLE_GAP - r0)
        half_w = WAIST_HALF_W + 2.0
        # Symmetric about brace: θ ∈ [−LAP, +LAP]
        with BuildPart() as lap:
            with BuildSketch(Plane.XZ):
                with Locations((0, r0)):
                    Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
            revolve(axis=Axis.X, revolution_arc=2 * a)
        return lap.part.rotate(Axis.X, -a)
    else:
        r0 = INNER_R
        thick = SHELL_T
        half_w = WAIST_HALF_W
        # θ ∈ [−LAP, +LAP+10 mm arc] — extra forward bite fuses to loft
        extra = _deg(10.0)
        span = 2 * a + extra
        with BuildPart() as lap:
            with BuildSketch(Plane.XZ):
                with Locations((0, r0)):
                    Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
            revolve(axis=Axis.X, revolution_arc=span)
        return lap.part.rotate(Axis.X, -(a + extra))


def _aft_shim() -> Part:
    """Bridge from organic shield end into the upper lap (outer radial only)."""
    # Cover from shield end (−LAP−8 mm arc) to −LAP so union fuses to 1 solid
    span = _deg(14.0)
    end = -_deg(LAP_ALONG)  # toward brace
    start = end - span       # toward aft tip
    with BuildPart() as j:
        with BuildSketch(Plane.XZ):
            with Locations((0, INNER_R + SHELL_T + LAP_CLEARANCE)):
                Rectangle(
                    2 * (WAIST_HALF_W + 2.0),
                    SHELL_T + CROWN_RISE + 1.0,
                    align=(Align.CENTER, Align.MIN),
                )
        revolve(axis=Axis.X, revolution_arc=span)
    # revolve 0..span then rotate so band sits at [start, end] in θ
    return j.part.rotate(Axis.X, -end)


def _fwd_shim() -> Part:
    """Bridge from lower lap into the organic fwd shield."""
    span = _deg(14.0)
    start = _deg(LAP_ALONG)
    with BuildPart() as j:
        with BuildSketch(Plane.XZ):
            with Locations((0, INNER_R)):
                Rectangle(2 * WAIST_HALF_W, SHELL_T + CROWN_RISE * 0.5, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=span)
    return j.part.rotate(Axis.X, -(start + span))


def _tie_slots(target: Part) -> Part:
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    with BuildPart() as cut:
        insert(target)
        for x in TIE_XS:
            with Locations((x, 0, brace_r - 2)):
                Box(
                    TIE_SLOT_L,
                    TIE_SLOT_W,
                    TIE_SLOT_RADIAL + 12,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
    return cut.part


def _stay_wings() -> Part:
    """Soft stay-hugging wings under the brace saddle."""
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    z_bottom = INNER_R + SHELL_T + LAP_CLEARANCE + 1.0
    z_top = max(brace_r - 2, z_bottom + STAY_WING_DROP)
    with BuildPart() as wings:
        for sign in (-1.0, 1.0):
            with Locations((sign * (STAY_HALF_GAP + STAY_WING_T / 2), 0, (z_bottom + z_top) / 2)):
                Box(
                    STAY_WING_T,
                    STAY_WING_ALONG,
                    z_top - z_bottom,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                )
        try:
            fillet(wings.edges(), 1.2)
        except Exception:
            pass
    return wings.part


def build_aft() -> Part:
    # Stop shield short of the lap zone so only the upper lap overlaps the fwd piece
    a0 = -_deg(AFT_ARC)
    a1 = -_deg(LAP_ALONG + 8.0)
    shield = _loft_shield(a0, a1)
    with BuildPart() as aft:
        insert(shield)
        insert(_aft_shim())
        insert(_lap_band(upper=True))
        insert(_saddle())
        insert(_stay_wings())
    return _tie_slots(aft.part)


def _upper_lap_clearance_cut() -> Part:
    """Oversized upper-lap envelope — subtracted from fwd so pieces nest."""
    a = _deg(LAP_ALONG + 2.0)
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    r0 = INNER_R + SHELL_T + LAP_CLEARANCE * 0.5  # leave designed gap
    thick = brace_r - r0 + 2.0
    half_w = WAIST_HALF_W + 4.0
    with BuildPart() as cut:
        with BuildSketch(Plane.XZ):
            with Locations((0, r0)):
                Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=2 * a)
    return cut.part.rotate(Axis.X, -a)


def build_fwd() -> Part:
    # Loft starts at +LAP; lower lap extends past +LAP to fuse (see _lap_band)
    a0 = _deg(LAP_ALONG)
    a1 = _deg(FWD_ARC)
    shield = _loft_shield(a0, a1)
    with BuildPart() as fwd:
        insert(_lap_band(upper=False))
        insert(shield)
        # Carve out space for the aft upper lap (radial nest)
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
    import numpy as np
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
        "walls_toward_axle": bool(float(r_side.min()) < INNER_R - 8),
        "pass": bool(float(r_side.min()) < INNER_R - FLANGE_DROP * 0.4),
    }


def export(parts: dict[str, Part] | None = None, tag: str = VERSION) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    parts = parts or build()
    tag_safe = tag.replace(".", "_")
    report = {
        "version": tag,
        "style": "organic_loft_sicomtb",
        "params": {
            "INNER_R": INNER_R,
            "TYRE_CLEARANCE": TYRE_CLEARANCE,
            "CROWN_RISE": CROWN_RISE,
            "FLANGE_DROP": FLANGE_DROP,
            "SHIELD_HALF_W": SHIELD_HALF_W,
            "WAIST_HALF_W": WAIST_HALF_W,
            "TIP_HALF_W": TIP_HALF_W,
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
            "bbox_mm": {
                "size": [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)],
            },
            "solids": len(part.solids()),
        }
    asm = assemble(parts)
    export_stl(asm, str(OUT / f"guard_assembled_{tag_safe}.stl"))
    report["assembled_stl"] = f"out/guard_assembled_{tag_safe}.stl"
    (OUT / f"report_{tag_safe}.json").write_text(json.dumps(report, indent=2))
    (ROOT / "model" / f"report_{tag_safe}.json").write_text(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    print(f"building rear guard {VERSION} (organic loft) …")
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
        print(name, flange_direction_check(OUT / f"guard_{name}_v0_3.stl"))
    print("done", VERSION)
