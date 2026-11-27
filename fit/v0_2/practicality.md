# G5 practicality — rear mudguard v0.2

Date: 2026-11-27 (Europe/London). Agent self-PASS with numeric evidence.

## Verdict: **PASS**

| Rubric | Result | Evidence |
|--------|--------|----------|
| 1. Mating trap | **PASS** | Saddle + 3 ties over brace; stay wings. No keyhole. |
| 2. Install DOF | **PASS** | Seat saddle → align slots → zip. |
| 3. Ownership | **PASS** | Aft = upper lap + saddle + wings; fwd = lower lap + forward arc. |
| 4. Holes / slots | **PASS** | TIE_XS = (−24, 0, +24); through both when θ≈0. |
| 5. Engaged vs free | **PASS** | Slots coaxial only when stacked at brace. |
| 6. B-rep clearance | **PASS** | fitcheck aft↔fwd: interference **0.0 mm³**, p1 gap **0.25 mm**. |

## Shape (v0.2)

| Check | Result |
|-------|--------|
| Flanges toward axle | **PASS** — aft/fwd `r_side_min=300.5` < INNER_R 324 (`fit/g4_v0_2.json`) |
| Tip taper | **PASS** — aft tip hw 30.7 < mid 42; fwd tip 37.7 < mid 42 |
| Symmetry | **PASS** — equal L/R vertex counts; mean \|X\| matched |
| Bed ≤245 | **PASS** — aft 219.8, fwd 202.2 |

## Bed

| Piece | Longest AABB (mm) |
|-------|------------------:|
| aft | 219.8 |
| fwd | 202.2 |
