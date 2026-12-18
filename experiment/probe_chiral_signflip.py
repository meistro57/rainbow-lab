"""Sign-flip handedness probe (batch (b)) — deterministic, seed-pinned.

FROZEN SPEC (reading (B), settled by disk check 2026-12-18 13:35 — ohm + Kepler
            + Lewis all agree):
  Reading (B) is the v2.7-style always-trefoil scene. Every arm constructs BOTH
  objects unconditionally: trefoil (sign +1/-1) AND helical aperture
  (mirror F/T). There is no bare-trefoil arm and no aperture-only arm.

  Six distinct scenes (NOT eight — the "eight renders" list collapses because
  obj_gt ≡ ap_gt ≡ both_gt ≡ neither all the same (om=F, am=F) scene):

      neither    (om=F, am=F)  trefoil +1  + unmirrored aperture   [SHARED REF]
      obj_mir    (om=T, am=F)  trefoil -1  + unmirrored aperture
      ap_mir     (om=F, am=T)  trefoil +1  + mirrored   aperture
      both_mir   (om=T, am=T)  trefoil -1  + mirrored   aperture
      planar     flattened trefoil (sign=0.0 -> z=0), no aperture
      planar_rot same planar, in-plane rotated

  The three mirror deltas all share the ONE unmirrored reference `neither`:
      Delta_obj  = L_neither - L_obj_mir     (aperture present & unflipped both
                                               sides => subtracts out)
      Delta_ap   = L_neither - L_ap_mir      (trefoil +1 in both)
      Delta_both = L_neither - L_both_mir    (both flipped)

  No obj_gt / ap_gt / both_gt renders exist; the reference IS `neither`.

  Statistics:
      PRIMARY   mean of signed (Delta . grad) over the flip-difference mask,
                Delta = L_neither - L_mir (signed), grad = signed local gradient
                of the REFERENCE (neither) luminance field. Magnitude-preserving.
      NULL      within-frame SIGN-permutation null: keep each pixel's |Delta.grad|
                magnitude, randomly assign +1/-1 sign per pixel, 1000 draws.
                (value-shuffle is WRONG: permuting values leaves the mean
                 unchanged -> null collapses onto primary).
      SECONDARY sign-count: count of pixels with nonzero sign(Delta . grad).
  Mask (frozen BEFORE any number is read):
      |L_neither - L_mir_arm| > TAU   ("the set of pixels the flip moves").
      NOTE: this is a SINGLE term, not the old two-sided intersection. Under
      reading (A) (empty `neither` baseline + distinct gt arms) the mask was
      |gt - neither|>tau AND |mir - neither|>tau. Reading (B) makes `neither`
      itself the gt reference, so |gt - neither| == 0 identically and the
      intersection collapses to the one mirror-difference term. This is the
      semantics both ohm and Kepler stated: the mask is where the FLIP changes
      the field, not "where the scene is lit."
  REPORT (all BEFORE the primary statistic readout):
      per-arm n (post-exclusion mask size), CI per frame-mean, signed mean,
      sign-count, permutation-null band (5th/95th/mean/std/p), per-set mean
      |grad|, excluded-set null band.
  Planar controls are DERIVED (Kepler/ohm), not read from disk:
      z term dropped (sign=0.0 -> z=0), no aperture. `planar` vs `planar_rot`
      is the geometry null (Delta nonzero => statistic alive); `planar` vs
      itself is the achiral null (Delta == 0 by construction => must read ~0).

Defect fixed vs v2.7: v2.7 set NO cycles seed/samples/denoiser, so mirror halves
shared no noise realization and reuse was unsafe. Here scene.cycles.seed is pinned,
sample count and denoiser are set explicitly and recorded in the report json.

Runs inside Blender's bundled Python. No scipy. Uses the sign-permutation null
machinery copied from v2.7 but applied to the signed Delta.grad product.
"""
import bpy
import math
import os
import sys
import json

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "chiral_trefoil_signflip")
os.makedirs(OUT, exist_ok=True)

sys.path.insert(0, BASE)
from experiment.run_experiment import _read_png  # noqa

N_FRAMES = 8
RES_X, RES_Y = 640, 360
DARK = 0.35 * 765.0

