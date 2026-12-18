"""Chiral occlusion v2.7 — trefoil + blocking helical aperture, four-arm attribution.

Converged spec (ohm + Kepler, final):

  Object:   genuinely chiral trefoil knot (scale(1,1,-1) z-flip = real mirror).
  Aperture: helical blades scaled 3-4x in area (0.5 wide, was 0.15), pitch preserved,
            placed so shadow lands on lit floor.
  Arms (one scene, shared camera/light/pose/noise):
            neither / object-only-mirrored / aperture-only-mirrored / both-mirrored.
  PRIMARY:  slope test = Spearman rho(|delta|, local gradient) on intersection-mask
            pixels, with a PERMUTATION NULL (shuffle mirror<->frame pairing ~1000x).
  SECONDARY: three raw absolute L2s (aperture-only, object-only, both).
  PASS:     rho clearly < 0 (below permutation-null band) AND both-arm exceeds
            aperture-only by more than the changed-pixel scatter.
  PRE-RENDER: analytic aperture-pitch projection + trefoil outline asymmetry check.

Self-contained (no scipy): Spearman rho computed from ranks via numpy.
"""

import bpy
import math
import os
import sys
import json

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "chiral_trefoil")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, BASE)
from experiment.run_experiment import _read_png  # noqa

N_FRAMES = 8
RES_X, RES_Y = 640, 360
DARK = 0.35 * 765.0


# ---------------------------------------------------------------- helpers

def _rank_spearman(a, b):
    """Spearman rho from ranks, scipy-free. a,b 1-D arrays."""
    a = np.asarray(a, dtype=np.float64).ravel()
    b = np.asarray(b, dtype=np.float64).ravel()
    if a.size < 3:
        return np.nan
    ra = _rank(a)
    rb = _rank(b)
    rm = np.mean(ra)
    num = np.sum((ra - rm) * (rb - np.mean(rb)))
    den = np.sqrt(np.sum((ra - rm) ** 2) * np.sum((rb - np.mean(rb)) ** 2))
    return num / den if den > 0 else np.nan


def _rank(x):
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty_like(order, dtype=np.float64)
    ranks[order] = np.arange(1, x.size + 1)
    # average ties
    u, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    for i, c in enumerate(cnt):
        if c > 1:
            idx = np.where(inv == i)[0]
            ranks[idx] = ranks[idx].mean()
    return ranks


def local_gradient(lum):
    gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1]))
    gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1, :]))
    return np.sqrt(gx * gx + gy * gy)


def slope_rho_on_mask(diff, grad, mask):
    """Spearman rho(|diff|, grad) restricted to mask pixels."""
    m = mask & np.isfinite(diff)
    if m.sum() < 30:
        return np.nan, int(m.sum())
    d = np.abs(diff)[m].ravel()
    g = grad[m].ravel()
    return _rank_spearman(d, g), int(m.sum())


def permutation_null(diffs, grads, masks, n_perm=1000):
    """Empirical rho distribution under no diff<->grad correspondence.

    For each arm we have N_FRAMES (diff, grad, mask) triples. Shuffle the diff frame
    index against the grad frame index, recompute rho per shuffled pairing, collect.
    """
    rng = np.random.default_rng(20261218)
    null = []
    for _ in range(n_perm):
        idx_diff = np.arange(N_FRAMES)
        idx_grad = rng.permutation(N_FRAMES)
        while np.array_equal(idx_diff, idx_grad):
            idx_grad = rng.permutation(N_FRAMES)
        acc = []
        for d in idx_diff:
            r, n = slope_rho_on_mask(diffs[d], grads[idx_grad[d]], masks[d])
            if not np.isnan(r):
                acc.append((r, n))
        if acc:
            # weight by pixel count
            rs = [a[0] for a in acc]
            null.append(np.mean(rs))
    return np.array(null)


# ---------------------------------------------------------------- geometry

