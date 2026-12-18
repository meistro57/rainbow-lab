"""Rainbow-projection falsification experiment — measurement harness.

Options A: synthetic ground truth. We render one hidden geometry (the "mystery
object") across a controlled rotation sequence and produce two observable masks per
frame:
  - ILLUMINATION mask : pixels where the emissive spectral ribbon is visible (saturated color)
  - SHADOW mask        : pixels occluded from the key light (dark regions on the floor)

Then we render each candidate geometry under identical conditions and ask, with a
pre-agreed IoU tolerance, which candidates remain compatible with the observations
at each stage:
  N0 = compatible with illumination alone
  N1 = compatible with shadow alone
  N2 = compatible with both static projections
  N3 = compatible with the full rotation sequence (time-aligned coupling)
plus a shuffle control (permute illumination<->shadow temporal correspondence).

Runs fully inside Blender's bundled Python (numpy + mathutils available). No scipy.

Usage:
  blender --background --python experiment/run_experiment.py
"""

import bpy
import math
import os
import json
import importlib.util

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "runs")
os.makedirs(OUT, exist_ok=True)

N_FRAMES = 8
RES_X = 640
RES_Y = 360

# ---- compatibility threshold (pre-agreed, fixed BEFORE looking at results) ----
IOU_THRESHOLD = 0.55   # candidate mask must overlap target mask at IoU >= this to count "compatible"


def setup_scene():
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
                    for d in gpu:
                        d.use = True
                    for d in prefs.devices:
                        if d not in gpu:
                            d.use = False
                    break
            except Exception as e:
                print("gpu warn", e)
    except Exception as e:
        print("gpu prefs warn", e)

    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"

    # near-black world so shadow is legible
    world = bpy.data.worlds.new("W")
    scene.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.008, 0.006, 0.02, 1.0)
    bg.inputs[1].default_value = 1.0

    # key light
    light_data = bpy.data.lights.new("Key", type="AREA")
    light_data.energy = 2200
    light_data.size = 3.0
    light = bpy.data.objects.new("KeyLight", light_data)
    light.location = (7, -4, 9)
    light.rotation_euler = (math.radians(35), math.radians(20), 0)
    scene.collection.objects.link(light)

    # floor to catch shadow
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -2.6))
    floor = bpy.context.object
    floor.name = "Floor"
    fmat = bpy.data.materials.new("FloorMat")
    fmat.use_nodes = True
    fb = fmat.node_tree.nodes["Principled BSDF"]
    fb.inputs["Base Color"].default_value = (0.7, 0.7, 0.75, 1.0)
    fb.inputs["Roughness"].default_value = 1.0
    floor.data.materials.append(fmat)

    # camera
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("Camera", cam_data)
    cam.location = (0, -11, 3.2)
    cam.rotation_euler = (math.radians(78), 0, 0)
    scene.collection.objects.link(cam)
    scene.camera = cam

    return scene


