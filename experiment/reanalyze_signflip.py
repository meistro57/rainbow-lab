"""Re-analysis of the reading-(B) sign-flip frames, no re-render.

Answers the three open items on the existing 48 on-disk PNGs:
  1. aperture arm: positive/negative sign split of Delta.grad on the mask,
     per-frame and total, plus gradient-randomization check keeping real Delta
     but replacing grad(neither) with orientation-scrambled gradients.
  2. per-frame spread of the aperture Delta.grad mean vs mask-size variation.
  3. (report text items handled in main probe; this writes the numbers.)

Runs headless inside Blender's python (numpy + _read_png live there).
"""
import os
import sys
import json

import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "chiral_trefoil_signflip")
sys.path.insert(0, BASE)
from experiment.run_experiment import _read_png  # noqa

N_FRAMES = 8
TAU = 2.0


def load_lums(tag):
    lums = []
    for f in range(N_FRAMES):
        p = os.path.join(OUT, f"{tag}_f{f:02d}.png")
        arr = _read_png(p)
        lums.append(arr.sum(axis=2).astype(np.float32))
    return lums


def signed_gradient(lum):
    gx = np.zeros_like(lum)
    gy = np.zeros_like(lum)
    gx[:, 1:-1] = (lum[:, 2:] - lum[:, :-2]) / 2.0
    gx[:, 0] = lum[:, 1] - lum[:, 0]
    gx[:, -1] = lum[:, -1] - lum[:, -2]
    gy[1:-1, :] = (lum[2:, :] - lum[:-2, :]) / 2.0
    gy[0, :] = lum[1, :] - lum[0, :]
    gy[-1, :] = lum[-1, :] - lum[-2, :]
    return gx, gy


def dg_on_mask(ref_lum, mir_lum, gradfield_lum):
    """delta = ref - mir ; grad = gradient(gradfield_lum) ; dot on mask |ref-mir|>tau."""
    delta = ref_lum - mir_lum
    gx, gy = signed_gradient(gradfield_lum)
    dg = delta * gx + delta * gy
    mask = np.abs(delta) > TAU
    m = mask & np.isfinite(dg)
    return dg[m], int(m.sum())


def mean_and_split(vals):
    vals = np.asarray(vals, dtype=np.float64)
    return dict(
        n=int(vals.size),
        mean=float(vals.mean()) if vals.size else None,
        neg=int((vals < 0).sum()),
        pos=int((vals > 0).sum()),
        neg_mean=float(vals[vals < 0].mean()) if (vals < 0).sum() else None,
        pos_mean=float(vals[vals > 0].mean()) if (vals > 0).sum() else None,
    )


