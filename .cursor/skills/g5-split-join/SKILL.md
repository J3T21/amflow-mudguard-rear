---
name: g5-split-join
description: >-
  Gate G5 — bed fit on the P1S, plan splits/joints/hardware, and design
  clearance coupon plates. Use when a part may exceed ~245 mm or a new
  interface needs a coupon. Follow with g5-practicality before G6.
---

# G5 — Split, join, coupons

## Goal
(a) Every piece fits the Bambu P1S with margin (plan ≤245×245×245 mm; diagonal OK if stated).  
(b) New interfaces get a coupon plate with **2–4 clearance variants** before the full part.  
(c) Install motion and mating trap are written down before cutting geometry.

## Steps
1. Measure bbox of each printable piece from `out/*.step` / model measure.
2. If oversize: choose cut planes away from stress, cosmetics, thin features; give each piece a flat print face; layer lines across load where possible.
3. Specify joints with **named parameters**: lap/flange + bolts, dowels, tongue-and-groove, dovetail, or keyhole (true bay ≠ neck). TPU clearances decided by coupon; PETG sliding ~0.2–0.3 mm/side as starting point.
4. In `joints/joint_spec.md` include: bboxes, orientations, cut planes, joint geometry, **one rigid install motion**, mating trap (what holds when locked), hardware BOM, coupon table, and any **frozen printed pieces** that must not change. Add `joints/joint_<name>.py` for the modeller.
5. Coupon: thin slice of just the interface; 2–4 variants; embossed IDs. Prefer coupon through G3–G4–G6 before the full part.
6. **Next:** run `g5-practicality` — do not slice until it PASSes.

## Pass criteria
- Every piece ≤245 mm in each planned bed axis (or explicit diagonal plan).
- Joint spec is numeric and states install DOF + mating trap.
- Coupon plate defined for every new interface.

## How James runs this
`Run G5 split-join for projects/<name>`  
(Also: `design a clearance coupon for <interface>`.)

## Do not
Hand back prose-only specs; skip coupons on new mating interfaces; skip practicality before G6.
