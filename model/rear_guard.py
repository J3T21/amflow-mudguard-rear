"""Amflow PR Carbon rear mudguard — Sicomtb-style, 72D TPU. v0.5

• Shell = continuous circular-arc **C** (one curve tip→tip, no flat/M).
• Brace sock = curved cradle lofted along the scan brace underside
  (round tube path), open upward; zip ties over the brace pull it tight.

Part frame: axle origin; +Z brace; +Y fwd; θ = atan2(Y, Z).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from build123d import *

VERSION = "v0.5"

# ============================== PARAMS ==============================
TYRE_R = 302.0                 # SCAN
BRACE_TO_TYRE_SCAN = 32.9      # SCAN
TYRE_CLEARANCE = 18.0          # EST
INNER_R = TYRE_R + TYRE_CLEARANCE  # 320 — C crown inner
# --- continuous C shell --------------------------------------------------------------------------
SHELL_T = 2.4                  # EST
SHIELD_HALF_W = 40.0           # EST  C tip half-width
FLANGE_DROP = 14.0             # EST  tip below crown (toward axle)
# --- coverage ------------------------------------------------------------------------------------
FWD_ARC = 180.0
AFT_ARC = 200.0
# --- curved brace sock ---------------------------------------------------------------------------
BRACE_TUBE_R = 6.0             # EST  brace bar equivalent radius
SOCK_GAP = 0.7                 # EST  snug around curved brace
SOCK_WALL = 2.4                # EST
SOCK_OPEN_ABOVE = 8.0          # EST  how much top of tube sock is cut open
BRACE_X_SPAN = 36.0            # SCAN  ± underside width used for loft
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
BRACE_SOCK_JSON = ROOT / "ref" / "sections" / "brace_sock.json"


def _deg(arc_mm: float, radius: float = INNER_R) -> float:
    return math.degrees(arc_mm / radius)


def _c_arc_params() -> tuple[float, float, float]:
    """Circle through crown (0, INNER_R) and tip (hw, INNER_R - drop)."""
    hw, drop = SHIELD_HALF_W, FLANGE_DROP
    num = hw**2 + (INNER_R - drop) ** 2 - INNER_R**2
    cz = -num / (2 * drop)  # center Z (X=0)
    R = INNER_R - cz
    phi = math.atan2(hw, INNER_R - drop - cz)
    return cz, R, phi


def _c_section_face() -> Face:
    """Closed face: continuous circular C, constant wall SHELL_T."""
    cz, R, phi = _c_arc_params()

    def pt(ang: float, rad_off: float = 0.0) -> Vector:
        rr = R + rad_off
        return Vector(rr * math.sin(ang), cz + rr * math.cos(ang))

    n = 11
    angs = np.linspace(-phi, phi, n)
    with BuildSketch(Plane.XZ) as sk:
        with BuildLine():
            Spline(*[pt(a) for a in angs])  # inner tipL→tipR
            Polyline(pt(phi), pt(phi, SHELL_T))
            Spline(*[pt(a, SHELL_T) for a in angs[::-1]])  # outer tipR→tipL
            Polyline(pt(-phi, SHELL_T), pt(-phi))
        make_face()
    faces = sk.sketch.faces()
    if not faces:
        raise RuntimeError("empty C section")
    return faces[0]


def _uniform_shield(theta0: float, theta1: float) -> Part:
    lo, hi = min(theta0, theta1), max(theta0, theta1)
    span = hi - lo
    with BuildPart() as bp:
        with BuildSketch(Plane.XZ):
            insert(_c_section_face())
        revolve(axis=Axis.X, revolution_arc=span)
    return bp.part.rotate(Axis.X, -hi)


def _brace_underside_profile() -> list[tuple[float, float]]:
    """(x, z_underside) from scan JSON or baked fallback."""
    if BRACE_SOCK_JSON.exists():
        data = json.loads(BRACE_SOCK_JSON.read_text())
        prof = data.get("profile_x_zmin") or []
        if prof:
            out = []
            for row in prof:
                x, z = float(row[0]), float(row[1])
                if abs(x) <= BRACE_X_SPAN + 1:
                    out.append((x, z))
            if out:
                return out
        old = data.get("profile_x_zmin_zmax") or []
        if old:
            return [(float(r[0]), float(r[1])) for r in old if abs(r[0]) <= BRACE_X_SPAN + 1]
    xs = np.linspace(-BRACE_X_SPAN, BRACE_X_SPAN, 19)
    z0 = TYRE_R + BRACE_TO_TYRE_SCAN
    return [(float(x), float(z0 - 2.0 * (x / BRACE_X_SPAN) ** 2)) for x in xs]


def _brace_centerline() -> tuple[np.ndarray, np.ndarray]:
    prof = _brace_underside_profile()
    xs = np.array([p[0] for p in prof])
    zs = np.array([p[1] for p in prof])
    mask = np.abs(xs) <= BRACE_X_SPAN + 0.1
    xs, zs = xs[mask], zs[mask]
    return xs, zs + BRACE_TUBE_R


def _loft_brace_tube(radius: float) -> Part:
    xs, zc = _brace_centerline()
    sections: list[Face] = []
    for x, z in zip(xs, zc):
        pl = Plane(origin=(float(x), 0.0, float(z)), x_dir=(0, 1, 0), z_dir=(1, 0, 0))
        with BuildSketch(pl) as sk:
            Circle(radius)
        sections.append(sk.sketch.faces()[0])
    with BuildPart() as bp:
        loft(sections)
    return bp.part


def _brace_cavity_cutters() -> tuple[Part, Part]:
    """Inner curved tube + top-open box — subtract from thickened shell."""
    r_inner = BRACE_TUBE_R + SOCK_GAP
    inner = _loft_brace_tube(r_inner)
    xs, zc = _brace_centerline()
    z_cut = float(zc.min())
    with BuildPart() as top:
        with Locations((0, 0, z_cut + SOCK_OPEN_ABOVE + 30)):
            Box(
                BRACE_X_SPAN * 2 + 24,
                (BRACE_TUBE_R + SOCK_GAP + SOCK_WALL) * 2 + 10,
                70,
                align=(Align.CENTER, Align.CENTER, Align.CENTER),
            )
    return inner, top.part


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
    # Lower lap: mostly forward of brace so it nests under upper without
    # colliding with the aft continuous C (which stops just aft of brace).
    r0 = INNER_R
    thick = SHELL_T
    half_w = SHIELD_HALF_W - 8.0
    back = _deg(6.0)   # small bite aft of brace for fuse/nest
    fwd = a + _deg(10.0)
    span = back + fwd
    with BuildPart() as lap:
        with BuildSketch(Plane.XZ):
            with Locations((0, r0)):
                Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=span)
    return lap.part.rotate(Axis.X, -fwd)


def _upper_lap_clearance_cut() -> Part:
    """Subtract from fwd so aft upper lap nests above it."""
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
    """Subtract from aft so fwd lower lap nests at INNER_R without clash.

    Only removes the nest band at ~INNER_R — does not cut up into the bridge/sock.
    """
    back = _deg(8.0)
    fwd = _deg(LAP_ALONG + 10.0)
    span = back + fwd
    with BuildPart() as cut:
        with BuildSketch(Plane.XZ):
            with Locations((0, INNER_R - 0.2)):
                Rectangle(
                    2 * (SHIELD_HALF_W - 4.0),
                    SHELL_T + LAP_CLEARANCE + 0.4,  # stop below bridge pad
                    align=(Align.CENTER, Align.MIN),
                )
        revolve(axis=Axis.X, revolution_arc=span)
    return cut.part.rotate(Axis.X, -fwd)


def _tie_slots(target: Part) -> Part:
    brace_r = TYRE_R + BRACE_TO_TYRE_SCAN
    with BuildPart() as cut:
        insert(target)
        for x in TIE_XS:
            with Locations((x, 0, brace_r + BRACE_TUBE_R)):
                Box(
                    TIE_SLOT_L,
                    TIE_SLOT_W,
                    TIE_SLOT_RADIAL + 10,
                    align=(Align.CENTER, Align.CENTER, Align.CENTER),
                    mode=Mode.SUBTRACT,
                )
    return cut.part


def _sock_bridge() -> Part:
    """Revolved pad under brace — digs into C outer and reaches sock floor.

    Biased to the aft side of the brace so it doesn't collide with the fwd C.
    """
    r0 = INNER_R + SHELL_T * 0.4
    sock_floor = TYRE_R + BRACE_TO_TYRE_SCAN - SOCK_GAP
    r1 = sock_floor + BRACE_TUBE_R + SOCK_GAP + SOCK_WALL * 0.5
    thick = r1 - r0
    # θ from −aft_span to +nose (nose just past brace for sock cheeks)
    aft_span = _deg(30.0)
    nose = _deg(4.0)
    span = aft_span + nose
    half_w = SHIELD_HALF_W - 2.0
    with BuildPart() as j:
        with BuildSketch(Plane.XZ):
            with Locations((0, r0)):
                Rectangle(2 * half_w, thick, align=(Align.CENTER, Align.MIN))
        revolve(axis=Axis.X, revolution_arc=span)
    # After revolve [0, span], rotate so band sits at [−aft_span, +nose]
    return j.part.rotate(Axis.X, -nose)


def build_aft() -> Part:
    # Continuous C stops short of lower-lap zone; bridge+sock+upper lap at brace
    a0 = -_deg(AFT_ARC)
    a1 = -_deg(10.0)  # overlap bridge pad for a single solid
    shield = _uniform_shield(a0, a1)
    cavity, top_cut = _brace_cavity_cutters()
    with BuildPart() as aft:
        insert(shield)
        insert(_sock_bridge())
        insert(_lap_band(upper=True))
        insert(cavity, mode=Mode.SUBTRACT)
        insert(top_cut, mode=Mode.SUBTRACT)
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
    """Reject M-shape: outer r vs x must be unimodal (single peak at center)."""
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
    # Unimodal: from left tip, rises to center region, then falls — no second valley
    rs = [p[1] for p in outer]
    # Count local maxima in outer envelope
    peaks = 0
    for i in range(1, len(rs) - 1):
        if rs[i] >= rs[i - 1] and rs[i] >= rs[i + 1] and rs[i] > rs[0] + 1:
            peaks += 1
    return {
        "theta": theta_deg,
        "outer_xr": [(round(a, 1), round(b, 1)) for a, b in outer],
        "n_peaks": peaks,
        "continuous_c": peaks <= 1,
        "pass": peaks <= 1,
    }


def export(parts: dict[str, Part] | None = None, tag: str = VERSION) -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    parts = parts or build()
    tag_safe = tag.replace(".", "_")
    cz, R, phi = _c_arc_params()
    report = {
        "version": tag,
        "style": "circular_c_plus_curved_brace_sock",
        "params": {
            "INNER_R": INNER_R,
            "SHIELD_HALF_W": SHIELD_HALF_W,
            "FLANGE_DROP": FLANGE_DROP,
            "C_arc_R": round(R, 2),
            "C_arc_cz": round(cz, 2),
            "BRACE_TUBE_R": BRACE_TUBE_R,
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
    # Refresh brace underside profile into JSON for sock
    try:
        env = json.loads((ROOT / "ref/sections/molded_envelope.json").read_text())
        ax = np.array(env["axle_in_scan_mm"])
        import trimesh

        s = np.asarray(trimesh.load(ROOT / "ref/scan_sym.stl", force="mesh").vertices)
        p = np.column_stack([s[:, 0] - ax[0], s[:, 2] - ax[2], s[:, 1] - ax[1]])
        prof = []
        for x0 in np.linspace(-BRACE_X_SPAN, BRACE_X_SPAN, 19):
            sel = (
                (np.abs(p[:, 0] - x0) < 2)
                & (np.abs(p[:, 1]) < 10)
                & (p[:, 2] > 328)
                & (p[:, 2] < 355)
            )
            if sel.sum() < 5:
                continue
            prof.append([float(x0), float(np.percentile(p[sel, 2], 5))])
        BRACE_SOCK_JSON.write_text(
            json.dumps(
                {
                    "frame": "part_axle",
                    "profile_x_zmin": prof,
                    "BRACE_TUBE_R": BRACE_TUBE_R,
                    "note": "underside z along X for curved sock loft",
                },
                indent=2,
            )
        )
        print("wrote", BRACE_SOCK_JSON)
    except Exception as e:
        print("brace profile refresh skipped:", e)

    print(f"building rear guard {VERSION} (circular C + curved sock) …")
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
        print(name, "flange", flange_direction_check(OUT / f"guard_{name}_v0_5.stl"))
    print("C-check", c_profile_check(OUT / "guard_assembled_v0_5.stl", -20))
    print("done", VERSION)
