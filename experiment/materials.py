"""Decoupled emission material — view-space (Window) rainbow.

Eli's v2.2 decoupled variant. The goal: break the object-space coupling so that
illumination (color) and occlusion (shadow) become INDEPENDENT channels.

Object-space emission (our v2.0/2.1 baseline) defines color by the object's own XYZ,
so illumination is slaved to geometry. The decoupled variant instead drives color by
SCREEN position (Window coordinates from ShaderNodeTexCoord), so the rainbow is a
function of WHERE THE OBJECT LANDS ON SCREEN, not what the object is.

Mechanically this means: two different shapes, placed to occupy overlapping screen
regions, will receive overlapping color fields -> matched illumination trajectories,
while their occlusion (shadow/shape) can still differ. That is the missing lever.

This module provides apply_rainbow_material_viewspace(obj) to replace the object-space
version in the harness.
"""
import bpy


def apply_rainbow_material_viewspace(obj):
    """Rainbow emission keyed to screen position (Window), decoupled from object space."""
    mat = bpy.data.materials.new("IridescentView")
    mat.use_nodes = True
    nt = mat.node_tree.nodes
    links = mat.node_tree.links

    tex = nt.new("ShaderNodeTexCoord")

    # Window coords: [0,1] across the rendered frame in X/Y
    sep = nt.new("ShaderNodeSeparateXYZ")
    links.new(tex.outputs["Window"], sep.inputs["Vector"])

    def rescale(sock):
        # map screen 0..1 -> emissive 0..1 with a phase so different screen regions
        # map to different hues
        m = nt.new("ShaderNodeMath"); m.operation = "MULTIPLY"; m.inputs[1].default_value = 1.0
        links.new(sock, m.inputs[0])
        cl = nt.new("ShaderNodeClamp"); cl.inputs["Min"].default_value = 0.0; cl.inputs["Max"].default_value = 1.0
        links.new(m.outputs[0], cl.inputs["Value"])
        return cl.outputs["Result"]

    rx = rescale(sep.outputs["X"])
    gy = rescale(sep.outputs["Y"])
    # Z of window is near/far; fold into blue by combining X and Y
    comb = nt.new("ShaderNodeCombineXYZ")
    links.new(rx, comb.inputs["X"])
    links.new(gy, comb.inputs["Y"])
    # blue = 1 - x (so front/back-facing screen edges differ)
    oneminus = nt.new("ShaderNodeMath"); oneminus.operation = "SUBTRACT"
    oneminus.inputs[0].default_value = 1.0
    links.new(rx, oneminus.inputs[1])
    links.new(oneminus.outputs[0], comb.inputs["Z"])

    emit = nt.new("ShaderNodeEmission")
    links.new(comb.outputs["Vector"], emit.inputs["Color"])
    emit.inputs["Strength"].default_value = 4.5
    links.new(emit.outputs[0], nt["Material Output"].inputs["Surface"])
    obj.data.materials.append(mat)
    return mat
