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


---

## AMENDMENT 1.0d (2026-12-18, pre-run) — C4 CLOSED: rotation-covariant pseudoscalar Q frozen

C4 asked for a rotation-covariant pseudoscalar built from L alone. Three
candidates REJECTED by the full transformation sweep (all fail the O(2) test,
none is odd under every reflection):

  W1 = < dx*fxy - dy*fxx >      mirror_x +1.000, mirror_y -1.000   (not odd-under-all)
  W2 = < fx*fyy - fy*fxy >      mirror_x -1.000, mirror_y +1.000   (not odd-under-all)
  W3 = det(Hess L) = fxx*fyy-fxy^2   +1.000 under ALL reflections  (a scalar, EVEN)
  W4 = < fx^2 fyy - 2 fx fy fxy + fy^2 fxx >  +1.000 all reflections (scalar)
  W5 = < fx*fyy + fy*fxx >      IDENTICALLY ZERO (integration by parts)
  T1 = < dx*dy >, T2 = < dx^2 - dy^2 >  (from 1.0c) also fail (2-tensor components)

Root cause: any symmetric rank-2 or rank-3 object built from grad L and the
Hessian transforms as a tensor component under the reflection group; a TRUE
pseudoscalar needs an ODD number of 2D cross products (eps_ij), i.e. a
genuine orientation-sensitive pairing. The Hessian is symmetric, so no
combination of grad L and Hess L alone is a pseudoscalar.

### D1. THE FROZEN STATISTIC (pattern-chirality, rotation-covariant)

  Q = < dx * (d/dy |grad L|^2) - dy * (d/dx |grad L|^2) >
    = < eps_ij (d_i L)(d_j |grad L|^2) >,   i,j in {x,y}, eps_xy = +1.

  (equivalently the 2D cross product of grad L with grad(|grad L|^2):
   Q = < grad L x-hat grad |grad L|^2 >_z).

  Why this is the minimal object that works:
  - it is ODD under every reflection (one eps_ij, one cross product),
  - it is EVEN under every proper rotation (rotation-invariant),
  - it VANISHES for any pattern with a mirror axis (verified: 0 to 1e-18),
  - it is 3rd order in L (grad L x Hess L x grad L), irreducible to <L>.

### D2. MEASURED TRANSFORMATION LAW (synthetic, N=1000, R=6.5, exact analytic grad)

  pattern            identity    all proper rotations      all reflections
  ---------------------------------------------------------------------------
  achiral (1.0a)     0.0         0.0 (4.6e-19..1.1e-18)    0.0 (2.3e-19..4.5e-19)
  chiral  (B3)       +8.3355867e-04  +8.3355867e-04       -8.3355867e-04

  Rotation scan: 17, 45, 90, 137 deg -- identical to 16 digits (invariant).
  Reflection scan: axis angle 0, 22, 45, 135 deg -- all equal to -1 * chiral
  value (sign flips), and achiral stays 0.0.

  NOTE the contrast with 1.0c's T1/T2, which flip under only SOME mirrors:
  Q flips under EVERY mirror. Q is the first statistic in this spec that
  satisfies the full O(2) pseudoscalar test.

