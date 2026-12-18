"""Analysis-only re-run of the sign-flip handedness probe against existing PNGs.

The full probe (probe_chiral_signflip.py) rendered 9 arms x 8 frames deterministically.
Its permutation null had a bug (value-shuffle leaves the mean unchanged -> degenerate).
This script re-reads the on-disk frames and recomputes the report with the corrected
sign-permutation null. No re-render needed: frames are deterministic, seed-pinned.

Runs inside Blender's bundled Python (needs bpy for _read_png).
"""
import bpy
import os
import sys
import json
import math

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "chiral_trefoil_signflip")
sys.path.insert(0, os.path.join(BASE, "experiment"))

from probe_chiral_signflip import (  # noqa
    _read_png, signed_delta_dot_grad, mean_signed_dg, sign_count,
    permutation_null_dg, wilson_ci_mean, mad, signed_gradient,
    field_distance_numbers,
    CYCLES_SEED, CYCLES_SAMPLES, DENOISER, TAU, N_FRAMES, PERM_N,
)


def load_arm(tag):
    return [_read_png(os.path.join(OUT, f"{tag}_f{f:02d}.png")).sum(axis=2).astype(np.float32)
            for f in range(N_FRAMES)]


def arm_pair_statistics(gt_tag, mir_tag, gt_lums, mir_lums, ref_lums):
    dg_frames = []
    masks = []
    common_n = []
    post_n = []
    for f in range(N_FRAMES):
        gt = gt_lums[f]
        mir = mir_lums[f]
        ref = ref_lums[f]
        dg = signed_delta_dot_grad(gt, mir)
        mask = (np.abs(gt - ref) > TAU) & (np.abs(mir - ref) > TAU)
        dg_frames.append(dg)
        masks.append(mask)
        common_n.append(int(mask.sum()))
        post_n.append(int((mask & np.isfinite(dg)).sum()))

    mean_vals = []
    sign_counts = []
    mean_grad = []
    for f in range(N_FRAMES):
        m = masks[f]
        mv, _ = mean_signed_dg(dg_frames[f], m)
        sc, _ = sign_count(dg_frames[f], m)
        mean_vals.append(mv)
        sign_counts.append(sc)
        gx, gy = signed_gradient(gt_lums[f])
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
        gx, gy = signed_gradient(gt_lums[f])
        gmag = np.sqrt(gx * gx + gy * gy)
        ex = ~masks[f]
        if ex.sum():
            excluded_grad.extend(gmag[ex].ravel().tolist())
    excl = np.array(excluded_grad) if excluded_grad else np.array([])

    return dict(
        gt_tag=gt_tag, mir_tag=mir_tag,
        common_mask_n=common_n, post_exclusion_n=post_n,
        mean_signed_dg_per_frame=[float(v) if not np.isnan(v) else None for v in mean_vals],
        mean_signed_dg=primary,
        ci=ci,
        sign_count_per_frame=sign_counts,
        perm_null_mean=float(null.mean()) if null.size else None,
        perm_null_5=null_lo, perm_null_95=null_hi, perm_null_std=null_std,
        perm_null_p_two_sided=null_p,
        mean_abs_grad_per_arm=[float(v) if not np.isnan(v) else None for v in mean_grad],
        excluded_null_band=dict(
            n=int(excl.size),
            mean=float(excl.mean()) if excl.size else None,
            std=float(excl.std()) if excl.size else None,
            mad=mad(excl) if excl.size else None,
        ),
        underpowered=bool(ci and (ci["lo"] <= 0.0 <= ci["hi"])),
    )


def main():
    # only bpy use is _read_png which needs bpy.data.images; called inside load_arm
    lums = {t: load_arm(t) for t in
            ("obj_gt", "obj_mir", "ap_gt", "ap_mir", "both_gt", "both_mir",
             "planar", "planar_rot", "neither")}
    ref = lums["neither"]

    report = {"render": dict(seed=CYCLES_SEED, samples=CYCLES_SAMPLES,
                             denoise=DENOISER, tau=TAU, n_frames=N_FRAMES,
                             perm_n=PERM_N, null_type="sign-permutation"),
              "arms": {}, "field_distance": {}}

    pairs = [
        ("obj_gt", "obj_mir", "object"),
        ("ap_gt", "ap_mir", "aperture"),
        ("both_gt", "both_mir", "both"),
        ("planar_rot", "planar", "planar_geometry"),
    ]
    for gt, mir, label in pairs:
        stats = arm_pair_statistics(gt, mir, lums[gt], lums[mir], ref)
        report["arms"][label] = stats
        print(f"\n[{label}] {gt} vs {mir}")
        print("  common-mask n /frame    :", stats["common_mask_n"])
        print("  post-exclusion n /frame :", stats["post_exclusion_n"])
        print("  mean signed dg /frame   :", ["%.5f" % (v if v is not None else float('nan')) for v in stats["mean_signed_dg_per_frame"]])
        print("  mean signed dg          : %.5f" % stats["mean_signed_dg"])
        c = stats["ci"]
        if c:
            print("  CI95                     : %.5f [%.5f, %.5f]  n=%d  underpowered=%s" % (c["mean"], c["lo"], c["hi"], c["n"], stats["underpowered"]))
        print("  sign-count /frame       :", stats["sign_count_per_frame"])
        print("  perm null 5/mean/95     : %.5f / %.5f / %.5f  (std=%.5f, p=%.4f)" % (stats["perm_null_5"], stats["perm_null_mean"], stats["perm_null_95"], stats["perm_null_std"], stats["perm_null_p_two_sided"]))
        print("  mean |grad| /arm        :", ["%.3f" % (v if v is not None else float('nan')) for v in stats["mean_abs_grad_per_arm"]])
        eb = stats["excluded_null_band"]
        print("  excluded null band      : n=%d mean=%.3f std=%.3f mad=%.3f" % (eb["n"], eb["mean"], eb["std"], eb["mad"]))

    achiral = arm_pair_statistics("planar", "planar", lums["planar"], lums["planar"], ref)
    report["arms"]["planar_achiral_null"] = achiral
    print("\n[planar_achiral_null] gt≡mir (same array)")
    print("  mean signed dg          : %.5f" % achiral["mean_signed_dg"])

    gt_arms = {"obj": lums["obj_gt"], "ap": lums["ap_gt"], "both": lums["both_gt"]}
    report["field_distance"] = field_distance_numbers(gt_arms, ref)
    print("\n=== SIX FIELD-DISTANCE NUMBERS (std / MAD) ===")
    for k, v in report["field_distance"].items():
        print("  %s: std=%.5f  mad=%.5f  n=%d" % (k, v["std_mean"], v["mad_mean"], v["common_px"][-1] if v["common_px"] else 0))

    with open(os.path.join(OUT, "signflip_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print("\nWrote signflip_report.json (corrected sign-permutation null)")


if __name__ == "__main__":
    main()
