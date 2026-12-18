"""Probe v2: does view-space emission decouple illumination from occlusion ACROSS rotation?

Frame-0 was degenerate (both shapes span the same screen region). The real test is
the ROTATION SEQUENCE: as the flattened ribbon rotates, its changed self-occlusion
profile should make its SHADOW diverge from the torus knot, while its screen-space
illumination (keyed to where it lands on screen) stays MATCHED.

Compare object-space vs view-space emission across 8 frames:
  - illum_iou_mean: how well the two shapes' illumination match across rotation
  - shadow_drop: how much the shadow matching diverges across rotation (structural signal)

Decoupling = view-space keeps illum_iou_mean HIGH while allowing shadow to diverge;
object-space ties both channels together so a shape change moves both together.
"""

import bpy
import math
import os
import sys
import json

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "decouple_probe2")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, BASE)
from experiment.run_experiment import (  # noqa
    setup_scene, apply_rainbow_material, extract_masks, _read_png, iou
)
from experiment.materials import apply_rainbow_material_viewspace  # noqa

N_FRAMES = 8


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


def render_sequence(obj, tag, mat_apply):
    scene = bpy.context.scene
    mat_apply(obj)
    illum, shadow = [], []
    for i in range(N_FRAMES):
        ang = i * (math.pi / 4)
        obj.rotation_euler.z = 0.4 + ang
        scene.frame_set(i + 1)
        scene.render.filepath = os.path.join(OUT, f"{tag}_f{i:02d}.png")
        bpy.ops.render.render(write_still=True)
        arr = _read_png(scene.render.filepath)
        ill, sh = extract_masks(arr)
        illum.append(ill)
        shadow.append(sh)
    return {"illumination": illum, "shadow": shadow}


def clear(prefixes):
    for o in list(bpy.data.objects):
        if any(o.name.startswith(p) for p in prefixes):
            bpy.data.objects.remove(o, do_unlink=True)


def main():
    scene = setup_scene()
    out = {"object_space": {}, "view_space": {}}

    for mode, mat_fn, pre in (("object_space", apply_rainbow_material, "os"),
                              ("view_space", apply_rainbow_material_viewspace, "vw")):
        tor = make_torus(f"{pre}_torus")
        tor_seq = render_sequence(tor, f"{pre}_torus", mat_fn)
        clear([f"{pre}_torus"])
        rb = make_ribbon(f"{pre}_ribbon")
        rb_seq = render_sequence(rb, f"{pre}_ribbon", mat_fn)
        clear([f"{pre}_ribbon"])

        il_ious = [iou(tor_seq["illumination"][f], rb_seq["illumination"][f]) for f in range(N_FRAMES)]
        sh_ious = [iou(tor_seq["shadow"][f], rb_seq["shadow"][f]) for f in range(N_FRAMES)]
        out[mode] = {
            "illum_iou_mean": float(np.mean(il_ious)),
            "shadow_iou_mean": float(np.mean(sh_ious)),
            "illum_per_frame": il_ious,
            "shadow_per_frame": sh_ious,
        }

    print("\n=== DECOUPLING PROBE v2 (rotation sequence) ===")
    for mode in ("object_space", "view_space"):
        r = out[mode]
        print(f"{mode}: illum_iou_mean={r['illum_iou_mean']:.4f}  shadow_iou_mean={r['shadow_iou_mean']:.4f}")
        print(f"    illum/frame: {['%.3f'%x for x in r['illum_per_frame']]}")
        print(f"    shadow/frame:{['%.3f'%x for x in r['shadow_per_frame']]}")

    # decoupling metric: view-space should spread illum & shadow APART
    # (illum stays high + matched while shadow diverges => only in view-space)
    os_spread = abs(out["object_space"]["illum_iou_mean"] - out["object_space"]["shadow_iou_mean"])
    vw_spread = abs(out["view_space"]["illum_iou_mean"] - out["view_space"]["shadow_iou_mean"])
    print(f"\nillum-shadow spread: object_space={os_spread:.4f}  view_space={vw_spread:.4f}")
    print("=> view-space spreads channels MORE apart:", vw_spread > os_spread + 0.05)

    with open(os.path.join(OUT, "probe2_report.json"), "w") as f:
        json.dump(out, f, indent=2)


if __name__ == "__main__":
    main()
