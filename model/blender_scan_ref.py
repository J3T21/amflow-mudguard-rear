"""Blender headless: denoise + symmetrize scan, export ref mesh + section loops.

Usage:
  blender -b --python model/blender_scan_ref.py

Reference only — never print or boolean this mesh.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
SCAN = ROOT / "ref" / "scan_clean.stl"
OUT_STL = ROOT / "ref" / "scan_sym.stl"
OUT_SECTIONS = ROOT / "ref" / "sections" / "shell_stations.json"
OUT_META = ROOT / "ref" / "scan_sym_meta.json"

# Scan-frame brace (G2) → estimate midplane X and axle for station cuts
BRACE = Vector((-140.2, 159.5, -202.0))
TYRE_R = 302.0
BRACE_TO_TYRE = 32.9


def clear_scene():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)


def import_stl(path: Path):
    # Blender 4.0: export_mesh / import_mesh; 4.1+ may use wm.stl_import
    if hasattr(bpy.ops.wm, "stl_import"):
        bpy.ops.wm.stl_import(filepath=str(path))
    else:
        bpy.ops.import_mesh.stl(filepath=str(path))
    obj = bpy.context.selected_objects[0]
    obj.name = "scan"
    return obj


def remesh_smooth(obj, voxel=1.5, smooth_iter=8):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    # STL import can share mesh data — make single-user before apply
    if obj.data.users > 1:
        obj.data = obj.data.copy()
    # Voxel remesh denoise
    mod = obj.modifiers.new("Remesh", "REMESH")
    mod.mode = "VOXEL"
    mod.voxel_size = voxel
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # Smooth
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    for _ in range(smooth_iter):
        bpy.ops.mesh.vertices_smooth(factor=0.5)
    bpy.ops.object.mode_set(mode="OBJECT")


def symmetrize_x(obj, mid_x: float):
    """Mirror +X half onto -X about mid_x (scan lateral midplane)."""
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    # Shift so midplane at X=0
    obj.location.x -= mid_x
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)

    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(obj.data)
    # Delete verts with x < -0.5 (keep +X half + thin center)
    bpy.ops.mesh.select_all(action="DESELECT")
    for v in bm.verts:
        v.select = v.co.x < -0.05
    bmesh.update_edit_mesh(obj.data)
    bpy.ops.mesh.delete(type="VERT")

    # Mirror modifier
    bpy.ops.object.mode_set(mode="OBJECT")
    mir = obj.modifiers.new("Mirror", "MIRROR")
    mir.use_axis[0] = True
    mir.use_clip = True
    bpy.ops.object.modifier_apply(modifier=mir.name)

    # Shift back
    obj.location.x += mid_x
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=False)


def estimate_mid_x(obj) -> float:
    xs = [v.co.x for v in obj.data.vertices]
    return 0.5 * (min(xs) + max(xs))


def cut_section_polyline(obj, z_mm: float, y_min: float, y_max: float, n=80):
    """Intersect mesh with plane Z=z; return XY points sorted by X (scan frame)."""
    # Sample by casting rays / using bmesh bisect on a copy
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    # Bisect keeps geometry; collect cut edges
    cut = bmesh.ops.bisect_plane(
        bm,
        geom=geom,
        plane_co=Vector((0, 0, z_mm)),
        plane_no=Vector((0, 0, 1)),
        clear_inner=False,
        clear_outer=False,
    )
    pts = []
    for e in cut.get("geom_cut", []):
        if isinstance(e, bmesh.types.BMEdge):
            for v in e.verts:
                if y_min <= v.co.y <= y_max:
                    pts.append((round(v.co.x, 3), round(v.co.y, 3), round(v.co.z, 3)))
    bm.free()
    # Unique + sort by X
    uniq = sorted(set(pts), key=lambda p: p[0])
    return uniq


def main():
    if not SCAN.exists():
        print(f"MISSING {SCAN}", file=sys.stderr)
        sys.exit(1)
    clear_scene()
    obj = import_stl(SCAN)
    remesh_smooth(obj, voxel=1.8, smooth_iter=6)
    mid_x = estimate_mid_x(obj)
    # Prefer brace X as midplane for stay symmetry
    mid_x = 0.5 * (mid_x + BRACE.x)
    symmetrize_x(obj, mid_x)

    OUT_STL.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_mesh.stl(filepath=str(OUT_STL), use_selection=True)

    # Stations along Z (fore-aft) around brace
    stations = []
    for dz in (-80, -40, 0, 40, 80, 120):
        z = BRACE.z + dz
        poly = cut_section_polyline(obj, z, y_min=BRACE.y - 90, y_max=BRACE.y + 40)
        if len(poly) < 4:
            continue
        xs = [p[0] for p in poly]
        ys = [p[1] for p in poly]
        half_w = 0.5 * (max(xs) - min(xs))
        y_top = max(ys)
        y_bot = min(ys)
        stations.append(
            {
                "z_mm": z,
                "dz_from_brace_mm": dz,
                "n": len(poly),
                "half_width_mm": round(half_w, 2),
                "y_top_mm": round(y_top, 2),
                "y_bot_mm": round(y_bot, 2),
                "depth_mm": round(y_top - y_bot, 2),
                "points_xyz_mm": poly[:: max(1, len(poly) // 40)],
            }
        )

    OUT_SECTIONS.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "frame": "scan_KIRI_mm",
        "note": "reference only — not for print/boolean",
        "midplane_x_mm": round(mid_x, 2),
        "brace_mm": {"x": BRACE.x, "y": BRACE.y, "z": BRACE.z},
        "stations": stations,
    }
    OUT_SECTIONS.write_text(json.dumps(payload, indent=2))
    meta = {
        "scan_sym_stl": str(OUT_STL.relative_to(ROOT)),
        "sections": str(OUT_SECTIONS.relative_to(ROOT)),
        "midplane_x_mm": round(mid_x, 2),
        "n_stations": len(stations),
    }
    OUT_META.write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