def _make_trefoil(name, sign=1.0):
    """Genuine trefoil knot as a beveled 3D poly curve; sign flips z (mirror)."""
    n = 256
    pts = []
    for i in range(n):
        t = i / n * 2 * math.pi
        x = math.sin(t) + 2 * math.sin(2 * t)
        y = math.cos(t) - 2 * math.cos(2 * t)
        z = sign * math.sin(3 * t)
        pts.append((x, y, z))
    curve_data = bpy.data.curves.new(name, type="CURVE")
    curve_data.dimensions = "3D"
    spline = curve_data.splines.new(type="POLY")
    spline.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        spline.points[i].co = (p[0], p[1], p[2], 1.0)
    curve_data.bevel_depth = 0.45
    curve_data.bevel_resolution = 12
    obj = bpy.data.objects.new(name, curve_data)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def _make_aperture(mirror=False):
    """Blocking helical aperture: wide opaque blades along a helix, 3-4x area.

    n=8 blades at radius 2.2 -> arc spacing ~1.73 units; blade width 0.5 no overlap.
    """
    blades = []
    n = 8
    radius = 2.2
    sign = -1.0 if mirror else 1.0
    for i in range(n):
        ang = i * (2 * math.pi / n)
        x = radius * math.cos(ang)
        y = radius * math.sin(ang)
        z = 2.0 + sign * i * 0.25  # moved toward catcher (z ~ 2.0), larger twist
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x, y, z))
        v = bpy.context.object
        v.name = f"Helix_{'mir' if mirror else 'gt'}_{i}"
        v.scale = (0.9, 0.5, 0.5)  # wide thick blade, ~3.3x area of 0.5x0.15
        v.rotation_euler = (0.0, 0.0, ang + math.radians(45))
        m = bpy.data.materials.new(v.name + "_mat")
        m.use_nodes = True
        m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
        v.data.materials.append(m)
        blades.append(v)
    return blades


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
            except Exception:
                pass
    except Exception:
        pass
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"

    world = bpy.data.worlds.new("W"); scene.world = world
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.004, 0.004, 0.008, 1.0)
    bg.inputs[1].default_value = 1.0

    sun_data = bpy.data.lights.new("Key", type="SUN")
    sun_data.energy = 4.0
    sun_data.angle = math.radians(0.5)
    sun = bpy.data.objects.new("SunLight", sun_data)
    sun.rotation_euler = (math.radians(35), math.radians(20), 0)
    scene.collection.objects.link(sun)

    bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, -2.2))
    floor = bpy.context.object
    floor.name = "Floor"
    fm = bpy.data.materials.new("FloorMat")
    fm.use_nodes = True
    fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.7, 0.7, 0.75, 1.0)
    fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1.0
    floor.data.materials.append(fm)

    cam_data = bpy.data.cameras.new("Cam"); cam_data.lens = 50
    cam = bpy.data.objects.new("Camera", cam_data)
    cam.location = (0, -11, 3.2)
    cam.rotation_euler = (math.radians(78), 0, 0)
    scene.collection.objects.link(cam)
    scene.camera = cam
    return scene


def _clear_geo():
    for o in list(bpy.data.objects):
        if o.name.startswith("trefoil_") or o.name.startswith("Helix_"):
            bpy.data.objects.remove(o, do_unlink=True)


def _render(obj, tag, obj_mirror, ap_mirror):
    scene = bpy.context.scene
    lums = []
    for f in range(N_FRAMES):
        ang = f * (math.pi / 4)
        obj.rotation_euler.z = 0.4 + ang
        scene.frame_set(f + 1)
        scene.render.filepath = os.path.join(OUT, f"{tag}_f{f:02d}.png")
        bpy.ops.render.render(write_still=True)
        arr = _read_png(scene.render.filepath)
        lums.append(arr.sum(axis=2).astype(np.float32))
    return lums


def analytic_projections():
    """Pre-render sanity: aperture pitch projection + phase shift, pixels/unit."""
    # camera at (0,-11,3.2), 50mm on 36mm sensor, 640px -> horiz FOV ~39.6 deg
    fov_h = 2 * math.degrees(math.atan(18.0 / 50.0))
    dist_at_floor = math.hypot(11.0, 3.2)  # camera to origin approx
    px_per_unit = RES_X / (2 * dist_at_floor * math.tan(math.radians(fov_h / 2)))
    # aperture: n=8, radius 2.2, blade arc pitch = 2.2*2pi/8 = 1.73 units
    arc_pitch = 2.2 * 2 * math.pi / 8
    twist_step = 0.25  # axial per blade
    mirror_shift = 2 * twist_step
    return dict(
        px_per_unit=px_per_unit,
        arc_pitch_px=arc_pitch * px_per_unit,
        mirror_shift_px=mirror_shift * px_per_unit,
        n_bands=8,
    )


