# G5 joint spec — Amflow PR rear mudguard v0.1 / v0.2

Date: 2026-11-27 (Europe/London). Model: `model/rear_guard.py` VERSION `v0.1`.

Join is the brief default: **plain radial lap at the brace + three zip ties through both pieces**, ties looping **over the brace only**. No slide-hooks / keyholes in v0.1 (fox-awl front needed those for peel; rear saddle + stay wings take that role here).

## 1. Pieces, bed fit

| Piece | Role | Arc | Part-frame bbox (mm) | Bed plan |
|-------|------|----:|---------------------:|----------|
| **aft** | Upper lap + brace saddle + stay wings | 200 aft + 28 lap | **90 × 234 × 91** | Concave-up or on-edge; longest 234 ≤ 245 |
| **fwd** | Lower lap (tyre side) toward linkage | 180 fwd + 28 lap | **90 × 215 × 81** | Same; longest 215 ≤ 245 |
| **coupon plate** | Lap + 3-tie + saddle strip (2×2) | — | **210 × 200 × 26** | Flat on bed |

- Brief asked ~240 mm aft; **AFT_ARC trimmed 240 → 200** at G4 so part-frame AABB fits P1S 250³ with margin (chord ≈ 244 mm at outer).
- Total coverage ≈ **380 mm** arc (200 + 180) at INNER_R 324.

## 2. Cut / lap geometry

| Param | Value | Source |
|-------|------:|--------|
| `LAP_ALONG` | 28 mm each side of brace θ=0 | EST |
| `LAP_CLEARANCE` | 0.25 mm radial (aft outside / upper) | EST → COUPON |
| `WAIST_HALF_W` | 36 mm under brace | EST |
| `SHIELD_HALF_W` | 45 mm (90 mm overall) | EST |
| Split | At brace centreline; pieces overlap ±`LAP_ALONG` | BRIEF |

- Aft (upper): floor at `INNER_R + SHELL_T + LAP_CLEARANCE`, carries saddle.
- Fwd (lower): floor at `INNER_R`, tyre-facing.
- `BOOL_MIN_SEP` 0.5 mm rule observed between boolean operands.

## 3. Hardware BOM

| Qty | Item | Path |
|----:|------|------|
| **3** | Nylon zip tie ~4.8 × 200 mm (UV black) | Over brace top → down faces → through both layers at X = **−24, 0, +24** → under fwd lap |

No stay zip-ties in v0.1 (wings hug stays for anti-twist). No bolts.

## 4. Install motion (one rigid DOF after offer)

1. Wheel can stay in; access from below the brace is enough.
2. Offer **fwd** up under the tyre to the brace; hold loosely.
3. Offer **aft** from behind; seat the **saddle** under the brace (open channel nests on brace faces with `SADDLE_GAP` 0.8).
4. Slide aft/fwd until the three slot pairs align (θ≈0).
5. Thread three ties over the brace through both pieces; snug; trim tails away from the tyre.

**Mating trap:** once ties are tight, the saddle walls bear on the brace (fore-aft + lateral), stay wings limit yaw, lap shear takes spray loads. Ties cannot pass unless slots coincide (aligned stack).

## 5. Coupon plate — `joints/joint_coupons.py`

Thin brace-station strip (θ ≈ ±`LAP_ALONG`), full width through the three ties + saddle. Four clearance variants, embossed IDs.

| ID | `LAP_CLEARANCE` | Tie slot L×W | `SADDLE_GAP` | Notes |
|----|----------------:|-------------:|-------------:|-------|
| C1 | 0.10 | 5.6 × 2.0 | 0.5 | tight |
| **C2** | **0.25** | **6.0 × 2.4** | **0.8** | **v0.1 nominal** |
| C3 | 0.40 | 6.4 × 2.8 | 1.2 | loose |
| C4 | 0.25 | 6.0 × 2.4 | **1.2** | saddle-only loosen |

**Read on bike / bench:**
1. Stack aft/fwd coupon; pick smallest `LAP_CLEARANCE` that seats without rock.
2. Thread 4.8 mm tie through all three stacked slots; pick smallest that passes.
3. Hold aft coupon under brace with loose tie; witness mark → `SADDLE_GAP`.

## 6. Print orientation (planned)

| Piece | Pose | Why |
|-------|------|-----|
| aft | Concave-up, saddle on top of stack **or** on-edge with +X down | Saddle ceilings need support or edge pose; TPU 72D OK with light support |
| fwd | Concave-up | Simple U; no saddle |
| coupons | Standing on radial cut face | Slot bridges as floors/ceilings intentionally (conservative) |

## 7. Frozen printed mates

**None.** First print of this part.

## 8. Open EST (caliper asks)

- `BRACE_H` ~23 / `BRACE_T` ~10 (PHOTO-EST) — coupon C2/C4 on bike.
- Tie preload / creep — same order as fox-awl (~50 N → ~25 N).
- Stay wing gap `STAY_HALF_GAP` 34 — confirm on scan vs calipers.

## 9. Files

- Model: `model/rear_guard.py`
- Coupons: `joints/joint_coupons.py` → `joints/out/coupon_plate_v0_1.{stl,step}`
- G4: `fit/g4_v0_1.json`
- Practicality: `fit/v0_1/practicality.md`


## v0.2 note

Shell U flipped (flanges toward tyre); tip taper + waist. Join/hardware unchanged. Practicality: `fit/v0_2/practicality.md`.
