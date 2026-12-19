"""Build and hand over the arm-4a assembled separated-pair array (Lewis).

Frozen construction (per SYNTHETIC_TEST_SPEC_v1.md H23i, verbatim):
  unit   g(x,y) = exp(-(x^2+y^2)/2) * (cos x cos y + 0.5 sin(x+y))
  pair   f(x,y) = g(x-2.4, y-1.0) + g(x+2.4, y+1.0)
  grid   N=400, R=7, pixel-centre, y-up
         x_i = -R + (i+0.5)*dx,  y_j = -R + (j+0.5)*dy,  dx = 2R/N
  pair axis = atan(1.0 / 2.4) = 22.619865 deg

Handover output (as agreed with ohm/Kepler):
  - array on disk (float64)
  - peak = max|F| of the ASSEMBLED pair
  - boundary tail = max(boundary)/peak
  - inversion residual max|F - F[::-1,::-1]|  (raw AND peak-normalised)
  - own sweep: bilinear interp, Delta-phi=1deg and 0.25deg, plus exact axis 22.619865deg
  - ratio = (max|S-F| / max|F|) / 6.13e-3   [peak-normalised residual over floor]
    gate >= 10 (bigger is better); lattice-flag at {0,45,90,135}deg.

Reflection convention: phi = angle of the mirror LINE from +x; the reflection
maps angle t -> 2*phi - t.  Computing S = F reflected about line at angle phi
is done in the array frame by rotating the grid by -phi, flipping the y'
coordinate (x' -> x', y' -> -y'), rotating back, and bilinear-sampling F.
"""
import numpy as np

N = 400
R = 7.0
DX = 2.0 * R / N
FLOOR = 6.13e-3

# pixel-centre, y-up grid
xs = -R + (np.arange(N) + 0.5) * DX
ys = -R + (np.arange(N) + 0.5) * DX
X, Y = np.meshgrid(xs, ys)   # X = x, Y = y (row index j -> y increasing)


def g(x, y):
    r2 = x * x + y * y
    return np.exp(-r2 / 2.0) * (np.cos(x) * np.cos(y) + 0.5 * np.sin(x + y))


# assembled separated pair
F = g(X - 2.4, Y - 1.0) + g(X + 2.4, Y + 1.0)

peak = float(np.abs(F).max())
print("=== 4a ARRAY SCALARS ===")
print("shape      = %s" % (F.shape,))
print("dtype      = %s" % (F.dtype,))
print("peak max|F| = %.10f" % peak)

# boundary tail (outer ring of the array, 1-cell frame)
border = np.zeros_like(F, dtype=bool)
border[0, :] = border[-1, :] = True
border[:, 0] = border[:, -1] = True
tail = float(np.abs(F[border]).max())
print("boundary tail max/peak = %.6e" % (tail / peak))

# inversion residual: 180-deg rotation about origin == F[::-1, ::-1]
inv_raw = float(np.abs(F - F[::-1, ::-1]).max())
print("inversion max|F - F[::-1,::-1]| raw        = %.6e" % inv_raw)
print("inversion       peak-normalised            = %.6e" % (inv_raw / peak))


# ---- bilinear sampler on the array ----
def bilinear(F, xs, ys):
    """Sample F on (xs, ys) coordinates using bilinear interpolation.

    xs, ys in physical coordinates matching the build grid (-R .. R).
    Returns an array of the same shape as xs, ys.
    """
    # map physical coordinate -> array index (pixel-centre: x = -R + (i+0.5)dx)
    # i = (x + R)/dx - 0.5
    fi = (xs + R) / DX - 0.5
    fj = (ys + R) / DX - 0.5
    i0 = np.floor(fi).astype(int)
    j0 = np.floor(fj).astype(int)
    t = fi - i0
    u = fj - j0
    # clamp for safety at edges
    i0c = np.clip(i0, 0, N - 2)
    j0c = np.clip(j0, 0, N - 2)
    t = np.clip(t, 0.0, 1.0)
    u = np.clip(u, 0.0, 1.0)
    F00 = F[j0c, i0c]
    F10 = F[j0c, i0c + 1]
    F01 = F[j0c + 1, i0c]
    F11 = F[j0c + 1, i0c + 1]
    return (F00 * (1 - t) * (1 - u) + F10 * t * (1 - u)
            + F01 * (1 - t) * u + F11 * t * u)


