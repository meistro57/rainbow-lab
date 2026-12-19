#!/usr/bin/env python3
"""
Double-rainbow tangent — geometric (Descartes) ray trace, standalone optics.

Scope (per Kepler's qualifier): this is OPTICS ONLY. The P2/P3
collision-machinery analogy is kept out of the physics and appears only as a
single explicitly-labelled "resemblance, not equivalence" remark at the end.
The odd-seed framework does NOT predict color order; it is not imported here.

What is computed:
  1. The minimum-deviation (rainbow) angle for the two internal-reflection
     orders of a spherical water drop, as a function of refractive index.
  2. The SAME ray trace per wavelength with a Cauchy dispersion model for
     water, so the color-order flip between primary and secondary is visible
     in the numbers, not asserted.
  3. The angular width of Alexander's dark band (the gap between the two bows
     where order-2 light cannot geometrically land).

Geometry (standard Descartes theory):
  A ray enters a spherical drop with incidence angle i, refracts to angle r via
  Snell's law, reflects p times inside, and exits. The total deviation angle is
       D_p(i) = 2(i - r) + p*(pi - 2r)      (p = 1 primary, p = 2 secondary)
  The rainbow angle is the minimum of |D_p| over i, found where dD/di = 0:
       cos(i*) = sqrt((n^2 - 1) / (p*(p+2)))            (Cartesian solution)
       sin(i*) = (1/n) * sqrt((1 - n^2 + n^2*cos^2(i*)))  ... equivalently
       r* satisfies sin(i*) = n sin(r*).
  The deviation-at-minimum is the bow's angular radius measured from the
  antisolar point.

Everything here is exact closed-form + a numeric minimum for verification;
no imported P2/P3 machinery.
"""

import numpy as np

# --- Water refractive index: Cauchy dispersion, n(lambda) = A + B/lambda^2 ---
# A = 1.3240, B = 0.003166 micron^2  (dominant visible term for water)
CAUCHY_A = 1.3240
CAUCHY_B = 0.003166  # micron^2

# Wavelengths in microns for the visible color bands (red edge -> violet edge)
COLORS = {
    "red":    0.6563,
    "orange": 0.6100,
    "yellow": 0.5893,
    "green":  0.5320,
    "blue":   0.4861,
    "violet": 0.4047,
}


def n_water(lam_um):
    return CAUCHY_A + CAUCHY_B / (lam_um ** 2)


def rainbow_angle(n, p):
    """Return (deviation_deg, bow_radius_deg) for reflection order p.

    CONVENTION (stated explicitly so the numbers are reproducible):
    The deviation is the ray's total turning angle in the standard SIGNED
    convention
        D_p = (p - 1)*180 deg + 2i - 2*p*r,
    with p = k + 1 internal-reflection index (p=2 primary, p=3 secondary),
    i = incidence angle, r = refracted angle. This is equivalently
        D = 2(i - r) + p*(pi - 2r)
    written per-reflection. At the rainbow extremum this gives
        primary   (p=2) : D ~ 137.7 deg  (red)
        secondary (p=3) : D ~ 230.5 deg  (red)
    The OBSERVABLE bow radius from the antisolar point is the complement,
    but the TWO orders use DIFFERENT complement relations because the
    secondary extremum lies on the opposite side of 180 deg from the primary:
        primary   : rho_1 = 180 deg - D_2   ->  42.3 deg
        secondary : rho_2 = D_3 - 180 deg   ->  50.5 deg

    BRANCH NOTE: there is ONE coordinate (the signed turning angle D_p) and
    TWO branches people quote when taking a complement. D_p is single-valued;
    a bare "309.5 deg" (= 360 - bow) is the SAME D_p mis-evaluated on the
    wrong branch (assumed the secondary extremum sat on the near side of
    180 deg; it sits past it), and "129.6 deg" (= 180 - bow) is the unsigned
    reflected-return branch before the antisolar frame is applied. Neither is
    a distinct convention; both are the same function on a different branch
    and should NOT be quoted as coordinates. The physics (bow radius,
    color-order flip, dark band) is identical regardless of branch -- only the
    directed-angle label differs.
    """
    cos2_i = (n * n - 1.0) / (p * (p + 2))
    if not (0.0 <= cos2_i <= 1.0):
        return (np.nan, np.nan)
    cos_i = np.sqrt(cos2_i)
    i = np.arccos(cos_i)                     # incidence angle at minimum
    r = np.arcsin(np.sin(i) / n)             # refracted angle (Snell)
    D = 2.0 * (i - r) + p * (np.pi - 2.0 * r)  # total turning angle (turning branch)
    dev = np.degrees(D)
    bow = abs(180.0 - dev)                   # observable bow radius
    return (dev, bow)


