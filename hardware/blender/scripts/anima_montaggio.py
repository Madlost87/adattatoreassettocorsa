"""Animazione: montaggio in sequenza + prova funzionale (accelerata, frenata, scalata, marcia su).

Si lancia sul file di progetto, che NON viene modificato: lo script salva subito una copia (animazione.blend) e lavora
solo su quella. Uso:
    blender -b asnuovagen.blend --python scripts/anima_montaggio.py            # crea animazione.blend
    blender -b asnuovagen.blend --python scripts/anima_montaggio.py -- render  # ... e renderizza l'MP4
    blender -b asnuovagen.blend --python scripts/anima_montaggio.py -- render alta   # EEVEE 1080p
Tasti: tasto 1 (barra sul dorso) = scala giu', tasto 2 (bottone sulla spondina) = marcia su,
tasto 3 (squadretta sulla manopola, in prova come alternativa alla barra).
"""
import bpy, math, os, sys
from mathutils import Vector, Matrix

D = bpy.data
MM = 0.001
QUI = os.path.dirname(os.path.abspath(bpy.data.filepath))
FILE_ANIM = os.path.join(QUI, 'animazione.blend')
VIDEO = os.path.join(QUI, '..', 'animazione')
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ALTA = 'alta' in ARGS

bpy.ops.wm.save_as_mainfile(filepath=FILE_ANIM)          # da qui in poi si lavora solo sulla copia
sc = bpy.context.scene
FPS = 24
sc.render.fps = FPS

fre = D.objects['Fre_Rotazione']; acc = D.objects['Acc_Rotazione']
fre.rotation_euler = (0, 0, 0); acc.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update()

PEZZI = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith('CUT_')
         and not any(c.name in ('Archivio', 'CUT') for c in o.users_collection)]
for o in PEZZI:
    o.animation_data_clear()

# ------------------------------------------------------------------ ordine di montaggio
# (pezzi, direzione da cui arrivano; 'auto' = verso l'esterno dal centro, sull'asse dominante)
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
SEQ = [
    (['Base_Piastra'], -Z),
    (['Base_Culla'], Z),
    (['Fre_Cuscinetto_DX'], X), (['Fre_Cuscinetto_SX'], -X),
    (['Base_PadRiposo', 'Base_PadFinecorsa'], Z),
    (['Fre_Braccio'], Z),
    (['Fre_Distanziale_DX_int', 'Fre_Distanziale_DX_est'], X), (['Fre_Distanziale_SX_int', 'Fre_Distanziale_SX_est'], -X),
    (['Fre_Perno', 'Fre_TestaVite'], X),
    (['Fre_Rondella_SX'], -X), (['Fre_Dado_SX'], -X),
    (['Base_SupportoPot_Freno'], 'auto'), (['Fre_Giunto'], 'auto'), (['Fre_Potenziometro'], 'auto'), (['Fre_DadoPot'], 'auto'),
    (['Base_TorrettaAmm'], Z), (['Fre_AttaccoAmm_DX'], X), (['Fre_VitePerno'], X),
    (['Fre_Amm_Stelo', 'Fre_Amm_Corpo', 'Fre_Amm_Molla'], X),
    (['Acc_Supporto'], Z),
    (['Acc_Cuscinetto_A'], -Y), (['Acc_Cuscinetto_B'], Y),
    (['Acc_Tamburo'], Z),
    (['Acc_Giunto'], Y), (['Acc_Potenziometro'], Y), (['Acc_DadoPot'], Y),
    (['Acc_Distanziale_A'], -Y), (['Acc_Adattatore'], -Y),
    (['Acc_Albero', 'Acc_TestaVite'], -Y),
    (['Acc_Distanziale_B'], Y), (['Acc_DadoPosteriore'], Y),
    (['Acc_Torretta'], Z), (['Fre_ViteBlocco'], X),
    (['Acc_Bottone'], Y), (['Acc_Barra'], Z), (['Acc_PernoBarra'], -X),
    (['Acc_Manopola'], -Y), (['Acc_Manovella'], -Z), (['Acc_VitiManopola'], -Z), (['Acc_ViteManovella'], Z), (['Acc_Bottone2'], X),
    (['Acc_Amm_Stelo', 'Acc_Amm_Corpo', 'Acc_Amm_Molla'], X),
    (['Acc_SquadraBottone'], X), (['Acc_VitiSquadra'], -X), (['Acc_Bottone3'], Z),
]
nomi = {n for g, _ in SEQ for n in g}
extra = [o.name for o in PEZZI if o.name not in nomi]
if extra:
    print('pezzi non in sequenza (messi in fondo):', extra)
    SEQ += [([n], 'auto') for n in extra]
SEQ = [([n for n in g if D.objects.get(n)], d) for g, d in SEQ]
SEQ = [(g, d) for g, d in SEQ if g]


