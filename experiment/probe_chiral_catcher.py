"""Chiral occlusion via non-planar (tilted + twisted) catcher — ohm's #1.

Flat floor is the degenerate receiver: floor and light are related by reflection about
the object's mirror plane, so the projected shadow is reflection-invariant -> achiral.

Break it: make the RECEIVER non-coplanar/asymmetric (a tilted plane, or better a
twisted ribbon catcher), so projection geometry becomes handed. Then the SAME object's
silhouette casts a DIFFERENT pattern than its mirror, because the receiver is no
longer symmetric under the mirror operation.

Critical constraint from ohm: this must be an INDEPENDENT physical encoding of
handedness, not a second reading of the object-space XYZ color map. So here the
illumination channel is disabled (diffuse white object, no emission) and we measure
ONLY the shadow channel, to confirm the tilted catcher alone recovers handedness.

Success: shadow IoU GT-vs-mirror drops below 1.0 (handed signal appears), and the
handed distance is non-trivial.
"""

import bpy
import math
import os
import sys
import json

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "chiral_catcher")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, BASE)
from experiment.run_experiment import extract_masks, _read_png, iou  # noqa

N_FRAMES = 8


def setup_catcher_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        for ct in ("OPTIX", "CUDA"):
            try:
                prefs.compute_device_type = ct
                prefs.get_devices()
                gpu = [d for d in prefs.devices if d.type in ("OPTIX", "CUDA")]
                if gpu:
                    for d in gpu: d.use = True
                    break
            except Exception as e:
                print("gpu warn", e)
    except Exception as e:
        print("gpu prefs warn", e)
    scene.render.resolution_x = 640
    scene.render.resolution_y = 360
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"

    # mid-gray world so catcher (white) vs shadow (darker) vs background are separable
    world = bpy.data.worlds.new("W"); scene.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.35, 0.35, 0.38, 1.0)
    bg.inputs[1].default_value = 1.0

    # key light: near-point/directional for CRISP shadow boundary (handedness lives in the edge)
    light_data = bpy.data.lights.new("Key", type="SUN")
    light_data.energy = 4.0
    light = bpy.data.objects.new("KeyLight", light_data)
    light.location = (7, -4, 9)
    light.rotation_euler = (math.radians(35), math.radians(20), 0)
    scene.collection.objects.link(light)

    # non-planar catcher: a tilted plane rotated well off the horizontal
    # (breaks floor/light reflection symmetry), plus a second tilted wing for a twist
    for i, (loc, rot, scale) in enumerate([
        ((0, 0, -2.6), (math.radians(-38), 0, math.radians(20)), (20, 20, 1)),   # main tilt
        ((-8, 0, -1.2), (math.radians(60), 0, math.radians(-30)), (12, 12, 1)),  # twisted wing
    ]):
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc)
        c = bpy.context.object
        c.name = f"Catcher_{i}"
        c.scale = scale
        c.rotation_euler = rot
        m = bpy.data.materials.new(c.name + "_mat")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.85, 0.85, 0.88, 1.0)
        m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
        c.data.materials.append(m)

    cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 50
    cam = bpy.data.objects.new("Camera", cam_data)
    cam.location = (0, -11, 3.2)
    cam.rotation_euler = (math.radians(78), 0, 0)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return scene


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
        shadow.append(arr.sum(axis=2).astype(np.int16))  # luminance (H,W)
    return shadow


def clear(prefixes):
    for o in list(bpy.data.objects):
        if any(o.name.startswith(p) for p in prefixes):
            bpy.data.objects.remove(o, do_unlink=True)


def main():
    scene = setup_catcher_scene()

    # baseline: render empty scene (no object) -> unshadowed catcher luminance
    scene.render.filepath = os.path.join(OUT, "baseline.png")
    bpy.ops.render.render(write_still=True)
    base = _read_png(scene.render.filepath).sum(axis=2).astype(np.int16)
    shadow_thresh = 38  # luminance drop below unshadowed catcher counts as shadow

    def shadow_mask(lum):
        return (base - lum) > shadow_thresh

    gt = make_torus("gt_knot")
    gt_lum = render_sequence(gt, "gt")
    clear(["gt_knot"])
    mir = make_torus("mirror_knot", mirror=True)
    mir_lum = render_sequence(mir, "mirror")
    clear(["mirror_knot"])

    gt_seq = [shadow_mask(l) for l in gt_lum]
    mir_seq = [shadow_mask(l) for l in mir_lum]
    shadow_ious = [iou(gt_seq[f], mir_seq[f]) for f in range(N_FRAMES)]

    # also report raw luminance L2 (continuous) to characterise magnitude
    l2s = [float(np.sqrt(((gt_lum[f].astype(np.float32) - mir_lum[f].astype(np.float32))**2).mean())) for f in range(N_FRAMES)]

    report = {
        "shadow_iou_per_frame": shadow_ious,
        "shadow_mean": float(np.mean(shadow_ious)),
        "shadow_min": float(np.min(shadow_ious)),
        "luminance_l2_per_frame": l2s,
        "shadow_area_fraction": float(np.mean([m.mean() for m in gt_seq])),
        "tilted_catcher_recovers_handedness": float(np.mean(shadow_ious)) < 0.98,
    }

    print("\n=== CHIRAL CATCHER PROBE v2 (baseline-referenced shadow) ===")
    print("shadow IoU GT-vs-mirror:", ["%.4f" % x for x in shadow_ious])
    print("luminance L2 per frame:", ["%.3f" % x for x in l2s])
    print(f"shadow area fraction (gt): {report['shadow_area_fraction']:.4f}")
    print(f"mean={report['shadow_mean']:.4f}  min={report['shadow_min']:.4f}")
    print("tilted catcher makes shadow discriminate handedness (mean < 0.98):",
          report["tilted_catcher_recovers_handedness"])

    with open(os.path.join(OUT, "chiral_catcher_report.json"), "w") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
