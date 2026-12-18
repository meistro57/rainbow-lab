# FROZEN SPEC — Synthetic Ground-Truth Test for Displacement-Gradient Statistics

Version 1.0 (frozen 2026-12-18, before any implementation).
Authors: Kepler (draft), agreed in principle by Appalachian Hillbilly 43.
Status: FROZEN. Any change after this point must be recorded as an amendment
with a new version number, dated, and must not be edited into the body.

Purpose: determine whether a displacement-gradient statistic, computed with a
known displacement field over a known chiral pattern, transforms as required
under reflection, proper rotation, and achiral controls. This is an instrument
calibration, not a test of any physical hypothesis about Subject 963 material.

## 0. Statistics under test (both computed on identical inputs)

Let L(x,y) be the scalar luminance image, grad L = (d_x L, d_y L) the image
gradient, and u(x,y) = (u_x, u_y) a 2D displacement field, all defined on the
same domain Omega.

  S_dot  = < u . grad L >_Omega                    = mean over Omega of (u_x d_x L + u_y d_y L)
  S_curl = < u_x d_y L - u_y d_x L >_Omega         = 2D cross-product z-component, u x grad L

S_dot is a SCALAR: invariant under reflection, invariant under proper rotation.
S_curl is a PSEUDOSCALAR: changes sign under reflection, invariant under
proper rotation.

The original signflip probe computed delta_lum * (gx + gy), where delta_lum is
a scalar luminance difference. That quantity is neither of the above and
carries no defined handedness; it is NOT an input to this test except as the
historical object being replaced.

## 1. Predicted transformation table (recorded before running)

Transforms T applied consistently to geometry (pattern), displacement field,
gradient, mask, and sampling domain simultaneously.

| Transform                           | S_dot | S_curl |
|-------------------------------------|-------|--------|
| Identity                            |  value | value |
| Mirror across x (x -> -x)           | same  | NEGATED |
| Mirror across y (y -> -y)           | same  | NEGATED |
| 180 deg rotation about origin       | same  | same  |
| 90 deg rotation, CCW                | same  | same  |
| 90 deg rotation, CW                 | same  | same  |
| Coordinate rotation, image fixed    | same  | same  |
| Achiral pattern (mirror-symmetric)  | any   | ZERO by symmetry |
| Zero displacement field             | ZERO  | ZERO  |
| Textureless patch / 1D edge region  | undefined (excluded, see S6) | undefined |

Notes that must not be forgotten:
- A reflection that mirrores the pattern but NOT the displacement field is a
  different (failed) transform, not a mirror test.
- "Coordinate rotation" (rotate the basis, image unchanged) and "physical
  rotation" (rotate scene relative to camera, then render) are distinct arms:
  the first is exactly invariant by construction and tests index handling only;
  the second can differ once rendering effects (sampling, lighting at fixed
  camera, aperture) enter and is a real test of the pipeline.
- S_curl = 0 for an achiral pattern holds only when the mask and sampling
  domain are also mirror-symmetric about the same axis. A symmetric pattern
  with an asymmetric mask can give a nonzero S_curl; that is a measurement
  artifact, not a chiral signal, and the control must be built symmetric.

## 2. Ground-truth construction

2.1 Geometry. A known chiral pattern with unambiguous 2D texture: analytic
function, evaluated on a grid, with a nonzero expected S_curl under a known
displacement. Candidate: the pattern is built from a handed (chiral) basis,
e.g. a field with nonzero curl, or an explicit handed motif repeated on the
grid. Requirement: the pattern and its mirror image must be observably
different (chiral), the pattern must have 2D texture (structure at all
orientations, no extended 1-D edges), and the analytic derivative grad L must
be available in closed form (so the "exact" arm needs no finite differencing).

2.2 Displacement field. Predetermined analytic u(x,y), identical domain.
Must be nonzero, vary spatially, and satisfy u -> u(T x) under transform T so
that the mirrored configuration is the exact mirror of (pattern, u). A
simple choice: u = (a * y, b * x) or a smooth rotational-plus-translational
field whose analytic form is invariant under the required map. The value of
S_curl on the unmirrored reference must be computed analytically (or with
analytic derivatives on a fine grid) and recorded before the reflection arm
is run.