def centro(o):
    vs = [o.matrix_world @ v.co for v in o.data.vertices]
    return sum(vs, Vector()) / len(vs)


tutti = [o.matrix_world @ v.co for o in PEZZI for v in o.data.vertices]
lo = Vector([min(v[k] for v in tutti) for k in range(3)]); hi = Vector([max(v[k] for v in tutti) for k in range(3)])
CENTRO = (lo + hi) / 2
DIAG = (hi - lo).length

# ------------------------------------------------------------------ colori (Workbench: colore dell'oggetto)
# i colori sono gia' negli oggetti (o.color, assegnato da build_meccanica.put)


def key(o, path, f, idx=-1):
    o.keyframe_insert(data_path=path, frame=f, index=idx)


ACC_CORSA, FRE_CORSA, BAR_STOP = 40.0, 30.0, 9.5
CER = Vector((0, 32.5, 28.0)) * MM
# barra sul dorso: perno alla cerniera, figlio del braccio
bar = D.objects['Acc_Barra']
piv = D.objects.new('Barra_Cerniera', None); sc.collection.objects.link(piv)
piv.parent = fre; piv.matrix_world = Matrix.Translation(CER)
mw = bar.matrix_world.copy(); bar.parent = piv; bar.matrix_world = mw
bpy.context.view_layer.update()

# (calcolata a riposo, prima dei keyframe di montaggio che spostano i pezzi)
PY, PZ = fre.location.y / MM, fre.location.z / MM

# (ammortizzatori: stelo, corpo e molla seguono da soli con i vincoli messi da build_meccanica.py)

# ------------------------------------------------------------------ montaggio
F0, PASSO, VOLO = 12, 9, 16          # inizio, intervallo fra un passo e l'altro, durata del volo (fotogrammi)
DIST = 0.12                          # m di distanza da cui arrivano i pezzi
f = F0
for g, d in SEQ:
    for n in g:
        o = D.objects[n]
        dd = d
        if isinstance(d, str):
            v = centro(o) - CENTRO
            k = max(range(3), key=lambda i: abs(v[i]))
            dd = Vector([0, 0, 0]); dd[k] = 1 if v[k] >= 0 else -1
        lunga = DIST * (1.6 if n in ('Acc_Albero', 'Acc_TestaVite', 'Fre_Perno', 'Fre_TestaVite') else 1.0)
        loc0 = o.location.copy(); mw0 = o.matrix_world.copy()
        o.matrix_world = Matrix.Translation(dd * lunga) @ mw0
        o.hide_render = True; o.hide_viewport = False
        key(o, 'hide_render', 0); key(o, 'hide_render', f - 1)
        o.hide_render = False; key(o, 'hide_render', f)
        key(o, 'location', f)
        o.location = loc0; key(o, 'location', f + VOLO)
    f += PASSO
F_MONTATO = f + VOLO

# ------------------------------------------------------------------ prova funzionale


GIALLO = (1.0, 0.85, 0.1, 1)


def lampo(o, f1, f2):
    c0 = tuple(o.color)
    o.color = c0; key(o, 'color', f1 - 1); key(o, 'color', f2 + 1)
    o.color = GIALLO; key(o, 'color', f1); key(o, 'color', f2)
    o.color = c0


SEZ = []                                     # (titolo, inizio, fine)
f = F_MONTATO + 24
# accelerata
acc.rotation_euler.y = 0; key(acc, 'rotation_euler', f, 1)
acc.rotation_euler.y = math.radians(ACC_CORSA); key(acc, 'rotation_euler', f + 24, 1); key(acc, 'rotation_euler', f + 40, 1)
acc.rotation_euler.y = 0; key(acc, 'rotation_euler', f + 64, 1)
SEZ.append(('Accelerata', f - 6, f + 70)); f += 84
# frenata
fre.rotation_euler.x = 0; key(fre, 'rotation_euler', f, 0)
fre.rotation_euler.x = math.radians(-FRE_CORSA); key(fre, 'rotation_euler', f + 24, 0); key(fre, 'rotation_euler', f + 40, 0)
fre.rotation_euler.x = 0; key(fre, 'rotation_euler', f + 64, 0)
SEZ.append(('Frenata', f - 6, f + 70)); f += 84
# scalata: tasto 1, il dorso alza la barra che preme il bottone
for k in range(2):
    piv.rotation_euler.x = 0; key(piv, 'rotation_euler', f, 0)
    piv.rotation_euler.x = math.radians(-BAR_STOP); key(piv, 'rotation_euler', f + 6, 0); key(piv, 'rotation_euler', f + 12, 0)
    piv.rotation_euler.x = 0; key(piv, 'rotation_euler', f + 18, 0)
    lampo(D.objects['Acc_Bottone'], f + 6, f + 12)
    f += 26
