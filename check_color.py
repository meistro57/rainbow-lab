import bpy
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
print("view_transform:", sc.view_settings.view_transform)
print("look:", sc.view_settings.look)
print("exposure:", sc.view_settings.exposure)
print("gamma:", sc.view_settings.gamma)
print("display_device:", sc.display_settings.display_device)
print("render.engine:", sc.render.engine)
# list available view transforms
print("available transforms:", [v for v in dir(sc.view_settings)])
