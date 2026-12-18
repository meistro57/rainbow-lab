"""Field-distance follow-up on existing v2.7 arrays (no new frames).

Answers ohm's attribution question: does the both-arm diff field differ from the
aperture-only diff field by more than the fields' own scatter (signed, per-pixel)?

Also reports object-only vs aperture-only field distance for the sub-additivity read.

Signed here = (arm - neither) kept with sign, NOT absolute value. The "neither" arm is
the empty scene, so arm-minus-neither is the shadow field cast by that arm.
"""
import os
import json
import numpy as np

BASE = "/home/dev/.openclaw/workspace/rainbow-projection"
OUT = os.path.join(BASE, "experiment", "chiral_trefoil")
N_FRAMES = 8
DARK = 0.35 * 765.0


def read_png(path):
    import bpy
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(img)
    return (px[:, :, :3] * 255.0).sum(axis=2)


def main():
    lums = {}
    for tag in ("neither", "obj_mir", "ap_mir", "both"):
        lums[tag] = [read_png(os.path.join(OUT, f"{tag}_f{f:02d}.png")) for f in range(N_FRAMES)]

    ref = lums["neither"]
    # signed shadow fields (arm - neither), keeping sign
    fields = {}
    for tag in ("obj_mir", "ap_mir", "both"):
        fields[tag] = [lums[tag][f] - ref[f] for f in range(N_FRAMES)]

    def common_mask(a, b):
        # fixed intersection of membership masks across the two arms
        return [( (lums[a][f] < DARK) & (lums[b][f] < DARK) ) for f in range(N_FRAMES)]

    def field_distance(tagA, tagB):
        """Signed per-pixel difference of two shadow fields, L2 vs per-frame scatter."""
        d = [fields[tagA][f] - fields[tagB][f] for f in range(N_FRAMES)]
        mask = common_mask(tagA, tagB)
        dists = []
        l2_abs = []
        n = []
        for f in range(N_FRAMES):
            m = mask[f]
            if m.sum() < 30:
                dists.append(np.nan); l2_abs.append(np.nan); n.append(int(m.sum()))
                continue
            dd = d[f][m]
            dists.append(float(np.mean(np.abs(dd))))        # mean abs field distance
            l2_abs.append(float(np.sqrt(np.mean(dd ** 2))))  # RMS field distance
            n.append(int(m.sum()))
        # scatter of each field over frames as the noise floor
        def field_scatter(tag):
            per = []
            for f in range(N_FRAMES):
                m = common_mask(tagA, tagB)[f]
                per.append(float(fields[tag][f][m].std()) if m.sum() > 1 else np.nan)
            return np.nanmean(per)
        scA = field_scatter(tagA)
        scB = field_scatter(tagB)
        return dict(
            mean_abs_distance=float(np.nanmean(dists)),
            rms_distance=float(np.nanmean(l2_abs)),
            dist_per_frame=[float(x) if not np.isnan(x) else None for x in dists],
            rms_per_frame=[float(x) if not np.isnan(x) else None for x in l2_abs],
            common_px=n,
            scatter_A=float(scA),
            scatter_B=float(scB),
            rms_over_max_scatter=float(np.nanmean(l2_abs) / max(scA, scB, 1e-9)),
        )

    results = {}
    for a, b in (("both", "ap_mir"), ("both", "obj_mir"), ("obj_mir", "ap_mir")):
        results[f"{a}_minus_{b}"] = field_distance(a, b)

    print("=== SIGNED FIELD DISTANCE (arm - neither, sign kept) ===")
    for k, v in results.items():
        print(f"\n{k}")
        print("  mean abs dist : %.5f   RMS: %.5f" % (v["mean_abs_distance"], v["rms_distance"]))
        print("  RMS per frame :", ["%.5f" % (x or 0) for x in v["rms_per_frame"]])
        print("  common px     :", v["common_px"])
        print("  scatter A/B   : %.5f / %.5f" % (v["scatter_A"], v["scatter_B"]))
        print("  RMS / max(scatter) : %.3f" % v["rms_over_max_scatter"])

    # sub-additivity check at scalar level, with scatter
    obj_l2 = np.nanmean([float(np.abs(fields["obj_mir"][f][common_mask("obj_mir","ap_mir")[f]]).mean())
                         if common_mask("obj_mir","ap_mir")[f].sum() else np.nan for f in range(N_FRAMES)])
    print("\nNote: earlier scalar L2s used mean|.|on each arm's OWN mask; these are signed fields on a COMMON mask.")

    with open(os.path.join(OUT, "trefoil_field_distance.json"), "w") as f:
        json.dump(results, f, indent=2)
    print("\nWrote trefoil_field_distance.json")


if __name__ == "__main__":
    main()
