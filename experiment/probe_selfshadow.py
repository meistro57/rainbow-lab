"""Self-shadowing measurement + variance/separability probe (v2.2).

Eli's pre-run protocol: before running the full H2 test, MEASURE variance and pairwise
separability of each channel. If self-shadow has non-trivial variance and distinguishes
candidates DIFFERENTLY from illumination, then H2 has room.

Self-shadow mask definition: pixels on the object's own surface that are NOT directly
lit by the key light (occluded by the object's own geometry = self-occlusion). This is
the channel sensitive to twist/winding/chirality, unlike the floor shadow.

Implementation: render with ONLY the key light and a dark world, emission OFF, so the
object's visible surface is white where directly lit and dark where self-occluded.
"""
import bpy
import math
import os
import sys
import json

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "selfshadow_probe")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, BASE)
from experiment.run_experiment import (  # noqa
    setup_scene, apply_rainbow_material, extract_masks, _read_png, iou
)

N_FRAMES = 8


def setup_selfshadow_scene():
    """Scene tuned for self-shadow measurement: only key light, dark world, no emission."""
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

    world = bpy.data.worlds.new("W")
    scene.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.001, 0.001, 0.001, 1.0)
    bg.inputs[1].default_value = 1.0

    # key light (directional-ish area) so self-occlusion shadows are crisp
    light_data = bpy.data.lights.new("Key", type="AREA")
    light_data.energy = 3000
    light_data.size = 2.0
    light = bpy.data.objects.new("KeyLight", light_data)
    light.location = (5, -7, 8)
    light.rotation_euler = (math.radians(40), math.radians(25), 0)
    scene.collection.objects.link(light)

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 50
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
    # diffuse white material, no emission, so self-shadow reads as shading
    m = bpy.data.materials.new(name + "_mat")
    m.use_nodes = True
    bsdf = m.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.9, 0.9, 0.9, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.6
    o.data.materials.append(m)
    return o


def selfshadow_mask(arr_rgb):
    """Self-occlusion mask: dark pixels on the object's own surface.

    arr_rgb: uint8 (H,W,3) of the lit-object render (dark world, no emission).
    lit object ~ bright (>= some threshold); self-occluded = dimmer but not background.
    We threshold on brightness: background is ~0, lit surface high, self-shadow mid.
    """
    lum = arr_rgb.sum(axis=2).astype(np.int16)
    # object present where lum above near-black; self-shadow = object but below lit threshold
    object_mask = lum > (255 * 3 * 0.02)      # exclude pure background
    lit = lum >= (255 * 3 * 0.45)             # directly lit
    selfshadow = object_mask & ~lit
    return selfshadow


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
        # illumination channel = object silhouette (lit+selfshadow region)
        object_mask = arr.sum(axis=2).astype(np.int16) > (255 * 3 * 0.02)
        ss = selfshadow_mask(arr)
        illum.append(object_mask)   # silhouette = "surface illumination" channel
        shadow.append(ss)           # self-shadow = occlusion channel
    return {"illumination": illum, "shadow": shadow}


def clear(prefixes):
    for o in list(bpy.data.objects):
        if any(o.name.startswith(p) for p in prefixes):
            bpy.data.objects.remove(o, do_unlink=True)


def main():
    scene = setup_selfshadow_scene()

    gt = make_torus("gt_knot")
    gt_seq = render_sequence(gt, "gt")
    clear(["gt_knot"])
    mir = make_torus("mirror_knot", mirror=True)
    mir_seq = render_sequence(mir, "mirror")
    clear(["mirror_knot"])

    # ---- per-frame channel IoU between GT and mirror ----
    il = [iou(gt_seq["illumination"][f], mir_seq["illumination"][f]) for f in range(N_FRAMES)]
    sh = [iou(gt_seq["shadow"][f], mir_seq["shadow"][f]) for f in range(N_FRAMES)]

    # ---- variance metrics ----
    # channel discriminative variance: how much the IoU itself varies across frames
    # (a frozen channel has IoU ~ constant near 1.0 and low variance)
    il_var = float(np.var(il))
    sh_var = float(np.var(sh))
    il_mean = float(np.mean(il))
    sh_mean = float(np.mean(sh))

    report = {
        "illum_iou_per_frame": il,
        "shadow_iou_per_frame": sh,
        "illum_mean": il_mean, "illum_var": il_var,
        "shadow_mean": sh_mean, "shadow_var": sh_var,
        "shadow_has_variance": sh_var > 0.001,
        "channels_differ": sh_mean < il_mean,  # self-shadow distinguishes more if lower mean IoU
    }

    print("\n=== SELF-SHADOW VARIANCE / SEPARABILITY PROBE ===")
    print("illumination IoU GT-vs-mirror:", ["%.3f" % x for x in il])
    print("self-shadow  IoU GT-vs-mirror:", ["%.3f" % x for x in sh])
    print(f"\nillumination: mean={il_mean:.4f}  var={il_var:.5f}")
    print(f"self-shadow:  mean={sh_mean:.4f}  var={sh_var:.5f}")
    print("self-shadow has discriminative variance:", report["shadow_has_variance"])
    print("self-shadow distinguishes GT/mirror MORE than illumination (lower mean IoU):",
          report["channels_differ"])

    with open(os.path.join(OUT, "selfshadow_report.json"), "w") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
