# G6 print review — v0.1

Date: 2026-11-27 (Europe/London). OrcaSlicer 2.5.2 · P1S 0.4 · **72D TPU** · process 0.20 · Textured PEI.

## Verdict: **PASS** (slice Success on all three plates)

Print **coupons first** (G7). Full guards after coupon clearances land.

| Plate | Time | Filament | Z height | Walls | Infill | Output |
|-------|-----:|---------:|---------:|------:|-------:|--------|
| Coupon C1–C4 | **2 h 47 m** | **42.3 g** | 11 mm | 3 | 15 % | `print/coupon_v0_1/sliced.3mf` |
| Guard aft | **9 h 17 m** | **135.3 g** | 90 mm | 3 | 15 % | `print/guard_aft_v0_1/sliced.3mf` |
| Guard fwd | **7 h 51 m** | **113.8 g** | 90 mm | 3 | 15 % | `print/guard_fwd_v0_1/sliced.3mf` |

Also: `plate_1.gcode` + `result.json` in each folder (`"error_string": "Success."`).

## Settings (preset)

| Item | Value |
|------|------:|
| Nozzle | 230 °C (235 first layer) |
| Bed | 40 °C cool / textured PEI |
| Layer | 0.20 mm |
| Walls | 3 |
| Brim | 5 mm (process) |
| Supports | on (process default tree) |
| Retraction | per `filament_tpu72d.json` |

## Checklist

| Check | Result |
|-------|--------|
| Slice Success | **PASS** all three |
| Bed fit | Coupon 200×126; guards oriented (Z=90) within 250³ |
| Walls ≥2 (prefer 3+) | **3** |
| Overhangs / supports | Supports enabled; review slot blockers in Studio before print — **block support in tie slots** |
| Tip sag | Coupons low (11 mm). Guards tall (90 mm) — keep brim; watch first layers |
| Bridges | Slot bridges 2.0–2.8 mm — OK for TPU |
| Cross-check G4 | Longest AABB 234/215 ≤250; watertight STLs used |

## How to print

1. Send `print/coupon_v0_1/sliced.3mf` to the P1S (or open in Bambu/Orca and export).
2. After coupons: stack aft on fwd, feeler `LAP_CLEARANCE`; thread 4.8 mm tie through slots; hold under brace for `SADDLE_GAP` witness (C2 nominal / C4 loose saddle).
3. Feed chosen values into `model/rear_guard.py` if needed → G8.
4. Then print `guard_aft_v0_1` and `guard_fwd_v0_1` (separately).

## FIX list

None blocking. Optional before full guards:

- In Studio: paint **support blockers** inside the three tie slots on each piece.
- Confirm brim on; dry TPU before the long aft/fwd runs.
