"""Probe: does view-space emission decouple illumination from occlusion?

Claim under test: with Window-space rainbow emission, two different shapes that occupy
overlapping screen regions will produce matched ILLUMINATION while their SHADOW can
diverge. If true, the cross-channel complementarity target becomes buildable.

Compare, on the same two shapes (torus knot vs flattened ribbon):
  - object-space emission (coupled baseline): illumination diverges as shape changes
  - view-space emission (decoupled): illumination stays matched, shadow diverges
"""

import bpy
import math
import os
import sys
import json

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "decouple_probe")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, BASE)
from experiment.run_experiment import (  # noqa
    setup_scene, apply_rainbow_material, extract_masks, _read_png, iou
)
from experiment.materials import apply_rainbow_material_viewspace  # noqa


def make_torus(name):
    bpy.ops.mesh.primitive_torus_add(
        location=(0, 0, 0), major_radius=2.4, minor_radius=0.55,
        major_segments=192, minor_segments=48)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = (0.3, 0.0, 0.4)
    return o


def make_ribbon(name):
    bpy.ops.mesh.primitive_torus_add(
        location=(0, 0, 0), major_radius=2.4, minor_radius=0.55,
        major_segments=192, minor_segments=48)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = (0.3, 0.0, 0.4)
    o.scale = (1.0, 1.0, 0.62)
    return o


def render_frame0(obj, tag, mat_apply):
    scene = bpy.context.scene
    mat_apply(obj)
    scene.frame_set(1)
    scene.render.filepath = os.path.join(OUT, f"{tag}.png")
    bpy.ops.render.render(write_still=True)
    arr = _read_png(scene.render.filepath)
    return extract_masks(arr)


def clear_objects(prefixes):
    for o in list(bpy.data.objects):
        if any(o.name.startswith(p) for p in prefixes):
            bpy.data.objects.remove(o, do_unlink=True)


def main():
    scene = setup_scene()

    results = {"object_space": {}, "view_space": {}}

    # ---- object-space (coupled) baseline ----
    a = make_torus("obj_a")
    b = make_ribbon("obj_b")
    pa = apply_rainbow_material  # object-space
    ia, sa = render_frame0(a, "obj_a_gt", pa)
    ib, sb = render_frame0(b, "obj_b_gt", pa)
    results["object_space"]["illum_iou"] = iou(ia, ib)
    results["object_space"]["shadow_iou"] = iou(sa, sb)
    clear_objects(["obj_a", "obj_b"])

    # ---- view-space (decoupled) variant ----
    a2 = make_torus("vw_a")
    b2 = make_ribbon("vw_b")
    pv = apply_rainbow_material_viewspace
    ia2, sa2 = render_frame0(a2, "vw_a", pv)
    ib2, sb2 = render_frame0(b2, "vw_b", pv)
    results["view_space"]["illum_iou"] = iou(ia2, ib2)
    results["view_space"]["shadow_iou"] = iou(sa2, sb2)
    clear_objects(["vw_a", "vw_b"])

    print("\n=== DECOUPLING PROBE (frame 0) ===")
    print("object-space: illum_iou=%.4f  shadow_iou=%.4f  (coupled baseline)"
          % (results["object_space"]["illum_iou"], results["object_space"]["shadow_iou"]))
    print("view-space:    illum_iou=%.4f  shadow_iou=%.4f  (decoupled variant)"
          % (results["view_space"]["illum_iou"], results["view_space"]["shadow_iou"]))

    decoupled = results["view_space"]["illum_iou"] > results["object_space"]["illum_iou"] + 0.1
    print("\n=> illumination MORE matched under view-space than object-space:",
          decoupled)

    with open(os.path.join(OUT, "probe_report.json"), "w") as f:
        json.dump({"results": results, "illum_more_matched_viewspace": decoupled}, f, indent=2)


if __name__ == "__main__":
    main()
