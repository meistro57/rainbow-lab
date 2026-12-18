"""Independent implementation of Test A for the frozen arm A0 (field-chirality).

Implements the analytic S_dot and S_curl exactly per SYNTHETIC_TEST_SPEC_v1.md
Amendments 1.0a/1.0b, and the A6 achiral control. This is a second, independent
realisation of the exact-field test (no finite differencing for grad L -- the
closed-form derivatives from A1 are evaluated pointwise).

Conventions pinned per spec A8/A9:
  - y UP (row j increasing => y increasing)
  - pixel CENTRE: x_i = -R + (i + 1/2) dx, y_j = -R + (j + 1/2) dy
  - box-mean divides by N^2 (pixel count), NOT analytic area
  - S_curl = < u_x d_y L - u_y d_x L >  (2D cross z-component)
  - S_dot  = < u_x d_x L + u_y d_y L >

Ground truth (from spec A4/A5/A6, recorded BEFORE this run):
  A0  (L_1.0a, u=(-y,x)):  S_dot = 0,  S_curl = pi/(e R^2) ~ 0.0273545 (R=6.5)
  A6a (lam=0, u=(x,y)):    S_dot = <x d_x L + y d_y L> = -2<L> + boundary -> NOT
                            zero in general; the ACHIRAL claim is about S_curl.
                            S_curl = 0 (analytic, divergence-only field).
  A6b (lam=0, u=(-y,x)):   S_curl = pi/(e R^2) (field carries handedness)

Run: /usr/local/bin/blender --background --python experiment/synthetic_test_a0.py
"""
import numpy as np

R = 6.5
N = 2500
dx = 2.0 * R / N
# pixel-centre grid, y UP
xs = -R + (np.arange(N) + 0.5) * dx
ys = -R + (np.arange(N) + 0.5) * dx
X, Y = np.meshgrid(xs, ys)          # X = x, Y = y (y up)

r2 = X * X + Y * Y
E = np.exp(-r2 / 2.0)


def pattern(a=0.0, b=0.0, lam=0.5):
    """L = E * [ cos x cos y + a sin(x+y) + b sin(x-y) ].

    lam is kept as 'a' per B3 naming; default lam=1/2 matches 1.0a.
    """
    return E * (np.cos(X) * np.cos(Y) + a * np.sin(X + Y) + b * np.sin(X - Y))


def grad_L(a=0.0, b=0.0):
    """Closed-form grad L from A1 (E*( -x h + h_x ), E*( -y h + h_y )).

    h     = cos x cos y + a sin(x+y) + b sin(x-y)
    h_x   = -sin x cos y + a cos(x+y) + b cos(x-y)
    h_y   = -cos x sin y + a cos(x+y) - b cos(x-y)
    """
    h = np.cos(X) * np.cos(Y) + a * np.sin(X + Y) + b * np.sin(X - Y)
    h_x = -np.sin(X) * np.cos(Y) + a * np.cos(X + Y) + b * np.cos(X - Y)
    h_y = -np.cos(X) * np.sin(Y) + a * np.cos(X + Y) - b * np.cos(X - Y)
    dLx = E * (-X * h + h_x)
    dLy = E * (-Y * h + h_y)
    return dLx, dLy


def box_mean(v):
    return float(v.sum() / (N * N))


def report(tag, ux, uy, a=0.0, b=0.0):
    dLx, dLy = grad_L(a, b)
    sdot = box_mean(ux * dLx + uy * dLy)
    scurl = box_mean(ux * dLy - uy * dLx)
    print("%-28s  S_dot=%+.10f   S_curl=%+.10f" % (tag, sdot, scurl))
    return sdot, scurl


print("R=%.1f N=%d dx=%.6f   expected S_curl_ref = pi/(e R^2) = %.10f"
      % (R, N, dx, np.pi / (np.e * R * R)))
print("expected box-mean scale note: closed form pi/(e R^2) with R=6.5")
print()
print("--- A0 field-chirality positive ---")
report("A0  L_1.0a, u=(-y,x)", -Y, X, a=0.5, b=0.0)

print()
print("--- A6 achiral controls ---")
# (a) valid achiral control: lam=0 pattern + mirror-symmetric field u=(x,y)
report("A6a lam=0, u=(x,y) radial", X, Y, a=0.0, b=0.0)
# (b) field-only chirality: lam=0 pattern + chiral field u=(-y,x)
report("A6b lam=0, u=(-y,x)", -Y, X, a=0.0, b=0.0)

print()
print("--- B3 chiral pattern, SAME u=(-y,x) — spec B2 claim: identical to achiral ---")
report("B3  L_chiral, u=(-y,x)", -Y, X, a=0.5, b=0.3)
report("B3  L_chiral, u=(-y,x) [repeat a=0.5,b=0.3 vs A0 a=0.5,b=0]", -Y, X, a=0.5, b=0.3)

print()
print("--- zero-displacement control (N5) ---")
report("N5  u=0", np.zeros_like(X), np.zeros_like(Y), a=0.5, b=0.0)
