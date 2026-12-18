"""Candidate geometry definitions for the rainbow-projection falsification experiment.

Each candidate is a Blender mesh primitive built via bpy.ops, named, and given a
deterministic rotation. All candidates are chosen so their FIRST-angle projection
(illuminated silhouette) is deliberately ambiguous — they look similar from the
front but differ structurally.

The "ground truth" mystery object is one of these; the others are distractors.
"""
import bpy
import math


def _scene():
    return bpy.context.scene


def build_candidates():
    """Return a list of (name, builder_fn). Each builder creates and returns the mesh object."""
    candidates = []

    def torus_knot():
        bpy.ops.mesh.primitive_torus_add(
            location=(0, 0, 0), major_radius=2.4, minor_radius=0.55,
            major_segments=192, minor_segments=48)
        o = bpy.context.object
        o.name = "torus_knot"
        o.rotation_euler = (0.3, 0.0, 0.4)
        return o
    candidates.append(("torus_knot", torus_knot))

    def flat_torus():
        bpy.ops.mesh.primitive_torus_add(
            location=(0, 0, 0), major_radius=2.4, minor_radius=0.55,
            major_segments=192, minor_segments=48)
        o = bpy.context.object
        o.name = "flat_torus"
        o.rotation_euler = (0.0, 0.0, 0.0)  # no twist — similar front blob, but no crossing
        return o
    candidates.append(("flat_torus", flat_torus))

    def double_loop():
        # two tori offset to create an intersecting double-loop silhouette
        bpy.ops.mesh.primitive_torus_add(
            location=(-0.6, 0, 0), major_radius=2.0, minor_radius=0.5,
            major_segments=128, minor_segments=40)
        o = bpy.context.object
        bpy.ops.mesh.primitive_torus_add(
            location=(0.6, 0, 0), major_radius=2.0, minor_radius=0.5,
            major_segments=128, minor_segments=40)
        o2 = bpy.context.object
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True); o2.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.join()
        joined = bpy.context.object
        joined.name = "double_loop"
        joined.rotation_euler = (0.3, 0.0, 0.4)
        return joined
    candidates.append(("double_loop", double_loop))

    def sphere_bulge():
        # a sphere scaled into a fat ring-ish blob — same outer silhouette, no hole detail
        bpy.ops.mesh.primitive_uv_sphere_add(location=(0, 0, 0), radius=2.2, segments=96, ring_count=64)
        o = bpy.context.object
        o.name = "sphere_bulge"
        o.scale = (1.0, 0.8, 1.0)
        o.rotation_euler = (0.3, 0.0, 0.4)
        return o
    candidates.append(("sphere_bulge", sphere_bulge))

    def ellipse_ring():
        # elliptical torus: same ring silhouette, different cross-section distribution
        bpy.ops.mesh.primitive_torus_add(
            location=(0, 0, 0), major_radius=2.4, minor_radius=0.5,
            major_segments=192, minor_segments=48)
        o = bpy.context.object
        o.name = "ellipse_ring"
        o.scale = (1.3, 0.7, 1.0)
        o.rotation_euler = (0.3, 0.0, 0.4)
        return o
    candidates.append(("ellipse_ring", ellipse_ring))

    return candidates
