# G0 brief — amflow_pr_rear_mudguard

Date opened: 2026-11-27 (Europe/London).

## Goal

Parametric **rear mudguard** for James’s **Amflow PR Carbon**, Sicomtb-style: deep sidewalls, central ridge, curved **saddle under the seatstay brace**, molded to the brace and seatstays so **three zip ties around the brace alone** hold the whole guard. Rebuild in **build123d** from calipers + the dimensioned KIRI scan (reference only). Onshape retired.

Style refs: `inputs/photos/sicomtb_product.png`, `inputs/photos/sicomtb_on_bike.png` (product + on-bike, down toward lower linkage).

## Interfaces

- **Brace saddle.** Guard nests under the brace. Contour from the scan; ties go **over** the brace. Mold to brace + seatstays so three ties give lateral and fore-aft stability (no stay zip-ties required).
- **Three zip ties.** Same join idea as fox-awl-front: **split at the brace**, ties pass through **both** printed pieces.
- **Seatstays.** Sidewalls / wings hug the stays for anti-twist (geometry from scan; not a second fastener set).
- **Tyre.** Arc clears the rear tyre; maximize gap while keeping strength (72D TPU).
- **Coverage.** ~**180 mm forward** of the brace (down toward lower linkage) + ~**240 mm aft** (as long as one P1S piece allows). Earlier “40 cm” is superseded by this split (~420 mm total arc target).

## Material / printer

- Material: **72D TPU**
- Printer: Bambu P1S, **256³** usable; plan ≤245 mm with margin

## Caliper list

| Name | Value | Notes |
|------|------:|-------|
| `longest_edge` / linkage span | **78 mm** | James — used for KIRI Measure & Rescale (distance between two linkage areas) |
| `scale_check_edge` / `tyre_width` | **~68 mm** | Outside knob-to-knob; James: scan correct (G2 PASS) |
| `brace_height` | ~16 mm SCAN | Visible tyre→top at mid (v1.2); not forced to 20 |
| `brace_thickness` / `U_CHANNEL_WIDTH` | **20 mm** | James — gap between parallel U faces (fore–aft Y) |
| `brace_to_tyre` | ~33 mm SCAN | Starting gap underside→crown; still maximize under strength |

## Scan needed

- [x] **Yes** — KIRI photogrammetry, already Measure & Rescale’d with 78 mm linkage span. Parked: `inputs/scan/kiri_dimensioned.zip` (`3DModel.obj` + mtl/jpg). OBJ is metres → convert ×1000 to mm for G2.

James: scan should already be dimensioned correctly; G2 still runs a right-angle scale check (do not silently rescale).

## Open questions / EST

- Soft stay flare ΔY ≈ 3 mm (ends ~23 mm Y) — EST, keep ≤24 mm without more scan.
- Exact aft length: target **~240 mm** or max that fits one bed piece after curve/orientation.
- Tyre clearance: **maximize** with SF ≥ 3; SCAN brace→tyre ≈ **33 mm** is the starting budget.

## Frozen printed mates

**None.**

## Bed / split

- **Two pieces**, join **at the brace zip-ties** (AWL-style: ties through both).
- Forward piece ~180 mm toward linkage; aft piece ~240 mm / bed-max over the tyre.
- Confirm bed bbox at G5 (print on edge if needed, same as front).

## Project folder

Repo root: `brief.md`, `inputs/`, `ref/`, `joints/`, `model/`, `out/`, `print/`, `fit/`.

## Cost ledger

- 2026-11-27 scaffold: Onshape 0.
- 2026-11-27 G0 interview + brief: Onshape 0, cloud agents 1.
- 2026-11-27 G2 scale check: **PASS**. James: scan correct; outside knob-to-knob ≈68 mm. No rescale. Brace underside + sections in `ref/`. Onshape 0.
- 2026-11-27 G3 model v0.1: revolve U-shield, brace saddle, lap + 3 ties, stay wings. `model/rear_guard.py` → `out/guard_{aft,fwd}_v0_1.{stl,step}`. Onshape 0.
- 2026-11-27 G4 **PASS** (v0.1): AFT_ARC 240→200 for P1S bed; watertight; SF≥5.0 (tie slot). Lap ownership fixed (interference 0). c2m deferred (frame align). `fit/g4_v0_1.json`. Onshape 0.
- 2026-11-27 G5 + practicality **PASS**: `joints/joint_spec.md`, coupon plate `joints/out/coupon_plate_v0_1.*`, `fit/v0_1/practicality.md`. Onshape 0.
- 2026-11-27 G6 **PASS**: Orca 2.5.2 tpu72d slices — coupon 2h47/42g, aft 9h17/135g, fwd 7h51/114g. `print/*/sliced.3mf`, `print/print_review_v0_1.md`. Onshape 0.
- 2026-11-27 G3–G6 **v0.2 PASS** (agent self-scrutiny): flanges toward tyre; tip taper; G4/G5p/G6 numbers in fit/ + print/. Onshape 0.
- 2026-11-27 G3–G6 **v0.4 PASS**: uniform tyre curve + molded brace sock (Sicomtb mount); G4/G5p/G6 in fit/ + print/. Onshape 0.
- 2026-11-27 G3–G6 **v0.5 PASS**: circular-arc C (no M) + curved brace sock from scan; G4/G5p/G6 in fit/ + print/. Onshape 0.
- 2026-11-28 G3–G6 **v0.6 PASS**: OBJ glove sock (brace underside from 3DModel.obj); mean fit err 0.46 mm. Onshape 0.
- 2026-11-28 G3–G6 **v0.7 PASS**: wrapping U-cradle + zip holes either side of brace; floor p50 0.22 mm. Onshape 0.
- 2026-11-30 **v0.8 brace-ref + open-top glove PASS**: OBJ→sections→CAD brace (underside mean 0.80 mm); wrap glove SOCK_GAP=0.6 / WALL=2.4, open top. No mudguard. Onshape 0.
- 2026-11-30 **v0.9 brace smooth-C + stay flares PASS**: Blender denoise brace band; stadium C (no hull); end flare ΔY=8 mm; underside mean 1.38 mm; open-top glove. Onshape 0.
- 2026-11-30 **v1.0 deep-wrap glove PASS**: OPEN_TOP_FRAC 0.88 (lips over top shoulders, slit open); underside p50 gap 0.6; same smooth-C + flares. Onshape 0.
- 2026-11-30 **v1.1 scan-matched brace negative PASS**: mid-scan template + 20 mm face; shape mean 1.90; underside 1.10; soft flare ΔY=3; full negative + slit `out/brace_negative_v1_1.stl`. Onshape 0.
- 2026-11-30 **v1.2 U-channel 20 mm Y PASS**: corrected — James’s 20 mm is gap between parallel aft/fwd walls (not Z wrap). Mid Y=20.0; underside 1.32; Z≈15.9 SCAN; soft flare ΔY=3; `out/brace_negative_v1_2.stl`. Onshape 0.
