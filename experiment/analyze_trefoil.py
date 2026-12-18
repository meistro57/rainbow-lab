"""Analysis-only pass over the already-rendered trefoil 4-arm PNGs.

Reads the 32 PNGs in experiment/chiral_trefoil/ and computes:
  PRIMARY: slope test = Spearman rho(|diff|, local gradient) on mask pixels,
           with permutation null (within-frame shuffle, per ohm's correction).
  SECONDARY: three raw absolute L2s (aperture-only, object-only, both).
Self-contained numpy, no scipy, no Blender.
"""
import os
import json
import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "chiral_trefoil")

N_FRAMES = 8
DARK = 0.35 * 765.0
SEED = 20261218


def read_png(path):
    import bpy
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return (px[:, :, :3] * 255.0).sum(axis=2)


def _rank(x):
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty_like(order, dtype=np.float64)
    ranks[order] = np.arange(1, x.size + 1)
    u, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    for i, c in enumerate(cnt):
        if c > 1:
            idx = np.where(inv == i)[0]
            ranks[idx] = ranks[idx].mean()
    return ranks


def spearman(a, b):
    a = np.asarray(a, dtype=np.float64).ravel()
    b = np.asarray(b, dtype=np.float64).ravel()
    if a.size < 3:
        return np.nan
    ra, rb = _rank(a), _rank(b)
    numa = np.sum((ra - ra.mean()) * (rb - rb.mean()))
    den = np.sqrt(np.sum((ra - ra.mean()) ** 2) * np.sum((rb - rb.mean()) ** 2))
    return numa / den if den > 0 else np.nan


def grad(lum):
    gx = np.abs(np.diff(lum, axis=1, prepend=lum[:, :1]))
    gy = np.abs(np.diff(lum, axis=0, prepend=lum[:1, :]))
    return np.sqrt(gx * gx + gy * gy)


def main():
    lums = {}
    for tag in ("neither", "obj_mir", "ap_mir", "both"):
        lums[tag] = [read_png(os.path.join(OUT, f"{tag}_f{f:02d}.png")) for f in range(N_FRAMES)]

    ref = lums["neither"]
    summary = {}

    for tag in ("obj_mir", "ap_mir", "both"):
        arm = lums[tag]
        diffs = [arm[f] - ref[f] for f in range(N_FRAMES)]
        grads = [grad(arm[f]) for f in range(N_FRAMES)]
        masks = [(arm[f] < DARK) & (ref[f] < DARK) for f in range(N_FRAMES)]
        # penumbra-sharp mask: gradient above floor AND dark in both
        sharp = [m & (g > 5.0) for m, g in zip(masks, grads)]

        rhos_mask, rhos_sharp, ns_mask, ns_sharp = [], [], [], []
        l2_mask = []

        for f in range(N_FRAMES):
            d = np.abs(diffs[f])
            # full mask
            mm = masks[f]
            r, n = (spearman(d[mm], grads[f][mm]), int(mm.sum())) if mm.sum() >= 30 else (np.nan, int(mm.sum()))
            rhos_mask.append(r); ns_mask.append(n)
            # sharp mask
            ms = sharp[f]
            r2, n2 = (spearman(d[ms], grads[f][ms]), int(ms.sum())) if ms.sum() >= 30 else (np.nan, int(ms.sum()))
            rhos_sharp.append(r2); ns_sharp.append(n2)
            l2_mask.append(float(np.abs(arm[f][mm] - ref[f][mm]).mean()) if mm.sum() else 0.0)

        # within-frame permutation null (ohm's correction): shuffle pixel pairing
        # between |diff| and gradient, holding the frame fixed.
        rng = np.random.default_rng(SEED)
        null_sharp = []
        for f in range(N_FRAMES):
            ms = sharp[f]
            if ms.sum() < 30:
                continue
            d = np.abs(diffs[f])[ms].ravel()
            g = grads[f][ms].ravel()
            for _ in range(125):  # 125 x 8 frames ~ 1000
                gs = g.copy()
                rng.shuffle(gs)
                r = spearman(d, gs)
                if not np.isnan(r):
                    null_sharp.append(r)
        null_sharp = np.array(null_sharp)

        wmask = [r for r, n in zip(rhos_mask, ns_mask) if not np.isnan(r)]
        wsh  = [r for r, n in zip(rhos_sharp, ns_sharp) if not np.isnan(r)]
        wmask_mean = float(np.mean(wmask)) if wmask else np.nan
        wsh_mean = float(np.mean(wsh)) if wsh else np.nan

        summary[tag] = dict(
            rho_mask_per_frame=[float('nan') if np.isnan(r) else r for r in rhos_mask],
            rho_mask_mean=wmask_mean,
            rho_sharp_per_frame=[float('nan') if np.isnan(r) else r for r in rhos_sharp],
            rho_sharp_mean=wsh_mean,
            changed_px_mask=ns_mask,
            changed_px_sharp=ns_sharp,
            mask_l2_per_frame=l2_mask,
            mask_l2_mean=float(np.mean(l2_mask)),
            perm_null_sharp_mean=float(null_sharp.mean()) if null_sharp.size else np.nan,
            perm_null_sharp_5=float(np.percentile(null_sharp, 5)) if null_sharp.size else np.nan,
            perm_null_sharp_95=float(np.percentile(null_sharp, 95)) if null_sharp.size else np.nan,
            rho_below_null5=bool(wsh_mean < np.percentile(null_sharp, 5)) if null_sharp.size and not np.isnan(wsh_mean) else False,
        )

        print(f"\n{tag}")
        print("  rho(mask)/frame   :", ["%.3f" % r for r in rhos_mask])
        print("  rho(mask) mean    : %.3f" % wmask_mean)
        print("  rho(sharp)/frame  :", ["%.3f" % r for r in rhos_sharp])
        print("  rho(sharp) mean   : %.3f" % wsh_mean)
        print("  changed px mask/sharp:", ns_mask, ns_sharp)
        print("  perm null(sharp) mean/5/95: %.3f / %.3f / %.3f" %
              (summary[tag]["perm_null_sharp_mean"], summary[tag]["perm_null_sharp_5"], summary[tag]["perm_null_sharp_95"]))
        print("  rho < null5       :", summary[tag]["rho_below_null5"])
        print("  mask L2 mean      : %.5f  (per frame %s)" %
              (summary[tag]["mask_l2_mean"], ["%.5f" % x for x in l2_mask]))

    ap_l2 = summary["ap_mir"]["mask_l2_mean"]
    obj_l2 = summary["obj_mir"]["mask_l2_mean"]
    both_l2 = summary["both"]["mask_l2_mean"]
    excess = both_l2 - max(ap_l2, obj_l2)
    print("\n=== THREE-NUMBER ATTRIBUTION (mask L2 means) ===")
    print("aperture-only: %.5f   object-only: %.5f   both: %.5f" % (ap_l2, obj_l2, both_l2))
    print("both - max(ap,obj) = %.5f" % excess)

    summary["attribution"] = dict(ap_l2=ap_l2, obj_l2=obj_l2, both_l2=both_l2, excess=excess)
    with open(os.path.join(OUT, "chiral_trefoil_report.json"), "w") as f:
        json.dump(summary, f, indent=2)
    print("\nReport written.")


if __name__ == "__main__":
    main()