def apply_rainbow_material(obj):
    """Emission rainbow (object-space XYZ -> RGB). This is the 'illumination' surface."""
    mat = bpy.data.materials.new("Iridescent")
    mat.use_nodes = True
    nt = mat.node_tree.nodes
    links = mat.node_tree.links
    sepxyz = nt.new("ShaderNodeSeparateXYZ")
    geom = nt.new("ShaderNodeTexCoord")
    links.new(geom.outputs["Object"], sepxyz.inputs["Vector"])

    def rescale(sock):
        m = nt.new("ShaderNodeMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = 0.20
        links.new(sock, m.inputs[0])
        a = nt.new("ShaderNodeMath"); a.operation = "ADD"; a.inputs[1].default_value = 0.5
        links.new(m.outputs[0], a.inputs[0])
        cl = nt.new("ShaderNodeClamp"); cl.inputs["Min"].default_value = 0.0; cl.inputs["Max"].default_value = 1.0
        links.new(a.outputs[0], cl.inputs["Value"])
        return cl.outputs["Result"]

    rx = rescale(sepxyz.outputs["X"])
    gy = rescale(sepxyz.outputs["Y"])
    bz = rescale(sepxyz.outputs["Z"])
    comb = nt.new("ShaderNodeCombineXYZ")
    links.new(rx, comb.inputs["X"])
    links.new(gy, comb.inputs["Y"])
    links.new(bz, comb.inputs["Z"])
    emit = nt.new("ShaderNodeEmission")
    links.new(comb.outputs["Vector"], emit.inputs["Color"])
    emit.inputs["Strength"].default_value = 4.5
    links.new(emit.outputs[0], nt["Material Output"].inputs["Surface"])
    obj.data.materials.append(mat)


def render_object_sequence(obj, tag):
    """Render obj across N_FRAMES rotations, returning dict of per-frame masks.

    Returns dict with keys 'illumination' and 'shadow', each a list (len N_FRAMES)
    of boolean numpy arrays shaped (RES_Y, RES_X).
    """
    scene = bpy.context.scene
    illum_masks = []
    shadow_masks = []
    for i in range(N_FRAMES):
        ang = i * (math.pi / 4)
        obj.rotation_euler.z = 0.4 + ang
        scene.frame_set(i + 1)
        scene.render.filepath = os.path.join(OUT, f"{tag}_frame_{i:02d}.png")
        bpy.ops.render.render(write_still=True)
        img = np.asarray(
            bpy.data.images.load(scene.render.filepath)
        ) if False else None  # placeholder; we read from disk in extract
        # read from disk into numpy
        arr = np.asarray(_read_png(scene.render.filepath))
        illum, shadow = extract_masks(arr)
        illum_masks.append(illum)
        shadow_masks.append(shadow)
    return {"illumination": illum_masks, "shadow": shadow_masks}


def _read_png(path):
    import struct
    # minimal PNG -> RGB numpy via Blender image load (avoid PIL dependency inside blender python)
    img = bpy.data.images.load(path)
    w, h = img.size
    # get pixels as a flat float list in RGBA
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return (px[:, :, :3] * 255.0).astype(np.uint8)


def extract_masks(arr_rgb):
    """Split an RGB frame into illumination mask (saturated color) and shadow mask (dark).

    arr_rgb: uint8 (H, W, 3).
    illumination: pixels with strong saturation (max-min channel spread) => the emissive ribbon.
    shadow: dark pixels => occluded floor regions.
    """
    h, w, _ = arr_rgb.shape
    spread = arr_rgb.max(axis=2).astype(np.int16) - arr_rgb.min(axis=2).astype(np.int16)
    lum = arr_rgb.sum(axis=2).astype(np.int16)  # brightness
    illum_mask = spread > 60          # saturated => rainbow ribbon
    shadow_mask = lum < (255 * 3 * 0.35)  # dark => shadowed floor
    return illum_mask, shadow_mask


def iou(a, b):
    inter = np.logical_and(a, b).sum()
    union = np.logical_or(a, b).sum()
    if union == 0:
        return 0.0
    return float(inter) / float(union)


def main():
    # late import of geometry builders
    import sys
    sys.path.insert(0, BASE)
    from experiment import geometry

    scene = setup_scene()
    candidates = geometry.build_candidates()

    # ---- ground truth: render the mystery object's observation sequence ----
    # ground truth = torus_knot (first candidate). Render its masks as the target.
    gt_name, gt_builder = candidates[0]
    gt_obj = gt_builder()
    apply_rainbow_material(gt_obj)
    gt_obs = render_object_sequence(gt_obj, "ground_truth")
    print("ground truth rendered:", gt_name)

    # ---- render each candidate ----
    results = {}
    for name, builder in candidates:
        # fresh scene-ish: remove previous object, build new
        for o in list(bpy.data.objects):
            if o.name in ("torus_knot", "flat_torus", "double_loop", "sphere_bulge", "ellipse_ring"):
                bpy.data.objects.remove(o, do_unlink=True)
        obj = builder()
        apply_rainbow_material(obj)
        obs = render_object_sequence(obj, f"candidate_{name}")
        results[name] = obs
        print("candidate rendered:", name)

    # ---- compatibility scoring ----
    # target = ground truth
    scores = {}
    for name, obs in results.items():
        # illumination-only compatibility: mean IoU over frames of illum mask
        il = [iou(obs["illumination"][f], gt_obs["illumination"][f]) for f in range(N_FRAMES)]
        sh = [iou(obs["shadow"][f], gt_obs["shadow"][f]) for f in range(N_FRAMES)]
        scores[name] = {
            "illum_iou_mean": float(np.mean(il)),
            "shadow_iou_mean": float(np.mean(sh)),
            "illum_per_frame": il,
            "shadow_per_frame": sh,
        }

    # ---- survivor counts ----
    # N0: illumination alone compatible (mean illum IoU >= threshold)
    # N1: shadow alone compatible
    # N2: both static (illum AND shadow compatible)
    # N3: full rotation sequence compatible (time-aligned: all frames above threshold)
    N0 = sum(1 for s in scores.values() if s["illum_iou_mean"] >= IOU_THRESHOLD)
    N1 = sum(1 for s in scores.values() if s["shadow_iou_mean"] >= IOU_THRESHOLD)
    N2 = sum(1 for s in scores.values()
             if s["illum_iou_mean"] >= IOU_THRESHOLD and s["shadow_iou_mean"] >= IOU_THRESHOLD)
    # temporal coupling: candidate must match target's per-frame illum AND shadow trajectory jointly
    def joint_compatible(s):
        return all(
            s["illum_per_frame"][f] >= IOU_THRESHOLD and s["shadow_per_frame"][f] >= IOU_THRESHOLD
            for f in range(N_FRAMES)
        )
    N3 = sum(1 for s in scores.values() if joint_compatible(s))

    # ---- shuffle control ----
    # permute temporal correspondence between illum & shadow within each candidate,
    # then recompute joint compatibility. If shuffle ~= real, coupling is an illusion.
    rng = np.random.default_rng(0)
    shuffled_survivors = []
    for trial in range(20):
        surv = 0
        for name, obs in results.items():
            # shuffle shadow frame order, keep illumination fixed
            order = rng.permutation(N_FRAMES)
            ok = all(
                obs["illumination"][f] is not None and  # noqa
                iou(obs["illumination"][f], gt_obs["illumination"][f]) >= IOU_THRESHOLD and
                iou(obs["shadow"][int(order[f])], gt_obs["shadow"][f]) >= IOU_THRESHOLD
                for f in range(N_FRAMES)
            )
            if ok:
                surv += 1
        shuffled_survivors.append(surv)
    shuffle_mean = float(np.mean(shuffled_survivors))

    report = {
        "ground_truth": gt_name,
        "iou_threshold": IOU_THRESHOLD,
        "n_frames": N_FRAMES,
        "scores": scores,
        "survivor_counts": {"N0": N0, "N1": N1, "N2": N2, "N3": N3},
        "shuffle_control": {"N3_shuffled_mean": shuffle_mean, "N3_real": N3},
    }

    out_path = os.path.join(OUT, "report.json")
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)
    print("REPORT WRITTEN:", out_path)
    print(json.dumps(report["survivor_counts"], indent=2))
    print("shuffle control:", report["shuffle_control"])


if __name__ == "__main__":
    main()