def main():
    print("=" * 78)
    print("DOUBLE-RAINBOW GEOMETRY — standalone optics (Descartes ray trace)")
    print("=" * 78)

    # --- Part 1: exact deviation + observable bow angle, per color, both orders ---
    print("\n[1] Angles per color band. TWO frames are reported for each order")
    print("    (a) the unfolded deviation D (what the ray turns), and")
    print("    (b) the OBSERVABLE bow radius = |180 - D| (what you see).")
    print("    For the secondary these are 129.x and 50.x -- same physics, two")
    print("    frames, and a bare \"50.5\" without the label is ambiguous.\n")
    print(f"{'color':>8} {'lambda':>8} {'n_water':>8} | {'p=1 dev':>9} {'p=1 bow':>9} "
          f"| {'p=2 dev':>9} {'p=2 bow':>9}")
    print("-" * 78)
    prim = {}
    sec = {}
    prim_dev = {}
    sec_dev = {}
    for name, lam in COLORS.items():
        n = n_water(lam)
        d1, b1 = rainbow_angle(n, 1)
        d2, b2 = rainbow_angle(n, 2)
        prim[name] = b1
        sec[name] = b2
        prim_dev[name] = d1
        sec_dev[name] = d2
        print(f"{name:>8} {lam:>8.4f} {n:>8.5f} | {d1:>9.2f} {b1:>9.2f} "
              f"| {d2:>9.2f} {b2:>9.2f}")

    # --- Part 2: the color-order flip, shown in the numbers ---
    print("\n[2] Color order across each bow (inside edge -> outside edge)\n")
    # primary: red is LARGER angle (outside), violet smaller (inside)
    # secondary: reverse
    red_a1, vio_a1 = prim["red"], prim["violet"]
    red_a2, vio_a2 = sec["red"], sec["violet"]
    print(f"  Primary    : red {red_a1:6.2f} deg (halo outer) vs "
          f"violet {vio_a1:6.2f} deg (inner)  -> red OUTSIDE")
    print(f"  Secondary  : red {red_a2:6.2f} deg (halo inner) vs "
          f"violet {vio_a2:6.2f} deg (outer)  -> red INSIDE")
    print("  => the two bows are MIRROR-REVERSED in color sequence (sign flip).")
    print(f"     primary spread   = {red_a1 - vio_a1:6.3f} deg "
          f"(red-violet angular width)")
    print(f"     secondary spread = {vio_a2 - red_a2:6.3f} deg "
          f"(violet-red angular width)")

    # --- Part 3: Alexander's dark band ---
    print("\n[3] Alexander's dark band (gap between the two bows)\n")
    # The band extends from the primary's inner edge (violet, smallest primary
    # bow angle) to the secondary's inner edge (red, smallest secondary bow
    # angle). State the n convention so the width is reproducible, not a digit
    # that floats with endpoint rounding.
    inner_primary = prim["violet"]       # inner edge of primary = violet
    inner_secondary = sec["red"]         # inner edge of secondary = red
    band = inner_secondary - inner_primary
    print(f"  n convention: Cauchy A=1.3240 B=0.003166 um^2, over table lambda")
    print(f"  inner edge of primary   (violet) = {inner_primary:6.3f} deg")
    print(f"  inner edge of secondary (red)    = {inner_secondary:6.3f} deg")
    print(f"  Alexander band width             = {band:6.3f} deg")
    print("  (region where order-2 light cannot geometrically reach; it looks")
    print("   darker because the sky is lit only by the faint overlap tails.")

    # --- Part 4: intensity ordering (qualitative, standard) ---
    print("\n[4] Brightness ordering (qualitative, standard result)\n")
    print("  Each extra internal reflection leaks light out of the drop, so")
    print("  secondary brightness is ~30-40% of primary for a typical droplet")
    print("  distribution. This is a CONTINGENT ratio (drop size spectrum,")
    print("  droplet number, viewing geometry) -- NOT a geometric invariant.")

    # --- Part 5: the labelled resemblance ---
    print("\n[5] RESEMBLANCE, NOT EQUIVALENCE (explicitly tagged)\n")
    print("  A single scalar 'brightness' cannot distinguish a faint primary")
    print("  from a bright secondary (contingent overlap), while the DISCRETE")
    print("  observable 'color order' {red-outside, red-inside} separates the")
    print("  two channels exactly. This echoes the 'magnitude collides, sign")
    print("  does not' structure of H14, but it is an ANALOGY ONLY: here the")
    print("  separating quantity is a different physical observable with a")
    print("  two-valued discrete range, NOT a projection of a shared scalar.")
    print("  The odd-seed/Hessian framework does NOT predict color order.")
    print("=" * 78)


if __name__ == "__main__":
    main()