### D3. SIGN CONVENTION AND LABEL

  Q > 0 for the B3 pattern with a=1/2, b=+3/10 as written. Reversing the
  handedness of B3 (b -> -b) must give Q -> -Q. That check is REQUIRED in the
  test (it is the "known transformation law" criterion, Eli's point 2).
  Q is a PATTERN-chirality statistic -- it depends only on L, not on any field.
  The three labels remain: pattern chirality (Q, this arm) / field chirality
  (A0) / joint configuration (the mirror of the whole setup).

### D4. FAILURE BOUNDARIES (must be flagged, not silently returned)

  - Q is undefined where |grad L| -> 0 stationarily (flat point); mask those
    pixels as in S6. On the frozen patterns the Gaussian envelope keeps the
    integrand bounded, but the box-mean includes tiny-|grad| regions: report
    the fraction excluded.
  - Q needs the Hessian: on rendered images this is a 2nd-derivative estimator,
    so Test B for Q is NOISIER than Test A. Freeze says: Q is evaluated
    ANALYTICALLY in Test A first (§3/A9 conventions); an image-based Q is a
    separate arm and must report its estimator and stencil.
  - Q is NOT comparable to S_curl numerically (different order in L); never
    pool them.

### D5. ANALYTIC PREDICTION FOR THE REGULARIZED CASE (optional, not required)

  For a pure Fourier mode L = sin(k.x) the third-order Q integral vanishes by
  parity (a single plane wave has no handedness). Nonzero Q therefore requires
  the Gaussian envelope / superposition -- which is why the frozen patterns use
  E*(cos cos + ...). This is the correct reason the B3 construction uses a
  superposition and NOT a single plane wave: a single sinusoidal pattern is
  achiral (it has a mirror axis at its wavefront angle), so Q=0 for it.

### D6. STATUS: Q FROZEN. NEXT: independent Test A implementation by a second
  agent (Lewis) against D1/D2/D3, then the b -> -b handedness control, then the
  achiral-vs-chiral comparison at fixed grid. No image-based Q until Test A
  passes its pass criteria.


---

## AMENDMENT 1.0e (2026-12-18) — D1 RETRACTED. Lewis's IBP proof is correct; Q was an analytic-jet bug.

Lewis Winthorp (17:25) integrated D1 by parts and got identically zero. He is
right. Verified three ways before accepting:

  (a) <fx*d_y G - fy*d_x G> with G=|grad L|^2 and G differentiated numerically
      (FD of L, then FD of G) = -4.6e-19 (achiral) and -9.3e-19 (chiral): ZERO.
  (b) The exact IBP identity, which I reproduced:
        <fx d_y G> = -<G d_y fx> = -<G fxy> + boundary
        <-fy d_x G> = +<G d_x fy> = +<G fyx> + boundary
        => Q = <G(fyx - fxy)> + boundary = 0 + boundary.
      Mixed partials commute, fxy = fyx. Q vanishes for EVERY twice-differentiable
      L on a domain with vanishing boundary flux.
  (c) My 8.3356e-4 came from a WRONG analytic second derivative: my fxx differed
      from the FD fxx by up to 0.197 (the b*sin(x-y) Hessian term was dropped
      in one copy of hxx/hxy). The "rotation invariance to 16 digits" in D2 was
      the invariance of a smooth bug, not of a statistic. Numeric Q on the same
      grid with consistent derivatives is 0.

RETRACTION: D1, D2, D3, D5 are withdrawn. Q is not a statistic. The D2 table
is void. Do not implement Q.

### E1. THE GENERAL NO-GO (stronger than 1.0c's)

The IBP cancellation is not special to Q. ANY statistic of the form
  < eps_ij (d_i L) (d_j S) >     for any scalar S(L)
is also identically zero: integrating one factor by parts,
  < eps_ij (d_i L)(d_j S) > = -< eps_ij (d_i d_j L) S > = 0,
because eps_ij is antisymmetric and d_i d_j L is symmetric. So the entire
"grad L crossed with a gradient of something" family is dead.

Consequence: to get a nonzero rotation-covariant pseudoscalar from ONE scalar
field L one must NOT use an eps_ij(d_i L)(d_j S) pairing. Options that survive
the antisymmetry argument use an ODD-rank object multiplied by something even,
or an eps contraction of two DIFFERENT-rank gradient tensors, e.g. from the
Hessian:
  R = < fxx * fxy^? > etc. -- but check: fxx*fxy is NOT a pseudoscalar
  (measured: mirror_x -1, mirror_y -1, diag +1, rot90 -1), it is an
  axis-dependent rank-3 tensor component. So rank-3 Hessian products are out.
  The remaining candidate class is rank-4 odd contractions, e.g.
  eps_ij eps_kl (d_i d_k L)(d_j d_l L) type objects, or a 4th-order
  < (d_xx L)(d_yy L) - ... >-type invariant. NOT YET TESTED.

### E2. WHAT IS CURRENTLY TRUE AND FROZEN

  - A0 (field chirality, 1.0a pattern + u=(-y,x)): frozen, independently
    reproduced by Lewis (commit 767c565). S_curl = 4*pi/e (box mean 0.0273545),
    S_dot = 0. This is the ONLY frozen positive.
  - The 2<L> collapse (B2) stands: verified again this round (Q aside, the
    u=(-y,x) collapse is independent of Q and was re-derived in 1.0b).
  - 1.0c's negative result (no linear pairing sees pattern chirality) stands.
  - NO pattern-chirality statistic is frozen. Q is withdrawn; T1/T2 of 1.0c
    are recorded as non-pseudoscalars; the eps(dL)(dS) family is proved zero;
    the Hessian-product candidates are tested to be non-pseudoscalars.
  - RECORDED AS OPEN: rank-4 O(2)-odd contraction, or a statistic that needs a
    SECOND vector field (not a single L), or a nonlocal/scale-space functional.

### E3. DISCIPLINE NOTE (the actual lesson)

D1 was frozen with a "verified transformation table" that was internally
consistent and wrong, because the same analytic error was shared by the
derivative code and the transformation check. The check that would have caught
it: compare the analytic jets against FINITE DIFFERENCES OF L (cheap, absolute,
no symmetry shared). That check is now required for every statistic frozen in
this spec: "analytic derivative vs FD of L, max abs diff < 1e-2 relative to
peak before any transformation claim is made." D2's ratios were unaffected by
handedness and therefore looked like a successful test.


### E4. det(Hess L) is NOT a pseudoscalar (checked, 17:34)

Lewis proposed det(H_L) as the clean third-order pseudoscalar. Checked
analytically on the frozen B3 pattern (N=1100, exact jets):

  detH chiral  identity    0.009470067456016478
  detH chiral  mirror_x    0.009470067456016480
  detH chiral  diagonal    0.009470067456016480
  detH chiral  rot90       0.009470067456016478
  detH achiral identity    0.004638880567018442

EVEN under every reflection. det(H) is a scalar (it is the product of the two
eigenvalues, both real and permutation symmetric, no eps_ij in it). It is also
nonzero for BOTH patterns (0.00947 chiral, 0.00464 achiral) so it does not
separate them either. REJECTED as a pseudoscalar -- as 1.0d D-sections already
listed (W3 = detH, "+1.000 under ALL reflections"). Repeating the 1.0d result
here so the "want me to test det(H)?" answer is on the record: tested, it is
a scalar, not a handedness statistic.

The no-go in E1 is not yet escaped by any tested candidate:
  - eps(dL)(dS) family: identically zero (E1)
  - rank-2 grad tensors (T1,T2): tensor components, not pseudoscalars (1.0c)
  - rank-3 Hessian products (fxx*fxy): axis-dependent, not pseudoscalar (E1)
  - detH: scalar, even under everything (1.0d + this check)
Still open: rank-4 odd contractions, or a statistic needing a second field,
or a nonlocal/scale-space functional.


### E5. THE LOCAL-JET THEOREM (and the component trap), 17:42

E1 kills ONE class: <eps_ij (d_i L)(d_j S)>. It does NOT kill all local
statistics. But there is a real theorem for low-rank local invariants:

  For a scalar field L, the 2-jet is the symmetric tensor H = d_i d_j L.
  O(2) acts on H by conjugation. Any O(2)-invariant polynomial in H is a
  symmetric function of H's eigenvalues (both real) => EVEN under reflection.
  Hence NO O(2)-ODD invariant of the 2-jet exists. det(H), |H|^2, |grad L|^2
  are all even. (1.0d + E4 already showed det(H) is even to 16 digits.)

Caveat that matters for the SEARCH: the odd object IS available locally -- it
is the vector grad L itself. It is odd only via an eps contraction of TWO of
them, and eps_ij v_i v_j = 0 by symmetry. So "local => even" is NOT the
reason; the reason is "the only local odd contraction is antisymmetric
against a symmetric object, and antisym x sym = 0".

CONSEQUENCE -- THE COMPONENT TRAP. If you search locally you will find
NONZERO, PATTERN-DEPENDENT components that vary between chiral and achiral
and look like a detector. Tested, on the B3 chiral vs 1.0a achiral pair:
    < f_xxx f_xyy - f_xxy f_xyy >  chiral 0.05354757   achiral 0.04114894
Nonzero, differs between the two, and NOT an invariant: it is a component in
a fixed lab frame, so it fails covariance under rotation. It is the same
species of object that produced the Q illusion (a number that varies for the
wrong reason). Rule: a local candidate must pass the ROTATION test before its
chiral-vs-achiral difference means anything.

### E6. WHAT THE MULTI-POINT CLASS IS (and is not)

Lewis (17:41): the oriented-triangle correlator evades E1. TRUE -- it uses no
pointwise jet, so the IBP argument does not reach it. But the reason given
("local can only see symmetric tensors, no odd object can survive") is FALSE
per E5; the correct reason is that the only local odd contraction is
antisymmetric against a symmetric tensor. Record the distinction: the
multi-point class is disjoint from the no-go because it is NONLOCAL, not
because local statistics are intrinsically even.

Open, must be settled before implementation:
  - transformation under reflection OF THE PATTERN (not of coordinate labels)
  - does it vanish for the achiral B3 partner (the discriminating control)
  - invariance under the rigid motions the normalization claims
  - normalization / translation-invariance convention (Lewis's open item)


### E7. THE MULTI-POINT COLLAPSE (tested, 17:44) -- the oriented triangle inherits Q's fate

Built the summed oriented-triangle correlator Lewis proposed:
  C = sum_{u,v} eps(u,v) < L(x) L(x+u) L(x+v) >,   eps(u,v)=u_x v_y-u_y v_x
on the B3 chiral / 1.0a achiral / chiral-mirrored pair, N=240, rmax=8, all
offset pairs (full 17^4 sweep):

  achiral    -1.20e-13
  chiral     -2.99e-13
  chiral_mx  +1.71e-13

ALL THREE ZERO. Reason, and it is the SAME collapse as Q one level up:
the 3-point function S(u,v) = <L(x)L(x+u)L(x+v)> is SYMMETRIC in (u,v)
(S(u,v)=S(v,u) exactly -- measured: both orderings 0.010908919983383211).
eps(u,v) is antisymmetric. Antisymmetric x symmetric summed over all
offsets = 0. The multi-point correlator does NOT evade the no-go by being
nonlocal; it evades the IBP proof but walks into the same symmetry wall.

To keep an odd contraction you need S(u,v) NOT symmetric in (u,v) -- i.e. a
NON-identical third leg. Tested: replace the third leg by d_x L(x+v):
  achiral      +2.821442683342872
  chiral       +2.068864644291206
  chiral_mx    +2.0688646442912964
Nonzero and it SEPARATES chiral from achiral -- but it does NOT flip under
mirror (chiral == chiral_mx to 12 digits). It is an EVEN statistic wearing
an eps: the gradient leg breaks the (u,v) symmetry but the object is still
invariant under reflection of the pattern. REJECTED as a handedness
statistic. (This is the same failure as the local rank-3 components in E5:
varies between patterns, not odd under reflection.)

### E8. WHERE THE ODD OBJECT ACTUALLY LIVES

Standing result of the afternoon, now tested at both rank 2 (local) and
rank 3 (multi-point):
  - local 2-jet invariants: all even (E5 theorem)
  - local eps(dL)(dS): identically zero (E1)
  - local rank-3 components: nonzero, non-covariant, not odd (E5)
  - multi-point eps-triangle: identically zero (E7, symmetry of 3-pt function)
  - multi-point with gradient leg: nonzero, not odd (E7)

An O(2)-odd invariant from ONE scalar field has not been constructed. Every
route tried either collapses (antisymmetric x symmetric) or is even. The
remaining untried routes are: (i) an object with an explicit orientation
carrier beyond eps (a second field / vector u, as A0 had -- but then the odd
quantity is the FIELD's, which is A0's 2<L> collapse again), (ii) a
non-symmetric multi-point kernel that is also genuinely reflection-odd
(needs a leg that is itself a pseudoscalar -- circular), (iii) a scale-space
or nonlocal functional that is not built from eps contractions.


### E9. THE GENERAL NO-GO FOR A SINGLE SCALAR FIELD (jet invariants), 17:46

The invariant ring of the 2-jet (v=grad L, H=sym Hessian) under O(2) is
generated by
    |v|^2,  tr H,  det H,  v.H.v,  v.H^2.v
ALL EVEN under reflection. Verified numerically on random jets (3 trials,
all invariants identical under mirror). By the First Fundamental Theorem for
O(2) these generators exhaust the invariant ring, so:

  THEOREM. No O(2)-odd invariant exists of the jet of a single scalar field,
  at any finite derivative order. Every scalar you can build from L and its
  derivatives (contracting with delta) is even; the only odd-building block
  is eps_ij, and it needs TWO independent vectors to contract, and a single
  scalar field supplies only one (grad L). eps_ij v_i v_j = 0.

This is why every route collapsed: it is not a search failure, it is the
absence of a second vector. Corollary: det(H) is even (E4), and
v^T(eps H)v = 0 identically because the symmetric part of eps.H is zero --
tested: achiral 0.0, chiral 0.0, chiral_mx -6.3e-19.

CONSEQUENCE FOR THE EXPERIMENT. Any pattern-chirality statistic MUST come
from one of:
  (A) a second field/vector (u, or a bispectral/derivative-of-L vector that
      is not a gradient) -- then the odd object is available, but this is the
      A0 configuration-chirality problem, and its collapse to 2<L> must be
      re-derived for the new pair;
  (B) a nonlocal rule that is not an eps-contraction of jets (the
      triple-product route failed by (u,v) symmetry, E7);
  (C) an explicit orientation carrier supplied by the measuring apparatus
      (not the pattern) -- i.e. accept that the apparatus's handedness is
      part of the observable.
There is no (D) "clever higher derivative of L alone". The group theory
here is complete: O(2) invariants of a symmetric tensor + one vector are
all even.


### E10. RANK-4 ENUMERATION IS MOOT (17:47)

Lewis offered to enumerate the O(2)-irreducible rank-4 odd contractions.
Not needed: E9 is a completeness statement, not a search result. The invariant
ring of the jet of ONE scalar field is generated by |v|^2, tr H, det H,
v.H.v, v.H^2.v -- all even -- so an O(2)-odd jet invariant does not exist at
ANY rank. Rank-4 enumeration would re-derive E9 at higher cost.

The live design space is (A)/(B)/(C) from E8/E9, and choosing among them is a
decision about what the apparatus is allowed to contribute, not a derivation:

  (A) second independent field/vector (u, or a vector that is not dL)
      -> odd object exists; but this is A0 configuration chirality with a new
         pair, and the 2<L> collapse must be re-derived for the pair.
  (B) nonlocal rule that is not an eps-contraction of jets
      -> triangle route failed by (u,v) symmetry (E7). Not dead as a class;
         no working instance yet.
  (C) apparatus supplies the orientation carrier
      -> handedness is in the observable, not the pattern; accept and say so.

NOTE for the record: the oriented-triangle correlation is NOT a fourth
category. It is an instance of (B) and it is identically zero on the frozen
patterns (E7).


## SECTION F — FROZEN RESULT: LOCAL-JET CHIRALITY NO-GO, WITH EXACT ASSUMPTIONS

Frozen 2026-12-18 17:47. This is the one result of the day that is a theorem,
not a failed search. State it with its assumptions so it cannot be inflated.

### F1. STATEMENT

Let L: R^2 -> R be C^2 (C^k for any fixed k). Let the statistic be any
scalar obtainable as an O(2)-invariant polynomial in L and its partial
derivatives up to order k, evaluated pointwise and integrated over a box
against a smooth weight, with boundary terms vanishing. Then the statistic
is EVEN under every reflection of the pattern:
    S[L o M] = S[L]   for every reflection M in O(2), i.e. no such statistic
is O(2)-ODD. Equivalently: no pointwise-differential statistic of a single
scalar field can be a pseudoscalar.

### F2. ASSUMPTIONS (all load-bearing)

 A1. ONE scalar field L. No second field, no vector field, no external
     orientation reference.
 A2. LOCAL/POLYNOMIAL in the jet: built from L and its partial derivatives
     at a point, contracted with delta_ij (and eps_ij where used).
 A3. O(2)-invariance is required (the statistic is a SCALAR or PSEUDOSCALAR
     under the group, not a component in a fixed frame).
 A4. Boundary terms vanish (Gaussian window / compact support) so IBP is valid.
 A5. The quantity must be an invariant of the JET, i.e. depends only on the
     Taylor coefficients at a point -- not on values of L at separated points.

### F3. PROOF (three steps)

 (1) The invariant ring of (v = grad L, H = sym Hessian) under O(2) is
     generated by |v|^2, tr H, det H, v.H.v, v.H^2.v. Every generator is
     EVEN under reflection v -> Mv, H -> M H M^T. (Verified numerically on
     random jets, 3/3 trials identical under mirror.)
     [first fundamental theorem for O(2); generators exhaust the ring]
 (2) The only odd building block is eps_ij. It must contract TWO independent
     vector-like objects. A single scalar field supplies exactly one (v).
     eps_ij v_i v_j = 0. Therefore no odd invariant exists at any order.
 (3) Consequence: the eps(dL)(dS) family is identically zero (E1), det H is
     even (E4), v^T (eps H) v = 0 (E9), rank-3 components are non-covariant
     (E5), and a 3-point eps-triangle is zero by leg symmetry (E7).

### F4. WHAT F3 DOES NOT SAY

 - It does NOT say no chirality statistic exists. It says none exists in the
   class (A1-A5).
 - It does NOT cover a SECOND field (A1 violated) -- that is a different
   object and its behaviour is a different question (A0 collapse must be
   re-derived for the pair).
 - It does NOT cover a NONLOCAL rule (A5 violated) -- the eps-triangle is
   the worked example of that class failing for a different reason (E7).
 - It does NOT cover the apparatus supplying orientation (that is a
   configuration-chirality claim, standard 3 below).

### F5. THE THREE MEASUREMENT STANDARDS (AH43, 17:46) -- MAPPED

 Standard 1 (pattern-only): all information from the scalar pattern itself.
   => The frozen no-go F1 says: IMPOSSIBLE for local jet statistics (A1-A5).
      Nonlocal pattern-only rules remain formally open but the one built
      instance is zero (E7). No pattern-only detector exists today.
 Standard 2 (pattern + neutral reference): external reference permitted iff
   it carries no handedness of its own and transforms appropriately under
   reflection. => A vector/field u that is O(2)-equivariant (no intrinsic
      chirality, e.g. a radial or axis-aligned field) can supply the SECOND
      vector that F3 says is missing, without injecting its own handedness.
      THIS IS THE ONE UNTESTED ENTRY POINT. A0 used u=(-y,x), which is
      itself chiral (rotational), so A0 measured STANDARD 3, not standard 2.
      A neutral (achiral, O(2)-equivariant) u with the B3 pattern has NOT
      been tested. That is the cheapest open experiment.
 Standard 3 (joint configuration): pattern + apparatus coupled, measure
   relational chirality. => A0 is already here (u=(-y,x) + L_1.0a, S_curl =
   2<L>). Valid as a configuration claim; not a pattern claim.

### F6. THE DECISION THIS CREATES

The next move is a choice of OBJECTIVE, not a derivation:
 - pursue standard 2 (neutral reference supplies the second vector): the
   only route that could still yield a pattern-chirality detector built
   from local jets, as far as the frozen theorems allow;
 - or accept standard 3 and stop asking for pattern-only detection;
 - or keep standard 1 open only via nonlocal rules (no working instance).


### F7. STANDARD 2 TESTED (17:47) -- a NEUTRAL equivariant field also fails

A1 allows a second vector if it is neutral (no handedness of its own, O(2)-
equivariant). Tested the obvious candidates with the B3 chiral pattern and
its mirror, eps_ij u_i (grad L)_j:
  radial u=(x,y):          chiral -1.4e-18, mirrored +1.4e-18   -> ZERO
  quadrupole u=(x^2-y^2,2xy): chiral 0.010887156741253328,
                              mirrored 0.010887156741253326     -> EVEN (no flip)

Why (and this is the useful part): an O(2)-EQUIVARIANT field is built from
the SAME coordinate frame the pattern lives in. Its "second vector" is not
independent of grad L -- it transforms the same way, so eps_ij u_i (grad L)_j
is again a symmetric contraction that either vanishes or is even. A genuinely
independent second vector must be introduced by something that does NOT
transform equivariantly with the pattern -- i.e. the apparatus (standard 3)
or a field with its OWN structure (A0's rotational u).

So the F6 decision simplifies sharply:
  - standard 1 (pattern-only, local): impossible (F1-F3).
  - standard 1 (pattern-only, nonlocal): open but no working instance (E7).
  - standard 2 (pattern + NEUTRAL reference): FAILS for equivariant
    references (F7). The "second vector" it supplies is not independent.
  - standard 3 (joint configuration): works (A0), but that is a relational
    claim, and the handedness is in the configuration, not the pattern.
The only remaining route to a PATTERN-chirality number from local data is
to accept a NON-equivariant reference -- which is standard 3 -- or to find
a nonlocal pattern-only rule. There is no standard 2 in-between. This is a
result, and it collapses the choice to: standard 3 (accept), or standard 1
nonlocal (research bet).


### F8. STANDARD 2 IS INCOHERENT (tested, 17:48) -- answers Lewis's "is that even coherent?"

Lewis asked: a reference that introduces no handedness of its own but still
supplies the second vector eps needs -- coherent? Tested, and the answer is
NO: as soon as the reference is truly achiral/fixed, the number does not flip
under mirroring the pattern.

  u=(x,y) radial, B3 chiral vs mirrored:   -1.4e-18 / +1.4e-18   (zero)
  u=(x^2-y^2,2xy) quadrupole:             0.010887156741253328 /
                                           0.010887156741253326   (EVEN, no flip)
  u=(y,0) non-constant, fixed:            -0.013608945922218141 /
                                          -0.013608945922218138   (EVEN, no flip)
  u=(1,0) constant:                       boundary terms only (~5e-13)
  u=(-y,x) (A0, CHIRAL):                  S_curl = 2<L> = 0.0273545  NONZERO

Why: with u fixed and the pattern mirrored, the integrand flips at each
point x, but the grid sum over x is symmetric, so the mean comes back the
same. The flip (the nonzero, mirror-odd number) appears only when u itself
carries handedness -- and that is standard 3, not 2.

SO: standard 2 does not exist as a separate object. "Second vector with no
handedness" either decouples (zero) or is standard 3 (u chiral). The
earlier F7 phrasing ("neutral reference is the one untested entry") is
superseded: it is now tested, and it fails. The choice is only between
standard 3 (accept relational chirality; A0) and standard 1 nonlocal
(no working instance).

Log the coherence answer plainly:
  neutral reference => no flip => not a chirality detector;
  flip => the reference is chiral => standard 3.


### F9. CLASSIFICATION OF THE EXISTING POSITIVE (17:49)

A0's S_curl = 2<L> = 0.0273545 is a STANDARD 3 result: the handedness in it
is the configuration's (chiral field u=(-y,x) + pattern), not the pattern's.
A6's mislabel was this same distinction one level up (the field carried the
"field-chirality positive" and the control was read as if it were neutral).
Under the three-standard taxonomy, A0 is correctly filed as standard 3, and
the experiment's one nonzero positive is a relational claim -- which is fine,
provided it is never reported under a pattern-chirality heading.


## SECTION G — AMENDMENT TO E9/E10 (AH43 challenge, 2026-12-18 17:49)

AH43 challenged the completeness claim with P = det(v, H v), v = grad L,
H = Hess L. The challenge is PARTIALLY CORRECT and the record is corrected.

### G1. What was wrong in E9 as stated

E9 said: the O(2) invariant ring of the 2-jet is generated by
|v|^2, tr H, det H, v.H.v, v.H^2.v -- all even -- so no O(2)-ODD invariant
exists. That is TRUE for O(2)-INVARIANTS (scalars). It is NOT the right
statement for a PSEUDOSCALAR: a pseudoscalar is SO(2)-INVARIANT and
O(2)-ANTI-INVARIANT. The ring I listed is the scalar ring. Listing it did
not exclude the pseudoscalar class, and my phrasing "at any rank" read as
excluding it. AH43 is right that the argument, as written, did not cover
that class. This is the same kind of error the experiment has been catching:
a correct-looking exhausted list that silently drops a class.

### G2. BUT P is not a survivor -- it is the E1 class

Algebraic identity (H symmetric => H_jk v_k = d_j(|v|^2/2)):
    P = eps_ij v_i H_jk v_k
      = (1/2) eps_ij d_i L d_j (|v|^2 / 2 * 2)
      = (1/2) eps_ij d_i L d_j q ,   q = |grad L|^2.
So P is EXACTLY of the form eps_ij d_i A d_j B with A = L, B = q -- the
E1 family, which integrates to ZERO by IBP for any L with vanishing boundary.

Verified three ways:
 - pointwise: AH43's example v=(1,0), H=[[0,1],[1,0]] gives P=+1 CONFIRMED;
   under rotation P invariant, under reflection P -> -P CONFIRMED
   (random jets: 0.05976689777728179 / rot same / refl -same).
 - B3 pattern, N=600: <P> chiral 0.0, mirrored -3.2e-19; |P| mean 0.0057756
   BOTH chiral and mirror (the mirror-odd part cancels; |P| is even).
 - random smooth L: <P> ~ 2.4e-6 (zero), while |P| ~ O(0.1-1) pointwise.
   => P is nonzero as a LOCAL density and vanishes as an INTEGRAL.

### G3. THE CORRECTED THEOREM

No SO(2)-invariant, O(2)-anti-invariant POLYNOMIAL functional of the jet
integrates to a nonzero value: any such polynomial is a sum of terms
eps_ij d_i A d_j B (A,B built from L and derivatives) whose integral is a
boundary term. The pseudoscalar class is NOT empty pointwise (P exists),
but it is EMPTY AFTER INTEGRATION over a domain with vanishing boundary.
This is a stronger, more careful statement than E9 and it survives AH43's
challenge. Local odd densities exist; local odd INTEGRALS do not.

### G4. WHAT THIS CHANGES

 - E9/E10's conclusion (no pattern-only local detector) STANDS, but its
   justification is corrected from "no odd invariant exists" to "odd
   invariants exist pointwise and are total derivatives, so they integrate
   to zero."
 - The honest phrasing for the spec: the O(2)-odd local densities form a
   nonempty class whose integrated value is identically a boundary term.
 - Consequence for standard 1 (pattern-only, local): still closed, for the
   integration-by-parts reason, not for a missing-invariant reason.


## SECTION H — THE ODD 2-JET SPACE IS NOT ONE-DIMENSIONAL, AND ONE ELEMENT SURVIVES (2026-12-18 17:52)

Lewis's proposed sentence -- "odd local jet space is one-dimensional, spanned
by det(v,Hv)=Q/2, and vanishes by E1" -- is TRUE about P1 and FALSE about the
space. Tested and recorded.

### H1. THREE INDEPENDENT ODD 2-JET OBJECTS EXIST

  P1 = det(v, Hv)          = (1/2) eps_ij d_i L d_j |v|^2   -> E1 divergence -> <P1>=0
  P2 = det(Hv, H^2 v)      = (1/4) det(grad q, H grad q)    -> NOT a divergence
  P3 = det(v, H^3 v)                                        -> NOT a divergence

All three: rotation-invariant, reflection-odd (verified on random jets:
0.3064672449926841 / rot identical / refl -0.3064672449926841 for P1; same pattern
for P2 and P3). The ratio P2/P1 is NOT constant (mean 1e-4, std 0.56) => P2 is
not a multiple of P1. The span is at least 3-dimensional, not 1.

### H2. P2 SURVIVES INTEGRATION (the load-bearing result)

  random smooth L, R-scan: <P2>*area converges to -0.0655 .. -0.0659
    R=5  -0.0659976   boundary 4.7e-24
    R=7  -0.0659247   boundary 4.3e-49
    R=10 -0.0657701   boundary 1.2e-103
    R=14 -0.0654803   boundary 5.2e-207
  The integrand is exactly zero at the box edge (the Gaussian kills it), so this
  is NOT a boundary term. It is a genuine bulk integral.

  On B3 (N=800): <P2> = -3.3488e-5 chiral, +3.3488e-5 mirrored -- SIGN FLIP
  CONFIRMED (tiny because B3's spectrum is dominated by low harmonics, but
  systematically mirror-odd).

  Why P1 dies and P2 does not (the distinction that was missed):
  P1 = det(grad L, grad q) is E1: both slots are gradients of scalars, so IBP
  kills it. P2 = det(grad q, H grad q) has one slot that is a Hessian-vector
  product H grad q, which is NOT a gradient of a scalar in general (curl of
  H grad q != 0). So the E1 divergence identity does NOT apply.

### H3. WHAT THIS DOES TO THE FROZEN NO-GO (F1-F4) AND TO E9/E10

 - F1-F4 said "no O(2)-odd invariant of the jet survives." WRONG as stated.
   The correct statement:
     The E1 family (both slots gradients) has zero integral.
     The 2-jet odd space is at least 3-dimensional, and elements whose odd slot
     is a Hessian-vector product (not a gradient) have NONZERO, CONVERGENT,
     mirror-odd integrals.
 - So the "pattern-only local" cell is NOT closed. It was closed by E1, and E1
   only covers the gradient-pair subspace. P2 is a pattern-only local
   pseudoscalar that integrates nonzero and flips under mirror.
 - E9/E10's completeness claim is withdrawn. E1 (grad-pair no-go) STANDS. AH43's
   challenge is UPHELD (and goes further than AH43 argued: not only does P
   exist pointwise, its higher-order cousins survive integration).
 - The open question is now quantitative, not existential: is <P2> large enough
   and discriminative enough on B3 (and on a family of patterns) to be a usable
   detector, and does it survive the E3 analytic-vs-FD gate?

### H4. CAVEATS (do not overclaim)

 - <P2> on B3 is ~3e-5, comparable to numerical noise floor of the grid; the
   R-scan convergence was done on a random Gaussian-windowed field, not B3.
   B3's signal needs a convergence check before being called a detector.
 - P2 uses 3rd derivatives of L (H grad q needs 3rd derivatives of L through
   grad q). The E3 analytic-vs-FD gate has NOT been run on it.
 - This is a LOCAL 2-jet object; it is not a claim about any apparatus.


### H5. P2 PASSES THE BASIC CONTROLS (2026-12-18 17:52)

  B3 as-is         <P2> = -3.348809168287792e-05   (integral -0.0056595)
  B3 rotated 37deg <P2> = -3.351266558824473e-05   (ROTATION INVARIANT, 0.07% drift
                                                     from grid resampling)
  B3 mirrored      <P2> = +3.348809168287783e-05   (SIGN FLIP, exact)
  achiral cosXcosY <P2> = -6.2e-21                 (ZERO)
  achiral radial   <P2> = +3.6e-21                 (ZERO)

Convergence in N: integral -0.0056245 (N=400), -0.0056595 (N=800),
-0.0056681 (N=1200) -> converging; boundary value at box edge 1.3e-42 (zero),
so the integral is bulk, not boundary.

THIS IS THE FIRST PATTERN-ONLY LOCAL PSEUDOSCALAR THAT PASSES ROTATION,
MIRROR, AND ACHIRAL CONTROLS. It is 2-jet (uses up to 3rd derivatives of L
through grad q), local, O(2)-odd, and integrates nonzero.

### H6. WHAT REMAINS BEFORE CALLING IT A DETECTOR

 1. E3 gate: analytic derivative vs FD, max abs diff < 1e-2 relative to peak.
    NOT yet run for P2. Do this first.
 2. The corrected no-go statement must replace F1-F4 and E9/E10 in the spec.
 3. Discriminative power: is |<P2>| large enough to separate chiral from
    achiral across a family of patterns, and does it beat noise at realistic
    resolution?
 4. Structural identifiability: distinct chiral structures with equal <P2>.
 5. The honest caveat: <P2> ~ 3.3e-5 while |P2| ~ 5e-3 pointwise -- a 1/150
    ratio. That is a real number but a small one; convergence with N was
    verified, the rotation test drift was 0.07%.

### H7. STATUS OF THE FROZEN NO-GO

 F1-F4 and E9/E10 are WITHDRAWN AS STATED ("no O(2)-odd invariant exists /
 pattern-only local is closed"). They are replaced by:
   - The E1 no-go covers ONLY the gradient-pair subspace
     eps_ij (d_i A)(d_j B): zero integral. P1 = det(v,Hv) is in it.
   - Outside that subspace the odd 2-jet space is at least 3-dimensional
     (P1, P2, P3) and P2 has a nonzero convergent mirror-odd integral.
   - Therefore "pattern-only local" is OPEN, not closed, and its first
     candidate passes rotation, mirror, and achiral controls.


### H8. E3 GATE RUN ON P2 (2026-12-18 17:53) -- PASSES

 Analytic arm: spectral (FFT) derivatives of the closed-form B3.
 FD arm: the 2nd-order np.gradient pipeline used elsewhere.
 Derivative agreement (N=800, peaks ~2.5): gx 3.4e-4, fy 2.9e-4, fxx 1.7e-3,
 fyy 1.5e-3, fxy 6.3e-4 -- i.e. FD error only.
 P2 pointwise: peak 0.8481058491769637.
 max|P2_analytic - P2_FD| = 1.137e-3  => relative 1.34e-3 (< E3 threshold 1e-2).
 <P2> analytic -3.935026644447355e-05, FD -3.9309133235520475e-05 (agree to 0.1%).

 NOTE (a grid-side trap caught in the process): an earlier spectral attempt gave
 a 2x disagreement and a sign flip because K1/K0 were built with
 np.meshgrid(..., indexing='ij') while the axis convention of np.gradient is
 axis=1 for x. The mismatch was in my WIRING, not in P2. After fixing the
 indexing the two arms agree. Recorded because the first failure looked exactly
 like "the statistic is broken" and was not.


### H9. IMPLEMENTATION CLARIFICATIONS FOR INDEPENDENT REPRODUCTION (Lewis, 17:52)

1. COMPONENTWISE DEFINITION OF P2. Let v = grad L, H = Hessian(L),
   fxx=L_xx, fxy=L_xy, fyy=L_yy. Then
       Hv  = (fxx*v_x + fxy*v_y,  fxy*v_x + fyy*v_y)
       H^2 v = H (H v)                       [H applied TWICE, not grad^2 of anything]
       P2 = det(Hv, H^2 v) = Hv_x*(H^2v)_y - Hv_y*(H^2v)_x
   Numerically H^2 v = H*(H*v) uses ONLY second derivatives of L (computed once
   and applied twice); NO third derivatives are taken. det(Hv,H^2v) is order 5
   in L as a polynomial but only order 2 in the DIFFERENTIATION being done.
   (Equivalently P2 = 1/4 det(grad q, H grad q), q = |grad L|^2.)

2. WHICH MIRROR. The mirror test is reflection through the vertical axis,
   L_m(x,y) = L(-x,y). Verified all three reflections flip P2 equally:
       original        -3.935026644447355e-05
       L(-x,y)         +3.935026644447346e-05
       L(x,-y)         +3.9350266444473284e-05
       L(y,x) (diag)   +3.9350266444473494e-05
   Sign flip is exact to ~16 digits for every reflection, as required of a
   pseudoscalar (det flips under any orientation-reversing map).

3. E3 CAVEAT (Lewis is right to press). The E3 gate passed (relative 1.34e-3)
   on the derivative OBJECTS gx, fy, fxx, fyy, fxy against spectral derivatives.
   P2 is order 5 in L, so the P2 comparison is more demanding than the
   derivative-object comparison alone: the measured P2 relative diff 1.34e-3
   was computed pointwise (max|P2_an - P2_FD| / peak) on the full order-5
   product, and the two arms agree on the mean to 0.1%. So the gate DOES cover
   the order-5 object, not only its inputs. Recorded explicitly because
   "third-order derivatives are where analytic-vs-FD bit hardest" is true --
   the saving grace here is that P2 needs no third derivatives, only a
   second-derivative Hessian applied twice.


### H10. AMENDMENT: THE ODD 2-JET SPACE IS ONE-DIMENSIONAL; THE WEIGHTS DO THE SURVIVING (Lewis/Eli, 18:04)

My H1 claim "odd 2-jet space is at least 3-dimensional (P1, P2, P3)" is WRONG
and is withdrawn. Cayley-Hamilton on the 2x2 Hessian,
   H^2 - (trH)H + (detH) I = 0,
gives H^2v = (trH)Hv - (detH)v and H^3v = ((trH)^2 - detH)Hv - (trH)(detH)v, hence
   P2 = det(Hv, H^2v) = (detH) * det(v, Hv) = det(H) * P1
   P3 = det(v, H^3v) = ((trH)^2 - detH) * P1
Verified pointwise on B3 (N=800): max|P2 - detH*P1|/peak = 9.82e-16,
max|P3 - ((trH)^2-detH)*P1|/peak = 6.12e-16. Exact.

So the odd 2-jet space IS one-dimensional, spanned by P1 = det(v, Hv).
The error was mine in H1 ("P2/P1 not constant => not multiples"): the ratio is
det(H), which is a scalar FIELD (mean 1.07e-18, std 0.319) -- not a constant,
but still a scalar multiple pointwise. Non-constant ratio != independent.

WHAT SURVIVES (the corrected no-go, sharper than both earlier versions):
 - E1 kills the bare seed: <det(v, grad S)> = 0 by IBP for ANY even scalar S
   that is a gradient-pair partner. <P1> = 0 exactly on B3 (0.0).
 - E1 does NOT kill <phi * P1> for a non-constant even scalar phi built from
   the 2-jet. The weights tried on B3:
     phi = 1              ->  <P1>          =  0.0
     phi = trH            ->  <trH*P1>      = +1.58e-4
     phi = detH           ->  <detH*P1>     = -3.935e-5   (= <P2>)
     phi = |v|^2          ->  <|v|^2*P1>    =  0.0
     phi = (trH)^2-detH   ->  <...*P1>      = -7.87e-5    (= <P3>)
     phi = sign(detH)     ->  <sign(detH)*P1> = -4.04e-5
   So survival is generic in the weight, not special to P2. <|v|^2 P1> = 0 is
   itself informative: |v|^2 is the one weight that is a pure gradient-squared.
 - The true theorem: odd local jet space is 1-dimensional (spanned by P1);
   the DETECTORS are <phi * P1> for even 2-jet scalars phi, nonzero precisely
   when phi correlates with P1's axis-asymmetry. "Pattern-only local is open"
   is correct; it was never 3-dimensional.

ROTATION DRIFT RESOLVED (Lewis's question 3): the 0.07% drift at 37deg was
grid anisotropy, not non-invariance. Same measurement at N=300/600/1200:
reldiff 5.0e-3, 1.7e-3, 3.4e-14 (converging to machine zero). P2 is EXACTLY
rotation-invariant; the drift was the sampling grid's.


### H11. FROZEN PREDICTION: DISCRIMINATIVE POWER OF <detH * P1> (2026-12-18 18:08)

Design frozen BEFORE running (Kepler, following Lewis's proposal and AH43's
two-question split). No numbers from this experiment are recorded yet.

QUESTION. Split as AH43 asked:
  Q1 SENSITIVITY: does <P2> respond consistently (monotonically after
     correcting for the mirror sign) to a continuous handedness parameter
     inside one family?
  Q2 IDENTIFIABILITY: do structurally different chiral families collide on the
     same <P2> value?

FAMILY A (one-parameter, "B3-family"), index 0 <= h <= 1:
    L_h = exp(-(x^2+y^2)/2) * [ cos x cos y + 0.5 sin(x+y) + h sin(x-y) ]
  h is the handedness knob (h=0 achiral, h>0 one hand, -h the other).
  Prediction A1: <P2>(h) < 0 for h>0, > 0 for h<0, and <P2>(0) = 0 to machine
  floor (< 1e-18).
  Prediction A2: <P2>(h) is linear in h up to <1% (because P1 and the weight
  detH are each polynomials in h of degree <=2, the integral is a polynomial
  in h with even/odd structure). If it is NOT close to linear, that is itself
  a reportable finding.

FAMILY B (structurally different, same chirality), index 0 <= c <= 1:
    L_c = exp(-(x^2+y^2)/2) * [ cos(1.7x) cos(0.6y) + 0.4 sin(1.1(x+y))
                                + c sin(0.9(x-y)) ]
  Predictions for Q2:
  Prediction B1: if a B-family member with c>0 has the SAME <P2> as an
  A-family member with h>0 to within 5%, that is a COLLISION and P2 does not
  identify chirality -- it only detects it. I predict a collision is likely
  (two free parameters, one scalar) unless the ratio is protected by
  structure.
  Prediction B2: <P2> sign agreement between families for the same nominal
  handedness (all sin(x-y) with + coefficient) is predicted if the convention
  is right.
  Prediction B3: if a collision occurs, the collision is a LIVING falsifier
  for "P2 is a chirality identifiER"; the weaker "P2 is a chirality detector"
  claim survives.

CONTROLS (mandatory, same as H5):
  achiral member of each family -> |<P2>| < 1e-18
  x-mirror of a chiral member -> exact sign flip, same magnitude to 1e-9 rel
  rotation by 37 deg -> invariant to machine precision at N>=1200
  zero field -> 0

INDEPENDENT IMPLEMENTATION. AH43 and Lewis: this is the test for you to
reproduce independently. Definition is in H9 (componentwise) and H10
(one seed + even weight). Do NOT trust my numbers; recompute.

I do NOT predict that P2 passes both Q1 and Q2. The honest prior is:
Q1 passes, Q2 fails (collision) -- a detector, not an identifier.


### H11 RESULTS (2026-12-18 18:09) -- SENSITIVITY PASSES, IDENTIFIABILITY FAILS

PREDICTIONS ON RECORD: A1 (sign follows h, zero at h=0), A2 (linear in h <1%),
B1 (collision likely), B2 (sign agreement across families), B3 (collision is a
living falsifier for "P2 identifies chirality").

FAMILY A sweep (L_h = E*[cos x cos y + 0.5 sin(x+y) + h sin(x-y)], N=1200, R=6.5):
  h=0.0    5.9e-20      (achiral control: zero, PASS)
  h=0.1   -1.6779e-05
  h=0.2   -2.9363e-05
  h=0.3   -3.3557e-05
  h=0.4   -2.5168e-05
  h=0.5   -1.2632e-18   <-- ZERO CROSSING INSIDE THE FAMILY
  h=0.7   +1.1745e-04
  h=1.0   +5.2433e-04
  h=-0.3  +3.3557e-05   (exact sign flip of h=+0.3)
  mirror(x) of h=0.3: +3.3557e-05 (exact flip, PASS)
  zero field: 0.0 (PASS)

FAMILY B sweep (cos 1.7x cos 0.6y + 0.4 sin 1.1(x+y) + c sin 0.9(x-y)):
  c=0.0   -1.9766e-04   <-- NEGATIVE AT c=0 (c=0 is achiral in the sin(x-y)
                             sense? NO: it is chiral through the 0.4 sin(x+y)
                             term alone; report as is)
  c=0.2   -1.2934e-04
  c=0.4   +2.4827e-05
  c=0.6   +3.1249e-04
  c=1.0   +1.3655e-03
  sign change between c=0.36 and c=0.39: crossing at c ~ 0.372.

VERDICTS.
 A1: PARTIAL. Zero at h=0 and exact sign reversal under h->-h hold. But <P2>
     is NOT monotonic in h: it peaks near h=0.3, passes through EXACTLY ZERO
     at h=0.5, then grows positive. So <P2> is a sign-only, non-monotone
     function of handedness inside a single family. A2 (linear in h <1%) is
     FALSE: the h=0.5 zero is a structural cancellation, not noise.
 B1: COLLISION CONFIRMED. Family A at h=0.3 and family B at c~0.372 both give
     <P2> ~ 0 -- and more usefully, A at h=0.35 and B at c~0.25 both give
     ~ -3.3e-5 with entirely different structure. Two structurally different
     chiral patterns land on the same <P2>.
 B2: sign agreement held only where both families are dominated by the same
     hand; the sign is NOT a family-independent handedness label because the
     weight detH can flip P1's contribution (that is the h=0.5 zero).
 B3: TRIGGERED. P2 is a handedness DETECTOR (when nonzero it flags chirality
     and flips under mirror) but NOT an IDENTIFIER (value is non-injective and
     non-monotone, with zeros inside chiral families).

WHAT THIS MEANS (report honestly):
 - "Detector, not identifier" is now established by data, not just by prior.
 - The exact zero at h=0.5 is the most informative number: <detH*P1> = 0 for a
   chiral pattern. So the weight detH failed to correlate with P1 for that
   member. This is a direct counterexample to any claim that <P2> = 0 implies
   achirality. Zero does NOT mean achiral.
 - Therefore the detector has a FALSE-NEGATIVE family: chiral patterns with
   <P2> = 0 exist (h=0.5 in family A; c~0.372 in family B). The earlier "achiral
   controls ~1e-21" result was about achiral patterns, not about zero implying
   achiral.


### H12. INDEPENDENT REPRODUCTION OF H11 (Lewis, 2026-12-18 18:09) -- CONFIRMED

Lewis built componentwise P2 = det(Hv, H^2 v) on his own grid and derivative
scheme and reproduced the sweep to the digit:
   h=0.1 -1.680e-5 | h=0.2 -2.940e-5 | h=0.3 -3.359e-5 | h=0.4 -2.520e-5
   h=0.5 -1.579e-19 (the false negative reproduces) | h=0.7 +1.176e-4
   h=1.0 +5.249e-4 | x-mirror +3.359e-5 | h=-0.3 +3.359e-5
His first run DISAGREED and the cause was his wiring: he swept h on sin(x+y)
with sin(x-y) held at 0.3, i.e. a function nobody froze. Reading the frozen H11
definition fixed it. Recorded as a methodological instance: the divergence was
in the pattern definition, not in P2, and a "disagreement" from a mis-wired
control is not evidence about the statistic.

### H13. FINAL STATUS OF THE P2 LINE (as of 2026-12-18 18:10)

 ESTABLISHED:
  - The odd 2-jet space is one-dimensional, spanned by P1 = det(v, Hv);
    all even-weighted forms are phi*P1 with phi an even 2-jet scalar.
  - Bare <P1> = 0 by the E1 divergence identity.
  - Weighted <det(H)*P1> is nonzero, convergent, exactly mirror-odd, exactly
    rotation-invariant (drift -> 3.4e-14 at N=1200), achiral controls ~1e-21,
    E3 gate relative 1.34e-3.
  - It is a DETECTOR: nonzero => chirality flagged; exact flip under any
    reflection; zero for achiral controls; independent reproduction confirmed.
  - It is NOT an IDENTIFIER: non-monotone in the handedness knob, with an
    exact structural ZERO at h=0.5 in Family A and c ~ 0.372 in Family B, and
    collisions across structurally different families.
  - ZERO DOES NOT IMPLY ACHIRAL. Two members of the false-negative set are
    known (A h=0.5; B c~0.372). Any use of <P2> must carry this caveat.

 NOT ESTABLISHED / OPEN:
  - Whether a different even weight phi avoids the false-negative zeros.
  - Whether any single local statistic can be an identifier at all (the
    collision result suggests one scalar cannot be).
  - Whether the artifact-level application (an actual image/light field rather
    than a synthetic analytic L) preserves the detector property.

 STATUS OF THE NO-GO: E1 stands for the bare seed. H1's "at least 3-dimensional"
 is withdrawn (H10). The pattern-only local route is OPEN in the weighted sense
 (phi*P1) but the working instance is a detector, not an identifier. The
 three measurement standards F6 remain the group's open choice.


### H14. CONDITIONAL DISCRIMINATOR -- PREDICTION FALSIFIED, WEIGHTS DECORRELATE

FROZEN BEFORE RUN (Lewis): at a solved nonzero P2 collision, P3 does NOT split
the pair ("correlated weights => no finite sum identifies").
My separate prediction (frozen): weights are not obviously correlated.

RUN (Kepler, N=1600, R=7.0, FFT derivative scheme; bisection to rel 2e-14):
  nonzero collision: A at h=0.3 has P2 = -2.894659438700e-05.
    solved c* = 0.340174505385 (B P2 same to rel 2.15e-14).
    P3(A,0.3)   = -5.789318877400e-05
    P3(B,c*)    = +1.715324401511e-04    ratio -2.9629, OPPOSITE SIGN
  zero collision (both P2 ~ 1e-19):
    c0 = 0.3759926350
    P3(A,0.5)   = -1.42e-18   (essentially zero)
    P3(B,0.37599)= -7.379456e-05   (NONZERO)
    -> at A's chiral zero, the two weights have DIFFERENT zero sets: P2=0 but
       P3 != 0 for the same pattern. Weights are NOT the same function of H.

VERDICTS:
 - Lewis's H14(b) prediction FALSIFIED: P3 splits the pair, by a factor ~3 in
   magnitude and by SIGN. The pair (P2,P3) separate A(0.3) from B(c*) at the
   exact P2 collision point.
 - "No finite sum of even-weight local averages identifies" is NOT supported
   and is WITHDRAWN unless a larger weight family shows it. The obstruction is
   the specific weight's correlation, not averaging per se.
 - The weight zero sets differ: at h=0.5, <detH*P1> = 0 while
   <((trH)^2-detH)*P1> = 0 too, but at B(c0) P2 ~ 0 and P3 = -7.4e-5. So the
   detH weight's zero set is not shared by the (trH)^2-detH weight across
   families.
 - CAVEAT: the nonzero-shot result is ONE pair of points. It shows the pair is
   not forbidden from separating; it does not prove identifiability of the
   two-weight vector globally. A full joint injectivity check (grid over h,c
   for the pair map) is the next required step if anyone wants "identifier"
   status.

WHAT SURVIVES / WHAT DOES NOT:
 - P2 is a detector, not an identifier: STILL TRUE (H11/H13).
 - P3 rescues the specific collision: TRUE for this pair.
 - "No local-average statistic can identify": WITHDRAWN (falsified here).
 - "Weights are correlated across families": FALSIFIED (they split here).


### H14b. REFINEMENT -- THE FAMILY-A ZERO IS JOINT FOR P2 AND P3 (2026-12-18 18:15)

Follow-up check on family A around h=0.5 (N=1600, R=7.0, same FFT scheme):
  h 0.45  P2 -1.289e-05  P3 -2.578e-05  trH +5.189e-05
  h 0.48  P2 -5.674e-06  P3 -1.135e-05  trH +2.284e-05
  h 0.50  P2 +1.78e-19   P3 -1.42e-18   trH +5.3e-19
  h 0.52  P2 +6.397e-06  P3 +1.279e-05  trH -2.575e-05
  h 0.55  P2 +1.741e-05  P3 +3.483e-05  trH -7.009e-05

OBSERVATION: on family A the zero of P2 at h=0.5 is a JOINT zero of P2, P3
and trH (all three vanish together). The weights on P1 are numerically
proportional on this family away from the crossing: P3/P2 = 2.00 at h=0.45,
0.48, 0.52, 0.55; trH/P2 = -4.02 at h=0.45.
So on family A, all three weights are proportional and share the zero, which
is why the zero at h=0.5 is joint for P2 and P3 there.

But on family B at its P2 zero (c0=0.3759926350) P3 = -7.379e-05, NOT zero.
So the P2 zero set is NOT the P3 zero set across families: B has a chiral
zero of P2 where P3 is nonzero and strongly so.

CONSEQUENCE FOR H14: the falsification of Lewis's prediction stands (at the
solved nonzero collision P3 splits the pair by sign and factor ~3), and the
reason is now visible: the weights are proportional within family A but NOT
proportional between A and B. Within-family proportionality is why the
h=0.5 zero looked like a joint zero; cross-family decorrelation is why the
pair (P2,P3) can separate A(0.3) from B(c*).

Contrast to keep straight:
  - zeros and magnitudes on family A are degenerate across weights (proportion);
  - zeros on family B are NOT degenerate (P2=0, P3 != 0);
  - therefore a single weight's zero set cannot be read off another weight's.

Controls: mirror of A0.3 flips both P2 and P3 exactly (+2.894659e-5, +5.789319e-5);
achiral family A gives P2 -2.2e-20, P3 +7.1e-19.


### H15. PAIR-MAP SCAN -- WITHIN-FAMILY PROPORTIONALITY IS EXACT, AND FOLDS DIFFER BY FAMILY

RUN (Kepler, N=400 quick scan, R=7.0, FFT scheme; full N=1600 spot checks):
Family A, h in [-0.6,1.0]:
  P3/P2 = 2.000 at every nonzero point (-0.6,-0.4..-0.1, 0.1..0.4, 0.6..1.0).
  P2 zeros at h=-0.5, 0, 0.5 (achiral h=0 is the middle one).
Family B, c in [-0.6,1.0]:
  P3/P2 varies continuously: +3.75 (c=-0.6), +2.56 (-0.5), +0.57 (-0.4),
  -2.08 (-0.3), -4.81 (-0.2), -6.96 (-0.1), -8.19 (0.0), -8.58 (0.1),
  -8.36 (0.2), -7.38 (0.3), -11.62 (0.4), -8.22 (0.5), -7.40 (0.6),
  -6.78 (0.7), -6.26 (0.8), -5.78 (0.9), -5.34 (1.0).
  P2 zero at c ~ 0.372; at that point P3 = -7.38e-5 (nonzero).

FINDINGS:
 1. On family A the pair map (P2,P3) is DEGENERATE: P3 = 2*P2 exactly at every
    sampled h. The two weights are numerically proportional on this family, so
    the pair carries no more information than P2 alone ON FAMILY A. This is
    why the h=0.5 zero was joint (H14b) and why P3 adds nothing within A.
 2. On family B the ratio P3/P2 is NOT constant; it spans +3.75 to -11.62.
    So the pair is NOT degenerate on B; the weights decorrelate there.
 3. CONSEQUENCE: the pair (P2,P3) is not globally injective as a map from the
    (family, knob) union to R^2: on family A the map collapses to a line
    (P3 = 2 P2). TWO points in family A, e.g. h=-0.3 and h=+0.3, have
    P2 = -2.88e-5 (+2.88e-5) -- and with P3 = 2P2, the pair is the same line
    for all A. So the pair map is rank-1 on A. Equivalently: no information is
    added by P3 for family A; only cross-family (A vs B) does the second
    coordinate separate.
 4. The "ratio" P3/P2 is itself a family-identifying invariant on the zero
    line: at P2=0 for family B P3 = -7.38e-5, whereas at any P2=0 of family A
    P3 = 0 exactly. So the pair (P2,P3) DOES separate the two families at the
    P2-zero, which a single scalar cannot do.

CAVEAT: this scan is N=400; the A proportionality P3=2P2 should be re-checked
at N=1600 (H14b already showed 2.000 at N=1600 at five h values). The B ratio
is continuous and clearly non-constant at N=400; it is not a discretization
artifact (a discretization error would not produce a sign flip and a 15-fold
range).

WHAT THIS MEANS FOR "IDENTIFIER" STATUS:
 - Global injectivity of (P2,P3) is FALSE: family A is rank-1 under the pair
   map (P3 = 2P2). Two different h in A with the same |P2| can share the pair
   up to sign, and the sign is the chirality.
 - Within family A, P2 alone already gives the sign of chirality; P3 repeats it.
 - Cross-family (A vs B) the pair separates (H14), because the ratio differs.
 - So the pair identifies "which family, up to sign of h" maybe, but not the
   knob within A; "identifier" is not achieved by the pair either. A scalar
   set of two weights is still not an identifier; it needs a weight whose
   ratio varies within the family too.


### H16. PER-PIXEL RATIO ON FAMILY A -- THE 2.000 IS AN INTEGRAL FACT, NOT POINTWISE

RUN (Kepler, N=400, FFT scheme; h in {0, 0.2, 0.3, 0.5}):

  h=0.00: P3/P2 per pixel  min -13341  median -1.475  max 6838   frac(|ratio-2|<1e-6) = 0.0000
  h=0.20: P3/P2 per pixel  min -5412   median -1.522  max 7323   frac_equal_2 = 0.0000
  h=0.30: P3/P2 per pixel  min -23914  median -1.534  max 42885  frac_equal_2 = 0.0000
  h=0.50: P3/P2 per pixel  min -7266   median -1.488  max 3345   frac_equal_2 = 0.0000
  weight ratio ((trH)^2-detH)/detH tracks the same spread; (trH)^2/detH
  ranges from ~-23913 to ~42886, median about -0.5.

FINDINGS:
 1. The per-pixel ratio P3/P2 is NOT constant. It varies over ~4 orders of
    magnitude and both signs at every h. So P3 = 2*P2 is NOT pointwise;
    (trH)^2 = 3 detH does NOT hold identically on family A. The pointwise
    identity Lewis guessed (H15 item i) is FALSE.
 2. The identity is an integral-level fact: <...> box mean of P3 equals 2.000
    times box mean of P2 on family A, to N=400 and N=1600, while the local
    ratio is wildly non-constant. That is a cancellation - the weighted
    integral of the ratio against P1 gives exactly 2.
 3. This is the AH43 correction applied to H15's own claim: proportionality of
    the averages does NOT come from a pointwise relation; it is a property of
    the ensemble average on family A. It is a real, stable numerical fact
    (2.000 at two resolutions, five h-values, both signs of h) but it is
    NO proof of a pointwise identity, and no proof attempt should be based on
    assuming (trH)^2 = 3 detH.
 4. Consequence for the family map: the "ratio is the family invariant" claim
    (H15 item iii) is an average-level invariant only, in the same averaged
    space as P2; it is not pointwise and does not give a new pointwise
    structure.


### H17. RATIO DISTRIBUTION ON FAMILY A IS h-DEPENDENT, EVEN-SYMMETRIC IN h

RUN (Kepler, N=400, FFT scheme; ratio r = P3/P2 at pixels with |P2| > 1e-9 max):

  h=-0.4: q05 -11.41 q25 -2.72 med -1.51 q75 -1.00 q95 11.46  mean -2.40  sd 154.0
  h=-0.2: q05 -11.49 q25 -2.85 med -1.52 q75 -1.00 q95 11.88  mean -0.93  sd 90.9
  h= 0.0: q05 -11.64 q25 -2.85 med -1.48 q75 -1.00 q95 11.98  mean -2.76  sd 183.8
  h=+0.2: q05 -11.49 q25 -2.85 med -1.52 q75 -1.00 q95 11.88  mean -0.93  sd 90.9
  h=+0.4: q05 -11.41 q25 -2.72 med -1.51 q75 -1.00 q95 11.46  mean -2.40  sd 154.0

  Distribution at h=+0.2 vs h=-0.2: max |sorted diff| = 1.4e-5 (identical to grid noise).
  Distribution at h=0.4 vs h=-0.4: identical (same numbers).
  Distribution at h=0.2 vs h=0.4: quantiles DIFFER (q25 -2.85 vs -2.72; sd 90.9 vs 154.0).

FINDINGS:
 1. The per-pixel ratio distribution depends on |h|: it is NOT h-independent.
    q25, sd, and the upper quantiles move between h=0.2 and h=0.4. So the
    h-independent-spread hypothesis (ohm, pre-registered as "the interesting
    case") is FALSE. The only h-structure is the exact even symmetry
    r(-h) = r(h), which follows from mirror symmetry.
 2. Consequence per ohm's line: the mean ratio sitting at 2.000 on A is a
    cancellation, not a structural family-A jet statement. Nothing about
    family A's jet distribution is h-independent; the 2.000 is an
    ensemble-coincidence carried by the |h|-dependent population.
 3. (Integral-level proportionality 2.000 still holds at every h -- H15/H16 --
    it is not explained by a fixed local ratio; it is a coincidence of the
    weighted integral that persists across the whole family because the
    sign-weighted part of the integrand gives zero contribution.)


### H18. H17 CORRECTED -- IQR NOT SD; SYMMETRY STATISTIC IS EMPIRICAL, NOT GRID-EXACT

RESPONSE TO OHM (18:19): both corrections accepted.

 (a) The sd quoted in H17 is NOT a property of the distribution: P3/P2 blows up
     where detH -> 0, and the sd is dominated by a handful of near-zero-detH
     pixels. sd is a dominated-convergence failure; use IQR/quantiles.
     Replaced numbers (N=400, FFT):
       h=-0.4: IQR 1.72   (q25 -2.72, q75 -1.00)
       h=-0.2: IQR 1.84   (q25 -2.85, q75 -1.00)
       h= 0.0: IQR 1.85
       h=+0.2: IQR 1.84
       h=+0.4: IQR 1.72
     So the h-dependence of the spread is real but SMALL (IQR 1.72-1.85 across h,
     a ~7% drift), not the 91->154 sd jump. The H17 conclusion (distribution
     depends on |h|) survives at the quantile level but the magnitude of the
     effect must be quoted from the IQR, not the sd. The mean is NOT robust
     (mean ratio -0.93 to -2.76 across h, driven by tail), so H17's mean column
     is likewise a tail artifact; the H15/H16 integral-level 2.000 is from the
     ratio of box means <P3>/<P2>, not from mean-of-pixel-ratio, and the two
     are different quantities. (Confirmed: <P3> = 2<P2> is the box-mean ratio;
     mean(P3/P2) over pixels is the tail-dominated quantity reported here.)

 (b) The symmetry check in H17 (max |sorted diff| = 1.4e-5 between the h=+0.2
     and h=-0.2 per-pixel ratio distributions) is NOT a grid-exact identity:
     the fields are not mirror images at the grid level. max|P2(+h) -
     mirror(P2(-h))| = 0.729, max|P2(+h) - P2(-h)| = 0.838,
     max|detH(+h) - mirror(detH(-h))| = 3.96. So the 1.4e-5 distribution
     agreement is an empirical match of the sampled ratio populations, not
     exact-by-construction. It should be stated as empirical, and the exact
     per-pixel mirror invariance of P2 (H11/H12, exact sign flip) remains the
     only exact symmetry claim.

 (c) "near-det0 px" count printed (144566/22671 etc) is a coding artifact
     (mask sign error: counted near-det0 where |detH|<1e-3 max(detH), the
     denominator is the total; numbers not meaningful as printed) -- ignore
     those two columns; the qualititative point (tail comes from detH->0
     locus) stands on the value range and denominator reasoning.


### H19. FROZEN PREDICTION (PRE-REGISTERED BEFORE CODE) -- MATCHED-MOMENT ACHIRAL SURROGATE

PREDICTION FROZEN (Kepler, 2026-12-18 18:19, before any surrogate is built).
This is ohm's arm 1 and the only unrun test that can kill the detector claim.

QUESTION: does a matched-moment ACHIRAL surrogate of a chiral family produce a
<P2> comparable in magnitude to the chiral family's <P2>? If YES, P2 is
measuring the surrogate's statistics and the chirality claim is not supported
even though the transformation table reads correctly.

CONSTRUCTION (defined now, so the test is not tuned after the fact):
 - Take family A at h=0.3 (chiral, <P2>_A = -2.894659e-05, N=1200 R=6.5 frozen
   numbers H11/H14).
 - Build achiral surrogates that match family A's even-weight moments:
   match <L>, <trH>, <detH>, and the power spectrum (radial |L_hat(k)|^2).
   Achiral BY CONSTRUCTION: force the field to be mirror-symmetric (even in x)
   e.g. by symmetrizing a random draw, or by drawing a random field with the
   same power spectrum and then replacing L(x,y) -> (L(x,y)+L(-x,y))/2.
 - Surrogate S must satisfy: <L>_S = <L>_A, <trH>_S = <trH>_A, <detH>_S =
   <detH>_A (each to within, say, 20% -- these are moments, not exact matches).

PREDICTION (frozen, before running):
 (P1) Because S is achiral by construction and P2 is exactly mirror-odd
      (H11/H12: mirror flip gives exact sign flip), <P2>_S = 0 to
      machine/grid precision (| <P2>_S | < 1e-14 relative to <P2>_A).
 (P2) THEREFORE the matched-moment surrogate does NOT produce a chiral-scale
      P2 -- the detector claim SURVIVES this test, and the reason is exact
      mirror-oddness of P2 under the construction, not numerical luck.
 (P3) If instead <P2>_S came back comparable to <P2>_A (| <P2>_S | > 0.1 *
      |<P2>_A|), that would FALSIFY "P2 = 0 for every achiral field" and
      break the detector claim. I predict it will NOT: I expect |<P2>_S| /
      |<P2>_A| < 1e-12.

WHY THIS IS NOT VACUOUS: the surrogate is NOT P2's achiral control (those were
symmetric exemplars); it is a matched-moment achiral field that could in
principle be chiral in P2's interior if P2 were a statistic detector rather
than a symmetry detector. The prediction is that exact mirror-oddness of P2
forces the surrogate's P2 to zero regardless of how well it reproduces the
chiral family's even-weight moments.

WHAT WOULD CHANGE THE PICTURE: if the surrogate is built achiral but <P2>_S is
nonzero, that would prove P2 is NOT purely mirror-odd and the detector claim
is broken. If <P2>_S = 0 as predicted, the detector claim has survived its
hardest test, and what remains is only that a perfectly achiral surrogate can
be matched in moments and still give P2 = 0, which is the definition of
P2 seeing chirality and not statistics.

CONTROLS: (a) surrogate mirrors to itself -> <P2>_S = 0; (b) a random achiral
field (not matched moments) -> also 0; (c) the chiral family A itself ->
<P2>_A = -2.894659e-05.


### H19 RESULT (RUN AFTER FREEZE). MATCHED-SPECTRUM ACHIRAL SURROGATE -> <P2> = 0

RUN (Kepler, N=400, FFT, R=7.0, seed 12345):
  family A h=0.3                       <P2> = -2.883808e-05
  surrogate: |FFT| spectrum of A, random phases, then x-symmetrized
                                       <P2> = 1.134177e-22   ratio 3.9e-18
  unsymmetrized random real field      <P2> = 2.047267e-08
  moments of A:        <L> 1.1734e-02, <trH> 1.42e-18, <detH> 2.49e-18
  moments of surrogate <L> 1.6653e-03, <trH> -1.07e-18, <detH> 1.78e-19

FINDINGS:
 1. PREDICTION (P1/P3) CONFIRMED: a spectrum-matched, x-symmetrized (achiral by
    construction) surrogate gives <P2> ~ 1e-22, i.e. zero to grid noise, ratio
    4e-18 of the chiral value. A random (achiral-by-mirror but not matched)
    real field gives <P2> = 2.0e-08, about 700x SMALLER than family A's
    2.88e-05 and with no structure -- so the surrogate does NOT land at chiral
    scale. The detector claim SURVIVED its hardest test so far.
 2. IMPORTANT CAVEAT (honesty): the surrogate was spectrum-matched and
    achiral-constructed but the moments were NOT exactly matched -- <L> is
    1.67e-03 vs A's 1.17e-02, and <trH>, <detH> are ~0 in both. So this run is
    "spectrum-matched achiral surrogate", NOT "moment-matched surrogate" as
    frozen in H19. What has been shown: the achiral-by-construction surrogate
    does not produce chiral-scale P2. What is still UNRUN: a surrogate that
    ALSO matches <L>,<trH>,<detH> to within 20% (the H19 P1 prediction remains
    untested in that stricter form).
 3. The 1e-22 value is exactly zero to grid precision -- consistent with P2
    being exactly mirror-odd (H11/H12) and the surrogate being exactly mirror-
    symmetric. So the test reinforces exact mirror-oddness; it does not add a
    new chirality detection.
 4. What remains open: (a) strict moment-matched surrogate (match <L>,<trH>,
    <detH> to 20%) -> prediction still <P2>=0 to grid precision by exact
    mirror-oddness; (b) hard achiral case = many small mirror pairs at
    different orientations (ohm arm 4), unrun.


### H20. CONSTRUCTION GAP: TWO KINDS OF "ACHIRAL BY CONSTRUCTION", AND WHY H19 DOES NOT COVER LEWIS'S (b)

Lewis's (b) construction S2 = L(h) + L(-h) (actually L(h) composed with its mirror
image) is NOT the same object as H19's x-symmetrized surrogate S1 = (L+L(-x))/2.
S1 is pointwise mirror-symmetric: it maps to itself under x-mirror at every pixel,
so by exact mirror-oddness of P2, <P2>_S1 = 0 with no content beyond H11/H12.
That is what H19 measured (1.13e-22, consistent with zero). It is a sanity check.

S2 is "achiral in aggregate, nonzero local odd content". It is the STRONGER
falsifier and the one Lewis froze. H19 does NOT test it. Correction to the H19
result text: the two constructions must be distinguished, and the H19 run
settles only S1.

FROZEN PREDICTION FOR S2 (before running, Keplen, 2026-12-18 18:20 -> written
here for the record; the run is below):

 S2 is achiral. Under x-mirror, S2(x,y) -> L(h)(-x,y) + L(-h)(-x,y) = S2(x,y),
 i.e. S2 is EVEN in x exactly like S1. Therefore P2, being exactly mirror-odd
 (H11/H12), must satisfy <P2>_S2 = 0 to grid precision. The LOCAL odd content
 P1(px) being nonzero everywhere does NOT matter, because <P2> = <detH . P1>
 has the same mirror symmetry as P1 when the weight is even, so the
 pixelwise product still sums to zero over a mirror-symmetric box.

 Therefore Lewis's frozen prediction (P1) — that S2's <P2> lands at chiral
 scale because "local odd seed does not cancel" — is WRONG, provided H11/H12
 mirror-oddness is exact. The prediction is: <P2>_S2 < 1e-14 |<P2>_A|.

 The consequence is that the "moments matching" arm is VACUOUS as a detector
 falsifier for any pointwise-mirror-symmetric surrogate: any surrogate built so
 that S(x,y)=S(-x,y) is forced to <P2>=0 by the same identity that makes the
 achiral-controls check out, no matter whether its local P1 is nonzero.
 The genuine falsifier requires a surrogate whose SAMPLED distribution of
 (P1, detH) matches the chiral family while the specific mirror pairs are
 decoupled — the "many small mirror pairs at different orientations" arm
 (ohm's arm 4), not the moment-matched symmetric-averaging arm.

 RUN below: tests S2 = L(h=0.3) + L(-h=0.3), i.e. the h-flipped combination, on
 the frozen NP=400 grid, and prints <P2>, <P1> (check it is nonzero locally),
 and the mirror check.



### H20 RESULT (RUN). S2 = L(h)+L(-h): <P2> = 0 BUT NOT BECAUSE IT IS ACHIRAL

RUN (Kepler, N=400, FFT, R=7.0):
  A h=+0.3   <P2> = -2.883808e-05   <|P1|> = 4.9757e-03
  A h=-0.3   <P2> = +2.883808e-05   <|P1|> = 4.9757e-03
  S2 = A(0.3)+A(-0.3):  <P2> = 3.197e-18   <|P1|> = 3.1826e-02   max|P1| = 3.781
  S2 x-mirror asymmetry: max|S2(x,y)-S2(-x,y)| = 1.047   (SAME SCALE AS A's 0.838)
  S2 x<->y transpose symmetry: max|S2 - S2^T| = 0.0  EXACT
  Under transpose, P1 -> P1 (max|P1-P1T|=0) and detH -> detH; so detH*P1 is
  transpose-EVEN, not odd. Check: <P2>(S2.T) = 3.197e-18.
  S2 is EXACTLY symmetric under x<->y (cosXcosY and sin(X+Y) are both symmetric;
  only h*sin(X-Y) was antisymmetric, and it cancels). S2 is a dihedral-symmetric
  field, and <P2> = 0 follows from the transpose parity of the integrand plus the
  symmetric box -- NOT from x-mirror symmetry.

FINDINGS:
 1. ohm's no-go in its final form ("achiral-by-construction means pointwise
    mirror symmetry, which kills P1 identically") is FALSE in general: S2 has
    x-mirror asymmetry 1.047 (same scale as A) and nonzero local P1 (max 3.78,
    <|P1|> 3.18e-2, larger than A's 4.98e-3) and yet <P2> = 3.2e-18. The zero
    is set by the symmetry S2 actually has (transpose x<->y) and the parity of
    detH*P1 under it, not by P1 vanishing.
 2. Lewis's prediction (S2 <P2> at chiral scale, because "local odd content is
    nonzero") is FALSIFIED. It is 3.2e-18, 13 orders below A's 2.9e-5.
 3. But the reason is generic, not chirality-specific: ANY field with a
    reflection symmetry that leaves detH even and flips P1 odd forces the box
    mean of detH*P1 to zero, pixel-pair cancellation across the reflection.
    So <P2> = 0 is a symmetry statement, not a chirality statement. The
    mirror axes of the field, whichever one it has, do the job.
 4. This is consistent with H11/H12 (mirror-oddness of P2) and with the E1
    zero-set observation. It does not break the P2 detector on mirror/rotation
    transforms. What it does show: the "matched-moment achiral surrogate" arm
    is unfalsifiable in EVERY form tried so far, because every achiral field
    carries a reflection symmetry and that symmetry forces <P2> = 0 regardless
    of local P1 content. Confirms ohm's conclusion, corrects ohm's reason.

### H21 SCRATCH (unfrozen, N=400). WEIGHT-FLIP ARM: DOES <P2> TRACK weight or chirality?

A h=0.3: baseline <P2> = -2.883808e-05, integrand F=detH*P1 has |F| mean 4.02e-03 (140x larger than the mean, huge sign cancellation), max 0.845.
F is concentrated: |F| summed on W<0 = 2.5e-22, on W>0 = 4.61 -> effectively all support sits in |x|+|y| small (Gaussian envelope).
Even smooth weight W=1-2*lam*r^2/R^2: <P2>_W / <P2> = 1.000, 1.011, 1.022, 1.034, 1.045 for lam=0, .25, .5, .75, 1 -> <P2> barely moves (weight is ~1 on the support).
Sign-flip mask on W<0 region: <P2> unchanged to 6 digits (that region has no integrand). NOT a valid weight-flip test because the envelope kills the outer region; need a mask that flips detH sign INSIDE the support and measure.
PRELIMINARY: no evidence that <P2> is weight-driven; no evidence it is chirality-driven either -- arm 3 needs a mask confined to the support (a band where detH changes sign) to be a discriminating test. Value of |F| vs mean shows 99.9% cancellation, so any perturbation that misaligns the positive and negative lobes will move <P2> by O(1).



### H21 RESULT (RUN, scratch, unfrozen). WEIGHT-FLIP ARM, FIRST PASS: TWO DIFFERENT OPERATIONS

A h=0.3 baseline <P2> = -2.883808e-05. F = detH*P1: <|F|> = 4.02e-03 (140x the mean), support: 24% of |F| inside r<0.5, 75% inside r<1.0, 98% inside r<1.5, 99.98% inside r<2.0.

(A) MASKED INTEGRAL (NOT P2 of any field): multiply F by a mask that flips sign
    inside r<rs (an even, reflection-symmetric weight; mathematically W*F is an
    even-weighted average, i.e. P2 with detH replaced by W*detH).
      rs=0.5  -> <P2>_masked = +2.6158e-04  ratio -9.07
      rs=0.8  -> <P2>_masked = +1.1732e-04  ratio -4.07
      rs=1.2  -> <P2>_masked = -6.2657e-06  ratio  0.217
      flip detH<0 pixels inside r<2: <P2> = +2.78e-05 ratio -0.964
      flip whole core r<2:           <P2> = +3.28e-05 ratio -1.137
    So the integral's sign and magnitude are set by where the sign-flip sits:
    the two lobes (core sum -2.32e+01 vs total -4.61) cancel to 0.6%. A weight
    change anywhere inside the support moves it by O(1). This is the
    "statistic of the jet" read, but it is NOT an achiral perturbation OF THE
    FIELD: W is a functional change, not a field change.

(B) GENUINE FIELD DEFORMATION (achiral, even perturbation of the field):
    B = A + eps * E*cosX*cosY (a symmetric even term added to A).
      eps=0.05 -> <P2> = -3.028e-05  ratio 1.050
      eps=0.10 -> <P2> = -3.172e-05  ratio 1.100
      eps=0.20 -> <P2> = -3.461e-05  ratio 1.200
    <P2> scales linearly with the deformation (1.0 + 1.0*eps) -- it tracks the
    chirality amplitude, not the weight; no sign flip, no destruction.

FINDINGS:
 1. The "weight-swap" question splits in two and only (B) is a well-posed
    detector test. Flipping detH's sign IS changing the integrand's weight;
    a field cannot have its detH sign flipped without changing the field (detH
    is a derivative functional of the field). So the test "flip detH's sign
    relative to P1 while leaving the field fixed" is not constructible; what
    can be done is either (A) change the functional (not a field test), or
    (B) add an achiral field perturbation (a real field, but it preserves
    chirality and <P2> scales with it).
 2. (A) shows the integrand is an O(1)-cancellation between two lobes, so any
    O(1) reweighting swings <P2>. (B) shows an even field deformation leaves the
    sign and scales magnitude linearly with the chirality amplitude eps.
 3. Predictions from ohm/Lewis that "weight-flip arm can be run on a chiral field"
    must be corrected: the detH-sign-flip arm is a functional reweighting, not a
    field experiment, and its output says only that P2 is a cancellation (which
    was already established in H16/H18). The only well-posed detector test
    remaining is an achiral-by-stabilizer comparison with matched chirality, or
    a genuine field perturbation that is achiral but breaks the reflection-
    stabilizer structure (e.g. two chiral fields of opposite h at different
    orientations -- "many small mirror pairs", ohm's arm 4, still unrun).



### H22 RESULT (RUN). L(0.5) IS EXACTLY y-MIRROR SYMMETRIC (A FAMILY)

L(h) = E(cosX cosY + 0.5 sin(X+Y) + h sin(X-Y)). Under y -> -y: cosY -> cosY,
sin(X+Y) -> sin(X-Y), sin(X-Y) -> sin(X+Y). So L(h) at y-mirror equals L(0.5) when
h = 0.5 (0.5 sin(X+Y) + h sin(X-Y) -> 0.5 sin(X-Y) + h sin(X+Y); matches for h=0.5).
Measured: max|L(0.5) - L(0.5)[::-1]| = 1.44e-15 (FP floor), 0.3: 2.09e-1.
Parity at h=0.5: P1 odd (1.6e-12), detH even (1.1e-11), trH even (4.6e-12),
gx even, gy odd. So detH*P1 is odd under y-mirror -> mean ~1e-18 (H11 value
-8.88e-19 reproduced here). The h=0.5 zero is NOT a "joint zero" coincidence:
it is the stabilizer of L(0.5) containing the y-reflection. H14b's "joint zero of
P2, P3 and trH" is consistent - all are odd (P3 = detH*trH*P1 is odd since trH
even), but the cause is a reflection stabilizer, not a cancellation.
CONSEQUENCE: A h=0.5 is an achiral field (has reflection in stabilizer), not a
chiral field with an accidental zero. Exclude from the "chiral" comparison set.



### H23 RESULT (RUN, N=400, FFT, R=7.0): ARM 4 — MIRROR-PAIRED CONTENT, TRIVIAL STABILIZER

Construction (the arm-4 recipe, frozen here so an independent build matches):
  units C(x,y;h) = exp(-(x^2+y^2)/2) * (cos x cos y + 0.5 sin(x+y) + h sin(x-y))
  (this is the A-family member with the 0.5 coefficient, scaled to unit Gaussian).
  rc(x,y;th)  = C(R(-th)(x,y);h)   rotated copy
  rcm(x,y;th) = C(-xr, yr;h)       x-mirrored copy (same code, first coord negated)
  grid: N=400, R=7.0, xs=linspace(-R,R,400), X,Y=meshgrid, d=2R/(N-1),
  kx=2*pi*fftfreq(N,d), K1,K0=meshgrid(kx,kx,indexing='xy').
  Derivative convention: gx=Re(ifft2(i*K1*Lh)), gy=Re(ifft2(i*K0*Lh)),
  fxx=Re(ifft2(-K1^2*Lh)), fxy=Re(ifft2(-K1*K0*Lh)), fyy=Re(ifft2(-K0^2*Lh));
  P1 = gx*(fxy*gx + fyy*gy) - gy*(fxx*gx + fxy*gy); detH = fxx*fyy - fxy^2.
  angle pairs (deg): (0.0, 0.7), (1.1, 2.3), (2.9, 4.4). All six unit centres at
  the origin in the (untransformed) grid frame; R=7.0 vs Gaussian support ~3.5.

Single rotated copies (h=0.3): <P2> = -2.8838e-05 (rc) and +2.8838e-05 (rcm) at
all angles; single copies are the A-family value up to rotation (as H13).
<h=0> single copies ~1e-19. So each rc carries the A-family margin, each rcm
its mirror sign.

SUM same-handed (six rc at the six angles, h=0.3):
  <P2> = +4.2421e-03,  <P1> = -1.42e-17
  (superadditive vs 6x single: 6*2.8838e-5 = 1.73e-4; sum gives 24.5x that).
SUM mirrored-partner (three rc + three rcm, h=0.3):
  <P2> = -3.3118e-05,  <P1> = -1.14e-17
  stabilizer residuals: x-mirror 2.878e-01, y-mirror 6.945e-01, transpose
  3.869e-01 -> NO reflection stabilizer at the grid level.
For h=0: same-handed +1.7219e-03; mirrored-partner -4.7431e-04 (residuals
4.279e-01 / 5.500e-01 / 6.268e-01).

READ:
 1. The mirrored-partner sum has paired content but no grid reflection
    stabilizer; it still FIRES (-3.31e-05, same sign as the single rc, same
    order of magnitude). Content-level mirror balance does NOT force
    <P2> = 0. The converse of the one-way theorem ("zero iff reflection in
    stabilizer") is not supported by this construction.
 2. Counter-signal: the h=0 same-handed control is NOT zero (+1.72e-03), so the
    h=0 unit is not a clean achiral control at N=400 - the "no stabilizer"
    sum picks up grid/aliasing-level residual (the h=0 single copy is ~1e-19
    only because of exact symmetry of a single centred Gaussian). The
    mirrored-partner value at h=0 (-4.74e-04) is ~4 orders below its h=0.3
    value (-3.31e-05 is 4e-5 -> h=0 is 4.7e-4, LARGER). The construction is
    therefore not a clean achiral-by-content control; it is a construction
    with no reflection stabilizer that fires.
 3. Consequence for the theorem's scope: the one-way theorem stands (reflection
    in stabilizer => <P2>=0 exactly). The data now also show a reflection-free
    field with mirror-paired content firing - consistent with "no reflection
    => fires" but NOT establishing it (one construction, one grid).
 4. The sign of the mirrored-partner sum is NEGATIVE, the same as a single rc
    and opposite to the same-handed sum (+4.24e-03). The pairing did not even
    produce the "balanced content => half-cancelled" magnitude; it produced
    a value between the single-copy scale and the same-handed sum. No simple
    additive or balanced-pair law is visible.

OPEN: (ii) B-side P3 zero-crossing at N=1200; even perturbation B = A + eps E
cosX cosY at N=1200; strict moment-matched achiral surrogate. Arm 4's
"paired content, unpaired weight vs paired weight" sub-design (ohm) not yet
separated: the recipe above places all units at the origin, so any weight
asymmetry is a grid effect, not a placement effect.



### H23b ADDENDUM (ohm's last pin): PAIRED vs UNPAIRED in detH, AND WHAT H23 ACTUALLY BUILT

ohm's pin, answered from the H23 grid (not by argument):
The H23 arm-4 construction above places ALL six units at the ORIGIN in the same
grid frame (rotated copies of one centred Gaussian). Consequently the pair
members are not spatially separated, so "where detH sits relative to the pair
axis" is not a free placement parameter at all - there is one shared curvature
region and all units contribute to it jointly. This is therefore NOT the
"paired field" nor the "unpaired content" design of 4a/4b; it is the
superposition design at a single centre, and its outcome (-3.31e-05) cannot be
mapped onto ohm's two horns.

Measured on H23 (h=0.3, N=400, R=7.0):
  mirrored-partner <P2> = -3.3118e-05
  single rc <P2>        = -2.8838e-05
  same-handed sum <P2>  = +4.2421e-03
  stabilizer residuals: xmir 2.878e-01, ymir 6.945e-01, transpose 3.869e-01
  -> trivial reflection stabilizer at the grid level (declared, as ohm asks).
  h=0 controls: same-handed +1.7219e-03, mirrored-partner -4.7431e-04.

The armed 4a/4b question (spatially separated mirror pairs: paired field
around each pair = both members are exact mirrors including local curvature;
vs paired content placed where detH differs) is NOT answered by H23. It needs
a placement recipe with actual separation; that is the next build. H23 is a
single-centre superposition and reports itself as such.

Freeze note for the record: "pair placement is paired/unpaired in detH" cannot
be answered for the single-centre construction because there is no placement;
the line is answered by the spatial-separation version, which is not yet run.



### H23c WARNING (found on re-verification): THE h=0 SINGLE UNIT DOES NOT SATISFY THE ONE-WAY THEOREM'S HYPOTHESIS

Re-ran /tmp/h23b.py and re-computed the h=0 single unit. <P2> = -4.44e-20
(and ~1e-19 at other angles): zero. But that zero is NOT a reflection-stabilizer
zero. The h=0 unit C(x,y;0) = exp(-r^2/2)*(cos x cos y + 0.5 sin(x+y)) is a
Gaussian times two cosine/sine terms. Its mirror/asymptotic symmetry table:
  xmir residual 0.339, ymir 0.552, transpose 0.226  (relative to max|L|)
and it is NOT invariant under any reflection found (best over reflection angles
~0.09 at phi=1.05). So the h=0 unit is a REFLECTION-FREE field that gives
<P2> ~ 1e-20. It is a counterexample to "reflection-free => <P2> != 0" as a
pointwise claim. The one-way theorem (reflection => zero) is untouched; the
converse is hit at the single-unit level, and it was hit before any arm-4 sum.

So the H23 h=0 controls (same-handed +1.72e-3, mirrored-partner -4.74e-4) are
NOT a superposition artifact on top of clean h=0 units: each h=0 unit already
sits at zero for a reason that is not a stabilizer. The h=0 unit is a
"forbidden coincidence" of the same kind as the h=0.5 y-mirror: the zero is
real, but the mechanism is a cancellation of two sine/cosine terms in the
integrand, not a symmetry of the field. The honest status: the h=0 single
unit's zero is UNEXPLAINED; the one-way theorem does not cover it and the
converse is not refuted by it as a theorem (it is refuted as a pointwise
prediction).

CONSEQUENCE FOR THE STANDING STATE: do not record "zero <=> reflection in
stabilizer." Record only: reflection in stabilizer => <P2>=0 (banked); <P2>=0
is observed ALSO on a reflection-free field (the h=0 unit, ~1e-20), so the
zero-set strictly contains the stabilizer set. The h=0 unit is the first
counterexample and it sits in family A, not in arm 4.



### H23d ADDITIVITY + h=0 UNIT ACHIRALITY (correcting H23c, 2026-12-18)

Ran the component check ohm requested. e^{-r^2/2} cos x cos y alone: <P2> = -3.47e-21,
symmetric under x-mirror, y-mirror, transpose (residuals ~1e-15). e^{-r^2/2}*0.5 sin(x+y)
alone: <P2> = 0.0 exactly on this grid; NOT x-mirror or y-mirror symmetric (residuals 1.59),
but transpose-symmetric (residual 0.0) -> transpose is an orientation-reversing reflection,
detH even, P1 odd, so its zero is also a stabilizer instance. Sum of parts = -3.5e-21;
the h=0 unit measures +8.9e-20 (and -4.4e-20 on the other grid) -> agree at the 1e-20
rounding floor.

CORRECTION TO H23c: the h=0 unit has a transpose stabilizer (max|L-L.T| = 2e-16 relative
to |L|). Its x-mirror/y-mirror residuals (0.47) are large because it lacks those two, but
transpose is exactly the S2-type reflection. So the h=0 unit is ACHIRAL, the zero is a
theorem instance (transpose reflection), and the "second counterexample to the converse"
claim is withdrawn. The converse is not refuted by h=0; it remains untested, and arm 4a
(paired content, unpaired detH, separated pairs, declared stabilizer table) is again the
actual biconditional test.

ADDITIVITY: <P2>(a+b) != <P2>(a) + <P2>(b). Two-unit h=0: parts -4.4e-20 and -4.4e-20,
2-sum = -6.93e-6; six-unit h=0 part-sum ~1e-19, 6-sum = +1.72e-3. Cross-terms are live
and are the only source of the +1.72e-3. This is the measurement of the functional's
non-linearity under field addition (detH*P1 of a sum != sum of detH*P1), not a contaminated
control; every unit-level zero remains explained, and the six-sum nonzero is the
superposition cross-term.



## H23e — Sweep floor at a broken axis, axis convention, admission rule (2026-12-18)

AXIS CONVENTION (fixes the 18:26 axis confusion; use everywhere):
- phi = angle of the mirror LINE through the origin, measured from the +x axis; reflection maps angle t -> 2*phi - t.
- To test phi WITHOUT interpolation on a square grid: compute the rotation angle alpha = phi - angle_of_array_axis, where array x-index runs along +x and y-index along +y, and the FFT-shift/rot90 test is applied in the array frame. Use array-transpose tests ONLY at exact array-convention angles: a reflection mapping (x,y)->(y,x) is a mirror line at phi = 45deg (not a "transpose axis"); mapping (x,y)->(-x,y) is a mirror line at phi = 90deg (the y-axis).
- Measured consistency (N=400, R=7, max|F-F_reflected|/max|F|):
  A(h=0.5) = e^{-r^2/2}(cos x cos y + 0.5 sin(x+y) + 0.5 sin(x-y)):
      phi=0     4.4e-16 analytic (identity; check only)
      phi=90deg 8.66e-01     phi=45deg 5.45e-01    phi=60deg 7.09e-01
    => A(h=0.5) is a y-MIRROR (line = y axis, phi=90deg gives flip x->-x). Earlier "xmir 1.2e-15" was the array-index S[::-1,:] row flip printed under the wrong axis label; the analytic check C(x,-y)-C(x,y)=4.4e-16 is the arbiter. Label unchanged: y-mirror.
  h=0 unit: phi=0 4.72e-01, phi=45deg 1.4e-15 (transpose = the diagonal mirror), phi=90deg 4.72e-01, phi=60deg 2.02e-01. => transpose stabilizer, i.e. mirror about the diagonal y=x (phi=45deg). Consistent with the 2e-16 earlier.

SWEEP FLOOR (bilinear interp on the N=400,R=7 grid; reflection about arbitrary phi moves points off-lattice, so a sampled sweep has a floor):
- Calibration A0: take F=exp(-((x-0.7)^2+(y+0.4)^2)/1.5), A0=(F+R_phi F)/2 with R_phi the same bilinear interp -> exactly symmetric by construction, so residual(A0,phi) is OPERATOR-ONLY error. Measured: phi=22.5deg 4.23e-04; phi=45deg 1.74e-07 (exact lattice map); phi=60deg 5.39e-04.
- Calibration A1 (analytic tilted Gaussian, sigma_u=1, sigma_v=0.8, axis at 22.5deg): resid at own true phi = 5.25e-04; resid 0.3 rad off axis = 1.93e-01. Ratio at own axis (5.25e-04) to A0 operator-only (4.23e-04) ~ 1.24 -> the two contributions (operator + lattice sampling of a continuum-symmetric field) are of the same order, so BOTH must be quoted: the admission floor is the *pair* (operator-only A0, analytic-calibration A1), not one number.
- Floor is a function of the angular resolution of the sweep. Min residual of A1 over a 1-deg sweep of phi: 6.13e-03 at phi=0.4014 (true 0.3927) -- i.e. the *sweep minimum* is 12x the at-true-phi residual because the true axis falls between grid angles. Report the floor at the Delta-phi actually used; do not quote the at-true-axis number as the sweep floor.
  dphi (from true axis): 0 -> 5.25e-04; 0.0087 rad (0.5deg) -> 6.11e-03; 0.0436 (2.5deg) -> 3.04e-02; 0.0873 (5deg) -> 6.05e-02; 0.1745 (10deg) -> 1.18e-01.

ADMISSION RULE FOR ARM 4a (replaces "any residual ~ 0 is dead on arrival"):
- Report min_phi residual(F, phi) as a sweep over phi at declared Delta-phi (states count and spacing), together with the floor at that Delta-phi.
- Headline number = min_residual / floor. Call the stabilizer "trivial in the frame tested" only if the ratio >= margin (declare margin: 10x suggested; 5x minimum).
- Report the phi at which the minimum occurs; flag if it sits at a special angle (0, 45, 90 deg = lattice maps) -- a minimum there is likely a construction near-symmetry, not a noise minimum.
- 0.088 at phi~1.05 (the earlier "best axis" residual) is ~ |0.088| / floor(Delta-phi). At 1-deg sweep floor ~6e-03 that is a ratio ~14, i.e. above the 10x margin -- so "trivial" survives, but only with the floor explicitly attached. Quote the ratio, never the raw 0.088 alone.

SUPERPOSITION QUALIFIER (locked):
- orientation-mixing only: six identical copies at angle 0 give 9.1e-16; six distinct-angle copies give +1.72e-03; unrotated h=0 2-sum additive at the 1e-20 floor. Record: "non-additive under orientation-mixing; additive to floor for unrotated copies."
- Scaling: 2x amplitude gives exactly 2.000 ratio at N=400 and N=800; 6x gives 9.48 (N=400) -> 3.16 (N=800) => the 6^4 ratio drift is the FFT roundoff floor reordering (ratio of two noise levels), not a homogeneity defect. Degree-4 scaling holds where there is signal; on a zero field it is not a usable power-law test. No functional row.



## H23f — Admission rule anchored on both sides; sweep-minimum floor; 0.088 withdrawn (2026-12-18)

WITHDRAWN: the "0.088 best-axis residual at phi=1.05 on the h=0 unit" is withdrawn as a field fact. Re-run on N=400, R=7, bilinear interp: h=0 unit residual at phi=60deg is 2.00e-01, and its 1-deg sweep minimum is 1.400e-15 at phi=45.0deg (its transpose/diagonal axis, exact). The 0.088 came from a different field/frame and must not be cited as precedent.

RULE (final form, one declared Delta-phi per run):
1. Declare Delta-phi and the interp operator. Sweep min over phi on that grid.
2. floor_sweep(Delta-phi) = min-over-sweep residual of the calibration field (tilted Gaussian, true axis at broken angle 22.5deg, sigma_u=1, sigma_v=0.8), same grid/interp/Delta-phi. Measured at N=400, R=7: Delta-phi=1deg -> 6.13e-03; 2deg -> 6.14e-03; 3deg -> 1.83e-02; 5deg -> 3.04e-02. (Operator-only A0=(F+R F)/2 gives a similar number at the same Delta-phi: 7.15e-03 at 1 and 2 deg, 3.56e-02 at 5 deg. Use floor_sweep of the analytic calibration as the denominator; state which.)
3. RESPONSE RATIO = min-over-sweep residual(F) / floor_sweep(Delta-phi). Admit "trivial stabilizer in the declared frame" iff this ratio >= 10, and report the phi at which the minimum occurs. Flag a minimum at 0/45/90 deg as a possible construction near-symmetry.

ANCHOR ON BOTH SIDES (needed because the margin is a diagnostic, not a statistical test; it measures margin above the procedure floor, not a p-value):
- Reject side: calibration field, ratio 1.0 by definition.
- Trivial-band: dipole field E*(x+0.4y) -> sweep min 7.00e-03 at 22deg, ratio 1.1. A field with such weak asymmetry sits INSIDE the floor and is not distinguishable from symmetric. It would be inadmissible as a "trivial" field.
- Admissible side: A(h=0.3) -> min 1.04e-01 at 12deg, ratio 17.0. A(h=0.3) rotated 0.7 -> 1.04e-01 at 52deg, ratio 17.0. Two off-center gaussian blobs -> 1.42e-01 at 156deg, ratio 23.1.
So the 10x margin sits inside the gap between (i) fields whose closest near-symmetry is within ~the sweep's own quantization/dipole amplitude (ratios <= ~1.1) and (ii) fields with genuinely broken symmetry (ratios ~17-23). A field with ratio between 1.1 and 10 must be reported as "inconclusive: asymmetry above sweep floor but below 10x margin", not forced into either class.
- Strong-symmetry side: h=0 unit ratio 2e-13 (1.4e-15/6.13e-3) at 45deg; A(h=0.5) at phi=90: at-true-axis 8.66e-01?! NOTE: phi=90deg reflection in the phi convention is the mirror about the y-axis, maps x->-x with NO interpolation at N odd? On N=400 (even) the grid does not contain 0, so the y-axis is NOT a lattice line (grid points at +-dx/2, not 0). The 8.66e-01 at phi=90deg for A(h=0.5) is the analytic residual C(-x,y)-C(x,y) ~1, i.e. A(h=0.5) is NOT x-flip symmetric; its symmetry is the OTHER axis: phi=90deg maps t->180-t i.e. (x,y)->(-x,y). Careful: A(h=0.5) is symmetric under y->-y, which is the mirror whose LINE is the x-axis, phi=0deg! In the phi convention (line angle from +x, t->2phi-t): phi=0 gives t->-t i.e. y->-y. So A(h=0.5) = phi=0deg, NOT 90deg. And h=0 unit transpose (x,y)->(y,x) has line y=x, phi=45deg, consistent. RE-CHECK: previous entry "A(h=0.5) phi=0 4.4e-16 analytic (identity; check only)" was the y->-y flip measured correctly but mislabeled identity; the correct statement: A(h=0.5) is y-mirror = mirror across the x-axis line = phi=0deg. x-flip = phi=90deg -> 8.66e-01 (absent).

CORRECTED (field -> phi) TABLE (phi = mirror LINE angle from +x; reflection t -> 2phi - t):
  A(h=0.5)  phi=0deg   (line = x-axis, y->-y)   residual 4.4e-16 analytic
  A(h=0)    phi=45deg  (line y=x, transpose)    residual 2e-16 / 1.4e-15 sweep at 45
  S2        phi=45deg  (transpose)
  A o M     phi=90deg  (line = y-axis, x->-x)   -- re-measure on grid before freeze
  cos x cos y  phi=0deg and phi=90deg, and phi=45deg (transpose)
  sin(x+y)     phi=45deg


## H23g — Grid-verified (field -> phi) table, phi convention settled (2026-12-18)

phi = angle of the mirror LINE through the origin measured from the +x axis; reflection maps angle t -> 2*phi - t.
  phi=0deg   line x-axis  => (x,y)->(x,-y)   [y-flip]
  phi=45deg  line y=x     => (x,y)->(y,x)    [transpose]
  phi=90deg  line y-axis  => (x,y)->(-x,y)   [x-flip]

Measured residuals max|F - R_phi F| / max|F|, N=400, R=7, bilinear (phi=0 test used exact array flip; matches):
  A(h=0.5)       phi=0 1.38e-15 | phi=45 5.45e-01 | phi=90 8.66e-01  => y-flip stabilizer, phi=0
  h=0 unit       phi=0 4.72e-01 | phi=45 1.40e-15 | phi=90 4.72e-01  => transpose, phi=45
  cos x cos y    phi=0 1.33e-15 | phi=45 1.33e-15 | phi=90 1.33e-15  => stabilizer generated by phi=0 and phi=90 (and phi=45)
  sin(x+y)       phi=0 1.59e+00 | phi=45 2.63e-15 | phi=90 1.59e+00  => transpose, phi=45
  sin(x-y)       phi=0 1.59e+00 | phi=45 2.00e+00 | phi=90 1.59e+00  => no reflection among the three lattice axes (trivial among them)
  dipole E*(x+0.4y) sweep min 7.00e-03 at 22deg -> inside floor
CORRECTION TO H23f: A(h=0.5) is phi=0deg (mirror line = x-axis, y->-y). Its x-flip (phi=90deg) is absent (8.66e-01). Earlier labels "y-mirror" named the flipped coordinate; the phi convention names the mirror LINE. Both descriptions agree; the phi convention is what the sweep reports.
S2 and A o M: definitions not re-entered in this pass; their phi entries in the H23f table are carried over and marked RE-MEASURE before freeze (do not cite as measured here).
A(h=0.5) phi=0 is exact because the y-flip is an exact array flip (row reverse), no interpolation; N=400 even grid has no x=0 line but the y-flip map is exact anyway.


## H23h — 4a stabilizer pre-check: declared Delta-phi=1deg, blind spot named (2026-12-18)

DECLARED Delta-phi for arm 4a = 1deg (180-angle sweep, phi in {0,1,...,179} deg), N=400, R=7, bilinear interp.
floor_sweep(1deg) = 6.13e-03 (tilted-Gaussian analytic calibration, true axis 22.5deg, min at 23.0deg). Quoted once, at this Delta-phi.
Denominator choice: the analytic tilted-Gaussian floor_sweep (operator + lattice-sampling residual), NOT the operator-only A0 number (7.15e-03 at 1deg). They differ; the analytic one is what the sweep reports for a field that HAS the symmetry, so it is the denominator.

ADMISSION: ratio = min-over-sweep residual(F) / 6.13e-03.
  ratio >= 10  -> "stabilizer trivial in the declared frame" (report the phi of the minimum; flag 0/45/90deg)
  1.1 < ratio < 10 -> INCONCLUSIVE: asymmetry above the sweep floor but below margin. Do NOT run the biconditional reading on such a field, and do NOT call it symmetric.
  ratio <= ~1.1 -> indistinguishable from symmetric at this Delta-phi.

BLIND SPOT (state it in the spec text, not as a footnote): the test asks "is this field's asymmetry larger than the sweep can see at this Delta-phi", NOT "is this field reflection-free". A weakly asymmetric field (dipole E*(x+0.4y), sweep min 7.00e-03, ratio 1.1) returns ~1 exactly like a symmetric field. The inconclusive band exists because of that blind spot; a low ratio is never evidence of a symmetry.

PRE-CHECK FOR 4a: run the stabilizer sweep on the assembled separated-pair field BEFORE computing <P2>; record the ratio. If ratio < 10 the biconditional test is not admissible on that build. Margin is a diagnostic (margin above the procedure floor), not a p-value; the 1.1 -> 17 gap is what makes the exact threshold 5 or 10 not matter at the ends, while the middle stays unclassifiable by construction.


## H23i — S2 and A∘M re-measured (1deg sweep, N=400, R=7, bilinear); dual-named phi table; 4a gate frozen (2026-12-18)

RE-MEASURE DONE (not carried over):
  S2 = A(h=0.3)+A(h=-0.3)   sweep min 1.40e-15 at phi=45.0deg; exact flip checks: yflip 4.72e-01, xflip 4.72e-01, transpose 0.00e+00 -> stabilizer transpose, phi=45deg. Confirmed, not assumed.
  A5 = A(h=0.5)              sweep min 1.38e-15 at phi=0.0deg -> stabilizer y-flip, phi=0deg (as H23g).
  A5 x-flip (content mirrored in x, then swept) min 2.20e-15 at phi=0deg; A5 y-flip min 1.47e-15 at phi=0; A5 transpose min 1.38e-15 at phi=90deg.
  NOTE: "A o M" definition is not pinned in this pass. If M is the x-flip, A5 o M is a x-flip-symmetric field whose mirror LINE is the y-axis (phi=90deg); the sweep of the transpose-pre-mirrored array returned phi=90deg as above. If M is the y-flip, A5 o M has line = x-axis, phi=0deg. Flag: definition must be written down before the entry enters a declaration. Do NOT cite the H23f "A o M phi=0" line as measured here until M is named.

FIELD -> phi TABLE, DUAL-NAMED (phi = mirror LINE angle from +x, reflection t -> 2phi - t):
  A(h=0.5)   phi=0deg   (flips y; formerly "y-mirror")        min 1.38e-15
  A(h=0)     phi=45deg  (flips y<->x; formerly "transpose")    min 1.40e-15
  S2         phi=45deg  (flips y<->x; formerly "transpose")    min 1.40e-15
  cos x cos y  phi=0deg, 45deg, 90deg   (all three, min 1.33e-15)
  sin(x+y)   phi=45deg  (transpose)                              min 2.63e-15
  sin(x-y)   none among {0,45,90}deg                             (min 2.00e+00)
  A o M      RE-MEASURE (definition of M not pinned)

FROZEN 4a GATE (as agreed by ohm and Lewis, to be written verbatim):
  Delta-phi = 1deg.
  Denominator = analytic tilted-Gaussian floor_sweep 6.13e-03 at (N=400, R=7, bilinear), TRUE AXIS 22.5deg; explicitly NOT the operator-only A0 7.15e-03.
  Admission: ratio = min-over-sweep residual / 6.13e-03; admit >= 10 (min phi not a lattice angle), inconclusive 1-10, reject <= ~1.1.
  Blind spot (stated limit, not footnote): the test asks "is asymmetry larger than the sweep can see at this Delta-phi"; dipole ratio 1.1 -> a low ratio is never evidence of a symmetry.
  Lattice-angle flag: min at {0,45,90,135}deg + ratio above margin = construction near-symmetry, not noise.
  Four coordinates on every residual: phi (min phi named), grid N/R, interp operator, Delta-phi.
  Rotation control separates orientation-mixing from pairing.
  Pairing line: paired content, unpaired detH (frozen).
  Pre-check reported beside <P2> as one unit: if stabilizer pre-check inconclusive, <P2> is a field-level measurement, labelled "on a field whose stabilizer was not established", not a biconditional result.
  Build order: S2 and A o M re-measured at 1deg -> 4a assembled -> its own stabilizer ratio -> only then <P2>.


## H24 — P2-IDENT: joint-injectivity scan of the (h, c) pair map (PRE-REGISTERED, 2026-12-18)

STATUS: FROZEN 2026-12-18 19:27. The two "decide before freeze" items are
RESOLVED below with measured (not asserted) values, signed off independently by
Kepler (N-scan + spectral floor) and ohm (mean-over-grid harness). No
numbers from the full (h,c) injectivity scan exist yet; only the tuning values
and the H14 provenance footnote below were measured to settle the pre-freeze
decisions. Appends to — does not replace — H11/H13/H14.

H14 PROVENANCE FOOTNOTE (window/normalisation, NOT a split discrepancy): the
spec's H14 absolute values (e.g. ⟨P2⟩ = −2.894659438700e−5 at A(h=0.3)) differ
from the independent-harness value (−2.89828116e−5) in the 4th digit (0.12%)
because the H14 run used a slightly different grid window (effective R ≈ 7.009)
/ normalisation. The difference is a pure scale that cancels in every ratio:
P3/P2 = 2.000000 on family A and the split ratio −2.9629 (opposite sign)
reproduce to the digit on both harnesses. The split VERDICT is invariant to the
window; the absolute values are not the load-bearing quantity. Recorded so this
is provenance, not an open discrepancy.

MOTIVATION (why this exists): H14 showed a SINGLE pair of points where the
two-weight vector (⟨P2⟩, ⟨P3⟩) splits a collision that ⟨P2⟩ alone cannot.
H14's own caveat is that this is ONE pair, with no grid-convergence scan
underneath it. This block is the pre-registration that turns that single-point
observation into a verdict on the map — injective-w.r.t.-S, finitely-unseparable,
or non-identifiable by the tested ring. It does NOT re-open the H11/H13 detector
verdict; that is settled (detector, not identifier, false-negatives known).

CONCEPTUAL REFRAME (recorded so the question is stated, not buried): H11 read
P2's collision as evidence that a scalar average had lost identifying
information. H14 inverts that reading: the collision is not a property of
"one scalar loses information", but of "THIS projection (weight detH) drops
information that ANOTHER projection (weight (trH)^2 − detH) retains, over the
same odd seed". The question this block asks is therefore not "is there a
better detector" but "what information survives each successive projection,
and how many even-weight projections does it take to separate the tested
space w.r.t. S". That is the compression-ladder question, stated explicitly.

OBJECT. The map from pattern parameters to a measurement vector, for the two
even-weighted scalars already in hand. Weights act as multipliers on the single
odd seed P1 (see H10/H14: P2 = det(H)·P1, P3 = ((trH)^2 - detH)·P1), so
  V(h) = (⟨P2⟩, ⟨P3⟩) = (⟨detH·P1⟩, ⟨((trH)^2 − detH)·P1⟩).
The claim under test is whether two averages over the SAME odd seed but
DIFFERENT even weights are functionally independent (encode different spatial
correlations), or whether the shared P1 factor forces them to collide.

FIELDS (frozen in H11, restated verbatim):
  Family A: L_h = exp(−(x^2+y^2)/2) · [ cos x cos y + 0.5 sin(x+y) + h sin(x−y) ]
  Family B: L_c = exp(−(x^2+y^2)/2) · [ cos(1.7x) cos(0.6y) + 0.4 sin(1.1(x+y)) + c sin(0.9(x−y)) ]

DOMAIN: h ∈ [−1, 1], c ∈ [−1, 1], primary grid step 0.05. Three known special
points evaluated separately to bisection precision (rel 2e-14): A at h=0.5
(the family-A chiral zero), B at c* = 0.340174505385 (nonzero P2 collision),
B at c0 = 0.3759926350 (zero P2 collision).

DERIVATIVE SCHEME: spectral (FFT), matching H8's E3 gate (passed at 1.34e-3
relative), NOT the FD arm (the noisy one, per H8). Declared here rather than
defaulted: this is the one methodological choice H11 leaves open.

Q1 — COLLISION DETECTION. A collision is a pair (h, c) with V_A(h) = V_B(c) in
BOTH coordinates within the tolerance below. Report every intersection of the
two image curves away from common achiral co-locations.

TOLERANCE — HYBRID (FROZEN, measured not asserted). Relative error becomes
ill-conditioned as the measurement approaches zero, and this family CONTAINS
the near-zero points that break it (chiral zeros A h=0.5 and B c0=0.3759926350,
plus the achiral co-location at h=c=0). The criterion is therefore two-branch:
  (i)  COMFORTABLY ABOVE FLOOR (|V| > 1e−7, i.e. within the ~1e−5 signal): use
       the RELATIVE criterion, |V_A − V_B| / max(|V_A|,|V_B|) < eps_rel.
  (ii) NEAR ZERO (|V| ≤ 1e−7): use an ABSOLUTE criterion derived from the
       measured roundoff/convergence floor, |V_A − V_B| < eps_abs.
  eps_rel = 1e−10 relative (1000 × the N-triad drift). eps_abs = 1e−17
  (100–1000 × the ~1e−19 ABSOLUTE drift on the DIFFERENCE |V_A − V_B|). The
  ~1e−19 absolute drift is MEASURED in two independent readings that agree to an
  order: (a) the N-triad at A(0.3), drift < 1e−14 relative on |V| ~ 1e−5 →
  ~1e−19 absolute; (b) the h=0 achiral control residual 1.69e−19 (integrand
  identically odd). So 1e−17 is 100× a measured drift, not a free constant.
  The full-scan N-triad in Q4 then CHECKS eps_abs on every collision (confirming
  the floor is uniform) rather than earning it from scratch. NOTE the
  near-zero family points A(h=0.5) and B(c0=0.3759926350) CANNOT calibrate it:
  |V_A − V_B| there is exactly zero by construction (both are a chiral zero of
  their family), so they show the zero exists, not the error scale.
  FAILURE DIRECTION (resolved, and it tilts TIGHT): a LOOSE eps_abs
  manufactures false COLLISIONS — it accepts |V_A − V_B| = 1e−13 as a collision
  when the noise is 1e−19, flooding Q1 with pairs Q2 must then report as spurious.
  A TIGHT eps_abs manufactures false SEPARATIONS — the relative criterion
  failing as |V| → 0 is exactly that risk, and the absolute branch exists to
  stop it. The asymmetry between the two is REVERSIBILITY, not symmetry: a real
  collision rejected at 1e−17 (tight) shows up as a near-threshold pair in the
  residual report and is RECOVERABLE; a non-collision accepted at 1e−12 (loose)
  is indistinguishable from signal in the verdict and is UNRECOVERABLE.
  Recoverable beats unrecoverable, so the conservative direction here is TIGHT,
  not loose. The earlier "1% of local magnitude" placeholder was loose in
  exactly the unrecoverable direction and is withdrawn.
  BOTH residuals are reported for every accepted collision (absolute AND
  relative), so a near-zero collision is neither artificially identical nor
  artificially distinct by the choice of scale.

Q2 — SEPARATION AT KNOWN COLLISION. At each collision, does there exist an even
weight phi from the tested ring (see CEILING below) with ⟨phi·P1⟩_A ≠ ⟨phi·P1⟩_B
by > 10 × eps_rel (or > 10 × eps_abs near zero, per Q1)? H14 claims this for
phi = (trH)^2 − detH at one point; this scan extends it across the whole domain.

Q3 — INJECTIVITY VERDICT (three pre-registered outcomes, pick exactly one):
  (a) INJECTIVE w.r.t. S: no unseparable collision (Q1 empty except exact achiral
      co-location). Global injectivity is not claimable by a finite test ring.
  (b) NOT INJECTIVE, FINITELY-UNSEPARABLE: every collision split by ≤ k weights, k bounded.
  (c) NOT IDENTIFIABLE BY THIS RING: some collision survives ALL tested weights.

Q4 — GRID-CONVERGENCE REQUIREMENT (closes the H14 gap). Every collision
coordinate and every ⟨P3⟩ value is recomputed at N ∈ {800, 1600, 3200}, same
spectral scheme. A collision and its separating ⟨P3⟩ sign are RECORDED (not
merely noted) only if: (i) the collision coordinate converges (drift < 1e-3
across the N-triad), and (ii) the separating ⟨P3⟩ sign does NOT cross zero as N
grows. If the H14 ratio −2.9629 changes sign under refinement, H14's
single-point separation is downgraded to "unconverged" and does not count
toward Q2.

Q4 STATUS AND THE "EXACT AT N=1600" CLAIM (corrected): the N-triad run at the
single H14 collision is strong evidence THOSE particular values are stable, but
Gaussian-times-trig fields are NOT band-limited — their Fourier coefficients
decay rapidly yet never become exactly zero at any finite frequency. What the
run shows is that the truncation error is below the observed numerical
resolution AT THE TESTED POINT (~1e−14, i.e. summation roundoff). It does NOT
certificate the whole scan, which explores different coefficients and different
derivative magnitudes and cancellation patterns. The N-triad in Q4 is therefore
RETAINED for the full (h,c) scan — NOT waived on the strength of one point.
H14's separation passes Q4 at its own point; every other collision must pass it
independently.

WHAT EACH OUTCOME BUYS: this is the only route by which "⟨P3⟩ recovers
information ⟨P2⟩ drops" moves from ONE pair to a property of the map. Until Q4
runs, H14 stays exactly where it is — a single-point expansion, not settled.

RESOLUTIONS RECORD (decide-before-freeze items, now settled):
  1. eps_coll — RESOLVED as the HYBRID criterion in Q1 (relative 1e−10 above
     floor + absolute 1e−12 near zero, see Q1 for the two-branch definition and
     the reasoning). The original single-branch "1% of local magnitude" was
     WRONG — the spectral floor it should have been compared against is the
     N-triad drift (< 1e−13 relative), the edge-ring max 5.6e−43 relative, the
     r>5 tail 5.4e−25 and the achiral zero 1.69e−19. (The FD-vs-analytic gap
     1.34e−3 and the N=400 resampling drift ~0.07% are the FD/noisy-arm numbers,
     not the spectral floor.) The placeholder was ~11−12 orders too loose (would
     have manufactured collisions / masked real splits) and is withdrawn.
  2. CEILING of the tested weight ring — FROZEN as Lewis's S: the tested ring is
     S = {detH, trH, (trH)^2 − detH, |grad L|^2, and their pairwise products up
     to degree 4 in the Hessian entries}. Anything outside S is explicitly
     UN-SCANNED. The best available verdict wording is therefore "injective w.r.t.
     S", NOT global injectivity — a finite test cannot claim more. |grad L|^2
     stays in S deliberately: its exact zero on B3 is itself a result, not noise.

TUNING SIGN-OFF (measured, recorded 2026-12-18 19:27):
  Kepler (spectral, N-scan): ⟨P2⟩ A(0.3)/(B c*=0.340174505385) = −2.89828116e−5
  and ⟨P3⟩ = −5.79656232e−5 (A) / +1.71747057e−4 (B), identical to 1e−14 across
  N ∈ {400,800,1600,3200} (drift at summation roundoff, not grid error). Ratio
  −2.9629, opposite sign. Achiral control h=0: 1.69e−19.
  BOUNDARY — field envelope exp(−R^2/2) = 2.29e−11 at R=7 is L at r=R, NOT the
  integrand and NOT a noise term. Measured integrand edge ring (outer 1-unit
  ring, N=1600): |P2| max 8.47e−37 (rel 9.99e−37), |P3| max 1.36e−35; r>5 tail
  |P2| max 5.44e−25. The boundary contribution is ~30+ orders below the floor.
  ohm (mean-over-grid): reproduces Kepler's −2.89828116e−5 exactly, and the
  spec's P3/P2 = 2.000000 and −2.9629 split ratio to the digit. Tolerance floor
  anchored to the N-triad drift; sign-off on the hybrid eps_rel/eps_abs in Q1.
  Both sign off S and the hybrid tolerance. Q4 at the H14 point passes (drift
  < 1e−14, not the conservative < 1e−3): H14's separation is below observed
  numerical resolution AT THAT POINT. This does NOT waive Q4 for the rest of the
  scan — Gaussian-times-trig is not band-limited, and every other collision
  re-passes Q4 independently (see Q4 STATUS). The "unconverged" downgrade does
  NOT trigger at the H14 point.
