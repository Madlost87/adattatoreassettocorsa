"""Immagini per la tavola e il video della leva v3. Non salva il file .blend.

    blender -b hardware/blender/asnuovagen_v3.blend --python hardware/blender/scripts/render_tavola_v3.py -- cartella modo [campioni]

modo:
  viste   -> fronte.png, lato.png, sopra.png (ortogonali, sfondo trasparente) + viste.json (scala e posizione degli assi)
  iso     -> iso.png e retro.png (prospettive dal lato mano e da dietro a destra, sfondo trasparente)
  video   -> video/0000.png ... (1280x720) + video.json (cosa succede in ogni fotogramma)
  prova   -> un solo fotogramma del video, per i tempi

Direzioni: X a destra di chi guida, Y in avanti (via dalla mano), Z in alto; il modello e' in metri.
"""
import bpy, math, os, sys, json, time
from mathutils import Vector

av = sys.argv[sys.argv.index('--') + 1:]
OUT, MODO = av[0], av[1]
CAMP = int(av[2]) if len(av) > 2 else 64
os.makedirs(OUT, exist_ok=True)
D, sc = bpy.data, bpy.context.scene
fre, acc = D.objects['Fre_Rotazione'], D.objects['Acc_Rotazione']

# ---------------------------------------------------------------- GPU, se c'e'
try:
    pr = bpy.context.preferences.addons['cycles'].preferences
    for t in ('OPTIX', 'CUDA'):
        try:
            pr.compute_device_type = t; pr.get_devices()
            if any(d.type == t for d in pr.devices):
                for d in pr.devices: d.use = d.type == t
                sc.cycles.device = 'GPU'; print('GPU', t); break
        except TypeError: pass
except Exception as e: print('niente GPU', e)


# ---------------------------------------------------------------- materiali
def mat(n, rgb, rough=0.45, metal=0.0):
    m = D.materials.new('Tav_' + n)
    b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    return m


NERO, GOMMA = mat('nero', (0.015, 0.015, 0.018), 0.35), mat('gomma', (0.02, 0.02, 0.022), 0.8)
ACCIAIO, CHIARO = mat('acciaio', (0.62, 0.63, 0.65), 0.25, 1.0), mat('chiaro', (0.55, 0.57, 0.6), 0.45)
ROSSO = mat('rosso', (0.75, 0.03, 0.02), 0.3)
BOT = {'Acc_Bottone1': mat('giallo', (0.95, 0.6, 0.05), 0.3), 'Acc_Bottone2': mat('viola', (0.42, 0.1, 0.75), 0.3)}   # come nel cablaggio
for n, m in BOT.items():
    b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); m['bsdf'] = b.name
    b.inputs['Emission Color'].default_value = b.inputs['Base Color'].default_value


def scelta(o):
    if o.name in BOT: return BOT[o.name]
    if o.name.endswith('_Molla'): return ROSSO
    if o.name == 'Base_Pad': return GOMMA
    if o.name.endswith(('_Amm_Corpo', '_Potenziometro')): return NERO
    if o.get('acquisto'): return ACCIAIO
    return CHIARO


vis = []
for o in D.objects:
    if o.type != 'MESH': continue
    if not o.visible_get(): o.hide_render = True; continue
    if not o.data.materials or o.data.materials[0] is None:
        o.data.materials.clear(); o.data.materials.append(scelta(o))
    elif o.name in BOT: o.data.materials[0] = BOT[o.name]
    o.hide_render = False; vis.append(o)


def bagliore(n, k):
    m = BOT[n]; m.node_tree.nodes[m['bsdf']].inputs['Emission Strength'].default_value = 6.0 * k


def posa(freno, gas):
    fre.rotation_euler.x = math.radians(-freno); acc.rotation_euler.y = math.radians(gas); bpy.context.view_layer.update()


def ingombro():
    bpy.context.view_layer.update()
    P = [o.matrix_world @ Vector(c) for o in vis for c in o.bound_box]
    return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])


posa(0, 0); MN, MX = ingombro(); C = (MN + MX) / 2

# ---------------------------------------------------------------- luci e resa
for o in D.objects:
    if o.type == 'LIGHT': o.hide_render = True