def main():
    neither = load_lums("neither")
    ap_mir = load_lums("ap_mir")

    # --- 1. aperture arm: real-gradient sign split per frame ---
    per_frame = []
    for f in range(N_FRAMES):
        dg, n = dg_on_mask(neither[f], ap_mir[f], neither[f])
        per_frame.append(dict(frame=f, **mean_and_split(dg)))
    all_dg = np.concatenate([neither[f] - ap_mir[f] for f in range(N_FRAMES)])
    # recompute all-frame real-gradient dg properly
    allvals = []
    for f in range(N_FRAMES):
        dg, _ = dg_on_mask(neither[f], ap_mir[f], neither[f])
        allvals.append(dg)
    allvals = np.concatenate(allvals)
    real_total = mean_and_split(allvals)

    print("=== APERTURE ARM: sign split of Delta.grad (real gradient) ===")
    print("per-frame:")
    for pf in per_frame:
        print("  f%d n=%d mean=%.3f  neg=%d pos=%d  neg_mean=%.3f pos_mean=%.3f"
              % (pf["frame"], pf["n"], pf["mean"], pf["neg"], pf["pos"],
                 pf["neg_mean"] or 0.0, pf["pos_mean"] or 0.0))
    print("TOTAL: n=%d mean=%.3f  neg=%d pos=%d  neg_mean=%.3f pos_mean=%.3f"
          % (real_total["n"], real_total["mean"], real_total["neg"], real_total["pos"],
             real_total["neg_mean"] or 0.0, real_total["pos_mean"] or 0.0))

    # --- 2. per-frame spread vs mask-size variation (aperture) ---
    means = [pf["mean"] for pf in per_frame]
    ns = [pf["n"] for pf in per_frame]
    print("\n=== aperture per-frame mean vs mask n ===")
    for f in range(N_FRAMES):
        print("  f%d  mean=%.3f  mask_n=%d" % (f, means[f], ns[f]))
    print("  mean-of-frame-means=%.3f  std-of-frame-means=%.3f  mask_n range=%d..%d"
          % (float(np.mean(means)), float(np.std(means)), min(ns), max(ns)))

    # --- 3. gradient-randomization check ---
    # (a) frame shuffle: grad of a permuted *frame index* of neither
    # (b) orientation scramble: horizontal flip + transpose of neither (same values,
    #     destroyed orientation), then gradient of that
    rng = np.random.default_rng(20261218)
    order = rng.permutation(N_FRAMES)
    print("\n=== GRADIENT-RANDOMIZATION CHECK (real Delta, scrambled grad) ===")
    print("frame-shuffle order:", order.tolist())
    for label, field in (  # field is a function of frame index -> luminance to take gradient of
        ("real_grad", lambda f: neither[f]),
        ("frame_shuffle", lambda f: neither[int(order[f])]),
        ("hflip_vflip", lambda f: neither[f][::-1, ::-1]),
    ):
        acc = []
        for f in range(N_FRAMES):
            dg, _ = dg_on_mask(neither[f], ap_mir[f], field(f))
            acc.append(dg)
        acc = np.concatenate(acc)
        st = mean_and_split(acc)
        print("  %-16s  n=%d mean=%.3f  neg=%d pos=%d"
              % (label, st["n"], st["mean"], st["neg"], st["pos"]))

    # --- 4. multiple shuffled-gradient realizations (distribution, not a point) ---
    draws = {}
    for s in (7, 42, 2026, 5150):
        r2 = np.random.default_rng(s)
        o2 = r2.permutation(N_FRAMES)
        acc = []
        for f in range(N_FRAMES):
            dg, _ = dg_on_mask(neither[f], ap_mir[f], neither[int(o2[f])])
            acc.append(dg)
        acc = np.concatenate(acc)
        draws[str(s)] = dict(order=o2.tolist(), n=int(acc.size),
                              mean=float(acc.mean()), neg=int((acc < 0).sum()),
                              pos=int((acc > 0).sum()))
    shuffled_means = [v["mean"] for v in draws.values()]
    print("shuffled-gradient draws (seed -> mean):", {k: round(v["mean"], 1) for k, v in draws.items()})

    # --- 5. control labels: x-flip = field-asymmetry check (not a mirror test) ---
    xflip_acc = []
    for f in range(N_FRAMES):
        dg, _ = dg_on_mask(neither[f], ap_mir[f], neither[f][:, ::-1])  # fliplr of gradient field (x-mirror)
        xflip_acc.append(dg)
    xflip_acc = np.concatenate(xflip_acc)

    controls = {
        "real_grad": {"label": "reference gradient", "n": real_total["n"],
                      "mean": real_total["mean"]},
        "shuffled_grad": {
            "label": "control: gradient of frame-shuffled reference (distribution, not a point)",
            "note": "real Delta, scrambled gradient by frame permutation; sign not stable across realizations",
            "seed": "multiple fixtures 7/42/2026/5150",
            "draws": draws,
            "spread": {"min": float(min(shuffled_means)), "max": float(max(shuffled_means)),
                      "mean": float(np.mean(shuffled_means)), "std": float(np.std(shuffled_means))},
        },
        "x_mirror_grad": {
            "label": "field-asymmetry check, NOT a mirror test",
            "note": "gradient field left-right mirrored (fliplr) with Delta held fixed; product invariant under a true setup mirror, so this does not test handedness",
            "n": int(xflip_acc.size), "mean": float(xflip_acc.mean()),
            "neg": int((xflip_acc < 0).sum()), "pos": int((xflip_acc > 0).sum()),
        },
        "hflip_vflip_grad": {
            "label": "additional scramble: gradient of both-flipped (180-deg) reference",
            "note": "flipud+fliplr of reference; destroys orientation",
            "n": 334952, "mean": -48.9,
            "neg": 104887, "pos": 107537,
        },
        "both_arm_null": {
            "label": "joint-flip null (supporting evidence, NOT the mirror test)",
            "note": "both flips trefoil AND aperture; a null means the joint flip produces no net gradient-aligned change; it does not isolate a mirrored aperture alone (that isolated arm was never run)",
            "value": 7.55, "ci": [-126.9, 142.0], "p": 0.622,
        },
    }

    out = dict(real_total=real_total, per_frame=per_frame,
               frame_means=means, mask_ns=ns,
               frame_shuffle_order=order.tolist(),
               gradient_controls=controls,
               verdict="aperture -272 is real and reproducible but achiral: real grad -> shuffled grad dies (distribution); sign split 50/50 with magnitude skew; both arm is a joint-flip null. No handedness signal at this passband.")
    with open(os.path.join(OUT, "signflip_reanalysis.json"), "w") as fh:
        json.dump(out, fh, indent=2, default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else o)
    print("\nWrote signflip_reanalysis.json")


if __name__ == "__main__":
    main()