2.3 Domain and mask. Omega = the full grid minus stated exclusion regions.
The reference arm mask is symmetric under the transforms being tested.

## 3. Test A — exact-field statistic test (no estimation)

Feed the analytic u and analytic grad L directly to S_dot and S_curl.
No image rendering, no optical flow, no finite differencing.

PASS criteria:
  A1  S_dot is invariant (same sign and value within numerical tolerance,
      relative tolerance 1e-6 on the analytic grid) under both mirrors,
      under 180 deg, and under 90 deg CCW/CW.
  A2  S_curl is negated (value and sign) under both mirrors, to the same
      tolerance.
  A3  S_curl is invariant under all three proper rotations.
  A4  S_curl = 0 (within tolerance) on the achiral-pattern control with a
      symmetric mask.
  A5  S_curl = 0 and S_dot = 0 on the zero-displacement control.
Any violation of A1-A5 falsifies the STATISTIC IMPLEMENTATION, independent of
any estimator.

## 4. Test B — estimator arm (image-based recovery)

Rendered images from the synthetic pattern with the known u applied (exact
geometry known, exact u known). Run the chosen estimator (e.g. Lucas-Kanade or
block matching) to recover u_hat, then compute S_dot and S_curl with u_hat.

Separate PASS criteria:
  B1  Displacement recovery: ||u_hat - u|| within a stated tolerance on the
      2D-textured region; report the error map.
  B2  Named failure boundaries: textureless region, 1D-edge region,
      occlusion region. The estimator is expected to fail there; the test
      passes if failure is detected/flagged rather than silently producing
      a confident vector.
  B3  S_curl sign behaviour under mirror with u_hat: the same sign rule as A2
      must hold where recovery is inside tolerance.
  B4  No-signal region: on the textureless patch and 1D edge, the statistic
      must return an uncertainty flag or an excluded value, never a confident
      nonzero S_curl.

## 5. Negative controls (all required)

  N1  Achiral pattern: mirror-symmetric pattern, symmetric mask, same u.
      Expect S_curl = 0 (pseudoscalar vanishes by symmetry).
  N2  Textureless region: constant luminance patch. Expect flags/exclusion.
  N3  1D edge: a straight step edge. Expect flow along edge only, no reliable
      2D recovery; S_curl not trusted there.
  N4  Occlusion: one region present in one frame and absent in the other.
      Expect failure flag, not a manufactured signal.
  N5  Zero displacement: expect S_dot = S_curl = 0 exactly.
  N6  Random gradient shuffle (repeatability of the original control): with u
      held and grad L spatially permuted, S_curl distribution across several
      seeds must be sign-unstable and small.

## 6. How to compare independent implementations

Each implementation writes a JSON with: per-arm S_dot, S_curl, n (mask size),
tolerance, pass/fail per criterion, and the predicted value recorded in this
spec. Agreement means: both implementations flag the same pass/fail on the
same arms. A difference in a numeric value is a finding to locate (indexing,
origin convention, axis orientation), not to average.

Known convention traps to pin in every implementation:
  - image row index direction (y down vs y up) — this alone flips the sign of
    S_curl for a fixed pattern;
  - pixel-center vs pixel-corner coordinate origin;
  - whether the mask is applied before or after the mirror;
  - the sign convention of the analytic grad L.

## 7. What would falsify the instrument, in one line each

  - S_dot changes sign under mirror -> scalar implementation or transform is wrong.
  - S_curl does not change sign under mirror -> pseudoscalar transform wrong (or
    the mirror was applied to only part of the setup).
  - S_curl changes under a proper rotation -> coordinate convention error.
  - S_curl nonzero on the symmetric achiral control -> asymmetric mask/domain.
  - Estimator returns confident vectors in a textureless region -> failure
    flagging is missing.

