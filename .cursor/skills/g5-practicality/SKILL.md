---
name: g5-practicality
description: >-
  Gate G5 practicality — mating trap, install DOF, hole orientation, ownership,
  and B-rep clearance after joints. Mandatory before G6 and after any joint edit.
---

# G5 practicality — mating & install

## Goal
Catch joint designs that look correct in CAD but will not assemble (wrong-way keyholes, opposing bay offsets, flanges over void, frozen-piece edits). **Numbers and checklist only** — no screenshots.

## When
After `g5-split-join` (or any joint change in G3). **Do not run G6 until PASS.**

## Rubric

1. **Mating trap** — bay ≠ neck (real width/length difference); when locked, flanges/heads rest on **solid** shell.
2. **Install DOF** — one rigid motion engages **all** rails/fasteners; multi-bay lateral offsets are same-side, not opposing.
3. **Ownership / freeze** — features on the correct piece; already-printed mates unchanged; brace/tie paths still through both when locked.
4. **Holes / slots** — plane vs bed, long axis vs fastener/slide, L/R sign consistent.
5. **Engaged vs free** — secondary ties/pins only line up when locked.
6. **B-rep** — engaged gap ≥ design clearance; drop-in clear for head; wrong-way clash or unsupported flanges documented.

```bash
.venv/bin/python tools/fitcheck.py projects/<name>/out/<part_a>.stl projects/<name>/out/<part_b>.stl
# or vs ref mating mesh when available
```

## Deliverable

`projects/<name>/fit/<ver>/practicality.md` with PASS/FAIL per row and one-line verdict.

## Pass criteria

All rubric rows PASS (or explicit James-accepted waiver named in the file).

## How James runs this

`Run G5 practicality for projects/<name> version <ver>`

## Do not

Approve on vibes; export or slice while FAIL; edit a frozen printed mate to “fix” the joint.
