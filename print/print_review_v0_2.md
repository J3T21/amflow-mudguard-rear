# G6 print review — v0.2

Date: 2026-11-27 (Europe/London). OrcaSlicer 2.5.2 · P1S 0.4 · **72D TPU**. Agent self-PASS.

## Verdict: **PASS** (all plates `"Success."`)

| Plate | Time | Filament | Output |
|-------|-----:|---------:|--------|
| Coupon C1–C4 | 2 h 47 m | 42.3 g | `print/coupon_v0_2/sliced.3mf` |
| Guard aft v0.2 | 7 h 59 m | 115.7 g | `print/guard_aft_v0_2/sliced.3mf` |
| Guard fwd v0.2 | 6 h 46 m | 97.2 g | `print/guard_fwd_v0_2/sliced.3mf` |

Also root copies: `print/guard_{aft,fwd}_v0_2_sliced.3mf`, `print/coupon_plate_v0_2_sliced.3mf`.

## Self-scrutiny before PASS

- Flanges toward axle: r_side_min 300.5 < INNER_R 324 (`fit/g4_v0_2.json`)
- Solids = 1 each; watertight; fitcheck interference 0 / p1 0.25
- Bed longest 219.8 / 202.2 ≤ 245
- Orca error_string Success on all three

## Notes

- Block supports in tie slots before printing full guards.
- Print coupons first.
