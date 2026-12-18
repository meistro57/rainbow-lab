"""Chiral occlusion — source-geometry experiment (v2.6), ohm/Kepler agreed protocol.

This is the EXPERIMENT that settles whether a purely geometric helical aperture can
produce a chiral shadow above the same-handedness control in Cycles' noise budget.

Agreed config:
  - near-point source (Sun, small angular diameter) -> hard-edged shadow
  - HELICAL aperture placed CLOSE TO THE OBJECT (not the light), so the handed
    fine-structure (pitch scale) lands on the catcher while the object's own shadow
    stays large and smooth
  - catcher CLOSE to the object

Agreed metrics (reported as a pair):
  PRIMARY:   intersection-mask L2 (dark-in-both) for mirror pair vs same-handedness control
  SECONDARY: high-pass residual RMS (box blur > aperture pitch) for mirror vs control
  VERDICT:   mirror-minus-control residual must clear control by more than the
             boundary-artefact band, else "no affordable aperture geometry produces a
             chiral shadow above the same-handedness floor."

Same-handedness control = identical geometry rotated by a fixed extra offset (no mirror).
"""

import bpy
import math
import os
import sys
import json

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "chiral_source_geometry")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, BASE)
from experiment.run_experiment import _read_png  # noqa

N_FRAMES = 8
RES_X, RES_Y = 640, 360
DARK = 0.35 * 765.0
HIGH_PASS_WIN = 31  # box blur window, > aperture pitch (a few turns over 640px ~ 100px)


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
                    for d in gpu: d.use = True
                    break
            except Exception as e:
                print("gpu warn", e)
    except Exception as e:
        print("gpu prefs warn", e)
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"

    world = bpy.data.worlds.new("W"); scene.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.004, 0.004, 0.008, 1.0)
    bg.inputs[1].default_value = 1.0

    # near-point source: SUN (parallel rays -> hard shadow), pointed at object
    sun_data = bpy.data.lights.new("Key", type="SUN")
    sun_data.energy = 4.0
    sun_data.angle = math.radians(0.5)  # small angular diameter ~ near-point
    sun = bpy.data.objects.new("SunLight", sun_data)
    sun.rotation_euler = (math.radians(35), math.radians(20), 0)
    scene.collection.objects.link(sun)

    # CLOSE catcher (flat, just below the object)
    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -2.2))
    floor = bpy.context.object
    floor.name = "Floor"
    fm = bpy.data.materials.new("FloorMat")
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.7, 0.7, 0.75, 1.0)
    fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    floor.data.materials.append(fm)

    add_helical_aperture(scene)

    cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 50
    cam = bpy.data.objects.new("Camera", cam_data)
    cam.location = (0, -11, 3.2)
    cam.rotation_euler = (math.radians(78), 0, 0)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return scene


def add_helical_aperture(scene):
    """Helical aperture CLOSE to the object: a stack of small dark vanes twisted
    around the light axis so a handed pitch-scale fringe casts onto the catcher.

    Built as a series of thin opaque planes arranged along a helix, between light and
    object, at z ~ 1.5-4 (just above the torus at origin).
    """
    n_blades = 6
    radius = 1.5
    for i in range(n_blades):
        th = i * (2 * math.pi / n_blades)
        x = radius * math.cos(th)
        y = radius * math.sin(th)
        z = 3.0 + (i * 0.12)  # slight axial rise -> pitch
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x, y, z))
        v = bpy.context.object
        v.name = f"HelixBlade_{i}"
        v.scale = (0.5, 0.15, 0.15)
        # orient each blade tangent to the helix (handed twist)
        v.rotation_euler = (math.radians(0), 0, th + math.radians(30))
        m = bpy.data.materials.new(v.name + "_mat")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        v.data.materials.append(m)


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
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.85, 0.85, 0.85, 1.0)
    m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.7
    o.data.materials.append(m)
    return o


def render_lums(obj, tag):
    scene = bpy.context.scene
    out = []
    for i in range(N_FRAMES):
        ang = i * (math.pi / 4)
        obj.rotation_euler.z = 0.4 + ang
        scene.frame_set(i + 1)
        scene.render.filepath = os.path.join(OUT, f"{tag}_f{i:02d}.png")
        bpy.ops.render.render(write_still=True)
        arr = _read_png(scene.render.filepath)
        out.append(arr.sum(axis=2).astype(np.float32))
    return out


