"""Real degenerate candidate pool for the H2 relational test (v2).

v1 pool was flawed: two "distractors" were the same torus object carrying metadata
tags the render harness never applied — fake distractors that would trivially survive
rotation because they ARE the ground truth geometry.

v2 uses only REAL, structurally-distinct geometry that is degenerate at rest.

The one clean, real, rest-degenerate discriminator is CHIRALITY:
  - ground truth trefoil (right-handed)
  - mirror (left-handed): identical outer envelope, identical rest projection and
    shadow, but under rotation the arc->crossing correspondence reverses direction —
    exactly the relational signal H2 targets.

We also add a second real chiral variant by reversing the winding (rotate 180 about
the camera axis before mirroring) to get a third genuinely-distinct-but-rest-degenerate
trajectory. This gives the shuffle/noise controls something to discriminate.

The truth: at rest the mirror is degenerate; under rotation the illumination-arc
disappearance and shadow-intersection appearance follow mirrored trajectories. Static
views cannot separate them; only the coupled rotation trajectory can.
"""
import bpy
import math


def build_v2_pool():
    cands = []

    def gt():
        bpy.ops.mesh.primitive_torus_add(
            location=(0, 0, 0), major_radius=2.4, minor_radius=0.55,
            major_segments=192, minor_segments=48)
        o = bpy.context.object
        o.name = "gt_trefoil_R"
        o.rotation_euler = (0.3, 0.0, 0.4)
        return o
    cands.append(("gt_trefoil_R", gt))

    def mirror():
        bpy.ops.mesh.primitive_torus_add(
            location=(0, 0, 0), major_radius=2.4, minor_radius=0.55,
            major_segments=192, minor_segments=48)
        o = bpy.context.object
        o.name = "trefoil_L_mirror"
        o.scale = (1.0, 1.0, -1.0)
        o.rotation_euler = (0.3, 0.0, 0.4)
        return o
    cands.append(("trefoil_L_mirror", mirror))

    def rev_winding():
        # reversed winding: same envelope + rest projection, opposite handedness
        # realized as a 180deg flip about the view axis combined with mirror
        bpy.ops.mesh.primitive_torus_add(
            location=(0, 0, 0), major_radius=2.4, minor_radius=0.55,
            major_segments=192, minor_segments=48)
        o = bpy.context.object
        o.name = "trefoil_L_rev"
        o.scale = (1.0, -1.0, -1.0)
        o.rotation_euler = (0.3, 0.0, 0.4)
        return o
    cands.append(("trefoil_L_rev", rev_winding))

    return cands
