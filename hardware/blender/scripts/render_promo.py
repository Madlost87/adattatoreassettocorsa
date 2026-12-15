"""Immagini di presentazione della leva v2 (hardware/immagini/). Non salva il file .blend.

    blender -b hardware/blender/asnuovagen_v2.blend --python hardware/blender/scripts/render_promo.py -- [cartella] [campioni] [viste]

Con la vista "movimento" scrive i fotogrammi PNG in cartella/movimento/ (da unire in una GIF).
"""
import bpy, math, os, sys
from mathutils import Vector

av = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
D, sc = bpy.data, bpy.context.scene
OUT = av[0] if av else os.path.join(os.path.dirname(D.filepath), '..', 'immagini')
CAMP = int(av[1]) if len(av) > 1 else 160
SOLO = av[2].split(',') if len(av) > 2 else None
os.makedirs(OUT, exist_ok=True)


def mat(n, rgb, rough=0.45, metal=0.0):
    m = D.materials.new('Promo_' + n); m.use_nodes = True
    b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m


GRAFITE, ARANCIO = mat('grafite', (0.035, 0.04, 0.048), 0.42), mat('arancio', (0.9, 0.17, 0.015), 0.38)
CHIARO, ACCIAIO = mat('chiaro', (0.5, 0.52, 0.55), 0.45), mat('acciaio', (0.62, 0.63, 0.65), 0.24, 1.0)
NERO, GOMMA = mat('nero', (0.012, 0.012, 0.014), 0.3), mat('gomma', (0.02, 0.02, 0.02), 0.8)
GIALLO, VIOLA, ROSSO = mat('giallo', (0.95, 0.55, 0.0), 0.25), mat('viola', (0.33, 0.04, 0.55), 0.25), mat('rosso', (0.75, 0.02, 0.02), 0.3)


def scelta(n):
    if n in ('Acc_Manopola', 'Acc_SquadraBottone'): return ARANCIO
    if n in ('Fre_Braccio', 'Acc_Supporto', 'Base_Telaio'): return GRAFITE
    if n == 'Base_Pad': return GOMMA
    if n.endswith('_Molla'): return ROSSO
    if n == 'Acc_Bottone1': return GIALLO                                    # come nello schema di cablaggio
    if n == 'Acc_Bottone2': return VIOLA
    if n.endswith('_Corpo'): return NERO
    return ACCIAIO if D.objects[n].get('acquisto') else CHIARO


vis = []
for o in D.objects:
    if o.type != 'MESH': continue
    if o.name.startswith(('Rif_', 'CUT_')) or o.hide_get() or not o.visible_get(): o.hide_render = True; continue
    o.data.materials.clear(); o.data.materials.append(scelta(o.name)); o.hide_render = False; vis.append(o)
    for p in o.data.polygons: p.material_index = 0


def ingombro():
    bpy.context.view_layer.update()
    P = [o.matrix_world @ Vector(c) for o in vis for c in o.bound_box]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])


def posa(freno, gas):
    D.objects['Fre_Rotazione'].rotation_euler.x = math.radians(-freno)
    D.objects['Acc_Rotazione'].rotation_euler.y = math.radians(gas)


posa(0, 0); mn, mx = ingombro(); c = (mn + mx) / 2; L = (mx - mn).length
print('INGOMBRO', [round(v * 1000) for v in mn], [round(v * 1000) for v in mx], len(vis))
# fondale curvo
f = bpy.data.meshes.new('Fondale'); r, n, w = 0.5, 24, 4.0
prof = [(-3.0, 0.0), (0.9, 0.0)] + [(0.9 + r * math.sin(a), r - r * math.cos(a)) for a in (math.pi / 2 * i / n for i in range(1, n + 1))] + [(0.9 + r, 3.0)]
f.from_pydata([(x, y, z + mn.z) for y, z in prof for x in (-w, w)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)])
f.shade_smooth(); fo = D.objects.new('Fondale', f); f.materials.append(mat('fondale', (0.16, 0.18, 0.21), 0.6)); sc.collection.objects.link(fo)
for o in D.objects:
    if o.type == 'LIGHT': o.hide_render = True
for p, e, s, col in (((-0.45, -0.5, 0.6), 11, 0.35, (1, .95, .88)), ((0.65, -0.2, 0.3), 5, 0.4, (.75, .87, 1)), ((0.15, 0.6, 0.5), 13, 0.3, (1, 1, 1))):
    l = D.lights.new('L', 'AREA'); l.energy = e; l.size = s; l.color = col; o = D.objects.new('L', l); o.location = c + Vector(p)
    o.rotation_euler = (-Vector(p)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(o)
sc.world = D.worlds.new('Promo'); sc.world.use_nodes = True
next(x for x in sc.world.node_tree.nodes if x.type == 'BACKGROUND').inputs[0].default_value = (0.07, 0.08, 0.1, 1)
sc.render.engine = 'CYCLES'; sc.cycles.samples = CAMP; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.render.film_transparent = False; sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
cd = D.cameras.new('Promo'); cam = D.objects.new('Promo', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 0.01; cd.clip_end = 20
def inquadra(d, lente, k, su=0.0):
    """Camera lungo d, a k volte l'ingombro; il fondale gira con lei. su = centro piu' in alto (m)."""
    d = Vector(d).normalized(); t = c + Vector((0, 0, su)); cd.lens = lente; cam.location = t + d * L * k
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    fo.rotation_euler.z = math.atan2(-d.y, -d.x) - math.pi / 2


def scatta(path, rx, ry):
    sc.render.resolution_x, sc.render.resolution_y = rx, ry; sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


for n, d, rx, ry, k in (('leva_v2', (-0.75, -1.0, 0.42), 1600, 1000, 2.5), ('leva_v2_retro', (0.95, 0.75, 0.4), 1600, 1000, 2.65)):
    if SOLO and n not in SOLO: continue
    posa(0, 0); inquadra(d, 70, k); scatta(os.path.join(OUT, n + '.jpg'), rx, ry); print('RENDER', n)

if SOLO and 'movimento' in SOLO:
    sc.render.image_settings.file_format = 'PNG'; os.makedirs(os.path.join(OUT, 'movimento'), exist_ok=True)
    inquadra((-1.0, -0.8, 0.3), 70, 2.5, 0.008)
    onda = lambda i, n: (1 - math.cos(2 * math.pi * i / n)) / 2          # 0 -> 1 -> 0
    N = 18
    for i in range(2 * N):
        if os.path.exists(os.path.join(OUT, 'movimento', f'{i:03d}.png')): continue      # riprende da dove era rimasto
        posa(0, 40 * onda(i, N)) if i < N else posa(30 * onda(i - N, N), 0)
        scatta(os.path.join(OUT, 'movimento', f'{i:03d}.png'), 720, 600)
    print('RENDER movimento', 2 * N)