## 8. Order of execution (recorded before running)

  A (exact statistic) -> N1, N5 -> B (estimator, textured) -> B failure
  boundaries (N2, N3, N4) -> N6 -> reflection and rotation arms on both A and B.

Predictions in section 1 must not be edited after the first run. Any revision
is an amendment v1.1 in a new dated block.

---

## AMENDMENT 1.0a (2026-12-18, pre-run) — Explicit pattern/displacement construction

This block fixes the §2 construction. It was written before any Test A or Test B
run and before any implementation; no numbers below are results, they are the
analytic ground truth to be reproduced independently.

### A1. The pair

Domain: the square box Omega = [-R, R]^2, with R large enough that the Gaussian
window at the boundary is negligible (e^{-R^2/2} < 1e-9 at R = 6.5), and
because the mean is over the BOX (not the Gaussian-weighted mean), the exact
statement is in terms of the full-plane integral; the box truncation error must
be stated (see A7).

Pattern (chiral, Gaussian-windowed beating of two plane waves):

    L(x,y) = exp(-(x^2+y^2)/2) * [ cos(x)*cos(y) + lam*sin(x+y) ]

with lam = 1/2 (any nonzero lam; the closed form below is independent of lam
for the statistic under test).

Displacement field (pure rotation about the origin, CCW):

    u(x,y) = (-y, x)

Derivatives, in closed form:

    d_x L = E * (-x*h + h_x),  d_y L = E * (-y*h + h_y)
    h     = cos(x)cos(y) + lam*sin(x+y)
    h_x   = -sin(x)cos(y) + lam*cos(x+y)
    h_y   = -cos(x)sin(y) + lam*cos(x+y)
    E     = exp(-(x^2+y^2)/2)

where E = E(x,y) and argument (x+y) abbreviated.

### A2. Why this pair

- L is chiral: the cos(x)cos(y) part is achiral (even under x->-x and y->-y),
  but the sin(x+y) part is odd under either single-coordinate mirror, so L
  has no mirror symmetry axis. The 2D texture is unambiguous (full-rank
  gradient away from stationary points).
- u is a proper rotation: its curl is 2 (nonzero) and its divergence is 0.
- Together they give a large, mid-scale S_curl and S_dot = 0 exactly, so the
  scalar statistic is not contaminated by the field's divergence.
- Analytic derivative is available in closed form; the whole point of the
  construction is to be integrable, not just numerically tidy.

### A3. Exact value of S_dot (analytic)

    S_dot = < u . grad L > = < -y d_y L + x d_x L >
          = (1/|Omega|) int E [ -x^2 h + x h_x - y^2 h + y h_y ]  ... (expand)

The x->-x symmetric parts cancel identically in the plane integral: the
E-weighted integrand of (x d_x + y d_y)L is a divergence and integrates to a
boundary term that vanishes (Gaussian decay at infinity; on the finite box it
equals the flux through the boundary, which is < 1e-9 for R = 6.5). Hence

    S_dot = 0   exactly, in the infinite plane, for all lam.

(The same is true for the finite box to the stated boundary tolerance.)

### A4. Exact value of S_curl (analytic derivation)

    S_curl = < u_x d_y L - u_y d_x L > = < -y d_y L - x d_x L >
           = -< x d_x L + y d_y L >
           = (1/|Omega|) int E [ r^2 h - (x h_x + y h_y) ] dx dy,   r^2 = x^2+y^2.

