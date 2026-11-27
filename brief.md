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
| `scale_check_edge` | *open* | Second distance at right angles for G2; candidate: tyre width |
| `tyre_width` | ~70 mm | **EST** — “about” |
| `brace_height` | ~23 mm | **EST** — tall (brace underside → top), “about” |
| `brace_thickness` | ~10 mm | **EST** — fore-aft at tie path, “about” |
| `brace_to_tyre` | *open* | Maximize clearance subject to strength; measure or take from scan after scale check |

## Scan needed

- [x] **Yes** — KIRI photogrammetry, already Measure & Rescale’d with 78 mm linkage span. Parked: `inputs/scan/kiri_dimensioned.zip` (`3DModel.obj` + mtl/jpg). OBJ is metres → convert ×1000 to mm for G2.

James: scan should already be dimensioned correctly; G2 still runs a right-angle scale check (do not silently rescale).

## Open questions / EST

- `tyre_width` ~70, `brace_height` ~23, `brace_thickness` ~10 — **EST** until confirmed or scan-checked.
- Exact aft length: target **~240 mm** or max that fits one bed piece after curve/orientation.
- Tyre clearance: **maximize** with SF ≥ 3; no fixed mm yet (`brace_to_tyre` open).
- `scale_check_edge` still needed for G2 (or confirm tyre width 70 as the cross-check).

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
- 2026-11-27 G2 scale check: **FAIL** (strict). Tyre EST ~70 vs scan w90 67.1 (−4.1%); linkage self-check ~78.5–78.8 vs 78. No rescale applied. See `ref/scale_check.md`. Onshape 0.
