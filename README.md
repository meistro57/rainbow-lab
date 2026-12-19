# Rainbow Lab

A Blender-based investigation into **chirality and field projection** — how a
scalar/vector *measurement* (a projection of a displacement field against an
image gradient) behaves under reflection, rotation, and achiral controls, and
whether the information a given projection *drops* can be recovered by a
*different* projection.

> **Important scope note:** this is a measurement-instrument calibration. The
> frozen synthetic-test spec and the probes below are about *whether a
> statistic transforms the way it should* — they are **not** a test of any
> physical hypothesis about "Subject 963" material. See the spec's own
> preamble (`experiment/SYNTHETIC_TEST_SPEC_v1.md`).

---

## What's here

```
rainbow-lab/
├── index.html                  → redirects to gallery/
├── gallery/                    → downscaled render previews + viewer (lens.html)
├── experiment/                 → probes, analysis, and the frozen test spec
│   ├── SYNTHETIC_TEST_SPEC_v1.md   ← FROZEN ground-truth test spec (v1.0)
│   ├── synthetic_test_a0.py        ← independent "Test A" (A0 field-chirality)
│   ├── synthetic_test_q.py         ← scan/projection harness (Q-series)
│   ├── build_4a.py                 ← builds the 4a pair field arrays
│   ├── F_4a_pair.npy               ← 4a pair field (see spec)
│   ├── *.py                        ← probe/analysis drivers
│   └── */                          ← per-probe render outputs + report JSON
├── tangent_double_rainbow.py   → standalone optics tangent (see below)
├── render_projection.py        → render helpers
└── check_color.py / probe_emit.py
```

## The core idea (in one paragraph)

The original "signflip" probe computed `delta_lum * (gx + gy)` — a scalar
luminance difference times a gradient sum. That quantity has **no defined
handedness**: it is neither the scalar dot-project `S_dot = ⟨u · ∇L⟩` nor the
pseudoscalar curl-project `S_curl = ⟨u × ∇L⟩`. The frozen spec replaces it with
those two well-defined statistics and specifies, *before running*, exactly how
each must transform under mirror, rotation, and achiral controls.

The deeper thread (H11 → H14) is the **compression ladder**: one
scalar projection (say, weighting by `det H`) can *collide* — send two distinct
states to the same number — while another projection (weighting by
`(tr H)² − det H`) *retains* what the first dropped. The question becomes: what
information survives each successive projection, and how many projections does
it take to separate the tested space **with respect to a stated weight ring S**?
The verdict language is deliberately **"injective w.r.t. S"**, not global
injectivity — anything outside S is explicitly un-scanned.

## The frozen spec

`experiment/SYNTHETIC_TEST_SPEC_v1.md` is **FROZEN (v1.0, 2026-12-18)**. It is an
instrument calibration specifying:

- the statistics under test (`S_dot`, `S_curl`) and their transformation table;
- a **hybrid collision tolerance**: relative `1e-10` above the numerical floor
  (`|V| > 1e-7`), absolute `1e-17` near zero (`|V| ≤ 1e-7`) — the absolute branch
  measured from the roundoff/convergence floor (achiral control `1.69e-19`,
  N-triad absolute drift `~1e-19`) and checked per-collision by an N-scan at
  N ∈ {800, 1600, 3200};
- the **weight-ring ceiling S** and the honest "injective w.r.t. S" verdict;
- the provenance footnotes recording every measured constant and where it came
  from.

Any change after freeze must be a *dated amendment with a new version number*,
never an in-place edit. The spec is the source of truth for constant values;
this README deliberately does not restate them so they can't drift.

## The double-rainbow tangent

`tangent_double_rainbow.py` is a **standalone optics** notebook (numpy-only),
kept deliberately *out* of the P2/P3 formalism. It computes the Descartes
geometry of the double rainbow:

- primary vs secondary rainbow angles and the **color-order flip** (red outside
  vs red inside);
- **Alexander's dark band** width;
- the deviation/bow-radius **convention** stated explicitly (`D_p = (p−1)·180°
  + 2i − 2pr`, with the two different complement relations `ρ₁ = 180° − D₂`
  vs `ρ₂ = D₃ − 180°`).

It is tagged a **"resemblance, not equivalence"** to the compression-ladder idea
— the optics does *not* predict, and is not predicted by, the odd-seed/Hessian
framework. Run it: `python3 tangent_double_rainbow.py`.

## Setup

Rendering probes target a local Blender install (Blender 5.x LTS). Analysis
scripts use numpy. There is no Python package install for the core; scripts are
run directly.

```bash
# run the standalone tangent
python3 tangent_double_rainbow.py

# (rendering probes are invoked through Blender's bundled Python)
```

## Status

- **Frozen:** synthetic test spec v1.0 (2026-12-18).
- **Open deliverable:** the full (h, c) injectivity scan and the P2-IDENT
  measurement on the assembled 4a pair — the spec freezes the *protocol*, not
  the *result*.

## License

No license file yet — ask before reusing.