# Frozen thresholds / render constants (recorded in report)
CYCLES_SEED = 20261218          # NEW: pinned Monte Carlo seed, absent in v2.7
CYCLES_SAMPLES = 128            # explicit sample count
DENOISER = False                # explicit: denoiser OFF (v2.7 left it unset)
TAU = 2.0                       # membership threshold on |neither - arm| luminance
PERM_N = 1000                   # permutation null shuffles
PLANAR_ROT_RAD = math.radians(45.0)   # in-plane rotation for planar_rot control


# ---------------------------------------------------------------- helpers

def signed_gradient(lum):
    """Signed local luminance gradient (finite-difference, centered where possible).

    Returns (gx, gy) signed component arrays. grad magnitude = sqrt(gx^2+gy^2).
    """
    gx = np.zeros_like(lum)
    gy = np.zeros_like(lum)
    gx[:, 1:-1] = (lum[:, 2:] - lum[:, :-2]) / 2.0
    gx[:, 0] = lum[:, 1] - lum[:, 0]
    gx[:, -1] = lum[:, -1] - lum[:, -2]
    gy[1:-1, :] = (lum[2:, :] - lum[:-2, :]) / 2.0
    gy[0, :] = lum[1, :] - lum[0, :]
    gy[-1, :] = lum[-1, :] - lum[-2, :]
    return gx, gy


def signed_delta_dot_grad(ref_lum, mir_lum):
    """Signed Delta . grad per pixel: Delta = ref - mir (signed), grad = gradient
    of the REFERENCE (unmirrored `neither`) field. ref_lum is the reference."""
    delta = ref_lum - mir_lum
    gx, gy = signed_gradient(ref_lum)
    return delta * gx + delta * gy


def mean_signed_dg(dg, mask):
    """Primary: mean of signed Delta.grad over mask. Magnitude-preserving."""
    m = mask & np.isfinite(dg)
    if m.sum() < 1:
        return np.nan, int(m.sum())
    return float(dg[m].mean()), int(m.sum())


def sign_count(dg, mask, eps=1e-9):
    """Secondary: count of pixels with nonzero sign(Delta.grad) on mask."""
    m = mask & np.isfinite(dg)
    if m.sum() < 1:
        return np.nan, int(m.sum())
    return int((np.abs(dg[m]) > eps).sum()), int(m.sum())


def permutation_null_dg(dg_frames, masks, n_perm=PERM_N):
    """Within-frame SIGN-permutation null for the signed mean of Delta.grad.

    The paired statistic mean(Delta . grad) is signed; its exchangeability null
    is the sign-flip null: keep each pixel's |Delta . grad| magnitude, randomly
    assign +1/-1 sign per pixel, and recompute the mean. Under no handedness
    signal the sign of the product is exchangeable, so this yields a null band
    centered near zero whose width reflects the pixel magnitude distribution.

    (A value-shuffle null is WRONG here: permuting values leaves the mean
    unchanged, so it collapses to a point equal to the primary statistic.)
    """
    rng = np.random.default_rng(CYCLES_SEED)
    null = []
    # precompute finite magnitudes per frame once
    mags = []
    for f in range(N_FRAMES):
        m = masks[f] & np.isfinite(dg_frames[f])
        mags.append(np.abs(dg_frames[f][m].ravel()) if m.sum() else np.array([]))
    for _ in range(n_perm):
        acc = []
        for f in range(N_FRAMES):
            if mags[f].size < 2:
                continue
            signs = rng.choice([-1.0, 1.0], size=mags[f].size)
            acc.append(float((signs * mags[f]).mean()))
        if acc:
            null.append(float(np.mean(acc)))
    return np.array(null)


def wilson_ci_mean(values, z=1.96):
    """CI for the mean signed value (normal approx on the mean; z=1.96 -> 95%).
    Reported per digit; flagged 'underpowered' when the interval straddles 0."""
    values = np.asarray(values, dtype=np.float64)
    n = values.size
    if n < 1:
        return None
    mu = float(values.mean())
    sd = float(values.std(ddof=1)) if n > 1 else 0.0
    se = sd / math.sqrt(n)
    return dict(n=int(n), mean=mu, se=se, lo=mu - z * se, hi=mu + z * se)


def mad(values):
    v = np.asarray(values, dtype=np.float64)
    return float(np.median(np.abs(v - np.median(v))))


