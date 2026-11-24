"""Render di anteprima Workbench da più viste.

Uso: blender -b hardware/blender/asnuovagen.blend --python hardware/blender/scripts/preview.py -- [cartella_output] [viste,separate,da,virgola]
"""
import bpy, mathutils, sys, os

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = argv[0] if argv else os.path.join(os.path.dirname(bpy.data.filepath), "preview")
wanted = argv[1].split(",") if len(argv) > 1 else None
os.makedirs(out, exist_ok=True)

sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'RANDOM'
sc.display.shading.show_cavity = True
sc.render.resolution_x = sc.render.resolution_y = 900

# Nasconde cutter booleani e oggetti non visibili nel viewport
for o in bpy.data.objects:
    if o.display_type in ('BOUNDS', 'WIRE') or o.hide_get():
        o.hide_render = True

cam_data = bpy.data.cameras.new('_preview_cam')
cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('_preview_cam', cam_data)
sc.collection.objects.link(cam)
sc.camera = cam

# Inquadra l'ingombro degli oggetti visibili
pts = [o.matrix_world @ mathutils.Vector(c) for o in bpy.data.objects
       if o.type == 'MESH' and not o.hide_render for c in o.bound_box]
mn = mathutils.Vector([min(p[i] for p in pts) for i in range(3)])
mx = mathutils.Vector([max(p[i] for p in pts) for i in range(3)])
target = (mn + mx) / 2
cam_data.ortho_scale = max(mx - mn) * 1.25

views = {'iso': (1, -1, 0.7), 'iso2': (-1, 1, 0.6), 'front': (0, -1, 0),
         'side': (1, 0, 0), 'top': (0, 0, 1)}
for name, d in views.items():
    if wanted and name not in wanted:
        continue
    d = mathutils.Vector(d).normalized()
    cam.location = target + d * 2.0
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(out, f"{name}.png")
    bpy.ops.render.render(write_still=True)
    print("PREVIEW", sc.render.filepath)
