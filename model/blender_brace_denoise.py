"""Blender headless: denoise brace-band crop → ref/brace_band_smooth.stl.

Reference only — never print or boolean this mesh.

Usage:
  blender -b --python model/blender_brace_denoise.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
SCAN = ROOT / "ref" / "scan_clean.stl"
ENV = ROOT / "ref" / "sections" / "molded_envelope.json"
OUT_STL = ROOT / "ref" / "brace_band_smooth.stl"
OUT_META = ROOT / "ref" / "brace_band_smooth_meta.json"

# Part-frame brace band (same as extract_brace_solid crop)
X_HALF = 40.0
Y_LO, Y_HI = -18.0, 22.0
Z_LO, Z_HI = 328.0, 365.0
VOXEL = 0.7  # brace crop is small; 1.8 mm collapses it
SMOOTH_ITERS = 8


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def import_stl(path: Path):
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(path))
    else:
        bpy.ops.import_mesh.stl(filepath=str(path))
    obj = bpy.context.selected_objects[0]
    obj.name = "scan"
    return obj


def scan_to_part(obj, ax):
    """Apply part_X=scan_X-ax; part_Y=scan_Z-az; part_Z=scan_Y-ay via vertex rewrite."""
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    ax0, ax1, ax2 = float(ax[0]), float(ax[1]), float(ax[2])
    for v in bm.verts:
        sx, sy, sz = v.co.x, v.co.y, v.co.z
        # part frame
        v.co.x = sx - ax0
        v.co.y = sz - ax2
        v.co.z = sy - ax1
    bm.to_mesh(me)
    bm.free()
    me.update()


def crop_brace_band(obj):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(obj.data)
    bpy.ops.mesh.select_all(action="DESELECT")
    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        keep = (abs(x) <= X_HALF) and (Y_LO <= y <= Y_HI) and (Z_LO <= z <= Z_HI)
        v.select = not keep
    bmesh.update_edit_mesh(obj.data)
    bpy.ops.mesh.delete(type="VERT")
    bpy.ops.object.mode_set(mode="OBJECT")


def remesh_smooth(obj, voxel=VOXEL, smooth_iter=SMOOTH_ITERS):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    mod = obj.modifiers.new("Remesh", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = voxel
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    for _ in range(smooth_iter):
        bpy.ops.mesh.vertices_smooth(factor=0.5)
    bpy.ops.object.mode_set(mode="OBJECT")


def main():
    if not SCAN.exists():
        print(f"MISSING {SCAN}", file=sys.stderr)
        sys.exit(1)
    if not ENV.exists():
        print(f"MISSING {ENV}", file=sys.stderr)
        sys.exit(1)
    ax = json.loads(ENV.read_text())["axle_in_scan_mm"]

    clear_scene()
    obj = import_stl(SCAN)
    scan_to_part(obj, ax)
    crop_brace_band(obj)
    n_before = len(obj.data.vertices)
    if n_before < 50:
        print(f"brace crop too small: {n_before} verts", file=sys.stderr)
        sys.exit(2)
    remesh_smooth(obj, voxel=VOXEL, smooth_iter=SMOOTH_ITERS)
    n_after = len(obj.data.vertices)
    # If remesh collapsed the band, retry smooth-only (no remesh)
    if n_after < 100:
        print(f"remesh collapsed ({n_after} verts) — smooth-only retry", file=sys.stderr)
        clear_scene()
        obj = import_stl(SCAN)
        scan_to_part(obj, ax)
        crop_brace_band(obj)
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        for _ in range(SMOOTH_ITERS):
            bpy.ops.mesh.vertices_smooth(factor=0.5)
        bpy.ops.object.mode_set(mode="OBJECT")
        n_after = len(obj.data.vertices)
        meta_method = "crop_brace_band + vertex_smooth_only"
    else:
        meta_method = "crop_brace_band + voxel_remesh + vertex_smooth"

    OUT_STL.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    # Blender 4.0: export_mesh.stl; 4.2+: wm.stl_export
    exported = False
    try:
        bpy.ops.export_mesh.stl(filepath=str(OUT_STL), use_selection=True)
        exported = True
    except Exception:
        pass
    if not exported:
        bpy.ops.wm.stl_export(filepath=str(OUT_STL), export_selected_objects=True)

    meta = {
        "frame": "part_axle",
        "source": str(SCAN.relative_to(ROOT)),
        "output": str(OUT_STL.relative_to(ROOT)),
        "method": meta_method,
        "voxel_mm": VOXEL,
        "smooth_iters": SMOOTH_ITERS,
        "crop": {"x_half": X_HALF, "y": [Y_LO, Y_HI], "z": [Z_LO, Z_HI]},
        "n_verts_before_remesh": n_before,
        "n_verts_after": n_after,
        "note": "reference only — never print or boolean",
    }
    OUT_META.write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
