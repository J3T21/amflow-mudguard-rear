---
name: scan-to-print
description: >-
  Orchestrate the lean KIRI → calipers → build123d → practicality → slice
  pipeline under projects/<name>/. Invoke with /scan-to-print. Interview first;
  drive G0–G8 skills; no user-facing renders.
disable-model-invocation: true
---

# /scan-to-print

Lean agentic path from a dimensioned KIRI OBJ + brief to a practical printable design in this repo. **Paths and numbers only** — no PNG galleries, `render_view`, or image handbacks unless James asks.

## Hard rules

1. **Interview first.** Batch every missing required field. Do not create a project, open the scan, or model until answered.
2. **Work here:** `projects/<name>/` via `bash tools/new_project.sh <slug>`. Do not invent a parallel layout.
3. **Drive existing gates** — read that gate’s `.cursor/skills/g*/SKILL.md` and run its commands. Do not re-implement G0–G8 in this file.
4. **Practicality is mandatory** after G5 (and after any later joint edit) via `g5-practicality` before G6.
5. **No required renders.** `tools/b123d_check.py` defaults to no PNG. Hand back paths + numbers.
6. **Blender:** skip unless the brief names an organic mating surface that named section loops cannot capture. If used: `blender -b --python` shrinkwrap reference skin only (never print/boolean); Blender MCP off. Then continue G3 in build123d.


## This workspace (standalone part repo)

The project folder is the **repo root** (like fox-awl-front). Do **not** run `tools/new_project.sh` or create `projects/<name>/`. Use existing `brief.md`, `inputs/`, `ref/`, `joints/`, `model/`, `out/`, `print/`, `fit/`. Pipeline tools still come from a checkout of `J3T21/scan-to-print`.

## Interview (required)

Ask only what the invoke left open:

| Field | Default if skipped |
| --- | --- |
| Product / use | (required — stop if missing) |
| Material + printer | 72D TPU @ Bambu Lab P1S 0.4 |
| Key specs | coverage, clearances, fasteners, split policy |
| Dimensioned KIRI OBJ path | (required if scan needed) |
| OBJ units | metres → mm ×1000 |
| Existing examples | none / fox-awl-front / … |
| Open calipers / EST | list explicitly |
| Frozen printed mates | which pieces must not change |

Then run G0 (`g0-brief`) so `brief.md` + `inputs/calipers.yaml` exist.

## Gate order

| # | Action | Skill / owner |
| --- | --- | --- |
| 0 | Interview + `new_project.sh` | this skill |
| G0 | Brief | `g0-brief` |
| G1 | Calipers + KIRI drop | James |
| G2 | Scale + `ref/` | `g2-scan-reference` |
| (rare) | Organic skin | Blender `-b` script → reference only |
| G3 | Parametric model | `g3-model` |
| G4 | Offline checks | `g4-checks` |
| G5 | Split / joints / coupons | `g5-split-join` |
| G5p | Practicality | `g5-practicality` — **PASS required** |
| G6 | Headless slice | `g6-slice` |
| G7 | Coupon print | James → `fit/<ver>.md` |
| G8 | Fit → params → release | `g8-fit-feedback` |

Fox traps (keyhole, Studio import, tip sag): `references/lessons.md` and `docs/lessons.md`. Full gate detail: `docs/pipeline.md`, `AGENTS.md`.

## Token / cost

- One interview round; progressive skill load (one gate SKILL at a time).
- Subagents only for practicality interpretation if needed.
- End hand-backs with tool/cost counts (`Onshape 0`). Cloud: Auto only.