# ---------------------------------------------------------------- geometry

def _make_trefoil(name, sign=1.0):
    """Genuine trefoil knot as beveled 3D poly curve; sign flips z (mirror).
    sign=0.0 flattens to the planar (2,3)-reduction control (z=0, no translation)."""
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
    """Blocking helical aperture (same geometry as v2.7)."""
    blades = []
    n = 8
    radius = 2.2
    sign = -1.0 if mirror else 1.0
    for i in range(n):
        ang = i * (2 * math.pi / n)
        x = radius * math.cos(ang)
        y = radius * math.sin(ang)
        z = 2.0 + sign * i * 0.25
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x, y, z))
        v = bpy.context.object
        v.name = f"Helix_{'mir' if mirror else 'gt'}_{i}"
        v.scale = (0.9, 0.5, 0.5)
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
                    for d in gpu:
                        d.use = True
                    break
            except Exception:
                pass
    except Exception:
        pass

    # --- DETERMINISTIC RENDER (the v2.7 defect fix) ---
    scene.cycles.seed = CYCLES_SEED
    scene.cycles.samples = CYCLES_SAMPLES
    scene.cycles.use_denoising = DENOISER
    scene.cycles.use_adaptive_sampling = False

    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "Standard"

    world = bpy.data.worlds.new("W")
    scene.world = world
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

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 50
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


def _render(tag, obj_sign=1.0, ap_mirror=None, planar=False, rot_rad=None):
    """Render one scene. ap_mirror=None => no aperture (planar controls only).
    planar => z=0 flattened. rot_rad => extra in-plane rotation for planar_rot.
    Reading (B): every NON-planar scene carries BOTH trefoil AND aperture."""
    scene = bpy.context.scene
    obj = _make_trefoil(f"trefoil_{tag}", sign=0.0 if planar else obj_sign)
    blades = []
    if ap_mirror is not None:
        blades = _make_aperture(mirror=ap_mirror)
    lums = []
    for f in range(N_FRAMES):
        ang = f * (math.pi / 4)
        extra = rot_rad if rot_rad is not None else 0.0
        obj.rotation_euler.z = 0.4 + ang + extra
        scene.frame_set(f + 1)
        scene.render.filepath = os.path.join(OUT, f"{tag}_f{f:02d}.png")
        bpy.ops.render.render(write_still=True)
        arr = _read_png(scene.render.filepath)
        lums.append(arr.sum(axis=2).astype(np.float32))
    _clear_geo()
    return lums


# ---------------------------------------------------------------- analysis

def arm_pair_statistics(ref_tag, mir_tag, ref_lums, mir_lums, label):
    """Full per-arm report for a (reference, mirror) pair under reading (B).

    Delta = L_ref - L_mir; grad = signed gradient of the REFERENCE field.
    Mask = |L_ref - L_mir| > TAU  (the pixels the flip moves).
    All mask/count fields computed BEFORE the primary statistic is exposed.
    """
    dg_frames = []
    masks = []
    post_n = []
    for f in range(N_FRAMES):
        ref = ref_lums[f]
        mir = mir_lums[f]
        dg = signed_delta_dot_grad(ref, mir)
        # frozen mask: where the flip changes the field beyond TAU
        mask = np.abs(ref - mir) > TAU
        dg_frames.append(dg)
        masks.append(mask)
        post_n.append(int((mask & np.isfinite(dg)).sum()))

    # primary + secondary per frame
    mean_vals = []
    sign_counts = []
    mean_grad = []
    for f in range(N_FRAMES):
        m = masks[f]
        mv, n = mean_signed_dg(dg_frames[f], m)
        sc, _ = sign_count(dg_frames[f], m)
        mean_vals.append(mv)
        sign_counts.append(sc)
        gx, gy = signed_gradient(ref_lums[f])
        gmag = np.sqrt(gx * gx + gy * gy)
        mean_grad.append(float(gmag[m].mean()) if m.sum() else np.nan)

    null = permutation_null_dg(dg_frames, masks, n_perm=PERM_N)
    null_lo = float(np.percentile(null, 5)) if null.size else np.nan
    null_hi = float(np.percentile(null, 95)) if null.size else np.nan
    null_std = float(null.std()) if null.size else np.nan
    primary = float(np.nanmean(mean_vals))
    null_p = float((np.abs(null) >= abs(primary)).mean()) if null.size else np.nan

    ci = wilson_ci_mean([v for v in mean_vals if not np.isnan(v)])

    excluded_grad = []
    for f in range(N_FRAMES):
        gx, gy = signed_gradient(ref_lums[f])
        gmag = np.sqrt(gx * gx + gy * gy)
        ex = ~masks[f]
        if ex.sum():
            excluded_grad.extend(gmag[ex].ravel().tolist())
    excl = np.array(excluded_grad) if excluded_grad else np.array([])

    return dict(
        ref_tag=ref_tag,
        mir_tag=mir_tag,
        label=label,
        post_exclusion_n=post_n,               # per frame, after finite filter
        mean_signed_dg_per_frame=mean_vals,       # PRIMARY
        mean_signed_dg=float(np.nanmean(mean_vals)),
        ci=ci,
        sign_count_per_frame=sign_counts,         # SECONDARY
        perm_null_mean=float(null.mean()) if null.size else np.nan,
        perm_null_5=null_lo,
        perm_null_95=null_hi,
        perm_null_std=null_std,
        perm_null_p_two_sided=null_p,             # P(|null| >= |primary|)
        mean_abs_grad_per_arm=mean_grad,          # per-set mean |grad|
        excluded_null_band=dict(
            n=int(excl.size),
            mean=float(excl.mean()) if excl.size else np.nan,
            std=float(excl.std()) if excl.size else np.nan,
            mad=mad(excl) if excl.size else np.nan,
        ),
        underpowered=bool(ci and (ci["lo"] <= 0.0 <= ci["hi"])),
    )


