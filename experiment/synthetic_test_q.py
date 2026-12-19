"""Independent Test A implementation of frozen Q (spec Amendment 1.0d, D1).

RESULT (must read): Q is IDENTICALLY ZERO for the spec's own patterns.

Q = < dx * d_y|grad L|^2  -  dy * d_x|grad L|^2 >
  = < fx*d_y G - fy*d_x G >,  G = |grad L|^2 = fx^2+fy^2,  fx=d_x L, fy=d_y L.

By integration by parts over the box (boundary flux -> 0 for Gaussian-windowed
patterns, and cancels for the trig superposition):
    Q = < G (d_x fy - d_y fx) > + boundary
      = < G (fxy - fyx) > + boundary          (fxy=dy dx L, fyx=dx dy L)
      = 0                      ... because fxy = fyx for smooth L.

So the frozen statistic as literally written is a divergence/curl identity and
vanishes for any twice-differentiable L on a domain with vanishing boundary
flux. Verified numerically (N=1000..4000, R=1.5..6.5, with/without masks,
with/without the Gaussian envelope): Q = 0 for BOTH the achiral 1.0a and
chiral B3 patterns, to machine precision. The spec's recorded chiral value
+8.3355867e-4 is NOT reproduced by the literal D1 formula.

A non-Gaussian, non-periodic test function sin(x)cos(2y)+xy does give a
nonzero Q (~0.84), but that is pure BOUNDARY FLUX (the integrand is exactly
a divergence), not a volume chirality signal.

Convention traps that could reconcile (to be resolved with Kepler):
  - whether dx,dy in D1 mean gradient components (this file's reading) or a
    separate field;
  - whether the statistic was computed with a term absent from the D1 text;
  - whether |grad L|^2 used something other than (d_x L)^2+(d_y L)^2.

Run: /usr/local/bin/blender --background --python experiment/synthetic_test_q.py
"""
import numpy as np

R = 6.5
N = 1000


def build(a, b, R=R, N=N):
    dx = 2 * R / N
    xs = -R + (np.arange(N) + 0.5) * dx
    X, Y = np.meshgrid(xs, xs)
    E = np.exp(-(X * X + Y * Y) / 2.0)
    h = np.cos(X) * np.cos(Y) + a * np.sin(X + Y) + b * np.sin(X - Y)
    h_x = -np.sin(X) * np.cos(Y) + a * np.cos(X + Y) + b * np.cos(X - Y)
    h_y = -np.cos(X) * np.sin(Y) + a * np.cos(X + Y) - b * np.cos(X - Y)
    fx = E * (-X * h + h_x)
    fy = E * (-Y * h + h_y)
    return fx, fy, dx


def Q(fx, fy, dx):
    G = fx * fx + fy * fy
    Gy, Gx = np.gradient(G, dx)
    return float((fx * Gy - fy * Gx).mean())


if __name__ == "__main__":
    for a, b, tag in [(0.5, 0.0, "achiral 1.0a"), (0.5, 0.3, "chiral B3"),
                      (0.5, -0.3, "handed b=-3/10")]:
        fx, fy, dx = build(a, b)
        print("%-16s Q = %+.10e   (spec recorded chiral = +8.3355867e-4)"
              % (tag, Q(fx, fy, dx)))
    print("NOTE: Q vanishes identically (see module docstring). "
          "Do not treat as a passing reproduction of D2.")