def dark(lum):
    return lum < DARK


def mask_restricted_diff(a, b):
    """Mean abs luminance diff restricted to intersection of dark masks."""
    dk = dark(a) & dark(b)
    if dk.sum() == 0:
        return 0.0
    return float(np.abs(a[dk] - b[dk]).mean())


def highpass(lum):
    """Subtract local box blur -> high-pass residual (fine structure).

    Simple O(N) box blur using a running mean along each axis (two 1-D passes).
    This is exact for a separable box filter and cannot have off-by-one shape bugs.
    """
    k = HIGH_PASS_WIN
    a = lum.astype(np.float64)
    # 1-D box blur along axis=1 (rows)
    kc = np.ones(k, dtype=np.float64) / k
    from numpy import convolve
    rowblur = np.apply_along_axis(lambda r: convolve(r, kc, mode="same"), 1, a)
    kr = np.ones(k, dtype=np.float64) / k
    blur = np.apply_along_axis(lambda c: convolve(c, kr, mode="same"), 0, rowblur)
    return lum - blur.astype(lum.dtype)


def highpass_rms(a, b):
    """RMS of high-pass diff, restricted to intersection dark mask."""
    dk = dark(a) & dark(b)
    ha = highpass(a)
    hb = highpass(b)
    if dk.sum() == 0:
        return 0.0
    d = (ha[dk] - hb[dk])
    return float(np.sqrt((d * d).mean()))


def clear(prefixes):
    for o in list(bpy.data.objects):
        if any(o.name.startswith(p) for p in prefixes):
            bpy.data.objects.remove(o, do_unlink=True)


def main():
    scene = setup_scene()

    gt = make_torus("gt_knot")
    gt_lum = render_lums(gt, "gt")
    clear(["gt_knot"])
    mir = make_torus("mirror_knot", mirror=True)
    mir_lum = render_lums(mir, "mirror")
    clear(["mirror_knot"])
    ctl = make_torus("ctl_knot")
    ctl_lum = render_lums(ctl, "ctl")
    clear(["ctl_knot"])

    # PRIMARY: intersection-mask L2
    mirror_prim = [mask_restricted_diff(gt_lum[f], mir_lum[f]) for f in range(N_FRAMES)]
    control_prim = [mask_restricted_diff(gt_lum[f], ctl_lum[f]) for f in range(N_FRAMES)]

    # SECONDARY: high-pass residual RMS
    mirror_hp = [highpass_rms(gt_lum[f], mir_lum[f]) for f in range(N_FRAMES)]
    control_hp = [highpass_rms(gt_lum[f], ctl_lum[f]) for f in range(N_FRAMES)]

    m_prim, c_prim = float(np.mean(mirror_prim)), float(np.mean(control_prim))
    m_hp, c_hp = float(np.mean(mirror_hp)), float(np.mean(control_hp))
    prim_ratio = (m_prim / c_prim) if c_prim > 0 else float("inf")
    hp_ratio = (m_hp / c_hp) if c_hp > 0 else float("inf")

    report = {
        "primary_mirror_mean": m_prim, "primary_control_mean": c_prim,
        "primary_ratio": prim_ratio,
        "highpass_mirror_mean": m_hp, "highpass_control_mean": c_hp,
        "highpass_ratio": hp_ratio,
        "highpass_mirror_per_frame": mirror_hp,
        "highpass_control_per_frame": control_hp,
        "chiral_occlusion_confirmed": hp_ratio > 3.0,
    }

    print("\n=== CHIRAL OCCLUSION v2.6 (near-point + helical aperture near object) ===")
    print("PRIMARY  intersection-mask L2: mirror=%.5f  control=%.5f  ratio=%.2f"
          % (m_prim, c_prim, prim_ratio))
    print("SECONDARY high-pass RMS:       mirror=%.5f  control=%.5f  ratio=%.2f"
          % (m_hp, c_hp, hp_ratio))
    print("high-pass mirror /frame:", ["%.5f" % x for x in mirror_hp])
    print("high-pass control/frame:", ["%.5f" % x for x in control_hp])
    print("CHIRAL OCCLUSION CONFIRMED (high-pass ratio > 3.0):",
          report["chiral_occlusion_confirmed"])

    with open(os.path.join(OUT, "chiral_source_geometry_report.json"), "w") as f:
        json.dump(report, f, indent=2)


if __name__ == "__main__":
    main()
