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

## Next

1. Answer the open questions in `brief.md`.
2. Fill `inputs/calipers.yaml` (values stay null until measured).
3. Drop a KIRI photogrammetry export in `inputs/` if a scan is needed (OBJ is metres; convert ×1000 to mm).
4. Run the gates from scan-to-print, starting at G2 once the brief and calipers exist.

```bash
# from a checkout of J3T21/scan-to-print, pointed at this tree
bash tools/setup_env.sh
```
