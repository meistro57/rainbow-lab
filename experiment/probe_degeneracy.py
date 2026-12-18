"""Degeneracy probe: verify distractors are indistinguishable from ground truth at rest.

Precondition for the H2 test: candidates must produce IDENTICAL illumination and
shadow masks at the starting view. If any candidate's rest projection differs, it
will be eliminated by static illumination alone (reproducing the N0=1 collapse) and
the relational signal again has no room to move.

This probe renders frame 0 for each candidate + ground truth and reports per-pair
IoU of illumination and shadow masks. Degeneracy = IoU ~ 1.0 on BOTH channels.
"""

import bpy
import math
import os
import sys

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "probe_runs")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, BASE)
from experiment import geometry as _g  # noqa
from experiment.run_experiment import (
    setup_scene, apply_rainbow_material, extract_masks, _read_png, iou
)
from experiment import degenerate as dg


def render_frame0(obj, tag):
    scene = bpy.context.scene
    scene.render.filepath = os.path.join(OUT, f"{tag}.png")
    scene.frame_set(1)
    bpy.ops.render.render(write_still=True)
    arr = _read_png(scene.render.filepath)
    return extract_masks(arr)


def main():
    scene = setup_scene()
    pool = dg.build_degenerate_pool()

    # render ground truth frame 0
    gt_name, gt_builder = pool[0]
    gt_obj = gt_builder()
    apply_rainbow_material(gt_obj)
    gt_illum, gt_shadow = render_frame0(gt_obj, "gt_frame0")
    print(f"ground truth ({gt_name}) frame0 rendered: illum px={int(gt_illum.sum())}, shadow px={int(gt_shadow.sum())}")

    results = {}
    for name, builder in pool[1:]:
        # clear previous candidate objects
        for o in list(bpy.data.objects):
            if o.name.startswith("knot_"):
                bpy.data.objects.remove(o, do_unlink=True)
        obj = builder()
        apply_rainbow_material(obj)
        ill, sh = render_frame0(obj, f"{name}_frame0")
        results[name] = {
            "illum_iou": iou(ill, gt_illum),
            "shadow_iou": iou(sh, gt_shadow),
        }
        print(f"{name}: illum_iou={results[name]['illum_iou']:.4f}  shadow_iou={results[name]['shadow_iou']:.4f}")

    degenerates = []
    for name, r in results.items():
        d = r["illum_iou"] > 0.97 and r["shadow_iou"] > 0.97
        if d:
            degenerates.append(name)
        print(f"  -> {name}: {'DEGENERATE' if d else 'NOT degenerate'}")

    print("\nSUMMARY: degenerate-at-rest candidates:", degenerates)

    with open(os.path.join(OUT, "probe_report.json"), "w") as f:
        import json
        json.dump({"ground_truth": gt_name, "results": results, "degenerate": degenerates}, f, indent=2)


if __name__ == "__main__":
    main()
