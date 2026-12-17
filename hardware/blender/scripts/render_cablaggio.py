"""Immagini dello schema di cablaggio in hardware/cablaggio/ (dopo build_cablaggio.py).

    blender -b hardware/blender/cablaggio.blend --python hardware/blender/scripts/render_cablaggio.py
"""
import bpy, os

QUI = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(QUI, '..', '..', 'cablaggio'))
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
pr = bpy.context.preferences.addons['cycles'].preferences
for tipo in ('OPTIX', 'CUDA'):
    try:
        pr.compute_device_type = tipo; pr.get_devices()
        if any(d.type == tipo for d in pr.devices):
            for d in pr.devices: d.use = d.type == tipo
            sc.cycles.device = 'GPU'; break
    except TypeError: pass
sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.render.use_persistent_data = True
sc.render.resolution_x = sc.render.resolution_y = 1300; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = 'Standard'
for cam, nome in (('Vista 1 dall alto', 'schema_dall_alto'), ('Vista 2 insieme', 'schema_insieme'), ('Vista 3 scheda', 'schema_scheda')):
    sc.camera = bpy.data.objects[cam]
    sc.render.filepath = os.path.join(OUT, nome + '.png')
    bpy.ops.render.render(write_still=True)
