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

## Next

1. Answer the open questions in `brief.md`.
2. Fill `inputs/calipers.yaml` (values stay null until measured).
3. Drop a KIRI photogrammetry export in `inputs/` if a scan is needed (OBJ is metres; convert ×1000 to mm).
4. Invoke `/scan-to-print` (or run G2 onward once the brief and calipers exist).

```bash
# CAD / slicer env still comes from a checkout of J3T21/scan-to-print
bash tools/setup_env.sh
```
