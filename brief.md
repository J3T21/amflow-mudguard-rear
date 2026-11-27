# G0 brief — amflow_pr_rear_mudguard

Date opened: 2026-11-27 (Europe/London).

## Goal

A parametric rear mudguard for James's Amflow PR Carbon, in its own repo. Rebuild it with the scan-to-print pipeline (calipers, KIRI scan as reference only, build123d). Do not reprint the Onshape-era rear layout from `J3T21/mudguard-test` pull request 6.

## Interfaces

- **Tyre.** The guard has to clear the rear tyre. Size and crown width are not confirmed in this repo.
- **Rear brace.** Earlier scratch work sat the guard under a brace. Confirm whether that is still the mount, and where the ties or fasteners go.
- **Stays.** Earlier scratch work had a stay slot. Confirm whether the stays are in the design.

## Material / printer

- Material: **72D TPU** (default). PETG only if James says so.
- Printer: Bambu P1S, ~250 mm usable (256³). Plan ≤245 mm with margin.

## Caliper list (James must measure)

| Name | How | Notes |
|------|-----|-------|
| `longest_edge` | Longest straight edge for KIRI Measure & Rescale | mm |
| `scale_check_edge` | Second distance at right angles to longest | mm |
| `tyre_width` | Across the tread at the crown, where the guard sits | mm |
| `brace_to_tyre` | Brace underside to tyre crown, along the gap the guard clears | mm, if the brace mount is still used |
| `brace_thickness` | Fore-aft at the mount or tie path | mm, if the brace mount is still used |

## Scan needed

- [ ] Yes — KIRI **photogrammetry** (not LiDAR), Measure & Rescale with `longest_edge`, export lowercase OBJ/STL. OBJ is metres → convert ×1000.
- [ ] No — calipers (+ photos) only; non-caliper values will be tagged EST.

Not chosen yet.

## Open questions

- Tyre size and the coverage James wants (arc length, width, how far the tail goes).
- Mount: brace, stays, or both. The mudguard-test rear layout is context only, not a spec.
- Whether a KIRI scan already exists, and of what (wheel, brace, stays).
- Split: one piece or two, and where the joint sits. The arc will not fit a 250 mm bed if it is long.

## Frozen printed mates

None.

## Bed / split

Unknown until coverage is set. Expect a split if the arc is longer than the bed, same as the front guard.

## Project folder

Repo root (`brief.md`, `inputs/`, `ref/`, `joints/`, `model/`, `out/`, `print/`, `fit/`).

## Cost ledger

- 2026-11-27 G0 scaffold: Onshape 0, cloud agents 1.
