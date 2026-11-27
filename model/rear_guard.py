"""Amflow PR Carbon rear mudguard — Sicomtb-style, 72D TPU. v0.4

Design intent (from Sicomtb product + on-bike refs):
  • Main body = *uniform* curved sheet along the tyre arc (shallow C).
  • All stability from a molded **brace sock** under the seatstay brace —
    a snug cradle that wraps the brace underside/sides; 3 zip ties over the
    brace pull the sock tight (no stay zip-ties required).
  • Soft edges, no box channel, no deep mid-arc sculpting.

Part frame: axle origin; +Z brace; +Y fwd/linkage; θ = atan2(Y, Z).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from build123d import *

VERSION = "v0.4"

# ============================== PARAMS ==============================
TYRE_R = 302.0                 # SCAN
TYRE_WIDTH = 68.0              # CALIPER
BRACE_TO_TYRE_SCAN = 32.9      # SCAN  underside→tyre crown
TYRE_CLEARANCE = 18.0          # EST  uniform gap under shell
INNER_R = TYRE_R + TYRE_CLEARANCE  # 320
# --- uniform tyre-arc shell (Sicomtb body) ------------------------------------------------------
SHELL_T = 2.4                  # EST  matches Sicomtb ~2.4 mm PP; we print 72D TPU
SHIELD_HALF_W = 40.0           # EST  constant half-width (uniform curve)
FLANGE_DROP = 12.0             # EST  modest side wrap — uniform, not deep sculpt
CROWN_BULGE = 2.0              # EST  tiny soft crown (not a ridge)
# --- coverage -----------------------------------------------------------------------------------
FWD_ARC = 180.0                # CALIPER/BRIEF
AFT_ARC = 200.0                # bed-safe
# --- brace sock (the molded mount — Sicomtb stability) ------------------------------------------
# Scan underside ≈ Z 334–336 across |X|≤35; Y contact ~±12 within probe band
BRACE_WIDTH = 70.0             # SCAN  ±35 mm underside
BRACE_T = 12.0                 # EST  fore-aft of brace bar at tie path
BRACE_H = 18.0                 # EST  wrap-up height of sock cheeks
BRACE_R_BOTTOM = TYRE_R + BRACE_TO_TYRE_SCAN  # 334.9 underside
SOCK_GAP = 0.6                 # EST  snug sock clearance (heli-tape friendly)
SOCK_WALL = 2.4                # EST
SOCK_LIP = 6.0                 # EST  lips that wrap onto brace sides
SOCK_ALONG = 36.0              # EST  sock length along tyre arc (fore+aft of brace)
# --- lap / ties (through both pieces, over brace) -----------------------------------------------
LAP_ALONG = 28.0               # EST
LAP_CLEARANCE = 0.30           # EST
TIE_XS = (-24.0, 0.0, 24.0)    # EST  three ties across brace
TIE_SLOT_L = 6.0
TIE_SLOT_W = 2.4
TIE_SLOT_RADIAL = 18.0
# ====================================================================

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "out"


def _deg(arc_mm: float, radius: float = INNER_R) -> float:
    return math.degrees(arc_mm / radius)


def _uniform_section_face() -> Face:
    """Shallow uniform C-section in XZ (Z = radial at θ=0)."""
    hw = SHIELD_HALF_W
    r_in = INNER_R
    r_out = INNER_R + SHELL_T
    r_crown = r_out + CROWN_BULGE
    r_tip = r_in - FLANGE_DROP
    pts_out = [
        Vector(-hw, r_tip + SHELL_T * 0.5),
        Vector(-hw * 0.7, r_out + CROWN_BULGE * 0.4),
        Vector(0.0, r_crown),
        Vector(hw * 0.7, r_out + CROWN_BULGE * 0.4),
        Vector(hw, r_tip + SHELL_T * 0.5),
    ]
    pts_in = [
        Vector(hw - SHELL_T * 0.3, r_tip),
        Vector(hw * 0.55, r_in),
        Vector(0.0, r_in),
        Vector(-hw * 0.55, r_in),
        Vector(-hw + SHELL_T * 0.3, r_tip),
    ]
    with BuildSketch(Plane.XZ) as sk:
        with BuildLine():
            Spline(*pts_out)
            Polyline(pts_out[-1], pts_in[0])
            Spline(*pts_in)
            Polyline(pts_in[-1], pts_out[0])
        make_face()
    return sk.sketch.faces()[0]


def _uniform_shield(theta0: float, theta1: float) -> Part:
    """Revolve the uniform C-section along the tyre arc [θ0, θ1]."""
    lo, hi = min(theta0, theta1), max(theta0, theta1)
    span = hi - lo
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            insert(_uniform_section_face())
        revolve(axis=Axis.X, revolution_arc=span)
    return bp.part.rotate(Axis.X, -hi)


def _brace_sock() -> Part:
    """Molded sock under the seatstay brace — Sicomtb stability.

    Floor follows the tyre arc (revolved pad) so the shell reads as one
    continuous curve; cheeks wrap up around the brace sides; open cavity
    nests the brace underside with SOCK_GAP. Zip ties over the brace pull
    this sock tight — that is the whole mount.
    """
    brace_r = BRACE_R_BOTTOM
    cav_w = BRACE_WIDTH + 2 * SOCK_GAP
    cav_t = BRACE_T + 2 * SOCK_GAP
    z_floor = brace_r - SOCK_GAP - SOCK_WALL
    outer_w = cav_w + 2 * SOCK_WALL + 2 * SOCK_LIP
    # Angular half-span of sock along tyre (~SOCK_ALONG/2 each side)
    half_a = _deg(SOCK_ALONG / 2, radius=brace_r)

    with BuildPart() as sock:
        # Arc-following floor pad (uniform curve continuity under the brace)
        with BuildSketch(Plane.XZ):
            with Locations((0, z_floor)):
                Rectangle(outer_w, SOCK_WALL + 1.0, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=2 * half_a)
        # Rotate so pad is centered on brace (θ=0)
        # current span [0, 2*half_a] → shift by -half_a
    floor = sock.part.rotate(Axis.X, -half_a)

    with BuildPart() as sock:
        insert(floor)
        # Raised cheeks / cradle walls wrapping brace sides (U open upward)
        wall_h = SOCK_WALL + BRACE_H + SOCK_LIP
        for sign in (-1.0, 1.0):
            x = sign * (cav_w / 2 + SOCK_WALL / 2)
            with Locations((x, 0, z_floor)):
                Box(
                    SOCK_WALL + SOCK_LIP,
                    cav_t + 2 * SOCK_WALL,
                    wall_h,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )
        # End walls (fore/aft of brace) — close the sock into a cradle
        for sign in (-1.0, 1.0):
            with Locations((0, sign * (cav_t / 2 + SOCK_WALL / 2), z_floor)):
                Box(
                    cav_w + 2 * SOCK_WALL,
                    SOCK_WALL,
                    wall_h * 0.85,
                    align=(Align.CENTER, Align.CENTER, Align.MIN),
                )
        # Soft molded look
        try:
            fillet(sock.edges().filter_by(Axis.Z), 3.0)
        except Exception:
            pass
        try:
            fillet(sock.edges().filter_by(Axis.Y), 4.0)
        except Exception:
            pass
        # Brace cavity — open upward
        with Locations((0, 0, z_floor + SOCK_WALL)):
            Box(
                cav_w,
                cav_t,
                BRACE_H + SOCK_LIP + 6.0,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        # Soften cavity rim
        try:
            fillet(
                sock.edges().filter_by(lambda e: abs(e.center().Z - (z_floor + SOCK_WALL)) < 1.5),
                1.5,
            )
        except Exception:
            pass

    return sock.part


def _lap_band(upper: bool) -> Part:
    """Nesting lap at the brace joint. Upper on aft, lower on fwd."""
    a = _deg(LAP_ALONG)
    brace_r = BRACE_R_BOTTOM
    if upper:
        r0 = INNER_R + SHELL_T + LAP_CLEARANCE
        thick = max(SHELL_T, brace_r - SOCK_GAP - r0)
        half_w = SHIELD_HALF_W - 4.0
        with BuildPart() as lap:
            with BuildSketch(Plane.XZ):
                with Locations((0, r0)):
                    Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
            revolve(axis=Axis.X, revolution_arc=2 * a)
        return lap.part.rotate(Axis.X, -a)
    else:
        r0 = INNER_R
        thick = SHELL_T
        half_w = SHIELD_HALF_W - 6.0
        extra = _deg(8.0)
        span = 2 * a + extra
        with BuildPart() as lap:
            with BuildSketch(Plane.XZ):
                with Locations((0, r0)):
                    Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
            revolve(axis=Axis.X, revolution_arc=span)
        return lap.part.rotate(Axis.X, -(a + extra))


def _upper_lap_clearance_cut() -> Part:
    a = _deg(LAP_ALONG + 2.0)
    brace_r = BRACE_R_BOTTOM
    r0 = INNER_R + SHELL_T + LAP_CLEARANCE * 0.5
    thick = brace_r - r0 + 2.0
    half_w = SHIELD_HALF_W
    with BuildPart() as cut:
        with BuildSketch(Plane.XZ):
            with Locations((0, r0)):
                Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=2 * a)
    return cut.part.rotate(Axis.X, -a)


def _tie_slots(target: Part) -> Part:
    brace_r = BRACE_R_BOTTOM
    with BuildPart() as cut:
        insert(target)
        for x in TIE_XS:
            with Locations((x, 0, brace_r - 1)):
                Box(
                    TIE_SLOT_L,
                    TIE_SLOT_W,
                    TIE_SLOT_RADIAL + 10,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
    return cut.part


def _bridge_shim(aft: bool) -> Part:
    """Short outer bridge from uniform shell into the sock / lap zone."""
    span = _deg(10.0)
    if aft:
        hi = -_deg(LAP_ALONG)
        with BuildPart() as j:
            with BuildSketch(Plane.XZ):
                with Locations((0, INNER_R + SHELL_T + LAP_CLEARANCE)):
                    Rectangle(
                        2 * (SHIELD_HALF_W - 4.0),
                        SHELL_T + CROWN_BULGE + 1.0,
                        align=(Align.CENTER, Align.MIN),
                    )
            revolve(axis=Axis.X, revolution_arc=span)
        return j.part.rotate(Axis.X, -(hi))
    else:
        lo = _deg(LAP_ALONG)
        with BuildPart() as j:
            with BuildSketch(Plane.XZ):
                with Locations((0, INNER_R)):
                    Rectangle(
                        2 * (SHIELD_HALF_W - 6.0),
                        SHELL_T + 1.0,
                        align=(Align.CENTER, Align.MIN),
                    )
            revolve(axis=Axis.X, revolution_arc=span)
        return j.part.rotate(Axis.X, -(lo + span))


def build_aft() -> Part:
    # Uniform shell stops short of lap; sock + upper lap own the brace zone
    a0 = -_deg(AFT_ARC)
    a1 = -_deg(LAP_ALONG + 6.0)
    shield = _uniform_shield(a0, a1)
    with BuildPart() as aft:
        insert(shield)
        insert(_bridge_shim(aft=True))
        insert(_lap_band(upper=True))
        insert(_brace_sock())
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
        "walls_toward_axle": bool(float(r_side.min()) < INNER_R - 4),
        "pass": bool(float(r_side.min()) < INNER_R - FLANGE_DROP * 0.4),
    }


def sock_fit_check(stl_path: Path) -> dict:
    """Confirm sock cavity sits under brace underside with wrap-up cheeks."""
    import numpy as np
    import trimesh

    m = trimesh.load(stl_path, force="mesh")
    v = np.asarray(m.vertices)
    # near brace: |Y| small, Z near brace
    near = (np.abs(v[:, 1]) < SOCK_ALONG / 2) & (np.abs(v[:, 0]) < BRACE_WIDTH / 2 + 8)
    z = v[near, 2] if near.any() else v[:, 2]
    return {
        "z_max_near_brace": round(float(z.max()), 2),
        "z_min_near_brace": round(float(z.min()), 2),
        "BRACE_R_BOTTOM": BRACE_R_BOTTOM,
        "wraps_above_underside": bool(float(z.max()) > BRACE_R_BOTTOM + BRACE_H * 0.4),
        "floor_below_underside": bool(float(z.min()) < BRACE_R_BOTTOM - SOCK_WALL * 0.5),
        "pass": bool(
            float(z.max()) > BRACE_R_BOTTOM + BRACE_H * 0.4
            and float(z.min()) < BRACE_R_BOTTOM - SOCK_WALL * 0.5
        ),
    }


def export(parts: dict[str, Part] | None = None, tag: str = VERSION) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    parts = parts or build()
    tag_safe = tag.replace(".", "_")
    report = {
        "version": tag,
        "style": "uniform_curve_plus_brace_sock",
        "params": {
            "INNER_R": INNER_R,
            "TYRE_CLEARANCE": TYRE_CLEARANCE,
            "SHIELD_HALF_W": SHIELD_HALF_W,
            "FLANGE_DROP": FLANGE_DROP,
            "BRACE_WIDTH": BRACE_WIDTH,
            "BRACE_T": BRACE_T,
            "BRACE_H": BRACE_H,
            "SOCK_GAP": SOCK_GAP,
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
    print(f"building rear guard {VERSION} (uniform curve + brace sock) …")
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
        print(name, "flange", flange_direction_check(OUT / f"guard_{name}_v0_4.stl"))
    print("sock", sock_fit_check(OUT / "guard_aft_v0_4.stl"))
    print("done", VERSION)