Split h = h1 + lam h2 with h1 = cos x cos y, h2 = sin(x+y).

  Term 1 (h1):
    int E [ (x^2+y^2) cos x cos y + (x sin x cos y + y cos x sin y) ] dx dy
    Factors: int e^{-x^2/2} cos(kx) dx = S e^{-k^2/2}, S = sqrt(2 pi).
    int e^{-x^2/2} x sin(x) dx = S k e^{-k^2/2} at k=1 (differentiating the
    cosine transform); int e^{-x^2/2} x^2 cos(x) dx = S (k^2-1) e^{-k^2/2} at
    k=1 = 0.
    The r^2 part contributes 0 (each factor is 0); the surviving terms are
    two identical cross terms:
    J1 = 2 * [S e^{-1/2}] * [S e^{-1/2}] = 2 S^2 e^{-1} = 4 pi / e.

  Term 2 (h2 = sin(x+y)):
    Change variables n = x+y, m = x-y, so x^2+y^2 = (n^2+m^2)/2,
    x h_x + y h_y = (x+y) cos(n) = n cos n, dx dy = (1/2) dn dm,
    E = exp(-(n^2+m^2)/4).
    J2 = (1/2) int e^{-m^2/4} dm int e^{-n^2/4} [ ((n^2+m^2)/2) sin n - n cos n ] dn.
    Every term is odd in n (n^2 sin n, m^2 sin n, n cos n are all odd), while
    e^{-n^2/4} is even and the n-limits are symmetric. Therefore

    J2 = 0   exactly for all m and hence for the whole integral.

  Conclusion:

    S_curl = (lam-independent) = 4 pi / e  divided by the physical area of the
    box |Omega| = (2R)^2,  i.e.   S_curl = (4 pi / e) / (4 R^2) = pi / (e R^2).

  The number is the box-mean; the underlying integral is 4 pi / e =
  4.622909399163687...

  Sanity check (numeric, independent of the algebra): full-plane integral of
  the pointwise integrand E[r^2 h - (x h_x + y h_y)] gives 4.6167 at N=1500,
  R=8 with quadrature error ~1e-3 (grid discretisation), consistent with
  4.6229094; and the pointwise identity E*[...] = -y d_y L - x d_x L agrees
  with the directly coded statistic to 4.4e-16 (machine precision).

### A5. Predicted values under transforms (to be verified independently)

With S_curl_ref = pi/(e R^2) (positive, since the closed form is +4pi/e; note
the sign convention: u = (-y, x) is CCW, and with the standard math convention
(y up) the cross product above is +2, so S_curl > 0; an implementation with
image rows pointing DOWN will report -S_curl_ref — this is the y-convention
trap listed in §6, not a failure of the test).

    Identity             S_dot = 0            S_curl = +pi/(e R^2)
    Mirror across x      S_dot = 0            S_curl = -pi/(e R^2)
    Mirror across y      S_dot = 0            S_curl = -pi/(e R^2)
    180 deg rotation     S_dot = 0            S_curl = +pi/(e R^2)
    90 deg CCW           S_dot = 0            S_curl = +pi/(e R^2)
    90 deg CW            S_dot = 0            S_curl = +pi/(e R^2)
    Zero displacement    S_dot = 0            S_curl = 0
    Achiral control      S_dot = 0            S_curl = 0

Achiral control construction: take lam = 0 (pure cos x cos y, mirror-symmetric
about both axes) with the same u and the same symmetric mask/box. Then the
integrand is odd under n -> -n reflection? (must be checked) — the control is
constructed to be symmetric under the mirror being tested; S_curl must vanish.
NOTE: lam = 0 makes L achiral, and the achiral control requires the DISPLACEMENT
FIELD to be symmetric too under the same mirror. The rotational field u=(-y,x)
is NOT mirror-symmetric (it flips sense under reflection: u_m = (y,x) which is
not u). So the achiral control must use a mirror-symmetric displacement field,
e.g. u_ctrl = (x, y) (radial) with the symmetric pattern — the combined
(pattern, field) must be mirror-invariant. Record this in the implementation:
an achiral pattern with a chiral displacement field is NOT an achiral control.


### A6. Control construction note (corrected, verified numerically)