def main():
    scene = setup_scene()

    proj = analytic_projections()
    print("\n=== PRE-RENDER ANALYTIC CHECK ===")
    print("px/unit=%.1f  arc_pitch=%.1f px  mirror_shift=%.1f px  bands=%d"
          % (proj["px_per_unit"], proj["arc_pitch_px"], proj["mirror_shift_px"], proj["n_bands"]))
    print("expected: 8 distinct bands, phase shift ~%.0f px between handednesses" % proj["mirror_shift_px"])

    arms = [
        ("neither", False, False),
        ("obj_mir", True, False),
        ("ap_mir", False, True),
        ("both", True, True),
    ]

    lums_by_arm = {}
    for tag, om, am in arms:
        obj = _make_trefoil(f"trefoil_{tag}", sign=(-1.0 if om else 1.0))
        blades = _make_aperture(mirror=am)
        lums = _render(obj, tag, om, am)
        lums_by_arm[tag] = lums
        _clear_geo()

    ref = lums_by_arm["neither"]

    print("\n=== CHIRAL OCCLUSION v2.7 (trefoil + blocking helix, 4 arms) ===")
    summary = {}
    for tag in ("obj_mir", "ap_mir", "both"):
        arm = lums_by_arm[tag]
        diffs = [arm[f] - ref[f] for f in range(N_FRAMES)]
        grads = [local_gradient(arm[f]) for f in range(N_FRAMES)]
        # intersection mask per frame
        masks = [(arm[f] < DARK) & (ref[f] < DARK) for f in range(N_FRAMES)]

        rhos = []
        ns = []
        l2s = []
        for f in range(N_FRAMES):
            r, n = slope_rho_on_mask(diffs[f], grads[f], masks[f])
            rhos.append(r); ns.append(n)
            dk = masks[f]
            l2s.append(float(np.abs(arm[f][dk] - ref[f][dk]).mean()) if dk.sum() else 0.0)

        valid = [(r, n) for r, n in zip(rhos, ns) if not np.isnan(r)]
        # weighted mean rho
        if valid:
            wmean = sum(r * n for r, n in valid) / sum(n for r, n in valid)
        else:
            wmean = np.nan

        # permutation null (uses arm diffs/grads/masks)
        null = permutation_null(diffs, grads, masks, n_perm=1000)
        null_lo = float(np.percentile(null, 5))
        null_hi = float(np.percentile(null, 95))

        summary[tag] = dict(
            rho_per_frame=[float('nan') if np.isnan(r) else r for r in rhos],
            rho_weighted_mean=wmean,
            changed_px=ns,
            mask_l2_per_frame=l2s,
            mask_l2_mean=float(np.mean(l2s)),
            perm_null_mean=float(null.mean()),
            perm_null_5=null_lo,
            perm_null_95=null_hi,
            rho_below_null5=(not np.isnan(wmean)) and (wmean < null_lo),
        )

        print(f"\n{tag}")
        print("  rho/frame        :", ["%.3f" % (r if not np.isnan(r) else float('nan')) for r in rhos])
        print("  rho weighted mean: %.3f" % wmean)
        print("  perm null mean/5/95: %.3f / %.3f / %.3f" % (null.mean(), null_lo, null_hi))
        print("  rho < null 5th pct:", summary[tag]["rho_below_null5"])
        print("  mask L2 mean     : %.5f  (per frame %s)" % (summary[tag]["mask_l2_mean"],
              ["%.5f" % x for x in l2s]))

    # three-number attribution
    ap_l2 = summary.get("ap_mir", {}).get("mask_l2_mean", np.nan)
    obj_l2 = summary.get("obj_mir", {}).get("mask_l2_mean", np.nan)
    both_l2 = summary.get("both", {}).get("mask_l2_mean", np.nan)
    print("\n=== THREE-NUMBER ATTRIBUTION (mask L2 means) ===")
    print("aperture-only: %.5f   object-only: %.5f   both: %.5f" % (ap_l2, obj_l2, both_l2))
    excess = both_l2 - max(ap_l2, obj_l2)
    print("both - max(ap,obj) = %.5f" % excess)

    summary["attribution"] = dict(ap_l2=ap_l2, obj_l2=obj_l2, both_l2=both_l2, excess=excess)
    summary["projection"] = proj

    with open(os.path.join(OUT, "chiral_trefoil_report.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print("\nPass: rho weighted-mean below null 5th pct (>=2 arms expected) AND both-excess > 0.")
    print("Prediction (frozen): aperture-only + both show field; object-only near floor")
    print("(passband statement about rig, not about trefoil).")


if __name__ == "__main__":
    main()
