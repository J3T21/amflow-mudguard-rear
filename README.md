# amflow_pr_rear_mudguard

Rear mudguard for the Amflow PR Carbon. This is a scan-to-print part repo, laid out the same way as [fox-awl-front](https://github.com/J3T21/fox-awl-front).

The pipeline (gates, checks, slicer) lives in [scan-to-print](https://github.com/J3T21/scan-to-print). Onshape is retired. Default material is **72D TPU** on a **Bambu P1S** (~250 mm usable).

An earlier rear layout is in [mudguard-test](https://github.com/J3T21/mudguard-test) pull request 6. Those numbers are not copied here. Calipers and a KIRI scan, when James supplies them, are the source.

## Layout

```
brief.md
inputs/     calipers.yaml, scan, photos/
ref/        scale check, clean scan, sections/
model/      parametric build123d
joints/     split and coupons
out/        STEP / 3MF / STL
print/      sliced 3MF and print review
fit/        coupon notes and practicality
```

## /scan-to-print skill

Skills and standing rules are vendored from [J3T21/scan-to-print](https://github.com/J3T21/scan-to-print) under `.cursor/skills/` and `.cursor/rules/`. They also sit in `~/.cursor/skills` for **Sync Skills for Cloud Agents**.

In Agent chat, type `/` and pick **scan-to-print**, then give product, material, specs, and the KIRI OBJ path. Confirm under Customize → Skills.

For this part repo the project folder is the **repo root** (not `projects/<name>/`).

## Status

- **G0** brief + calipers — done.
- **G2** scale check — **PASS** (knob-to-knob ≈68 mm).
- **G3** model v0.1 — `model/rear_guard.py` (aft + fwd). Rebuild: `.venv/bin/python model/rear_guard.py`.
- **G4** — **PASS** (`fit/g4_v0_1.json`). AFT_ARC 240→200 mm; lap interference 0.
- **G5** — **PASS** (`joints/joint_spec.md`, `fit/v0_1/practicality.md`). Coupon plate ready.

## Next

1. **G6** headless slice (72D TPU) when ready to print coupons / pieces.
2. Caliper brace height/thickness (still EST ~23×10) when convenient.

```bash
# CAD env: checkout J3T21/scan-to-print and run tools/setup_env.sh, or use this repo's .venv
.venv/bin/python model/rear_guard.py
```