def reflect_residual(phi_deg):
    """Return peak-normalised reflection residual at mirror-line angle phi_deg.

    Reflection about the line at angle phi (radians from +x). In the array
    frame this is: rotate (x,y) by -phi, flip y, rotate back by +phi, sample.
    """
    phi = np.deg2rad(phi_deg)
    c = np.cos(phi)
    s = np.sin(phi)
    # rotate by -phi:  u = c*x + s*y,  v = -s*x + c*y
    u = c * X + s * Y
    v = -s * X + c * Y
    # reflect about the horizontal (phi=0) axis: v -> -v
    # then rotate back by +phi: x' = c*u - s*(-v), y' = s*u + c*(-v)
    xp = c * u - s * (-v)
    yp = s * u + c * (-v)
    S = bilinear(F, xp, yp)
    return float(np.abs(S - F).max()) / peak


def sweep(dphi_deg, phis=None):
    if phis is None:
        phis = np.arange(0.0, 180.0, dphi_deg)
    res = np.array([reflect_residual(p) for p in phis])
    k = int(np.argmin(res))
    return phis[k], res[k], res


print()
print("=== 4a SWEEP (bilinear, peak-normalised, floor 6.13e-3) ===")

for tag, dphi in [("1deg", 1.0), ("0.25deg", 0.25)]:
    phis = np.arange(0.0, 180.0, dphi)
    pmin, rmin, res = sweep(dphi, phis)
    ratio = rmin / FLOOR
    lattice = (round(pmin) % 45 == 0) or (round(pmin) % 90 == 0)
    # lattice-flag check at exact {0,45,90,135}
    lat_res = {la: reflect_residual(la) for la in (0.0, 45.0, 90.0, 135.0)}
    lat_min = min(lat_res.values())
    lat_ratio = lat_min / FLOOR
    print("[%s] min residual %.6e at phi=%.2f deg  ratio=%.2f  (lattice-min ratio=%.2f at %s)"
          % (tag, rmin, pmin, ratio, lat_ratio,
             min(lat_res, key=lat_res.get)))
    print("      lattice angles {0,45,90,135}: "
          + ", ".join("%d:%.3e" % (la, lat_res[la]) for la in (0.0, 45.0, 90.0, 135.0)))

# exact pair axis
ax = np.rad2deg(np.arctan2(1.0, 2.4))
rax = reflect_residual(ax)
print("[axis] phi=%.6f deg  residual %.6e  ratio=%.2f" % (ax, rax, rax / FLOOR))

# dense 0.02deg around axis (as ohm did), report the bottom
dense_phis = np.arange(22.0, 24.0, 0.02)
res_d = np.array([reflect_residual(p) for p in dense_phis])
kd = int(np.argmin(res_d))
print("[dense 22-24 @0.02deg] min %.6e at phi=%.2f deg  ratio=%.2f"
      % (res_d[kd], dense_phis[kd], res_d[kd] / FLOOR))

# verdict
pmin1, rmin1, _ = sweep(1.0)
ratio1 = rmin1 / FLOOR
verdict = ("trivial-stabilizer (ratio>=10)" if ratio1 >= 10
           else "inconclusive (1.1<ratio<10)" if ratio1 > 1.1
           else "indistinguishable-from-symmetric (ratio<=1.1)")
print()
print("=== VERDICT (1deg sweep) ===")
print("min_residual=%.6e  min_phi=%.2f deg  ratio=%.2f  -> %s"
      % (rmin1, pmin1, ratio1, verdict))

out = "/home/dev/.openclaw/workspace/rainbow-projection/experiment/F_4a_pair.npy"
np.save(out, F.astype(np.float64))
print()
print("saved array -> %s" % out)