sc.world = D.worlds.new('Tav')
next(x for x in sc.world.node_tree.nodes if x.type == 'BACKGROUND').inputs[0].default_value = (0.07, 0.08, 0.1, 1)
sc.render.engine = 'CYCLES'; sc.cycles.samples = CAMP; sc.cycles.use_denoising = True
sc.render.use_persistent_data = True                                   # la scena resta in memoria fra un fotogramma e l'altro
if sc.cycles.device == 'GPU':
    try: sc.cycles.denoiser = 'OPTIX'                                   # anche il denoise sulla GPU
    except TypeError: pass
    try: sc.cycles.denoising_use_gpu = True
    except AttributeError: pass
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError: pass
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
cd = D.cameras.new('Tav'); cam = D.objects.new('Tav', cd); sc.collection.objects.link(cam); sc.camera = cam
cd.clip_start = 0.005; cd.clip_end = 20
LUCI = []


def luce(d, e, s, col=(1, 1, 1)):
    l = D.lights.new('L', 'AREA'); l.energy = e; l.size = s; l.color = col; o = D.objects.new('L', l)
    d = Vector(d).normalized(); o.location = C + d * 0.9; o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    sc.collection.objects.link(o); LUCI.append(o); return o


def scatta(path, rx, ry):
    sc.render.resolution_x, sc.render.resolution_y = rx, ry; sc.render.filepath = path
    t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', os.path.basename(path), f'{time.time() - t:.1f} s')


if MODO == 'viste':
    sc.render.film_transparent = True
    luce((-0.6, -1.0, 0.9), 13, 0.6, (1, 0.96, 0.9)); luce((0.9, 0.3, 0.6), 6, 0.8, (0.85, 0.92, 1)); luce((0.2, 1.0, 0.4), 6, 0.8)
    PPM = 8.0                                                        # pixel per mm del modello
    cd.type = 'ORTHO'; M = 6.0                                       # margine in mm
    # nome: direzione di sguardo, asse orizzontale del foglio, asse verticale del foglio (in coordinate modello)
    VISTE = {'fronte': ((0, 1, 0), (1, 0, 0), (0, 0, 1)),           # da chi guida
             'lato': ((1, 0, 0), (0, -1, 0), (0, 0, 1)),            # da sinistra (metodo europeo: va a destra del fronte)
             'sopra': ((0, 0, -1), (1, 0, 0), (0, 1, 0))}           # dall'alto (metodo europeo: va sotto il fronte)
    info = {'ppm': PPM, 'viste': {}}
    for n, (d, u, v) in VISTE.items():
        d, u, v = Vector(d), Vector(u), Vector(v)
        lu = [p.dot(u) * 1000 for p in (MN, MX)]; lv = [p.dot(v) * 1000 for p in (MN, MX)]
        u0, u1, v0, v1 = min(lu) - M, max(lu) + M, min(lv) - M, max(lv) + M
        rx, ry = round((u1 - u0) * PPM), round((v1 - v0) * PPM)
        cd.ortho_scale = max(rx, ry) / PPM / 1000
        cen = (u * ((u0 + u1) / 2) + v * ((v0 + v1) / 2)) / 1000
        cam.location = C - d * 1.0 + u * (cen.dot(u) - C.dot(u)) + v * (cen.dot(v) - C.dot(v))
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler() if n != 'sopra' else (0, 0, 0)
        bpy.context.view_layer.update()
        R = cam.matrix_world.to_3x3()
        assert (R.col[0] - u).length < 1e-6 and (R.col[1] - v).length < 1e-6, (n, R.col[0], R.col[1])
        scatta(os.path.join(OUT, n + '.png'), rx, ry)
        info['viste'][n] = {'px': [rx, ry], 'u': list(u), 'v': list(v), 'u0': u0, 'v1': v1}
    info['ingombro_mm'] = [[round(x * 1000, 2) for x in MN], [round(x * 1000, 2) for x in MX]]
    info['asse_freno'] = list(fre.matrix_world.translation * 1000); info['asse_gas'] = list(acc.matrix_world.translation * 1000)
    for n in ('Base', 'Leva', 'Manopola'):
        o = D.objects[n]; P = [o.matrix_world @ Vector(c) for c in o.bound_box]
        info[n] = [[round(min(p[i] for p in P) * 1000, 1) for i in range(3)], [round(max(p[i] for p in P) * 1000, 1) for i in range(3)]]
    json.dump(info, open(os.path.join(OUT, 'viste.json'), 'w'), indent=1)