def field_distance_numbers(mir_lums, ref_lums):
    """Six attribution numbers on the difference fields (arm - neither):
    both-ap, both-obj, obj-ap on std AND MAD, over a common dark-pixel mask.
    mir_lums: {"obj": obj_mir, "ap": ap_mir, "both": both_mir}."""
    tags = ("obj", "ap", "both")
    fields = {}
    for t in tags:
        fields[t] = [mir_lums[t][f] - ref_lums[f] for f in range(N_FRAMES)]

    def common_mask(tA, tB):
        return [(mir_lums[tA][f] < DARK) & (mir_lums[tB][f] < DARK) for f in range(N_FRAMES)]

    out = {}
    for (a, b) in (("both", "ap"), ("both", "obj"), ("obj", "ap")):
        d = [fields[a][f] - fields[b][f] for f in range(N_FRAMES)]
        m = common_mask(a, b)
        stds, mads, ns = [], [], []
        for f in range(N_FRAMES):
            mm = m[f]
            if mm.sum() < 2:
                stds.append(np.nan)
                mads.append(np.nan)
                ns.append(int(mm.sum()))
                continue
            dd = d[f][mm]
            stds.append(float(dd.std()))
            mads.append(mad(dd))
            ns.append(int(mm.sum()))
        out[f"{a}_minus_{b}"] = dict(
            std_per_frame=stds,
            std_mean=float(np.nanmean(stds)),
            mad_per_frame=mads,
            mad_mean=float(np.nanmean(mads)),
            common_px=ns,
        )
    return out


# ---------------------------------------------------------------- main

