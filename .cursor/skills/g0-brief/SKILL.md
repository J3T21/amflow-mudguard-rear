---
name: g0-brief
description: >-
  Gate G0 — write projects/<name>/brief.md with interfaces, material, the exact
  caliper list James must measure, and whether a KIRI scan is needed. Use when
  starting a new scan-to-print job or when James asks for a brief.
---

# G0 — Brief

## Goal
Produce `projects/<name>/brief.md` so James knows exactly what to measure and scan, and so later gates have a single source of intent.

## Steps
1. Confirm or create the project folder (`bash tools/new_project.sh <name>` if missing).
2. Write `brief.md` covering:
   - Goal (what part, for what machine/use)
   - Interfaces (each mating surface / hole / slot)
   - Material (default **72D TPU**; PETG only if stated)
   - Printer (Bambu P1S, ~250 mm usable) and bed/split expectations
   - **Exact caliper list** James must fill (name, how to measure, units mm). Include longest straight edge for KIRI Measure & Rescale **and** a second distance at right angles for scale check.
   - Scan need: yes/no; if yes — photogrammetry only, Measure & Rescale with longest caliper edge, export lowercase OBJ/STL
   - Open questions (tag any EST)
   - Frozen printed mates (pieces that must not be redesigned)
   - Cost ledger stub (`Onshape 0`)
3. Seed `inputs/calipers.yaml` keys for every asked measurement (values null until James fills them).

## Pass criteria
- `brief.md` exists with interfaces, material, caliper list, scan need.
- No invented numbers presented as fact.
- Hand-back lists paths and open asks for James only.

## How James runs this
In Cursor Agent (Auto):  
`Run G0 brief for projects/<name>: <one-sentence goal>`  
Or: `@g0-brief start a brief for <name>`.

## Do not
Model geometry, invent missing calipers, call Onshape, or launch a named-model cloud agent.
