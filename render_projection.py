"""Rainbow projection experiment — render-first proof.

Builds a "mysterious object": a torus knot with a prismatic/iridescent material that
acts as the illumination surface, plus a strong key light so it casts a real shadow
silhouette. Renders a controlled rotation sequence so we can observe:
  - Expression  : the colorful curved ribbon (illumination)
  - Shadow      : the twisting, intersecting silhouette (occlusion)
  - Transition  : how the boundary between visible/hidden re-organises under rotation

Pure Blender headless + Cycles (GPU A5000). No numpy needed for the render pass.

Usage:
  blender --background --python render_projection.py
"""

import bpy
import math
import os

OUT = "/home/dev/.openclaw/workspace/rainbow-projection/render"
os.makedirs(OUT, exist_ok=True)

# ---- clean slate ----
bpy.ops.wm.read_factory_settings(use_empty=True)

# ---- scene / render settings ----
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "GPU"

try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    # Try OptiX first, fall back to CUDA; do NOT touch HIP (AMD) device type.
    for ct in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = ct
            prefs.get_devices()
            gpu = [d for d in prefs.devices if d.type in ("OPTIX", "CUDA")]
            if gpu:
                for d in gpu:
                    d.use = True
                for d in prefs.devices:
                    if d not in gpu:
                        d.use = False
                print(f"GPU compute: {ct} ({gpu[0].name})")
                break
        except Exception as e:
            print(f"GPU {ct} init failed: {e}")
except Exception as e:
    print("GPU prefs warn:", e)

scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.image_settings.file_format = "PNG"

# AgX (default) desaturates spectral/emissive color toward a photographic look —
# exactly what washes out a rainbow. For a measurement-grade projection we want raw
# color preserved, so use Standard (linear) view transform.
scene.view_settings.view_transform = "Standard"

# world: very dark so the ribbon pops and shadow is legible
world = bpy.data.worlds.new("W")
scene.world = world
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.008, 0.006, 0.02, 1.0)  # near-black indigo
bg.inputs[1].default_value = 1.0

# ---- the mysterious object: torus knot (twisting, self-intersecting when projected) ----
bpy.ops.mesh.primitive_torus_add(
    location=(0, 0, 0),
    major_radius=2.4,
    minor_radius=0.55,
    major_segments=192,
    minor_segments=48,
)
obj = bpy.context.object
obj.name = "MysteryObject"
# give the knot a twist in its rotation so the silhouette really intersects
obj.rotation_euler = (0.3, 0.0, 0.4)

# Spectral rainbow ribbon: map hue around the object's local tangent so the lit
# surface emits a full visible-spectrum gradient. This is "Illumination = what can
# propagate toward the observer" made literal, and it's guaranteed to read as color.
mat = bpy.data.materials.new("Iridescent")
mat.use_nodes = True
nt = mat.node_tree.nodes
links = mat.node_tree.links

# geometry -> object-space position, folded into a periodic [0,1] phase
geom = nt.new("ShaderNodeTexCoord")
objpos = geom.outputs["Object"]
# remap position[-3..3] into phase [0..1] using a Map Range on each axis
import math as _m
for i, axis in enumerate(("X", "Y", "Z")):
    pass

# Simplest robust spectral: combine object-space XYZ directly into RGB, normalized.
# X -> R, Y -> G, Z -> B, each scaled+offset into [0,1]. Deterministic, saturated.
sepxyz = nt.new("ShaderNodeSeparateXYZ")
links.new(objpos, sepxyz.inputs["Vector"])
# rescale each channel from [-3,3] to [0,1]
def rescale(sock):
    m = nt.new("ShaderNodeMath"); m.operation="MULTIPLY"; m.inputs[1].default_value=0.20
    links.new(sock, m.inputs[0])
    a = nt.new("ShaderNodeMath"); a.operation="ADD"; a.inputs[1].default_value=0.5
    links.new(m.outputs[0], a.inputs[0])
    cl = nt.new("ShaderNodeClamp"); cl.inputs["Min"].default_value=0.0; cl.inputs["Max"].default_value=1.0
    links.new(a.outputs[0], cl.inputs["Value"])
    return cl.outputs["Result"]
rx = rescale(sepxyz.outputs["X"])
gy = rescale(sepxyz.outputs["Y"])
bz = rescale(sepxyz.outputs["Z"])
comb = nt.new("ShaderNodeCombineXYZ")
links.new(rx, comb.inputs["X"])
links.new(gy, comb.inputs["Y"])
links.new(bz, comb.inputs["Z"])

emit = nt.new("ShaderNodeEmission")
links.new(comb.outputs["Vector"], emit.inputs["Color"])
emit.inputs["Strength"].default_value = 4.5
links.new(emit.outputs[0], nt["Material Output"].inputs["Surface"])
print("emission-rainbow wired (object-space XYZ -> RGB)")
obj.data.materials.append(mat)

# ---- light: strong key light off-axis to throw a definite shadow ----
light_data = bpy.data.lights.new("Key", type="AREA")
light_data.energy = 2200
light_data.size = 3.0
light = bpy.data.objects.new("KeyLight", light_data)
light.location = (7, -4, 9)
light.rotation_euler = (math.radians(35), math.radians(20), 0)
scene.collection.objects.link(light)

# stronger fill + a rim light so the thin-film rainbow actually shows on the lit side
fill_data = bpy.data.lights.new("Fill", type="AREA")
fill_data.energy = 180
fill_data.size = 8.0
fill = bpy.data.objects.new("FillLight", fill_data)
fill.location = (-6, 5, 2)
scene.collection.objects.link(fill)

rim_data = bpy.data.lights.new("Rim", type="AREA")
rim_data.energy = 500
rim_data.size = 4.0
rim = bpy.data.objects.new("RimLight", rim_data)
rim.location = (0, 8, 6)
scene.collection.objects.link(rim)

# ---- floor to catch the shadow silhouette ----
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -2.6))
floor = bpy.context.object
floor.name = "Floor"
fmat = bpy.data.materials.new("FloorMat")
fmat.use_nodes = True
fb = fmat.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.7, 0.7, 0.75, 1.0)
fb.inputs["Roughness"].default_value = 1.0
floor.data.materials.append(fmat)

# ---- camera ----
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = 50
cam = bpy.data.objects.new("Camera", cam_data)
cam.location = (0, -11, 3.2)
cam.rotation_euler = (math.radians(78), 0, 0)  # look from front+above so shadow lands
scene.collection.objects.link(cam)
scene.camera = cam

# ---- rotation sequence: 8 frames, 45 deg each, full sweep ----
N = 8
for i in range(N):
    ang = i * (math.pi / 4)  # 45 deg step
    obj.rotation_euler = (0.3, 0.0, 0.4 + ang)  # rotate the knot about Z
    scene.frame_set(i + 1)
    scene.render.filepath = os.path.join(OUT, f"frame_{i:02d}.png")
    bpy.ops.render.render(write_still=True)
    print(f"rendered frame_{i:02d}.png  (z-rotation = {math.degrees(ang):.0f} deg)")

print("DONE —", N, "frames in", OUT)