if MODO in ('iso', 'video', 'prova'):
    luce((-0.55, -0.8, 0.75), 13, 0.5, (1, 0.95, 0.88)); luce((0.9, -0.1, 0.35), 5, 0.6, (0.78, 0.88, 1)); luce((0.2, 0.9, 0.6), 9, 0.5)
    cd.type = 'PERSP'; cd.lens = 50; L = (MX - MN).length

    def inquadra(az, el, k, su=0.0):
        d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)),
                    math.sin(math.radians(el))))
        t = C + Vector((0, 0, su)); cam.location = t + d * L * k; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        if 'Fondale' in D.objects: D.objects['Fondale'].rotation_euler.z = math.atan2(-d.y, -d.x) - math.pi / 2; D.objects['Fondale'].location = (C.x, C.y, 0)

if MODO == 'iso':
    sc.render.film_transparent = True
    inquadra(-38, 24, 1.6); scatta(os.path.join(OUT, 'iso.png'), 2000, 2000)
    inquadra(127, 22, 1.6); scatta(os.path.join(OUT, 'retro.png'), 2000, 2000)

if MODO in ('video', 'prova'):
    sc.render.film_transparent = False
    next(x for x in sc.world.node_tree.nodes if x.type == 'BACKGROUND').inputs[0].default_value = (0.2, 0.22, 0.25, 1)
    # fondale curvo chiaro, come nelle altre immagini della v3
    f = D.meshes.new('Fondale'); r, n, w = 0.35, 24, 3.0
    prof = [(-3.0, 0.0), (0.45, 0.0)] + [(0.45 + r * math.sin(a), r - r * math.cos(a)) for a in (math.pi / 2 * i / n for i in range(1, n + 1))] + [(0.45 + r, 3.0)]
    f.from_pydata([(x, y, z + MN.z) for y, z in prof for x in (-w, w)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)])
    f.shade_smooth(); fo = D.objects.new('Fondale', f); f.materials.append(mat('fondale', (0.42, 0.44, 0.47), 0.6)); sc.collection.objects.link(fo)
    sc.cycles.use_adaptive_sampling = True
    FPS = 25

    def liscia(t):                                                    # 0 -> 1 -> 0 dolce, t in [0, 1]
        return (1 - math.cos(2 * math.pi * min(max(t, 0), 1))) / 2

    # (inizio s, fine s, didascalia, funzione t -> freno, gas, bottone1, bottone2)
    SCENE = [(0.0, 1.0, 'Leva v3', lambda t: (0, 0, 0, 0)),
             (1.0, 3.6, 'Freno: spingi la leva in avanti, 0–30°', lambda t: (30 * liscia(t), 0, 0, 0)),
             (3.6, 6.2, 'Gas: ruota la manopola, 0–40°', lambda t: (0, 40 * liscia(t), 0, 0)),
             (6.2, 7.6, 'Due pulsanti', lambda t: (0, 0, liscia(min(t * 2, 1)), liscia(max(t * 2 - 1, 0)))),
             (7.6, 10.4, 'Freno e gas insieme', lambda t: (30 * liscia(t), 40 * liscia(min(t * 1.25, 1)), 0, 0))]
    TOT = round(SCENE[-1][1] * FPS)
    os.makedirs(os.path.join(OUT, 'video'), exist_ok=True)
    meta = []
    quali = [int(TOT * 0.2)] if MODO == 'prova' else range(TOT)
    for i in quali:
        s = i / FPS; a, b, txt, fn = next(x for x in SCENE if x[0] <= s < x[1]) if s < SCENE[-1][1] else SCENE[-1]
        fr, ga, b1, b2 = fn((s - a) / (b - a)); meta.append({'i': i, 'testo': txt, 'freno': round(fr, 2), 'gas': round(ga, 2), 'b1': round(b1, 3), 'b2': round(b2, 3)})
        p = os.path.join(OUT, 'video', f'{i:04d}.png')
        if MODO == 'video' and os.path.exists(p): continue          # riprende da dove era rimasto
        posa(fr, ga); bagliore('Acc_Bottone1', b1); bagliore('Acc_Bottone2', b2)
        inquadra(-40 + 16 * s / SCENE[-1][1], 16, 2.3, 0.012)        # giro lento della camera
        sc.render.image_settings.color_mode = 'RGB'; scatta(p, 1280, 720)
    json.dump({'fps': FPS, 'fotogrammi': meta}, open(os.path.join(OUT, 'video.json'), 'w'), indent=0)
