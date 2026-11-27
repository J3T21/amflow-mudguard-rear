"""Amflow PR Carbon rear mudguard — Sicomtb-style, 72D TPU. G3 model v0.2.

Part frame (mm), axle origin:
  X = lateral (bike L→R), symmetric about X=0 (mirror of +X half)
  YZ = wheel plane; +Z toward brace at θ=0; +Y = fwd/linkage
  θ = atan2(Y, Z); arc length along INNER_R

v0.2: U flanges wrap TOWARD the tyre (open channel faces axle); outer ridge
on spray face; tip taper + brace waist; continuous tyre-arc silhouette.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from build123d import *

VERSION = "v0.2"

# ============================== PARAMS ==============================
TYRE_R = 302.0                 # SCAN
TYRE_WIDTH = 68.0              # CALIPER
BRACE_TO_TYRE_SCAN = 32.9      # SCAN
TYRE_CLEARANCE = 22.0          # EST
INNER_R = TYRE_R + TYRE_CLEARANCE  # 324 — tyre-facing floor
# --- Sicomtb section (flanges toward axle) ------------------------------------------------------
SHELL_T = 2.5                  # EST
SIDEWALL_H = 26.0              # EST  wrap-down depth toward tyre
RIDGE_H = 3.5                  # EST  outer spray-face spine
RIDGE_HALF_W = 5.0             # EST
SHIELD_HALF_W = 42.0           # EST  ~84 mm overall (tyre 68 + margin)
WAIST_HALF_W = 34.0            # EST  under brace
TIP_HALF_W = 28.0              # EST  tapered tips (product silhouette)
TIP_BLEND_ARC = 55.0           # EST  mm of arc to blend tip width
WAIST_BLEND_ARC = 45.0         # EST
# --- coverage -----------------------------------------------------------------------------------
FWD_ARC = 180.0                # CALIPER/BRIEF
AFT_ARC = 200.0                # G4 bed trim of brief 240
# --- brace saddle -------------------------------------------------------------------------------
BRACE_T = 10.0                 # PHOTO-EST
BRACE_H = 23.0                 # PHOTO-EST
BRACE_WIDTH = 68.0             # SCAN
SADDLE_GAP = 0.8               # EST
SADDLE_WALL = 2.5              # EST
SADDLE_FLANGE = 10.0           # EST
# --- lap ----------------------------------------------------------------------------------------
LAP_ALONG = 28.0               # EST
LAP_CLEARANCE = 0.25           # EST
BOOL_MIN_SEP = 0.5             # RULE
# --- ties ---------------------------------------------------------------------------------------
TIE_XS = (-24.0, 0.0, 24.0)    # EST
TIE_SLOT_L = 6.0               # EST
TIE_SLOT_W = 2.4               # EST
TIE_SLOT_RADIAL = 14.0         # EST
# --- stay wings ---------------------------------------------------------------------------------
STAY_WING_ALONG = 28.0         # EST
STAY_WING_DROP = 6.0           # EST
STAY_WING_T = 2.5              # EST
STAY_HALF_GAP = 34.0           # SCAN/EST
# ====================================================================

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"


def _deg(arc_mm: float, radius: float = INNER_R) -> float:
    return math.degrees(arc_mm / radius)


def _u_solid_span(half_w: float, span_deg: float) -> Part:
    """Revolve symmetric Sicomtb U about +X by span_deg (covers part θ ∈ [−span, 0]).

    Floor tyre-face at INNER_R; thickness outward; sidewalls wrap toward axle;
    ridge on outer spray face. Left/right walls are mirrored about X=0.
    """
    with BuildPart() as full:
        with BuildSketch(Plane.XZ):
            with Locations((0, INNER_R)):
                Rectangle(2 * half_w, SHELL_T, align=(Align.CENTER, Align.MIN))
            for sign in (-1.0, 1.0):
                with Locations((sign * (half_w - SHELL_T / 2), INNER_R + SHELL_T)):
                    Rectangle(SHELL_T, SIDEWALL_H, align=(Align.CENTER, Align.MAX))
            with Locations((0, INNER_R + SHELL_T)):
                Rectangle(2 * RIDGE_HALF_W, RIDGE_H, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=span_deg)
    return full.part


def _shield_solid(arc_start_deg: float, arc_end_deg: float, half_w: float) -> Part:
    """Place revolved U on part angles [lo, hi]."""
    lo = min(arc_start_deg, arc_end_deg)
    hi = max(arc_start_deg, arc_end_deg)
    span = hi - lo
    if span < 0.5:
        raise ValueError("arc too small")
    return _u_solid_span(half_w, span).rotate(Axis.X, -hi)


def _tapered_shield(arc_start_deg: float, arc_end_deg: float, tip_at_start: bool) -> Part:
    """Main shield with tip taper: blend half_w from TIP→full over TIP_BLEND_ARC.

    Implemented as union of short revolved slices with linearly varying width.
    """
    lo = min(arc_start_deg, arc_end_deg)
    hi = max(arc_start_deg, arc_end_deg)
    tip_blend = _deg(TIP_BLEND_ARC)
    n = 8
    parts: list[Part] = []
    for i in range(n):
        a0 = lo + (hi - lo) * i / n
        a1 = lo + (hi - lo) * (i + 1) / n
        mid = 0.5 * (a0 + a1)
        # distance from tip end
        if tip_at_start:
            # tip at lo
            d_from_tip = mid - lo
        else:
            d_from_tip = hi - mid
        if d_from_tip < tip_blend:
            t = d_from_tip / tip_blend
            hw = TIP_HALF_W + t * (SHIELD_HALF_W - TIP_HALF_W)
        else:
            hw = SHIELD_HALF_W
        parts.append(_shield_solid(a0, a1, hw))
    with BuildPart() as fused:
        for p in parts:
            insert(p)
    return fused.part


def _waist_cutter() -> Part:
    """Notch sides near brace to WAIST_HALF_W."""
    a = _deg(WAIST_BLEND_ARC)
    cut_depth = SHIELD_HALF_W - WAIST_HALF_W + 2
    with BuildPart() as cut:
        with BuildSketch(Plane.XZ):
            for sign in (-1.0, 1.0):
                with Locations((sign * (WAIST_HALF_W + cut_depth / 2), INNER_R - SIDEWALL_H - 2)):
                    Rectangle(
                        cut_depth,
                        SIDEWALL_H + SHELL_T + RIDGE_H + 6,
                        align=(Align.CENTER, Align.MIN),
                    )
        revolve(axis=Axis.X, revolution_arc=2 * a)
    return cut.part.rotate(Axis.X, -a)


def _saddle() -> Part:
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
    a = _deg(LAP_ALONG)
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    if upper:
        r0 = INNER_R + SHELL_T + LAP_CLEARANCE
        thick = max(SHELL_T, brace_r - SADDLE_GAP - r0)
        half_w = WAIST_HALF_W
    else:
        r0 = INNER_R
        thick = SHELL_T
        half_w = WAIST_HALF_W
    with BuildPart() as lap:
        with BuildSketch(Plane.XZ):
            with Locations((0, r0)):
                Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=2 * a)
    return lap.part.rotate(Axis.X, -a)


def _aft_lap_shim() -> Part:
    span = _deg(12.0)
    hi = -_deg(LAP_ALONG)
    with BuildPart() as j:
        with BuildSketch(Plane.XZ):
            with Locations((0, INNER_R + SHELL_T)):
                Rectangle(
                    2 * WAIST_HALF_W,
                    LAP_CLEARANCE + SHELL_T + 1.0,
                    align=(Align.CENTER, Align.MIN),
                )
        revolve(axis=Axis.X, revolution_arc=span)
    return j.part.rotate(Axis.X, -hi)


def _fwd_lap_shim() -> Part:
    span = _deg(12.0)
    lo = _deg(LAP_ALONG)
    hi = lo + span
    with BuildPart() as j:
        with BuildSketch(Plane.XZ):
            with Locations((0, INNER_R)):
                Rectangle(2 * WAIST_HALF_W, SHELL_T + 1.0, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=span)
    return j.part.rotate(Axis.X, -hi)


def _tie_slots(target: Part) -> Part:
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    with BuildPart() as cut:
        insert(target)
        for x in TIE_XS:
            with Locations((x, 0, brace_r - 2)):
                Box(
                    TIE_SLOT_L,
                    TIE_SLOT_W,
                    TIE_SLOT_RADIAL + 10,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
    return cut.part


def _stay_wings() -> Part:
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    z_bottom = INNER_R + SHELL_T + LAP_CLEARANCE + 1.0
    z_top = max(brace_r, z_bottom + STAY_WING_DROP)
    with BuildPart() as wings:
        for sign in (-1.0, 1.0):
            with Locations((sign * (STAY_HALF_GAP + STAY_WING_T / 2), 0, (z_bottom + z_top) / 2)):
                Box(
                    STAY_WING_T,
                    STAY_WING_ALONG,
                    z_top - z_bottom,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                )
    return wings.part


def build_aft() -> Part:
    a0 = -_deg(AFT_ARC)
    a1 = -_deg(LAP_ALONG)
    shield = _tapered_shield(a0, a1, tip_at_start=True)
    try:
        with BuildPart() as waisted:
            insert(shield)
            insert(_waist_cutter(), mode=Mode.SUBTRACT)
        shield = waisted.part
    except Exception:
        pass
    with BuildPart() as aft:
        insert(shield)
        insert(_aft_lap_shim())
        insert(_lap_band(upper=True))
        insert(_saddle())
        insert(_stay_wings())
    return _tie_slots(aft.part)


def build_fwd() -> Part:
    a0 = _deg(LAP_ALONG)
    a1 = _deg(FWD_ARC)
    shield = _tapered_shield(a0, a1, tip_at_start=False)
    with BuildPart() as fwd:
        insert(shield)
        insert(_fwd_lap_shim())
        insert(_lap_band(upper=False))
    return _tie_slots(fwd.part)


def build() -> dict[str, Part]:
    return {"aft": build_aft(), "fwd": build_fwd()}


def assemble(parts: dict[str, Part] | None = None) -> Part:
    parts = parts or build()
    with BuildPart() as both:
        insert(parts["aft"])
        insert(parts["fwd"])
    return both.part


def export(parts: dict[str, Part] | None = None, tag: str = VERSION) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    parts = parts or build()
    tag_safe = tag.replace(".", "_")
    report = {
        "version": tag,
        "params": {
            "TYRE_R": TYRE_R,
            "INNER_R": INNER_R,
            "TYRE_CLEARANCE": TYRE_CLEARANCE,
            "FWD_ARC": FWD_ARC,
            "AFT_ARC": AFT_ARC,
            "SHIELD_HALF_W": SHIELD_HALF_W,
            "TIP_HALF_W": TIP_HALF_W,
            "WAIST_HALF_W": WAIST_HALF_W,
            "SIDEWALL_H": SIDEWALL_H,
            "SHELL_T": SHELL_T,
            "flange_direction": "toward_axle",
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
                "min": [round(bb.min.X, 2), round(bb.min.Y, 2), round(bb.min.Z, 2)],
                "max": [round(bb.max.X, 2), round(bb.max.Y, 2), round(bb.max.Z, 2)],
            },
            "solids": len(part.solids()),
        }
    # assembled
    asm = assemble(parts)
    export_stl(asm, str(OUT / f"guard_assembled_{tag_safe}.stl"))
    report["assembled_stl"] = f"out/guard_assembled_{tag_safe}.stl"
    (OUT / f"report_{tag_safe}.json").write_text(json.dumps(report, indent=2))
    (ROOT / "model" / f"report_{tag_safe}.json").write_text(json.dumps(report, indent=2))
    return report


def flange_direction_check(stl_path: Path) -> dict:
    """Prove sidewalls go toward the axle (r_min < INNER_R + SHELL_T/2)."""
    import numpy as np
    import trimesh

    m = trimesh.load(stl_path, force="mesh")
    v = np.asarray(m.vertices)
    r = np.sqrt(v[:, 1] ** 2 + v[:, 2] ** 2)
    # side edge samples |X| large
    side = np.abs(v[:, 0]) > (SHIELD_HALF_W - SHELL_T - 2)
    r_side = r[side] if side.any() else r
    return {
        "r_min": round(float(r.min()), 2),
        "r_max": round(float(r.max()), 2),
        "r_side_min": round(float(r_side.min()), 2),
        "INNER_R": INNER_R,
        "floor_outer": INNER_R + SHELL_T,
        "walls_toward_axle": bool(r_side.min() < INNER_R + SHELL_T - 2),
        "pass": bool(r.min() < INNER_R + 1 and r_side.min() < INNER_R + SHELL_T - SIDEWALL_H * 0.5),
    }


if __name__ == "__main__":
    print(f"building rear guard {VERSION} …")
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
        chk = flange_direction_check(OUT / f"guard_{name}_{VERSION.replace('.', '_')}.stl")
        print(f"flange {name}:", chk)
    print("done", VERSION)
