---
name: g4-checks
description: >-
  Gate G4 — offline design checks: validate, design_audit, printability,
  deviation/fit, strength SF>=3, watertight mesh. Use after G3 model changes.
  Numbers only; no required renders.
---

# G4 — Design checks

## Goal
Prove the model offline. Nothing leaves for James until gates pass or the failing gate is named with numbers. **No PNG requirement.**

## Commands
```bash
V=.venv/bin
$V/python tools/b123d_check.py projects/<name>/model/<part>.py --out projects/<name>/out/<part>_<ver>
# → validate, measure, design_audit, analyze_printability (250 250 250), export step/stl/3mf
# → out/<part>_<ver>_report.json  (PNG only if you pass --render; agents should not)

tools/c2m.sh projects/<name>/ref/scan_clean.stl projects/<name>/out/<part>_<ver>.stl projects/<name>/out/dev
$V/python tools/fitcheck.py projects/<name>/out/<part>_<ver>.stl projects/<name>/ref/<mating>.stl
```

Watertight (trimesh):
```bash
.venv/bin/python -c "
import trimesh, sys
m=trimesh.load(sys.argv[1], force='mesh')
print('watertight', m.is_watertight, 'euler', m.euler_number)
print('open_edges', len(m.edges[trimesh.grouping.group_rows(m.edges_sorted, require_count=1)]))
"
```

## Pass criteria (report all numbers in `model/report_<ver>.json`)
| Check | Pass |
|-------|------|
| validate | `passes_gate`, 1 solid per piece |
| design_audit | no unexplained brittle params (±10 %) |
| printability | no hard errors at `build_volume "250 250 250"` |
| deviation / fit | interface faces = intended clearance ± scan noise; interference 0 unless press-fit by design |
| strength | hand-calc SF ≥ **3** at critical sections (state material allowables; 72D TPU ~35 MPa EST unless James gives better) |
| watertight | **0** open edges, **0** non-manifold edges on release STL/3MF |

## Retries
Max **2** per gate. Each retry names the cause it fixes. Then ask James.

## How James runs this
`Run G4 checks for projects/<name> version <ver>`

## Do not
Approve on vibes; hide failing numbers; burn more than 2 blind retries; treat PNG renders as a pass criterion.
