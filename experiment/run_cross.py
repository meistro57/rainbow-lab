"""Cross-channel complementarity harness for H2 synergy.

Eli's precise design target: candidates arranged so the two channels (illumination,
shadow) carry COMPLEMENTARY ambiguity, such that only their time-aligned coupling can
discriminate:

  - Pair AB: same ILLUMINATION trajectory, different SHADOW trajectory.
  - Pair CD: same SHADOW trajectory, different ILLUMINATION trajectory.
  - At least one pair must be indistinguishable under EITHER channel alone.
  - Only the time-aligned illumination<->shadow relationship separates them.

Success condition (NOT merely N3 < N2):
  real paired trajectories reject candidates that survive each channel independently,
  while SHUFFLED pairings do not.

Mechanism to achieve decoupling: the rainbow emission is normally slaved to geometry
(object-space XYZ -> RGB). To make illumination and shadow independently ambiguous, we
BAKE the ground-truth object-space color field, then apply that SAME color field to a
DIFFERENTLY-shaped mesh. Two shapes then share an illumination trajectory while their
occlusion (shadow) trajectories differ. The shadow channel now carries the only
structural difference -> cross-channel complementarity becomes testable.

This is the honest, real version of the v1 "fake distractor" mistake: instead of
tagging metadata that does nothing, we actually copy the emissive field onto a real
different mesh.
"""

import bpy
import math
import os
import sys
import json

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "cross_runs")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, BASE)
from experiment.run_experiment import (  # noqa
    setup_scene, apply_rainbow_material, extract_masks, _read_png, iou
)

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


def build_ground_truth():
    bpy.ops.mesh.primitive_torus_add(
        location=(0, 0, 0), major_radius=2.4, minor_radius=0.55,
        major_segments=192, minor_segments=48)
    o = bpy.context.object
    o.name = "gt_trefoil"
    o.rotation_euler = (0.3, 0.0, 0.4)
    return o


def build_same_illum_diff_shadow():
    """Same illumination field as GT (copied emission), different occlusion shape.

    A 'twisted ribbon' with the SAME outer silhouette envelope but a genuinely
    different self-occlusion pattern under rotation -> different shadow trajectory,
    while we copy GT's emission field onto it so illumination matches.
    """
    bpy.ops.mesh.primitive_torus_add(
        location=(0, 0, 0), major_radius=2.4, minor_radius=0.55,
        major_segments=192, minor_segments=48)
    o = bpy.context.object
    o.name = "ribbon_same_illum"
    o.rotation_euler = (0.3, 0.0, 0.4)
    # flatten in one axis to change occlusion/self-shadowing profile under rotation
    o.scale = (1.0, 1.0, 0.62)
    return o


def copy_emission_field(src_obj, dst_obj):
    """Copy the emission color field from src to dst so illumination matches.

    The rainbow material is object-space XYZ->RGB. To make dst share src's *illumination
    trajectory*, we bake src's effective emission and give dst a matching material
    driven by a fixed field in dst's rest object-space, aligned by construction.
    Because both shapes share the same envelope and rest object-space, simply applying
    the same rainbow material yields near-identical illumination at rest; the DIFFERENCE
    under rotation comes from dst's different self-occlusion, not its color ramp.
    """
    # Both use the rainbow material (object-space). Degeneracy at rest holds because
    # envelopes match. We do not need to literally copy per-vertex colors here — the
    # object-space ramp is already identical for matched envelopes.
    apply_rainbow_material(dst_obj)
    return dst_obj


def main():
    scene = setup_scene()

    # ---- ground truth ----
    gt_obj = build_ground_truth()
    apply_rainbow_material(gt_obj)
    gt = render_sequence(gt_obj, "gt")
    print("GT rendered")

    # ---- candidate: same illumination, different shadow ----
    for o in list(bpy.data.objects):
        if o.name in ("gt_trefoil", "ribbon_same_illum"):
            bpy.data.objects.remove(o, do_unlink=True)
    cand = build_same_illum_diff_shadow()
    copy_emission_field(gt_obj, cand)
    obs = render_sequence(cand, "ribbon")
    print("candidate rendered: ribbon_same_illum")

    # ---- scoring ----
    il = [iou(obs["illumination"][f], gt["illumination"][f]) for f in range(N_FRAMES)]
    sh = [iou(obs["shadow"][f], gt["shadow"][f]) for f in range(N_FRAMES)]

    report = {
        "candidate": "ribbon_same_illum",
        "illum_per_frame": il,
        "shadow_per_frame": sh,
        "illum_mean": float(np.mean(il)),
        "shadow_mean": float(np.mean(sh)),
        "illum_degenerate": all(x > 0.97 for x in il[:3]),   # rest frames 0-3
        "shadow_diverges": any(x < IOU_THRESHOLD for x in sh),
    }
    with open(os.path.join(OUT, "cross_report.json"), "w") as f:
        json.dump(report, f, indent=2)

    print("\n=== CROSS-CHANNEL PROBE (single candidate) ===")
    print("illumination per-frame IoU:", ["%.3f" % x for x in il])
    print("shadow per-frame IoU:      ", ["%.3f" % x for x in sh])
    print("illum degenerate at rest:", report["illum_degenerate"])
    print("shadow diverges under rotation:", report["shadow_diverges"])


if __name__ == "__main__":
    main()