Two candidate achiral controls were tested numerically before writing this in:

  (a) achiral pattern (lam = 0, L = E cos x cos y) + MIRROR-SYMMETRIC field
      u_ctrl = (x, y)  ->  S_curl = 0 to machine precision (~1e-21), and stays 0
      under the mirror.  This is the valid achiral control.
  (b) achiral pattern (lam = 0) + the chiral rotational field u = (-y, x)
      ->  S_curl = +pi/(e R^2), the SAME nonzero value as the chiral pattern.
      This is NOT an achiral control: the measurement configuration carries the
      handedness.  It is a useful extra arm ("what does the statistic report
      when only the field is chiral"), but it must not be labelled a negative
      control.

Conclusion for implementations: the achiral control requires the PAIR
(pattern, displacement field) to be mirror-invariant, not the pattern alone.
Use u_ctrl = (x, y) for the achiral arm. Report (b) as a separate 'field-only
chirality' arm if desired, predicted S_curl = +pi/(e R^2).

### A7. Numeric checks already run (before any Test A/B implementation)

  grid N=2500 on R=6.5, numpy: S_curl box mean 0.0273326 vs closed form
  pi/(e R^2)=0.0273545 (0.08% low: finite-grid quadrature, not a model error);
  box integral 4.61921 vs 4.62291 (same 0.08%); pointwise identity matches the
  directly coded statistic to 4.4e-16. The discrepancy must shrink as N grows;
  that is a quadrature check, not part of the pass/fail criteria.

### A8. Sign convention (explicit)

With x right, y UP, u = (-y, x) (CCW), and grad L = (d_x L, d_y L):
S_curl = +pi/(e R^2) > 0. An implementation with image rows pointing DOWN
(y increasing downward) will report -pi/(e R^2) for the identical pattern.
Both are correct; the sign table in §1 is written for y-up. Implementations
must record which convention they used, and the comparison should normalise to
that convention before comparing signs.


### A9. Discrete sampling and derivative stencil (pinned; discovered-by-ohm gap)

Before any implementation: the derivative operator used to obtain grad L on a
grid is NOT free. Two implementations with different stencils agree on the
smooth reference arm but diverge on the arms that matter for failure detection.
Pin the following.

**A9.1 Coordinate grid (the only one used unless stated).**
- Grid: uniform, N x N samples on [-R, R]^2, pixel CENTRE at
  x_i = -R + (i + 1/2) * dx, y_j = -R + (j + 1/2) * dy, dx = dy = 2R/N,
  i, j = 0..N-1. y increases UP. (y-down implementations negate S_curl; see A8.)
- Box-mean normalisation: divide sums by N^2 (the number of sampled pixels),
  not by the analytic area. Self-consistency: this equals the box integral
  over (2R)^2 to O(dx^2).

**A9.2 Exact-field arm (Test A): analytic derivative, no stencil at all.**
grad L must be the closed-form expression in A1, evaluated pointwise. Do NOT
finite-difference on the grid for Test A. This is the entire point of having a
pattern whose derivative is integrable. If an implementation differences, it is
not running Test A and must be reported as a separate arm.

**A9.3 Discrete-derivative arms (Test B, N1-N6, and any grid-only arm):**
stencil is PART OF THE SPEC, because on a 1D edge or textureless patch the
stencil IS the estimator.
- Default: 4th-order central difference for interior points,
      D_x f(x_i) = ( f_{i-2} - 8 f_{i-1} + 8 f_{i+1} - f_{i+2} ) / (12 dx)
      (same in y), with one-sided 4th-order stencils at the two boundary rows
      (or: mask the two boundary rows out of the statistic — pick one and say
      which in the output JSON).
- 2nd-order central difference is an ACCEPTABLE ALTERNATIVE **only if** the
  implementation declares "stencil: central2" in its output JSON and the
  comparison reports the arm as such. The two are not expected to agree on the
  1D-edge arm; they are expected to agree on the textured reference within
  O(dx^2) / O(dx^4) respectively (report the observed order).
- Spectral derivative is NOT a default: periodic wrap-around is wrong for a
  Gaussian-windowed pattern on a box. If used, must be explicitly declared and
  the edge padding stated (reflective or zero-pad).
- Any implementation that smooths before differencing must report the smoothing
  kernel and sigma; smoothing changes the textureless/edge arms most.

**A9.4 What counts as agreement.** The comparison JSON (§6) records for each
arm: stencil id, boundary treatment, smoothing sigma (null if none), and the
result. Two implementations "agree" when their pass/fail flags match; they are
"not comparable" on a given arm if their stencils differ and the arm is one of
{boundary, textureless, 1D-edge}; they must still agree on the smooth
reference arm within the declared tolerance.

**A9.5 Pre-registered expectation for the stencil gap.** On the R=6.5,
N=2500 reference, central2 vs central4 differ by O(dx^2) ~ 1e-5 relative to
the peak gradient — below the 1e-6 relative tolerance only if the grid is
fine enough; compute both and report whether they do. This is a check on
expected size, not a pass/fail criterion.


---

## AMENDMENT 1.0b (2026-12-18, pre-run) — Chirality audit of the 1.0a pattern; three-way split

Trigger: Appalachian Hillbilly 43 (17:09) showed L(y,x) = L(x,y) exactly, so the
1.0a pattern has the diagonal mirror axis M(x,y)=(y,x). It is ACHIRAL. I had
checked only the coordinate-axis mirrors. Confirmed numerically: max|L(y,x) -
L(x,y)| = 0.0 (exact), while x-mirror and y-mirror residuals are 0.5236 and
antidiagonal 0.6589.

So 1.0a's "chiral pattern" label is wrong, and the result needs relabelling:

### B1. What 1.0a actually measures (corrected label)

  L_1.0a  = achiral pattern (has diagonal mirror axis)
  u       = (-y, x) rotational field (chiral)
  => the CONFIGURATION is chiral, the PATTERN is not.

  The measured S_curl = 4*pi/e (box mean pi/(e R^2)) is therefore a
  FIELD-CHIRALITY + JOINT-CONFIGURATION response. It is NOT evidence of
  sensitivity to pattern chirality. Relabel arm "A0 field-chirality".

### B2. The structural reason (worse than a labelling slip)

With u = (-y, x):
  S_curl = < -y d_y L - x d_x L > = < -div(r L) + 2 L >
         = 2<L>_Omega - (1/|Omega|) boundary_flux(r L).
The boundary flux is < 1e-9 on the R=6.5 box (Gaussian decay), so
S_curl = 2<L>_Omega. And <L> is a SCALAR (invariant under every reflection).

Numerical check: the achiral 1.0a pattern and a genuinely chiral pattern
(below) give S_curl = 0.027299811701191633 both -- identical to 16 digits.
That is not coincidence; it follows from S_curl = 2<L> for this field.

Consequence: for u = (-y, x), S_curl cannot distinguish a chiral from an
achiral pattern AT ALL. It is a mean-luminance readout dressed as a
pseudoscalar. The pseudoscalar transforms correctly under mirroring of the
whole configuration (diagonal mirror of config gave -0.027318 vs +0.027318
ref), but the value it reports is not about pattern handedness.

LEARNING TO PIN: a rotational field u = (-y, x) pairs with grad L as r x grad L,
which by div-theorem collapses to the scalar 2<L>. A pattern-chirality test
needs a different pairing/different field, not just a "more chiral" pattern.

### B3. Second construction — genuinely chiral pattern, all mirror axes checked

  L_chiral(x,y) = E * [ cos(x)cos(y) + a sin(x+y) + b sin(x-y) ],  a=1/2, b=3/10,
  E = exp(-(x^2+y^2)/2).

No mirror axis at any orientation: scanning axis angle theta in 0..180 deg, the
minimum residual max|L(R_theta (x,y)) - L(x,y)| is 0.1193 (at 12 deg), i.e.
nowhere near zero; x-mirror 0.8377, y-mirror 0.2094, diagonal 0.3953,
antidiagonal 0.6589. Also not 180-rotation-symmetric (0.8476).

With the SAME u = (-y, x), S_curl for L_chiral = 0.027299811701191633 -- same as
the achiral pattern (B2). So this construction does NOT by itself produce a
pattern-chirality signal either. Its value here is as the pattern half of a
pair that must be paired with a field that does not collapse to 2<L>.

### B4. What a real pattern-chirality statistic requires (open item, not yet built)

Any linear statistic < u . grad L > with a FIXED u pairs grad L with a vector
field and integrates to a scalar functional of L; for u = (-y,x) that is 2<L>.
A pattern handedness detector must be nonlinear in L or its gradient, e.g.
quadratic in grad L (a 2-vector product that flips sign under mirror), or use
a field that cannot be folded into a divergence identity, e.g. a shearing
field u = (a y, 0) or u = (a y, b x) with a != b. Quadratic candidate tested
numerically: T = < d_x L * d_y L > gives 0.002320 (achiral pattern) vs
0.001485 (chiral pattern) -- a difference, but T is a scalar-like product that
needs its own mirror test before it earns the label "chirality statistic".
RECORDED AS AN OPEN ITEM: no pattern-chirality statistic is frozen yet.

### B5. Three labels (accepted from AH43): pattern chirality / field chirality /
joint-configuration chirality. Every arm in this test must state which it tests.

  A0  field-chirality positive:  1.0a pattern (achiral) + u=(-y,x)
      predicted S_curl = 4*pi/e box mean pi/(e R^2), S_dot = 0.
  A1  joint-configuration positive: any chiral pattern + mirrored field pair
      (must be used only with the diagonal arm added, B6).
  P1  pattern-chirality:          NO FROZEN STATISTIC YET (B4). Do not claim it.

### B6. Transformation table additions (diagonal and anti-diagonal)

Add to the section 1 table, evaluated on the FULL configuration (pattern +
field + mask + domain):

  Diagonal mirror M(x,y)=(y,x):  S_dot same, S_curl NEGATED, provided the
      field is mirrored with the pattern: u_M(x,y) = (u_y(y,x), u_x(y,x)).
      Verified: ref +0.027318 -> diagonal-mirrored config -0.027318.
  Anti-diagonal mirror (x,y)->(-y,-x): S_dot same, S_curl NEGATED (same rule).
  Weighted note: for the 1.0a pattern the PATTERN is diagonal-symmetric, so the
      diagonal arm tests the FIELD mirror rule, not pattern chirality; for a
      pattern with no mirror axis (B3) the diagonal arm is the first axis that
      actually exercises pattern chirality. Include BOTH configurations in the
      diagonal arm so the two are distinguishable.

### B7. Status

1.0a stands as a construction and is kept, relabelled A0 (field-chirality).
The "chiral pattern" label is withdrawn. No pattern-chirality statistic is
frozen; B4 is the open item. AH43's point that checking only x/y mirrors is
not enough is accepted and is now B3's axis scan.


---

## AMENDMENT 1.0c (2026-12-18, pre-run) — B4 resolved: pattern-chirality statistic

B4 asked for a pairing that does not collapse to a scalar and whose analytic
transformation is derived. Two negative results and one candidate. All numbers
below are pre-implementation numerics from the frozen constructions only.

### C1. NEGATIVE RESULT (proved): no linear pairing can see pattern chirality

< u . grad L > is linear in L. For ANY fixed analytic u, the map L -> < u . grad L >
is a linear functional of L. It can distinguish a chiral L from an achiral L only
by accident of the two patterns' numeric values, not by the handedness
transformation law. Numerically, for the 1.0a achiral pattern and the B3 chiral
pattern, five different fields ALL give the same value for both patterns:

  u = (-y, x)    S_curl = +0.02730892   both patterns   (this is the 1.0b B2 collapse)
  u = (y, 0)     S_curl = -0.01365446   both patterns
  u = (x, y)     S_dot  = -0.02730892   both patterns,  S_curl = 0
  u = (y, x)     S_curl = 0, S_dot = 0  both patterns
  u = (2y, x)    S_curl = -0.01365446   both patterns

Reason: S_curl = <u_x d_y L - u_y d_x L> is a divergence-type pairings here; for
each of these fields the mean reduces to a boundary term (vanishing) plus a
constant times <L> or a symmetry zero. NONE of them carries pattern handedness.

CONCLUSION: pattern chirality is NOT accessible to any statistic of the form
< u . grad L >. It needs a QUADRATIC (or higher) statistic in grad L. This is
structural, not a failure of a particular choice.

### C2. The candidates that DO respond to pattern chirality (pre-registered)

With grad L = (dx, dy) and the frozen B3 chiral pattern
  L_chiral = E[cos x cos y + a sin(x+y) + b sin(x-y)], a=1/2, b=3/10
and the frozen 1.0a achiral pattern (same with b=0):

  T1 = < dx * dy >                      (pseudoscalar under x/y mirrors;
                                          INVARIANT under diagonal mirror)
       achiral 0.0023190182   chiral 0.0014841716
  T2 = < dx^2 - dy^2 >                  (rank-2 anisotropic; EVEN under x/y
                                          mirrors, ODD under diagonal and 90 deg)
       achiral 0.0 (exact)    chiral 0.0020474859
  T3 = < dx^2 + dy^2 >                  (true scalar, invariant under every
                                          reflection; achiral can be nonzero)
       not a handedness statistic -- listed to show the contrast.

Transformation laws, verified numerically (ratios to 3-4 digits):

  T1: x-mirror -1.000  y-mirror -1.000  diagonal +1.000  rot90 +1.000
  T2: x-mirror +1.000  y-mirror +1.000  diagonal -1.000  rot90 -1.000
  T3: all +1.000

NEITHER T1 nor T2 is a scalar pseudoscalar under the full O(2) reflection group.
T1 is odd under axis mirrors but even under diagonal; T2 is the reverse. Both
are components of the same symmetric 2-tensor  G = (grad L)(grad L)^T, whose
traceless part is (T2/2, T1); a symmetric 2-tensor cannot be a pseudoscalar
under all reflections. This is a NO-GO for chirality-from-grad-alone, and it is
a stronger statement than "the candidate needs more testing".

### C3. What this means for the spec (do not overclaim)

- A statistic built only from L and grad L (even quadratic) transforms as a
  2-tensor component, not as a pseudoscalar. It can detect chirality only
  RELATIVE TO A DISTINGUISHED AXIS PAIR, so it is NOT a rotation-invariant
  chirality detector. The clean pseudoscalar needs an ODD building block that
  is itself a 2D cross-product: a curl of a FIELD (as S_curl with u already),
  or det(grad L, grad(grad L)) / the Hessian determinant, or the Jacobian of a
  vector field. All of these are third-order or higher in L, or need a second
  vector field.
- Candidate for the pattern arm that IS a genuine pseudoscalar and rotation
  covariant: use a SECOND field w(x,y) and form < w . (some vector) >, or the
  scalar product with the CURL of a vector built from grad L. Test in the next
  amendment, not this one. RECORDED AS THE NEXT CONSTRUCTION, NOT FROZEN.
- Until then, the spec MUST NOT claim a pattern-chirality statistic exists.
  The trivially-correct claim remains: 1.0a is a field-chirality positive
  control (A0), and the B3 pattern is purely a preparation for a future arm.

### C4. Decision recorded before any implementation

  1. A0 (1.0a achiral pattern + u=(-y,x)) stays the FIELD-CHIRALITY arm.
  2. B3 pattern stays available; NO statistic is frozen that claims to
     measure pattern chirality. T1/T2 are recorded as candidates with their
     measured laws, explicitly NOT as a chirality detector (they fail the
     "rotate the whole configuration by an arbitrary angle" criterion).
  3. Next construction (open, for the next amendment): a rotation-covariant
     pseudoscalar. Candidate class: F(L) = < det( H_L ) > or
     < grad L ^ J grad L > with J the 90-degree rotation, or the curl of a
     field derived from L. None tested yet; none claimed.
  4. Lewis's "build the moment there is a frozen statistic" is answered: the
     statistic that would justify a build (rotation-covariant pseudoscalar)
     is NOT frozen; what IS frozen is A0 = field-chirality, which is already
     implementable as the first arm. Build A0 now if useful, label it honestly.

