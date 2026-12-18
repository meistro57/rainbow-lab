import bpy, math, os
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "GPU"
try:
    p = bpy.context.preferences.addons["cycles"].preferences
    p.compute_device_type = "OPTIX"; p.get_devices()
    for d in p.devices: d.use = (d.type=="OPTIX")
except Exception as e: print("gpu warn", e)
sc.render.resolution_x=640; sc.render.resolution_y=360
sc.render.image_settings.file_format="PNG"
w = bpy.data.worlds.new("W"); sc.world=w
w.node_tree.nodes["Background"].inputs[0].default_value=(0,0,0,1)
bpy.ops.mesh.primitive_uv_sphere_add(location=(0,0,0), radius=2)
o = bpy.context.object
m = bpy.data.materials.new("M"); m.use_nodes=True
nodes = m.node_tree.nodes; links = m.node_tree.links
e = nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value=(1.0,0.0,0.0,1); e.inputs["Strength"].default_value=5.0
links.new(e.outputs["Emission"], nodes["Material Output"].inputs["Surface"])
o.data.materials.append(m)
cam = bpy.data.objects.new("C", bpy.data.cameras.new("C"))
cam.location=(0,-8,3); cam.rotation_euler=(math.radians(70),0,0)
sc.collection.objects.link(cam); sc.camera=cam
OUT="/home/dev/.openclaw/workspace/rainbow-projection/render"
sc.render.filepath=os.path.join(OUT,"probe_emit.png")
bpy.ops.render.render(write_still=True)
