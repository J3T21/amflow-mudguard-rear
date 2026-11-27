---
name: g8-fit-feedback
description: >-
  Gate G8 — fold coupon/fit results into named parameters, re-run checks,
  release STEP/3MF, and git-tag the version. Use after James fills fit/.
---

# G8 — Fit feedback → release

## Goal
Close the loop: James’s coupon / fit notes update `CLEARANCE` (and friends), then re-verify and release. Paths + numbers only.

## Steps
1. Read `fit/<ver>.md` (and photos if James attached them). Record which coupon variant fitted.
2. Update the matching `UPPER_CASE` params in `model/<part>.py` with source `# COUPON <id>` / `# FIT <ver>`.
3. Re-run G3–G4–(G5 practicality if joints changed)–G6 as needed (max 2 retries per gate). Confirm:
   - validate PASS, printability OK
   - strength SF ≥ 3
   - watertight: 0 open / 0 non-manifold edges
   - practicality PASS if joints exist
   - slice Success with time + grams
4. Copy release artefacts to `out/<part>_<ver>_final.{step,stl,3mf}` (no required renders).
5. Commit, **git tag** `v<major>.<minor>`, push tag. Update `brief.md` cost ledger and decision log.
6. Hand James: short plain-language summary, key numbers, links to STEP/3MF.

## Pass criteria
- Parameters updated from real fit data (not guesses).
- All G4/G6 numbers reported; watertight + SF≥3.
- Git tag exists for the version sent to James.

## How James runs this
After printing: drop notes/photos under `fit/`, then  
`Run G8 fit-feedback for projects/<name> version <ver> — variant B fitted, …`

## Do not
Release without watertight + SF≥3; retag over a failed gate; call Onshape; require PNG proof images.
