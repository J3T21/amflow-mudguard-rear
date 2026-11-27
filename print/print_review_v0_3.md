# G6 print review — v0.3

Date: 2026-11-27 (Europe/London). OrcaSlicer 2.5.2 · P1S 0.4 · **72D TPU**. Agent self-PASS.

## Verdict: **PASS** (all plates `"Success."`)

| Plate | Time | Filament | Output |
|-------|-----:|---------:|--------|
| Coupon C1–C4 | 2 h 47 m | 42.3 g | `print/coupon_v0_3/sliced.3mf` |
| Guard aft v0.3 | 12 h 41 m | 171.8 g | `print/guard_aft_v0_3/sliced.3mf` |
| Guard fwd v0.3 | 10 h 0 m | 131.4 g | `print/guard_fwd_v0_3/sliced.3mf` |

Also root copies: `print/guard_{aft,fwd}_v0_3_sliced.3mf`, `print/coupon_plate_v0_3_sliced.3mf`.

## Self-scrutiny before PASS

- Organic loft (not box channel): wrap depth **26 mm** crown→side (`fit/shape_v0_3.json`)
- Flanges toward axle: r_side_min **292** < INNER_R **318** (`fit/g4_v0_3.json`)
- Solids = 1 each; watertight; fitcheck interference **0.0** / p1 **0.286**
- Bed longest 222.6 / 204.3 ≤ 245
- Orca error_string Success on all three

## Notes

- Block supports in tie slots before printing full guards.
- Print coupons first.
- v0.3 uses more filament than v0.2 (deeper wrap + fuller mid-arc width).
