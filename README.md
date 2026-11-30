# amflow_pr_rear_mudguard

## Current revision — v1.2 (U-channel 20 mm between parallel faces)

James’s **20 mm** is the fore–aft gap between the two parallel U walls (min-Y /
max-Y), not Z wrap depth. Tyre-side face = min-Z. Z height from scan (~16 mm mid).
Soft stay flares; bend-on negative with narrow top slit.

```bash
.venv/bin/python model/extract_brace_solid.py
.venv/bin/python model/brace_ref.py
# → out/brace_negative_v1_2.stl   (print this, 72D TPU)
# fit/brace_ref_v1_2.json
```

Gates (PASS): mid Y-span = 20.0 mm; underside mean ≤ 2.0; open-top slit.


## Previous — v1.1 (scan-matched negative)

Mis-mapped James’s 20 mm onto Z wrap height; mid Y was only ~10.7 mm.


## Previous — v1.0 (deep wrap over top shoulders)

Same smooth-C brace + stay flares as v0.9. Glove now wraps the tyre-side fully
and continues slightly over the top (`OPEN_TOP_FRAC=0.88`), leaving a narrow
clip-on slit.

```bash
.venv/bin/python model/brace_ref.py   # → out/brace_glove_v1_0.stl
```


## Current revision — v0.9 (smooth C brace + stay flares)

Denoised brace-band scan → one smooth stadium C lofted along X, with slight
end flares at the seatstay junctions. Open-top wrap glove (no zip holes).

```bash
blender -b --python model/blender_brace_denoise.py   # → ref/brace_band_smooth.stl
.venv/bin/python model/extract_brace_solid.py
.venv/bin/python model/brace_ref.py                  # → out/brace_{ref,glove}_v0_9.stl
```


## Current revision — v0.8 (brace solid + open-top wrap glove)

Stop mudguard. Reconstruct the horizontal seatstay brace from the KIRI OBJ as a
CAD solid, then wrap an open-top glove around it (no zip holes).

```bash
# unzip inputs/scan/kiri_dimensioned.zip → inputs/scan/kiri_raw/ if needed
.venv/bin/python model/extract_brace_solid.py   # → ref/sections/brace_sections.json
.venv/bin/python model/brace_ref.py             # → out/brace_ref_v0_8.stl + out/brace_glove_v0_8.stl
# also: ref/interface_brace.step  fit/brace_ref_v0_8.json
```

Underside deviation gate ≤ 1.5 mm. Mudguard imprint comes after James accepts the brace.

## Previous — v0.7 (wrapping brace cradle)

U-cradle wraps the seatstay brace underside (from OBJ) and up both sides.
Zip-tie holes pierce the lips on either side of the channel — ties go over the brace.

```bash
.venv/bin/python model/extract_brace_glove.py
.venv/bin/python model/rear_guard.py   # → out/guard_{aft,fwd}_v0_7.stl
```


## Current revision — v0.6 (OBJ glove brace sock)

Brace mount top face is lofted from the KIRI scan underside
(`inputs/scan/kiri_raw/3DModel.obj` → `ref/sections/brace_glove.json`),
offset by 0.6 mm — Sicomtb-style glove fit. Shell remains a continuous C.

```bash
.venv/bin/python model/extract_brace_glove.py
.venv/bin/python model/rear_guard.py   # → out/guard_{aft,fwd}_v0_6.stl
```


## Current revision — v0.5 (circular C + curved brace sock)

Shell is a **continuous circular-arc C** around the tyre (not M-shaped).
Brace mount is a **curved sock** lofted along the scanned brace underside.

```bash
.venv/bin/python model/rear_guard.py   # → out/guard_{aft,fwd}_v0_5.stl
```


## Current revision — v0.4 (uniform curve + brace sock)

Sicomtb layout: **uniform** curved shell along the tyre, plus a molded **brace sock**
under the seatstay brace. Three zip ties over the brace pull the sock tight — that
is the whole mount (no stay zip-ties).

```bash
.venv/bin/python model/rear_guard.py   # → out/guard_{aft,fwd}_v0_4.stl
```

Refs: `inputs/photos/sicomtb_{product,on_bike}.png`. Gates in `fit/g4_v0_4.json`,
`fit/v0_4/practicality.md`, `print/print_review_v0_4.md`.


## Current revision — v0.3 (organic loft)

Sicomtb-style molded shell: lofted C-section wraps the tyre (26 mm flange drop),
waist under the brace, tip taper. Not a box channel.

```bash
.venv/bin/python model/rear_guard.py   # → out/guard_{aft,fwd}_v0_3.stl
```

Print: `print/guard_{aft,fwd}_v0_3_sliced.3mf` (72D TPU, P1S).
Gates: `fit/g4_v0_3.json`, `fit/v0_3/practicality.md`, `print/print_review_v0_3.md`.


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
- **G5** — **PASS** (`joints/joint_spec.md`, `fit/v0_1/practicality.md`).
- **G6** — **PASS** v0.1 and **v0.2** (flanges fixed). See `print/print_review_v0_2.md`.

## Print (v0.1)

| Plate | File | Time | Filament |
|-------|------|-----:|---------:|
| Coupons C1–C4 | `print/coupon_v0_1/sliced.3mf` | 2 h 47 m | 42 g |
| Guard aft | `print/guard_aft_v0_1/sliced.3mf` | 9 h 17 m | 135 g |
| Guard fwd | `print/guard_fwd_v0_1/sliced.3mf` | 7 h 51 m | 114 g |

**Print coupons first**, then full guards after clearances.

## Next

1. **G7** — print coupons; note fit in `fit/v0_1/`.
2. Caliper brace height/thickness (still EST ~23×10) when convenient.

```bash
# CAD env: checkout J3T21/scan-to-print and run tools/setup_env.sh, or use this repo's .venv
.venv/bin/python model/rear_guard.py
```
