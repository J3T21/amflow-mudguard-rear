"""Brace-station clearance coupon plate for Amflow PR rear mudguard v0.1.

Compact flat strip coupons — four aft+fwd pairs (C1–C4) for LAP_CLEARANCE,
tie slots, and SADDLE_GAP. Minimal runner base. Target: ≤245 bed, short print.
"""
from __future__ import annotations

import json
from pathlib import Path

from build123d import *

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).resolve().parent / "out"
VERSION = "v0_1"

VARIANTS = [
    ("C1", 0.10, 5.6, 2.0, 0.5),
    ("C2", 0.25, 6.0, 2.4, 0.8),  # v0.1 nominal
    ("C3", 0.40, 6.4, 2.8, 1.2),
    ("C4", 0.25, 6.0, 2.4, 1.2),
]

STRIP_X = 72.0
STRIP_Y = 32.0
SHELL_T = 2.5
BRACE_T = 10.0
BRACE_H = 12.0          # shortened coupon saddle (full brace height not needed)
BRACE_WIDTH = 40.0      # half-width coupon saddle (still covers centre + one side tie)
SADDLE_WALL = 2.5
SADDLE_FLANGE = 6.0
TIE_XS = (-24.0, 0.0, 24.0)  # three slots still on strip


def _label(n: int) -> Part:
    with BuildPart() as lab:
        Box(5, 1.6, 0.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for i in range(n):
            with Locations((-1.8 + i * 1.8, 2.4, 0)):
                Box(1.0, 1.0, 0.5, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return lab.part


def _fwd_strip(tie_l: float, tie_w: float) -> Part:
    with BuildPart() as p:
        Box(STRIP_X, STRIP_Y, SHELL_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
        for x in TIE_XS:
            with Locations((x, 0, SHELL_T / 2)):
                Box(tie_l, tie_w, SHELL_T + 4, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
    return p.part


def _aft_strip(lap_clr: float, tie_l: float, tie_w: float, saddle_gap: float) -> Part:
    _ = lap_clr
    with BuildPart() as p:
        Box(STRIP_X * 0.92, STRIP_Y, SHELL_T, align=(Align.CENTER, Align.CENTER, Align.MIN))
        cavity_w = BRACE_WIDTH + 2 * saddle_gap
        cavity_t = BRACE_T + 2 * saddle_gap
        with Locations((0, 0, SHELL_T)):
            Box(
                cavity_w + 2 * SADDLE_WALL,
                cavity_t + 2 * SADDLE_WALL,
                SADDLE_WALL + SADDLE_FLANGE,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
            )
        with Locations((0, 0, SHELL_T + SADDLE_WALL)):
            Box(
                cavity_w,
                cavity_t,
                SADDLE_FLANGE + BRACE_H + saddle_gap,
                align=(Align.CENTER, Align.CENTER, Align.MIN),
                mode=Mode.SUBTRACT,
            )
        for x in TIE_XS:
            with Locations((x, 0, SHELL_T / 2)):
                Box(tie_l, tie_w, 30, align=(Align.CENTER, Align.CENTER, Align.CENTER), mode=Mode.SUBTRACT)
    return p.part


def build_plate() -> Part:
    """2×2 cells; thin runners only (no full slab)."""
    pitch_x = 95.0
    pitch_y = 85.0
    with BuildPart() as plate:
        for i, (cid, lap, tl, tw, sg) in enumerate(VARIANTS):
            col, row = i % 2, i // 2
            x0 = col * pitch_x
            y0 = row * pitch_y
            fwd = _fwd_strip(tl, tw).translate((x0 - 18, y0, 0))
            aft = _aft_strip(lap, tl, tw, sg).translate((x0 + 18, y0, 0))
            insert(fwd)
            insert(aft)
            insert(_label(int(cid[1])).translate((x0, y0 + 22, 0)))
            # thin runner connecting the pair + label
            with Locations((x0, y0, 0)):
                Box(55, 1.2, 0.8, align=(Align.CENTER, Align.CENTER, Align.MIN))
            with Locations((x0, y0 + 11, 0)):
                Box(1.2, 22, 0.8, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return plate.part


def export() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    plate = build_plate()
    # Origin at min corner, Z=0 for slicer
    bb = plate.bounding_box()
    plate = plate.translate((-bb.min.X, -bb.min.Y, -bb.min.Z))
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
        "note": "Flat strip coupons on thin runners; feeler-check LAP_CLEARANCE when stacking",
    }
    (OUT / f"coupon_plate_{VERSION}_report.json").write_text(json.dumps(rep, indent=2))
    return rep


if __name__ == "__main__":
    print("building coupon plate…")
    print(json.dumps(export(), indent=2))