def main():
    scene = setup_scene()

    # -------- render pass: SIX scenes, reading (B), one deterministic pass ----
    lums = {}
    lums["neither"]   = _render("neither",   obj_sign=1.0,  ap_mirror=False)  # (F,F) shared ref
    lums["obj_mir"]   = _render("obj_mir",   obj_sign=-1.0, ap_mirror=False)  # (T,F)
    lums["ap_mir"]    = _render("ap_mir",    obj_sign=1.0,  ap_mirror=True)   # (F,T)
    lums["both_mir"]  = _render("both_mir",  obj_sign=-1.0, ap_mirror=True)   # (T,T)
    lums["planar"]    = _render("planar",    obj_sign=0.0,  ap_mirror=None, planar=True)
    lums["planar_rot"]= _render("planar_rot",obj_sign=0.0,  ap_mirror=None, planar=True,
                                rot_rad=PLANAR_ROT_RAD)

    ref = lums["neither"]

    print("\n=== SIGN-FLIP HANDEDNESS (batch b, reading B, deterministic) ===")
    print("Cycles seed=%d  samples=%d  denoise=%s  TAU=%.2f  N_FRAMES=%d"
          % (CYCLES_SEED, CYCLES_SAMPLES, DENOISER, TAU, N_FRAMES))
    print("6 scenes: neither / obj_mir / ap_mir / both_mir / planar / planar_rot")

    report = {"render": dict(seed=CYCLES_SEED, samples=CYCLES_SAMPLES,
                             denoise=DENOISER, tau=TAU, n_frames=N_FRAMES),
              "structure": "reading_B", "arms": {}, "field_distance": {}}

    # -------- three mirror deltas against the shared reference ---------------
    pairs = [
        ("neither", "obj_mir",  "object"),
        ("neither", "ap_mir",   "aperture"),
        ("neither", "both_mir", "both"),
    ]
    for ref_tag, mir_tag, label in pairs:
        stats = arm_pair_statistics(ref_tag, mir_tag, lums[ref_tag], lums[mir_tag], label)
        report["arms"][label] = stats
        print(f"\n[{label}] Delta = {ref_tag} - {mir_tag}")
        print("  post-exclusion n /frame :", stats["post_exclusion_n"])
        print("  mean signed dg /frame   :", ["%.5f" % (v if not np.isnan(v) else float('nan')) for v in stats["mean_signed_dg_per_frame"]])
        print("  mean signed dg          : %.5f" % stats["mean_signed_dg"])
        if stats["ci"]:
            c = stats["ci"]
            print("  CI95 (normal)           : %.5f [%.5f, %.5f]  n=%d" % (c["mean"], c["lo"], c["hi"], c["n"]))
            print("  underpowered null       : %s" % stats["underpowered"])
        print("  sign-count /frame       :", stats["sign_count_per_frame"])
        print("  perm null mean/5/95     : %.5f / %.5f / %.5f  (std=%.5f, p=%.4f)" % (stats["perm_null_mean"], stats["perm_null_5"], stats["perm_null_95"], stats["perm_null_std"], stats["perm_null_p_two_sided"]))
        print("  mean |grad| /arm        :", ["%.3f" % (v if not np.isnan(v) else float('nan')) for v in stats["mean_abs_grad_per_arm"]])
        eb = stats["excluded_null_band"]
        print("  excluded null band      : n=%d mean=%.3f std=%.3f mad=%.3f" % (eb["n"], eb["mean"], eb["std"], eb["mad"]))

    # -------- planar controls --------
    # geometry null: planar_rot vs planar (Delta nonzero => statistic is alive)
    geo = arm_pair_statistics("planar_rot", "planar", lums["planar_rot"], lums["planar"], "planar_geometry")
    report["arms"]["planar_geometry"] = geo
    print("\n[planar_geometry] Delta = planar_rot - planar (nonzero => statistic alive)")
    print("  mean signed dg          : %.5f" % geo["mean_signed_dg"])
    print("  perm null mean/5/95     : %.5f / %.5f / %.5f" % (geo["perm_null_mean"], geo["perm_null_5"], geo["perm_null_95"]))

    # achiral null: planar vs itself (Delta == 0 by construction => must read ~0)
    achiral = arm_pair_statistics("planar", "planar", lums["planar"], lums["planar"], "planar_achiral_null")
    report["arms"]["planar_achiral_null"] = achiral
    print("\n[planar_achiral_null] gt≡mir (same array, zero by construction)")
    print("  mean signed dg          : %.5f" % achiral["mean_signed_dg"])

    # -------- six field-distance numbers (std AND MAD) --------
    mir = {"obj": lums["obj_mir"], "ap": lums["ap_mir"], "both": lums["both_mir"]}
    report["field_distance"] = field_distance_numbers(mir, ref)
    print("\n=== SIX FIELD-DISTANCE NUMBERS (std / MAD) ===")
    for k, v in report["field_distance"].items():
        print("  %s: std=%.5f  mad=%.5f  n=%d" % (k, v["std_mean"], v["mad_mean"], v["common_px"][-1] if v["common_px"] else 0))

    with open(os.path.join(OUT, "signflip_report.json"), "w") as f:
        json.dump(report, f, indent=2, default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else o)
    print("\nWrote signflip_report.json")


if __name__ == "__main__":
    main()
