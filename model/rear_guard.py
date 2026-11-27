"""Amflow PR Carbon rear mudguard — Sicomtb-style, 72D TPU. G3 model.

Part frame (mm), rebased from G2 scan pack:
  origin = tyre axle (SCAN circle fit)
  X = lateral (bike L→R), symmetric about X=0
  YZ = wheel plane; +Z toward brace at s=0; arc length along INNER_R

Pieces
  * AFT  — behind the brace over the tyre (~240 mm arc), upper lap + saddle
  * FWD  — toward lower linkage (~180 mm arc), lower lap
  * Join AT the brace: plain lap; three zip-tie slots through both (ties over brace)

Scan mesh is reference only — never booleaned or printed.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from build123d import *

VERSION = "v0.1"

# ============================== PARAMS ==============================
# --- tyre / clearance ---------------------------------------------------------------------------
TYRE_R = 302.0                 # SCAN  G3 circle fit on scan_clean midplane (rms ~2.9, n=725)
TYRE_WIDTH = 68.0              # CALIPER 2026-11-27 outside knob-to-knob (James; scan ~69.9)
BRACE_TO_TYRE_SCAN = 32.9      # SCAN  underside→crown at brace Z (ref/reference.json)
TYRE_CLEARANCE = 22.0          # EST   air gap tyre→inner skin (maximize under strength)
INNER_R = TYRE_R + TYRE_CLEARANCE  # derived  324.0 — shield tyre-facing radius
# --- shell / Sicomtb section --------------------------------------------------------------------
SHELL_T = 2.5                  # EST   72D TPU wall (fox-awl / LEGACY)
SIDEWALL_H = 28.0              # EST   deep Sicomtb sidewalls (photo)
RIDGE_H = 4.0                  # EST   central spine height above floor (toward axle)
RIDGE_HALF_W = 6.0             # EST
SHIELD_HALF_W = 45.0           # EST   90 mm overall (tyre 68 + spray margin)
WAIST_HALF_W = 36.0            # EST   narrower under brace
WAIST_BLEND_ARC = 40.0         # EST   arc mm to blend waist → full width
# --- coverage (arc at INNER_R) ------------------------------------------------------------------
FWD_ARC = 180.0                # CALIPER/BRIEF  toward lower linkage
AFT_ARC = 200.0                # BRIEF 240 trimmed — P1S bed (chord≈244≤245 @ OUTER); G4/G5
# --- brace saddle -------------------------------------------------------------------------------
BRACE_T = 10.0                 # PHOTO-EST  fore-aft at tie path (James about)
BRACE_H = 23.0                 # PHOTO-EST  tall (James about)
BRACE_WIDTH = 68.0             # SCAN  across stays
SADDLE_GAP = 0.8               # EST   clearance to brace faces
SADDLE_WALL = 2.5              # EST
SADDLE_FLANGE = 10.0           # EST   wrap up brace sides
# --- lap join at brace --------------------------------------------------------------------------
LAP_ALONG = 28.0               # EST   lap length along arc each side of brace centreline
LAP_CLEARANCE = 0.25           # EST   radial gap between aft (upper) and fwd (lower)
BOOL_MIN_SEP = 0.5             # RULE
# --- three zip ties through both pieces ---------------------------------------------------------
TIE_XS = (-24.0, 0.0, 24.0)    # EST   three ties across brace
TIE_SLOT_L = 6.0               # EST   along X (fox C2 / 4.8 mm tie)
TIE_SLOT_W = 2.4               # EST   along arc (1.3 mm tie)
TIE_SLOT_RADIAL = 14.0         # EST   cut through saddle + lap
# --- stay wings ---------------------------------------------------------------------------------
STAY_WING_ALONG = 30.0         # EST
STAY_WING_DROP = 6.0           # EST  kept above fwd lap (bottom ≥ INNER_R+SHELL_T+1)
STAY_WING_T = 2.5              # EST
STAY_HALF_GAP = 34.0           # SCAN/EST
# ====================================================================

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"


def _deg(arc_mm: float, radius: float = INNER_R) -> float:
    return math.degrees(arc_mm / radius)


def _u_sketch_on_xz(half_w: float) -> None:
    """Pending sketch on Plane.XZ: U-section with floor at Z=INNER_R, radial +Z out."""
    inner = half_w - SHELL_T
    with Locations((0, INNER_R)):
        Rectangle(2 * half_w, SHELL_T + SIDEWALL_H, align=(Align.CENTER, Align.MIN))
    with Locations((0, INNER_R + SHELL_T)):
        Rectangle(2 * inner, SIDEWALL_H + 1, align=(Align.CENTER, Align.MIN), mode=Mode.SUBTRACT)
    with Locations((0, INNER_R)):
        Rectangle(2 * RIDGE_HALF_W, RIDGE_H, align=(Align.CENTER, Align.MAX))


def _shield_solid(arc_start_deg: float, arc_end_deg: float, half_w: float) -> Part:
    """Revolve U-section about X. Part angles: θ=atan2(Y,Z); 0=+Z brace, +θ=+Y fwd.

    build123d +revolve/+rotate about +X both sweep +Z → −Y. A +span revolve covers
    θ∈[−span,0]; rotate(Axis.X, −hi) maps that onto [lo, hi].
    """
    lo = min(arc_start_deg, arc_end_deg)
    hi = max(arc_start_deg, arc_end_deg)
    span = hi - lo
    if span < 0.5:
        raise ValueError("arc too small")
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            _u_sketch_on_xz(half_w)
        revolve(axis=Axis.X, revolution_arc=span)
    return bp.part.rotate(Axis.X, -hi)


def _waist_cutter() -> Part:
    """Cut side notches near the brace to waist the shield (Sicomtb under-brace narrow)."""
    a = _deg(WAIST_BLEND_ARC)
    # Cover θ∈[−a,+a]: revolve 2a then rotate(−a)
    with BuildPart() as cut:
        with BuildSketch(Plane.XZ):
            for sign in (-1.0, 1.0):
                with Locations((sign * (WAIST_HALF_W + 20), INNER_R - 1)):
                    Rectangle(40, SIDEWALL_H + SHELL_T + 4, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=2 * a)
    return cut.part.rotate(Axis.X, -a)


def _saddle() -> Part:
    """Open channel under the brace (U along X), sitting radially outside the shield."""
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    cavity_w = BRACE_WIDTH + 2 * SADDLE_GAP
    cavity_t = BRACE_T + 2 * SADDLE_GAP
    cavity_h = BRACE_H + SADDLE_GAP
    outer_w = cavity_w + 2 * SADDLE_WALL
    outer_t = cavity_t + 2 * SADDLE_WALL
    # Local frame at brace: Y along brace thickness (arc), Z radial
    # Place box with its top (open) at brace_r - SADDLE_GAP
    z_floor = brace_r - SADDLE_GAP - SADDLE_WALL
    with BuildPart() as sad:
        with Locations((0, 0, z_floor)):
            Box(
                outer_w,
                outer_t,
                SADDLE_WALL + SADDLE_FLANGE,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        with Locations((0, 0, z_floor + SADDLE_WALL)):
            Box(
                cavity_w,
                cavity_t,
                SADDLE_FLANGE + cavity_h,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
    return sad.part


def _lap_band(upper: bool) -> Part:
    """Short revolved band at the brace for the lap joint."""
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
    return lap.part.rotate(Axis.X, -a)  # covers θ∈[−a, +a]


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
    """Wings hug seatstays; kept radially outside the fwd lap skin."""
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


def _aft_lap_shim() -> Part:
    """Radial step just aft of the lap so the UPPER lap fuses to the shield roof.

    Lives only in θ < −LAP (no fwd material), bridging INNER_R+SHELL_T up into the lap band.
    """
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


def build_aft() -> Part:
    # Full U only aft of the lap zone. Through ±LAP the aft piece is the *upper*
    # band only (_lap_band) so it clears the fwd lower skin by LAP_CLEARANCE.
    a0 = -_deg(AFT_ARC)
    a1 = -_deg(LAP_ALONG)
    shield = _shield_solid(a0, a1, SHIELD_HALF_W)
    try:
        waist = _waist_cutter()
        with BuildPart() as waisted:
            insert(shield)
            insert(waist, mode=Mode.SUBTRACT)
        shield = waisted.part
    except Exception:
        pass
    lap = _lap_band(upper=True)
    shim = _aft_lap_shim()
    sad = _saddle()
    wings = _stay_wings()
    with BuildPart() as aft:
        insert(shield)
        insert(shim)
        insert(lap)
        insert(sad)
        insert(wings)
    return _tie_slots(aft.part)


def _fwd_lap_shim() -> Part:
    """Join fwd shield to lower lap just forward of +LAP (no aft material there)."""
    span = _deg(12.0)
    lo = _deg(LAP_ALONG)
    hi = lo + span
    with BuildPart() as j:
        with BuildSketch(Plane.XZ):
            with Locations((0, INNER_R)):
                Rectangle(2 * WAIST_HALF_W, SHELL_T + 1.0, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=span)
    return j.part.rotate(Axis.X, -hi)


def build_fwd() -> Part:
    # Full U only forward of the lap zone; lower lap band covers ±LAP at INNER_R.
    a0 = _deg(LAP_ALONG)
    a1 = _deg(FWD_ARC)
    shield = _shield_solid(a0, a1, SHIELD_HALF_W)
    lap = _lap_band(upper=False)
    shim = _fwd_lap_shim()
    with BuildPart() as fwd:
        insert(shield)
        insert(shim)
        insert(lap)
    return _tie_slots(fwd.part)


def build() -> dict[str, Part]:
    return {"aft": build_aft(), "fwd": build_fwd()}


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
            "TYRE_WIDTH": TYRE_WIDTH,
            "BRACE_T": BRACE_T,
            "BRACE_H": BRACE_H,
            "SHELL_T": SHELL_T,
            "SHIELD_HALF_W": SHIELD_HALF_W,
        },
        "pieces": {},
    }
    for name, part in parts.items():
        stem = OUT / f"guard_{name}_{tag_safe}"
        export_stl(part, f"{stem}.stl")
        export_step(part, f"{stem}.step")
        # build123d 0.13 has no export_3mf — STL/STEP are the G3 candidates; G6 owns plate 3MF.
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
    (OUT / f"report_{tag_safe}.json").write_text(json.dumps(report, indent=2))
    (ROOT / "model" / f"report_{tag_safe}.json").write_text(json.dumps(report, indent=2))
    return report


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
    print("done", VERSION)
