"""Brace-station clearance coupon plate for Amflow PR rear mudguard v0.1.

Four aft+fwd pairs (C1–C4) testing LAP_CLEARANCE / tie slots / SADDLE_GAP.
Embossed IDs. Flat plate layout for P1S.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from build123d import *

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "model"))
import rear_guard as rg  # noqa: E402

OUT = Path(__file__).resolve().parent / "out"
VERSION = "v0_1"

# Coupon variants: (id, lap_clr, tie_L, tie_W, saddle_gap)
VARIANTS = [
    ("C1", 0.10, 5.6, 2.0, 0.5),
    ("C2", 0.25, 6.0, 2.4, 0.8),  # v0.1 nominal
    ("C3", 0.40, 6.4, 2.8, 1.2),
    ("C4", 0.25, 6.0, 2.4, 1.2),  # saddle loose only
]

COUPON_ARC = rg.LAP_ALONG  # ± mm about brace
HALF_W = rg.WAIST_HALF_W
SHELL_T = rg.SHELL_T
INNER_R = rg.INNER_R
BRACE_R = rg.TYRE_R + rg.BRACE_TO_TYRE_SCAN
TIE_XS = rg.TIE_XS
BRACE_T = rg.BRACE_T
BRACE_H = rg.BRACE_H
BRACE_WIDTH = rg.BRACE_WIDTH
SADDLE_WALL = rg.SADDLE_WALL
SADDLE_FLANGE = rg.SADDLE_FLANGE


def _deg(arc_mm: float) -> float:
    return math.degrees(arc_mm / INNER_R)


def _label(text: str) -> Part:
    """Small raised ID block (no font dependency — block bars)."""
    with BuildPart() as lab:
        # three raised pips encoding C1..C4 via count; plus a bar length by index
        n = int(text[1])
        Box(6, 2, 0.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for i in range(n):
            with Locations((-2 + i * 2, 3, 0)):
                Box(1.2, 1.2, 0.6, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return lab.part


def _coupon_pair(lap_clr: float, tie_l: float, tie_w: float, saddle_gap: float) -> tuple[Part, Part]:
    a = _deg(COUPON_ARC)
    # --- fwd (lower) ---
    with BuildPart() as fwd:
        with BuildSketch(Plane.XZ):
            with Locations((0, INNER_R)):
                Rectangle(2 * HALF_W, SHELL_T, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=2 * a)
    fwd_p = fwd.part.rotate(Axis.X, -a)
    # tie slots
    with BuildPart() as fwd_slotted:
        insert(fwd_p)
        for x in TIE_XS:
            with Locations((x, 0, INNER_R + SHELL_T / 2)):
                Box(tie_l, tie_w, SHELL_T + 8, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
    fwd_p = fwd_slotted.part

    # --- aft (upper + mini saddle) ---
    r0 = INNER_R + SHELL_T + lap_clr
    thick = max(SHELL_T, BRACE_R - saddle_gap - r0)
    with BuildPart() as aft:
        with BuildSketch(Plane.XZ):
            with Locations((0, r0)):
                Rectangle(2 * HALF_W, thick, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=2 * a)
    aft_p = aft.part.rotate(Axis.X, -a)
    # mini saddle
    cavity_w = BRACE_WIDTH + 2 * saddle_gap
    cavity_t = BRACE_T + 2 * saddle_gap
    z_floor = BRACE_R - saddle_gap - SADDLE_WALL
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
                SADDLE_FLANGE + BRACE_H + saddle_gap,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
    with BuildPart() as aft_full:
        insert(aft_p)
        insert(sad.part)
        for x in TIE_XS:
            with Locations((x, 0, BRACE_R - 2)):
                Box(
                    tie_l,
                    tie_w,
                    20,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
    return aft_full.part, fwd_p


def build_plate() -> Part:
    """2×2 grid on a thin base — keeps plate ≤245 mm on P1S."""
    pitch_x = 100.0
    pitch_y = 95.0
    with BuildPart() as plate:
        Box(2 * pitch_x + 10, 2 * pitch_y + 10, 2, align=(Align.MIN, Align.MIN, Align.MAX))
        for i, (cid, lap, tl, tw, sg) in enumerate(VARIANTS):
            col, row = i % 2, i // 2
            x0 = 5 + col * pitch_x + pitch_x / 2
            y0 = 5 + row * pitch_y + pitch_y / 2
            aft, fwd = _coupon_pair(lap, tl, tw, sg)
            # park aft/fwd stacked in Y within the cell
            aft_m = aft.translate((x0, y0 - 22, -INNER_R + 4))
            fwd_m = fwd.translate((x0, y0 + 22, -INNER_R + 4))
            insert(aft_m)
            insert(fwd_m)
            insert(_label(cid).translate((x0, y0, 0.1)))
    return plate.part


def export() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    plate = build_plate()
    stem = OUT / f"coupon_plate_{VERSION}"
    export_stl(plate, f"{stem}.stl")
    export_step(plate, f"{stem}.step")
    bb = plate.bounding_box()
    rep = {
        "version": VERSION,
        "variants": [
            {"id": v[0], "LAP_CLEARANCE": v[1], "tie_L": v[2], "tie_W": v[3], "SADDLE_GAP": v[4]}
            for v in VARIANTS
        ],
        "bbox_mm": [round(bb.size.X, 2), round(bb.size.Y, 2), round(bb.size.Z, 2)],
        "volume_cm3": round(float(plate.volume) / 1000, 2),
        "solids": len(plate.solids()),
        "stl": str(stem.relative_to(ROOT)) + ".stl",
        "step": str(stem.relative_to(ROOT)) + ".step",
    }
    (OUT / f"coupon_plate_{VERSION}_report.json").write_text(json.dumps(rep, indent=2))
    return rep


if __name__ == "__main__":
    print("building coupon plate…")
    rep = export()
    print(json.dumps(rep, indent=2))
