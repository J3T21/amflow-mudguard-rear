---
name: g6-slice
description: >-
  Gate G6 — headless OrcaSlicer slice for Bambu P1S (tpu72d or petg) and write
  print/print_review_<ver>.md. Use after g5-practicality PASSes and G4 exports a 3MF/STL.
---

# G6 — Slice & print review

## Goal
Prove the export slices cleanly for James’s P1S and give time, grams, and a pass/fix list. Numbers only — no renders.

## Preconditions
- `fit/<ver>/practicality.md` is **PASS** when joints exist.
- Input is 3MF or STL (not STEP).

## Command
```bash
tools/slice.sh projects/<name>/out/<part>_<ver>.3mf tpu72d projects/<name>/print/
# or: … petg …
```
Requires Orca AppImage + xvfb from `tools/setup_env.sh`.

## Review checklist
- Slice result `"Success"`; estimated time + filament grams from gcode header
- Bed fit with margin; orientation vs load / layer lines
- Walls: ≥2 perimeters at 0.4 mm; prefer **3+** for structural TPU
- Overhangs >45°, tree supports, **blockers in slots/grooves**
- Tip sag risk: outer wall speed, overhang fan, min layer time, denser trees under tips
- Bridges, first-layer contact, brim
- Hole / slot sizes after shrink
- Cross-check G4 printability findings
- TPU preset: 230/235 °C, bed 40 °C, ~4 mm³/s, **0.8 mm retraction**, top Z 0.3, brim

## Optional Bambu Studio presets
If writing Studio filament/process JSON for James: include Semver `"version"` (e.g. `"2.0.0.0"`) and `"compatible_printers": ["Bambu Lab P1S 0.4 nozzle"]` or import fails with “0 configs imported”.

## Deliverables
- `print/<part>_<ver>_sliced.3mf`
- `print/print_review_<ver>.md` — PASS or FIX list with measurable changes; time; grams; settings deltas

## How James runs this
`Run G6 slice for projects/<name> out/<part>_<ver>.3mf filament tpu72d`

## Do not
Approve without a slice result; feed STEP to Orca; change James’s printer remotely; require PNG renders.
