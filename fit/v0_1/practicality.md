# G5 practicality — rear mudguard v0.1

Date: 2026-11-27 (Europe/London). Spec: `joints/joint_spec.md`.

## Verdict: **PASS**

| Rubric | Result | Notes |
|--------|--------|-------|
| 1. Mating trap | **PASS** | Saddle walls bear on brace; three ties over brace clamp both layers; stay wings limit yaw. No keyhole/bay. |
| 2. Install DOF | **PASS** | One stack motion: seat saddle under brace → align three slot pairs → zip. Wheel-in OK. |
| 3. Ownership / freeze | **PASS** | Aft = upper lap + saddle + wings; fwd = lower lap + forward arc. No frozen mates. |
| 4. Holes / slots | **PASS** | Three slots at X=−24,0,+24; long axis along X; through both when θ≈0. L/R symmetric. |
| 5. Engaged vs free | **PASS** | Slots only coaxial when lap is stacked at brace; ties are the lock. |
| 6. B-rep clearance | **PASS** | `fitcheck` aft↔fwd: interference **0.0 mm³**, p1 gap **0.25 mm** (= `LAP_CLEARANCE`). min_gap 0.0 = coincident lap-end faces (allowed). |

## Bed

| Piece | Longest AABB (mm) | ≤245 |
|-------|------------------:|:----:|
| aft | 234.0 | yes |
| fwd | 215.1 | yes |
| coupon plate | 390 (plate length) | plate may need rotate/split on bed — individual coupons ≪245 |

## Fitcheck command

```bash
.venv/bin/python tools/fitcheck.py out/guard_aft_v0_1.stl out/guard_fwd_v0_1.stl
```
