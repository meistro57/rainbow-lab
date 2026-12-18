"""H2 relational/synergistic test on the degenerate (chiral) pool.

Ground truth = right-handed trefoil. Distractors = left-handed mirrors/rewinds that
are DEGENERATE at rest (identical illumination + shadow at frame 0) but diverge under
rotation via mirrored arc<->crossing correspondence.

Hypothesis under test (Eli's H2): the coupled illumination-shadow TRAJECTORY under
rotation rejects more candidates than the static combination. Because static views
are degenerate (N0 ~ N1 ~ N2 ~ all candidates survive), any reduction at N3 must come
from the rotation-linked correspondence — IF it carries information.

Controls:
  - static compatibility (N0, N1, N2)
  - full rotation sequence (N3)
  - shuffle control: permute the shadow frame order independently of illumination
    frame order within each candidate, then recompute joint trajectory compatibility.
    If shuffled ~= real, the coupling is an illusion.

Crucially, the metric for the trajectory is now TIME-ALIGNED: a candidate is
joint-compatible only if, at EACH rotation frame, its illumination AND shadow both
match the ground truth's SAME frame. This is what catches chirality: a mirror's arc
appears/disappears at the mirrored rotation angle, so at intermediate frames its
illumination mask matches a DIFFERENT ground-truth frame -> joint mismatch.
"""

import bpy
import math
import os
import sys
import json

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "h2_runs")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, BASE)
from experiment.run_experiment import (  # noqa
    setup_scene, apply_rainbow_material, extract_masks, _read_png, iou
)
from experiment import degenerate as dg

N_FRAMES = 8
IOU_THRESHOLD = 0.55


def render_sequence(obj, tag):
    scene = bpy.context.scene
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


def main():
    scene = setup_scene()
    pool = dg.build_v2_pool()

    # ground truth
    gt_name, gt_builder = pool[0]
    gt_obj = gt_builder()
    apply_rainbow_material(gt_obj)
    gt = render_sequence(gt_obj, "gt")
    print("GT rendered:", gt_name)

    results = {}
    for name, builder in pool[1:]:
        for o in list(bpy.data.objects):
            if o.name.startswith(("gt_", "trefoil_")):
                bpy.data.objects.remove(o, do_unlink=True)
        obj = builder()
        apply_rainbow_material(obj)
        results[name] = render_sequence(obj, name)
        print("rendered:", name)

    # ---- scoring ----
    all_names = [gt_name] + [n for n, _ in pool[1:]]
    scores = {}
    for name, obs in results.items():
        il = [iou(obs["illumination"][f], gt["illumination"][f]) for f in range(N_FRAMES)]
        sh = [iou(obs["shadow"][f], gt["shadow"][f]) for f in range(N_FRAMES)]
        scores[name] = {"illum": il, "shadow": sh}

    def mean(l):
        return float(np.mean(l))

    N0 = sum(1 for s in scores.values() if mean(s["illum"]) >= IOU_THRESHOLD)
    N1 = sum(1 for s in scores.values() if mean(s["shadow"]) >= IOU_THRESHOLD)
    N2 = sum(1 for s in scores.values() if mean(s["illum"]) >= IOU_THRESHOLD and mean(s["shadow"]) >= IOU_THRESHOLD)

    def joint(s):
        return all(s["illum"][f] >= IOU_THRESHOLD and s["shadow"][f] >= IOU_THRESHOLD for f in range(N_FRAMES))
    N3 = sum(1 for s in scores.values() if joint(s))

    # ---- shuffle control (temporal correspondence) ----
    rng = np.random.default_rng(0)
    shuffled = []
    for trial in range(50):
        surv = 0
        for name, obs in results.items():
            order = rng.permutation(N_FRAMES)
            ok = all(
                iou(obs["illumination"][f], gt["illumination"][f]) >= IOU_THRESHOLD
                and iou(obs["shadow"][int(order[f])], gt["shadow"][f]) >= IOU_THRESHOLD
                for f in range(N_FRAMES)
            )
            if ok:
                surv += 1
        shuffled.append(surv)
    shuffle_mean = float(np.mean(shuffled))

    report = {
        "ground_truth": gt_name,
        "candidates": all_names,
        "iou_threshold": IOU_THRESHOLD,
        "n_frames": N_FRAMES,
        "scores": {k: {"illum": v["illum"], "shadow": v["shadow"]} for k, v in scores.items()},
        "survivor_counts": {"N0": N0, "N1": N1, "N2": N2, "N3": N3},
        "shuffle_control": {"N3_real": N3, "N3_shuffled_mean": shuffle_mean, "trials": 50},
    }
    with open(os.path.join(OUT, "h2_report.json"), "w") as f:
        json.dump(report, f, indent=2)

    print("\n=== H2 RESULT ===")
    print(json.dumps(report["survivor_counts"], indent=2))
    print("shuffle control:", json.dumps(report["shuffle_control"], indent=2))
    print("\nper-candidate per-frame illumination IoU:")
    for name, s in scores.items():
        print(f"  {name}: {['%.3f' % x for x in s['illum']]}")
    print("per-candidate per-frame shadow IoU:")
    for name, s in scores.items():
        print(f"  {name}: {['%.3f' % x for x in s['shadow']]}")


if __name__ == "__main__":
    main()
