---
name: g2-scan-reference
description: >-
  Gate G2 — scale-check the KIRI scan, build smooth datums, and write the
  reference pack under projects/<name>/ref/. Use after James drops calipers and
  a scan into inputs/.
---

# G2 — Scan & reference pack

## Goal
Turn `inputs/calipers.yaml` + KIRI scan + photos into `ref/` that the modeller can trust without guessing.

## Steps
1. Read `inputs/calipers.yaml`. List any missing mating dimension and **stop** — ask James; do not estimate silently.
2. Load the scan. If OBJ from KIRI, treat units as **metres** and convert ×1000 to mm. Prefer lowercase `.stl`.
3. **Scale check:** measure the second caliper distance (⊥ to the rescale edge) on the scan. PASS if within **0.5 % or 0.3 mm**. Write `ref/scale_check.md` (+ optional `.json`). On fail, report the factor and stop.
4. Clean: crop ROI, remove islands, decimate ≤200k tris, align to a stated part frame. Save `ref/scan_clean.stl`. Prefer trimesh / pymeshlab (or ScanRuler on a box with page mode).
5. Record scan noise; mark detail < 3× noise unreliable.
6. Fit smooth primitives / datums for interfaces. For symmetric parts: fit the **clean side** and mirror — do not overfit noise.
7. Cut named sections → `ref/sections/` as **numeric loops / JSON** (PNG section images not required). Export interface regions as `ref/interface_*.step` (reference only).
8. Write `ref/reference.json`: every dimension with `value_mm`, `source` (`CALIPER`|`SCAN`|`PHOTO-EST`), `uncertainty_mm`, frame, `used_for`. Caliper wins over scan; disagreements >0.5 mm become open questions.
9. Organic irregular contact only: optional Blender `-b` shrinkwrap reference skin (see `docs/lessons.md`) — never default; never print that mesh.

## Pass criteria
- Scale check PASS (or explicit fail with numbers).
- `ref/scan_clean.stl` + `reference.json` + `scale_check.md` present.
- Open questions ≤5, phrased so James can answer with a caliper reading.
- Hand back paths + numbers (0 images by default).

## How James runs this
Drop scan into `projects/<name>/inputs/` (OBJ or STL), fill `calipers.yaml`, then in Agent (Auto):  
`Run G2 scan-reference for projects/<name>`

## Do not
Invent dimensions, boolean the scan into the printable solid, or proceed on a failed scale check.
