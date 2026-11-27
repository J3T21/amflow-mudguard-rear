# Scale check — Amflow PR rear (KIRI)

Scan: `inputs/scan/kiri_raw/3DModel.obj` (KIRI, James Measure & Rescale with **78 mm** linkage span).  
trimesh loads OBJ in **metres** → converted **×1000** to mm.  
Exports: `inputs/scan_raw.stl`, `inputs/scan/scan_mm.stl`, `ref/scan_clean.stl` (largest component, welded).

Mesh: **29 233** verts, **58 328** faces after weld, **open** (not watertight).  
Extents **205.5 × 306.3 × 282.4 mm**.

## Frame (working hypothesis)

| Axis | Meaning |
|------|---------|
| **X** | Lateral across the bike (tyre width measured along X) |
| **Y** | Up (floor band near **Y ≈ −49**) |
| **Z** | Fore–aft in the wheel plane |

Origin is still the KIRI export frame (not yet rebased to the brace). JSON: `ref/scale_check.json`.

## Checks

| Quantity | Scan (mm) | Caliper (mm) | Error | Notes |
|----------|----------:|-------------:|------:|-------|
| Linkage span (rescale edge), mean-center Z | **78.80** | **78** | **+0.80 mm (+1.02 %)** | X≈−90±18, clusters Z≈−323 / −245, Y 50–120 |
| Linkage span, best mode-to-mode | **78.54** | **78** | **+0.54 mm (+0.69 %)** | X≈−60, Y 50–120 |
| Tyre width w90 median (⊥ check) | **67.12** | ~**70** EST | **−2.88 mm (−4.11 %)** | Y 90–120, clean Z stations |
| Tyre width w98 median | **69.04** | ~**70** EST | **−0.96 mm (−1.37 %)** | same stations |

Strict G2 gate: second caliper distance within **0.5 % or 0.3 mm**.

## Verdict: **FAIL** (strict) — do **not** rescale yet

- The **78 mm** rescale edge is recoverable on the mesh to about **+0.7–1.0 %** (click / cluster ambiguity).
- The only right-angle check available is tyre width, given as **about 70** (EST). w90 is **−4.1 %**; knobby-sensitive w98 is **−1.4 %**.
- Implied factors if forced (not applied): tyre w90→70 ⇒ **×1.043**; linkage mean→78 ⇒ **×0.990**. They disagree — do not pick one silently.

Noise proxy: median edge **2.75 mm** → detail finer than **~8 mm** (3×) is unreliable.

## Open asks for James (need one to continue G2)

1. **Caliper tyre width** at the crown (knob-to-knob or carcass — say which), to replace the “about 70” EST, **or**
2. **Waive** the strict tyre check and accept the KIRI 78 mm scale as-is (PASS-by-waiver), **or**
3. Point to the **exact two linkage landmarks** you clicked in KIRI (photo or description) so the 78 mm edge can be remeasured cleanly.

Also still open from G0: `brace_to_tyre` (maximize clearance), brace ~23×10 EST.
