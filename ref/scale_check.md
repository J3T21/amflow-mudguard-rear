# Scale check — Amflow PR rear (KIRI)

Scan: `inputs/scan/kiri_raw/3DModel.obj` (KIRI, James Measure & Rescale with **78 mm** linkage span).  
trimesh loads OBJ in **metres** → converted **×1000** to mm.  
Exports: `inputs/scan_raw.stl`, `inputs/scan/scan_mm.stl`, `ref/scan_clean.stl`.

Mesh: **29 176** verts, **58 328** faces (welded, largest component), **open**.  
Extents **205.5 × 306.3 × 282.4 mm**.

## Frame (working)

| Axis | Meaning |
|------|---------|
| **X** | Lateral across the bike |
| **Y** | Up (floor near **Y ≈ −49**) |
| **Z** | Fore–aft |

Brace underside (SCAN approx): **X ≈ −140**, **Y ≈ 159.5**, **Z ≈ −202** (not yet the part origin).

## Checks

| Quantity | Scan (mm) | Caliper (mm) | Error | Notes |
|----------|----------:|-------------:|------:|-------|
| Linkage span (rescale edge) | **78.8** | **78** | +0.8 mm (+1.0 %) | Self-check of KIRI edge |
| Tyre outside knob-to-knob (⊥) | **69.9** | **~68** | +1.9 mm (+2.8 %) | James: about 68; **scan is correct** |

## Verdict: **PASS** — do **not** rescale

James (2026-11-27): scan values are correct; outside knob-to-knob is **about 68 mm**. The right-angle check agrees within “about” tolerance (same stance as fox-awl-front on approximate calipers). Linkage self-check is within ~1 %.

Noise proxy: median edge **2.75 mm** → detail finer than **~8 mm** unreliable.

## Brace / tyre (SCAN, for G3)

| Item | SCAN (mm) |
|------|----------:|
| Brace underside Y | ≈ 159.5 |
| Brace→tyre crown gap at brace Z | ≈ **33** |
| Brace width across stays (ROI) | ≈ 68 |

Brace height/thickness EST 23 / 10 remain caliper asks (scan spans are noisier). See `ref/reference.json` and `ref/sections/`.
