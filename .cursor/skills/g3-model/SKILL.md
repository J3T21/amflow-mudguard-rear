---
name: g3-model
description: >-
  Gate G3 — write a parametric build123d part script from the reference pack,
  with UPPER_CASE sourced parameters. Use when ref/ is ready and modelling starts.
---

# G3 — Parametric model (build123d)

## Goal
Build the printable part as `model/<part>.py` from `ref/`, never from the raw mesh as geometry.

## Environment
```bash
# after tools/setup_env.sh
.venv/bin/python   # build123d 0.13.0, OCP, trimesh, …
```
Interactive MCP (optional): slim tool list from `docs/feasibility.md`. Every `execute` starts with `from build123d import *`.

## Script shape
```python
from build123d import *
# PARAMS — every functional size UPPER_CASE with source comment
CLEARANCE = 0.3  # COUPON S3.1-B
WALL = 2.5       # EST
def build():
    ...
    return part  # one Part per printed piece
```
- Import reference STEP from `ref/interface_*.step` for mating faces; use `mesh_holes` / `mesh_section` only to **read** the scan.
- Symmetric parts: clean side + mirror.
- Organic contact: loft through `ref/sections` loops (or rare Blender shrinkwrap skin as **reference only** — MCP off). Printed solid stays build123d.
- Keep boolean inputs ≥0.5 mm apart or exactly coincident.

## Steps
1. Read `brief.md` + `ref/reference.json` (+ joint snippet if G5 already ran).
2. Write/update `model/<part>.py` with PARAMS block, `build()`, standalone runnable.
3. Smoke-run: `.venv/bin/python model/<part>.py` or `tools/b123d_check.py` (no PNG by default; G4 owns full gates).
4. Export candidate STEP/3MF/STL under `out/` only after validate starts looking clean — full gate report belongs to G4.

## Pass criteria
- One solid per printed piece; every functional size named and sourced.
- No scan mesh used as boolean operand or print geometry.

## How James runs this
`Run G3 model for projects/<name> part <part>`  
Agent (Auto) only.

## Do not
Print or repair the scan mesh; leave magic numbers; skip naming sources.