SEZ.append(('Scalata - tasto 1 (barra sul dorso)', f - 60, f + 4)); f += 18
# marcia su: tasto 2, il mignolo preme il bottone sulla spondina
for k in range(2):
    lampo(D.objects['Acc_Bottone2'], f + 4, f + 12)
    f += 26
SEZ.append(('Marcia su - tasto 2 (mignolo)', f - 56, f + 4)); f += 30
# prova: tasto 3 sulla squadretta della manopola, premuto alzando il dorso
for k in range(2):
    lampo(D.objects['Acc_Bottone3'], f + 4, f + 12)
    f += 26
SEZ.append(('Prova - tasto 3 (squadretta sul dorso)', f - 56, f + 4)); f += 30
F_FINE = f
SEZ.insert(0, ('Montaggio', 1, F_MONTATO))
sc.frame_start, sc.frame_end = 1, F_FINE

# ------------------------------------------------------------------ telecamera, titoli, luci
tgt = D.objects.new('Anim_Centro', None); sc.collection.objects.link(tgt); tgt.location = CENTRO
orb = D.objects.new('Anim_Orbita', None); sc.collection.objects.link(orb); orb.location = CENTRO
cam = D.objects.new('Anim_Camera', D.cameras.new('Anim_Camera')); sc.collection.objects.link(cam)
cam.parent = orb; cam.data.lens = 50; cam.data.clip_start = 0.01
R = DIAG * 2.7
cam.location = (R * math.cos(math.radians(20)) * math.sin(math.radians(-40)),
                -R * math.cos(math.radians(20)) * math.cos(math.radians(-40)), R * math.sin(math.radians(20)))
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
sc.camera = cam
orb.rotation_euler.z = 0; key(orb, 'rotation_euler', 1, 2)
orb.rotation_euler.z = math.radians(300); key(orb, 'rotation_euler', F_MONTATO, 2)
orb.rotation_euler.z = math.radians(360 + 10); key(orb, 'rotation_euler', F_MONTATO + 24, 2)

for i, (tit, f1, f2) in enumerate(SEZ):
    cu = D.curves.new(f'Titolo_{i}', 'FONT'); cu.body = tit; cu.size = 0.032; cu.align_x = 'LEFT'
    t = D.objects.new(f'Titolo_{i}', cu); sc.collection.objects.link(t)
    t.parent = cam; t.location = (-0.34, -0.185, -1.0); t.color = (1, 1, 1, 1)
    t.hide_render = True; key(t, 'hide_render', 0); key(t, 'hide_render', f1 - 1); key(t, 'hide_render', f2 + 1)
    t.hide_render = False; key(t, 'hide_render', f1); key(t, 'hide_render', f2)
    t.hide_render = True

for o in sc.objects:                                     # niente rimbalzi: tutto morbido, i titoli a scatto
    ad = o.animation_data
    if ad and ad.action:
        for fc in getattr(ad.action, 'fcurves', []):
            for kp in fc.keyframe_points:
                kp.interpolation = 'CONSTANT' if fc.data_path == 'hide_render' else 'BEZIER'

# ------------------------------------------------------------------ render
sc.render.resolution_x, sc.render.resolution_y = (1920, 1080) if ALTA else (1280, 720)
sc.render.resolution_percentage = 100
if ALTA:
    for eng in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            sc.render.engine = eng; break
        except TypeError:
            pass
else:
    sc.render.engine = 'BLENDER_WORKBENCH'
    sh = sc.display.shading
    sh.light = 'STUDIO'; sh.color_type = 'OBJECT'; sh.show_cavity = True; sh.show_object_outline = True
if sc.world is None:
    sc.world = D.worlds.new('Mondo')
sc.world.color = (0.08, 0.09, 0.11)
imf = sc.render.image_settings
if hasattr(imf, 'media_type'):                         # Blender >= 5: prima il tipo di uscita, poi il formato
    imf.media_type = 'VIDEO'
imf.file_format = 'FFMPEG'
ff = sc.render.ffmpeg
ff.format = 'MPEG4'; ff.codec = 'H264'; ff.constant_rate_factor = 'HIGH'
os.makedirs(VIDEO, exist_ok=True)
sc.render.filepath = os.path.join(VIDEO, 'montaggio_alta.mp4' if ALTA else 'montaggio_anteprima.mp4')
sc.frame_set(1)
bpy.ops.wm.save_mainfile()
print(f'animazione: {len(SEQ)} passi di montaggio, {F_FINE} fotogrammi ({F_FINE / FPS:.1f} s) -> {FILE_ANIM}')
if 'render' in ARGS:
    bpy.ops.render.render(animation=True)
    print('video:', sc.render.filepath)
