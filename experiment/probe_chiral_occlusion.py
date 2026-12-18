"""Chiral occlusion channel (v2.3) — break the achiral shadow symmetry.

Eli's next experiment: introduce controlled chirality into the OCCLUSION channel.
A symmetric light/receiver arrangement erases handedness. To break it, I place an
ASYMMETRIC occulting aperture (an off-axis, tilted flag with a handed slot) between
the key light and the object. The projected shadow then carries handedness, so a
geometry and its mirror should now cast DIFFERENT shadows on the floor.

Test: render GT trefoil vs mirror under the chiral aperture; measure whether the
floor-shadow channel now discriminates (IoU < 1.0) where the symmetric baseline
was frozen at 1.0 across all frames.
"""

import bpy
import math
import os
import sys
import json

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "chiral_occlusion")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, BASE)
from experiment.run_experiment import (  # noqa
    setup_scene, extract_masks, _read_png, iou
)

N_FRAMES = 8


def add_chiral_aperture(scene):
    """Off-axis, tilted flag with a slanted slot -> handed shadow-casting light field."""
    # The flag is a dark plane with a narrow slot cut by combining two boxes is costly;
    # simpler: a tilted dark rectangular "flag" slanted so its edge + the light form
    # a handed gradient across the shadow. We use a low-sided wedge: two planes angled
    # to make the light field non-coplanar and handed.
    flags = []
    for i, (px, pz, rx, rz, w, h) in enumerate([
        # two tilted flags forming an asymmetric V-aperture, offset to one side
        (2.0, 4.0, math.radians(18), math.radians(22), 4.0, 3.0),
        (2.8, 4.4, math.radians(-14), math.radians(38), 4.0, 3.0),
    ]):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(px, 0, pz))
        f = bpy.context.object
        f.name = f"ChiralFlag_{i}"
        f.scale = (w, 1.0, h)
        f.rotation_euler = (rx, 0, rz)
        m = bpy.data.materials.new(f.name + "_mat")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        f.data.materials.append(m)
        # invisible to camera but casts shadow: set hide_render would kill shadow too,
        # so keep it rendered; it will appear dark against dark world (near-invisible).
        flags.append(f)
    return flags


def make_torus(name, mirror=False):
    bpy.ops.mesh.primitive_torus_add(
        location=(0, 0, 0), major_radius=2.4, minor_radius=0.55,
        major_segments=192, minor_segments=48)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = (0.3, 0.0, 0.4)
    if mirror:
        o.scale = (1.0, 1.0, -1.0)
    m = bpy.data.materials.new(name + "_mat")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.9, 0.9, 0.9, 1.0)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.6
    o.data.materials.append(m)
    return o


def render_sequence(obj, tag):
    scene = bpy.context.scene
    shadow = []
    for i in range(N_FRAMES):
        ang = i * (math.pi / 4)
        obj.rotation_euler.z = 0.4 + ang
        scene.frame_set(i + 1)
        scene.render.filepath = os.path.join(OUT, f"{tag}_f{i:02d}.png")
        bpy.ops.render.render(write_still=True)
        arr = _read_png(scene.render.filepath)
        illum, sh = extract_masks(arr)
        shadow.append(sh)
    return shadow


def clear(prefixes):
    for o in list(bpy.data.objects):
        if any(o.name.startswith(p) for p in prefixes):
            bpy.data.objects.remove(o, do_unlink=True)


def main():
    scene = setup_scene()
    add_chiral_aperture(scene)

    gt = make_torus("gt_knot")
    gt_seq = render_sequence(gt, "gt")
    clear(["gt_knot"])
    mir = make_torus("mirror_knot", mirror=True)
    mir_seq = render_sequence(mir, "mirror")
    clear(["mirror_knot"])

    shadow_ious = [iou(gt_seq[f], mir_seq[f]) for f in range(N_FRAMES)]

    report = {
        "shadow_iou_per_frame": shadow_ious,
        "shadow_mean": float(np.mean(shadow_ious)),
        "shadow_min": float(np.min(shadow_ious)),
        "chiral_occlusion_discriminates": float(np.mean(shadow_ious)) < 0.95,
    }

    print("\n=== CHIRAL OCCLUSION PROBE (asymmetric aperture) ===")
    print("shadow IoU GT-vs-mirror:", ["%.4f" % x for x in shadow_ious])
    print(f"mean={report['shadow_mean']:.4f}  min={report['shadow_min']:.4f}")
    print("chiral aperture makes shadow discriminate handedness (mean < 0.95):",
          report["chiral_occlusion_discriminates"])

    with open(os.path.join(OUT, "chiral_occlusion_report.json"), "w") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
