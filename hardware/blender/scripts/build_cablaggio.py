"""Schema di cablaggio 3D: ESP32 DevKit V1, potenziometri gas e freno, pulsanti marcia su e giu'.

    blender -b --factory-startup --python hardware/blender/scripts/build_cablaggio.py

Crea da zero hardware/blender/cablaggio.blend (unita': 1 = 1 mm). I pin sono letti da firmware/src/main.c: se il firmware
cambia, lo script si ferma invece di disegnare uno schema sbagliato.
"""
import bpy, gzip, json, math, os, re
from mathutils import Vector

QUI = os.path.dirname(os.path.abspath(__file__))
RADICE = os.path.normpath(os.path.join(QUI, '..', '..', '..'))
USCITA = os.path.join(QUI, '..', 'cablaggio.blend')

# ---------------------------------------------------------------- pin del firmware (ramo ESP32 classico, dopo #else)
src = open(os.path.join(RADICE, 'firmware', 'src', 'main.c')).read()
v1 = src[src.index('#include "driver/uart.h"'):src.index('#define ADC_FAILURE_LIMIT')]
ADC1 = {0: 36, 3: 39, 4: 32, 5: 33, 6: 34, 7: 35}
gpio = lambda n: int(re.search(rf'#define {n} GPIO_NUM_(\d+)', v1).group(1))
adc = lambda n: ADC1[int(re.search(rf'#define {n} ADC_CHANNEL_(\d+)', v1).group(1))]
PIN = dict(gas=adc('POT_ADC_CHANNEL'), freno=adc('BRAKE_ADC_CHANNEL'), su=gpio('UP_GPIO'), giu=gpio('DOWN_GPIO'))
assert PIN == dict(gas=34, freno=35, su=25, giu=26), f'pin del firmware cambiati, rivedere lo schema: {PIN}'

bpy.ops.wm.read_factory_settings(use_empty=True)
D, sc = bpy.data, bpy.context.scene
sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.001; sc.unit_settings.length_unit = 'MILLIMETERS'


def mat(nome, rgb, rough=0.5, metal=0.0):
    m = D.materials.get(nome)
    if m: return m
    m = D.materials.new(nome); m.use_nodes = True; m.diffuse_color = (*rgb, 1)
    n = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    n.inputs['Base Color'].default_value = (*rgb, 1); n.inputs['Roughness'].default_value = rough
    n.inputs['Metallic'].default_value = metal
    return m


ROSSO = mat('Filo 3V3 rosso', (0.75, 0.02, 0.02)); NERO = mat('Filo GND nero', (0.012, 0.012, 0.014))
COL = dict(gas=mat('Filo gas verde', (0.02, 0.45, 0.06)), freno=mat('Filo freno blu', (0.02, 0.12, 0.75)),
           su=mat('Filo marcia su giallo', (0.9, 0.6, 0.0)), giu=mat('Filo marcia giu viola', (0.4, 0.05, 0.6)))
METALLO = mat('Metallo', (0.6, 0.6, 0.62), 0.3, 0.9); ORO = mat('Pin dorati', (0.85, 0.6, 0.2), 0.3, 0.9)
PLAST = mat('Plastica nera', (0.02, 0.02, 0.022)); BIANCO = mat('Scritte chiare', (0.95, 0.95, 0.95), 0.8)
SCURO = mat('Scritte scure', (0.03, 0.03, 0.04), 0.8)


def coll(nome):
    c = D.collections.get(nome)
    if not c:
        c = D.collections.new(nome); sc.collection.children.link(c)
    return c


def mesh(nome, v, f, m, c, liscio=False):
    me = D.meshes.new(nome); me.from_pydata(v, [], f); me.validate(); me.materials.append(m)
    if liscio: me.shade_smooth()
    o = D.objects.new(nome, me); coll(c).objects.link(o)
    return o


def scatola(nome, c0, c1, m, c, smusso=0.0):
    (a, b, d), (e, f, g) = c0, c1
    o = mesh(nome, [(x, y, z) for x in (a, e) for y in (b, f) for z in (d, g)],
             [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)], m, c)
    if smusso:
        k = o.modifiers.new('Smusso', 'BEVEL'); k.width = smusso; k.segments = 3
    return o


def cilindro(nome, p, asse, r, h, m, c, n=64, smusso=0.0):
    """Cilindro dal punto p lungo asse ('Z' o 'Y', h puo' essere negativo)."""
    p = Vector(p); e = Vector((0, 0, 1)) if asse == 'Z' else Vector((0, 1, 0))
    u, w = Vector((1, 0, 0)), (Vector((0, 1, 0)) if asse == 'Z' else Vector((0, 0, 1)))
    giro = [r * (math.cos(2 * math.pi * i / n) * u + math.sin(2 * math.pi * i / n) * w) for i in range(n)]
    o = mesh(nome, [p + g for g in giro] + [p + g + e * h for g in giro],
             [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], m, c)
    if smusso:
        k = o.modifiers.new('Smusso', 'BEVEL'); k.width = smusso; k.segments = 3; k.limit_method = 'ANGLE'
    return o


def testo(nome, t, p, size, m, c='Etichette', align='CENTER', rot=(0, 0, 0)):
    cu = D.curves.new(nome, 'FONT'); cu.body = t; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'
    cu.extrude = 0.02 * size; cu.offset = 0.018 * size; cu.materials.append(m)
    o = D.objects.new(nome, cu); o.location = p; o.rotation_euler = rot; coll(c).objects.link(o)
    return o


# ---------------------------------------------------------------- scheda
ALZA = 22.0                                                    # scheda sollevata: sotto ci stanno i connettori Dupont
W = lambda p: (-p[0], p[2], p[1] + ALZA)                       # dal CAD: lato componenti in su, USB verso -Y
SX = ['EN', 'VP', 'VN', 'D34', 'D35', 'D32', 'D33', 'D25', 'D26', 'D27', 'D14', 'D12', 'D13', 'GND', 'VIN']
DX = ['D23', 'D22', 'TX0', 'RX0', 'D21', 'D19', 'D18', 'D5', 'TX2', 'RX2', 'D4', 'D2', 'D15', 'GND', '3V3']
PY = lambda i: 19.86 - 2.54 * i
POS = {('SX', n): (-12.7, PY(i)) for i, n in enumerate(SX)} | {('DX', n): (12.7, PY(i)) for i, n in enumerate(DX)}

gruppi, visti = {}, set()
for i, s in enumerate(json.load(gzip.open(os.path.join(QUI, '..', '..', 'cad', 'esp32_devkit_v1.json.gz'), 'rt'))):
    v = [W(p) for p in s['v']]
    a = [min(p[k] for p in v) for k in range(3)]; b = [max(p[k] for p in v) for k in range(3)]
    cx, cy = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; dim = [b[k] - a[k] for k in range(3)]
    if dim[0] > 25: g = ('Scheda_PCB', mat('Circuito', (0.012, 0.016, 0.03), 0.35))
    elif dim[0] > 17: g = ('Scheda_Modulo', mat('Modulo ESP32', (0.02, 0.03, 0.05), 0.4))
    elif dim[0] > 15: g = ('Scheda_Schermo', METALLO)
    elif abs(cx) > 11 and -17 < cy < 21.3:
        if abs(dim[0] - 2.5) < 0.2 and abs(dim[2] - 2.4) < 0.1: g = ('Scheda_Strip', PLAST)
        else:
            riga = round((19.86 - cy) / 2.54)
            assert abs(PY(riga) - cy) < 0.2 and abs(abs(cx) - 12.7) < 0.2, ('pin fuori passo', i, cx, cy)
            lato = 'SX' if cx < 0 else 'DX'; nome = (SX if cx < 0 else DX)[riga]; visti.add((lato, nome))
            g = (f'Pin_{lato}_{nome}', ORO)
    elif cy < -20: g = ('Scheda_USB_Pulsanti', METALLO)
    else: g = ('Scheda_Componenti', mat('Componenti', (0.05, 0.05, 0.055)))
    V, F, _ = gruppi.setdefault(g[0], ([], [], g[1])); n = len(V); V += v; F += [tuple(x + n for x in f) for f in s['f']]
assert visti == set(POS), ('pin mancanti', set(POS) - visti)
for nome, (V, F, m) in gruppi.items(): mesh(nome, V, F, m, 'ESP32 DevKit V1')
for x in (-11.9, 11.9):
    for y in (-23.6, 23.6): cilindro('Distanziale', (x, y, 0), 'Z', 2.4, ALZA + 2.4, mat('Distanziali', (0.5, 0.5, 0.5)), 'ESP32 DevKit V1', 24)
for (lato, n), (x, y) in POS.items():                          # serigrafia
    testo(f'Seri_{lato}_{n}', n, (x + (2.45 if lato == 'SX' else -2.45), y, ALZA + 3.9), 1.15, BIANCO, 'ESP32 DevKit V1')

# ---------------------------------------------------------------- componenti (terminali = punti dove arriva il filo)
T = {}


def potenziometro(k, x, y):
    c = 'Potenziometri'; n = f'Pot_{k}'; z = 9.0
    cilindro(n + '_corpo', (x, y, 0), 'Z', 8.2, z, METALLO, c, smusso=0.6)
    scatola(n + '_base', (x - 7.5, y - 10.5, z - 2.2), (x + 7.5, y, z - 0.6), mat('Bachelite', (0.25, 0.12, 0.04)), c, 0.2)
    cilindro(n + '_boccola', (x, y, z), 'Z', 3.5, 7, ORO, c, 48)
    cilindro(n + '_dado', (x, y, z + 1), 'Z', 5.6, 2.4, METALLO, c, 6)
    cilindro(n + '_albero', (x, y, z), 'Z', 3, 15, METALLO, c, 48, 0.4)
    for j, r in ((-1, '3V3'), (0, 'segnale'), (1, 'GND')):
        scatola(f'{n}_piedino_{r}', (x + 5 * j - 1.1, y - 17, z - 1.7), (x + 5 * j + 1.1, y - 9, z - 1.1), METALLO, c, 0.1)
        T[k, r] = Vector((x + 5 * j, y - 16.2, z - 1.4))


def pulsante(k, x, y):
    """Arcade 30 mm coricato: tasto verso chi guarda (-Y), linguette verso la scheda (+Y)."""
    c = 'Pulsanti'; n = f'Pulsante_{k}'; z = 17.0
    cilindro(n + '_corpo', (x, y, z), 'Y', 14.8, 18, PLAST, c, smusso=0.8)
    cilindro(n + '_ghiera', (x, y, z), 'Y', 16.5, -3.5, PLAST, c, 96, 1.2)
    cilindro(n + '_tasto', (x, y - 3, z), 'Y', 12.2, -4.5, COL[k], c, 96, 1.0)
    for j, r in ((-1, 'GND'), (1, 'segnale')):
        scatola(f'{n}_linguetta_{r}', (x + 5 * j - 1.4, y + 18, z - 0.3), (x + 5 * j + 1.4, y + 26, z + 0.3), METALLO, c, 0.1)
        T[k, r] = Vector((x + 5 * j, y + 25.0, z))


def morsetto(nome, p, n, m, verso):
    """Morsetto a leva; verso = direzione da cui entrano i fili ('-Y' o '+X'). Restituisce gli n ingressi."""
    c = 'Morsetti'; L = 5.6 * n + 1.6; x, y, z = p[0], p[1], 8.3; out = []
    for i in range(n):
        d = 5.6 * (i - (n - 1) / 2)
        if verso == '-Y':
            out.append(Vector((x + d, y - 9, 4.2)))
            scatola(f'{nome}_leva{i + 1}', (x + d - 2.3, y - 7, z - 0.2), (x + d + 2.3, y + 5, z + 1.3), m, c, 0.4)
        else:
            out.append(Vector((x + 9, y + d, 4.2)))
            scatola(f'{nome}_leva{i + 1}', (x - 5, y + d - 2.3, z - 0.2), (x + 7, y + d + 2.3, z + 1.3), m, c, 0.4)
    h = (L / 2, 9.3) if verso == '-Y' else (9.3, L / 2)
    scatola(nome, (x - h[0], y - h[1], 0), (x + h[0], y + h[1], z), mat('Morsetto grigio', (0.35, 0.36, 0.38)), c, 0.6)
    return out


potenziometro('gas', -50, 96); potenziometro('freno', -100, 96)
pulsante('giu', -50, -88); pulsante('su', -100, -88)
M3 = morsetto('Morsetto_3V3', (12, 72), 3, ROSSO, '-Y')
MP = morsetto('Morsetto_GND_potenziometri', (44, 72), 3, NERO, '-Y')   # GND destro, accanto al 3V3: solo i potenziometri
MB = morsetto('Morsetto_GND_pulsanti', (-152, 0), 3, NERO, '+X')       # GND sinistro: solo i pulsanti

# ---------------------------------------------------------------- fili
FILI = []


def raccorda(P, r=5.0, n=8):
    P = [Vector(p) for p in P]; out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        u, v = a - b, c - b; k = min(r, u.length * 0.49, v.length * 0.49)
        if k < 1e-6 or u.normalized().cross(v.normalized()).length < 1e-6: out.append(b); continue
        p, q = b + u.normalized() * k, b + v.normalized() * k
        out += [(1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q for t in (i / n for i in range(n + 1))]
    return out + [P[-1]]


def filo(da, a, m, punti):
    n = len(FILI) + 1; nome = f'Filo_{n:02d}_{da}__{a}'.replace(' ', '-')
    cu = D.curves.new(nome, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.85; cu.bevel_resolution = 4; cu.use_fill_caps = True
    P = raccorda(punti); s = cu.splines.new('POLY'); s.points.add(len(P) - 1)
    for q, p in zip(s.points, P): q.co = (*p, 1)
    s.use_smooth = True; cu.materials.append(m)
    o = D.objects.new(nome, cu); o['da'] = da; o['a'] = a; coll('Fili').objects.link(o)
    FILI.append((n, da, a, m.name, sum((y - x).length for x, y in zip(P, P[1:])), Vector(punti[0]), Vector(punti[-1])))


def dal_pin(lato, n, m, q):
    """Connettore Dupont sotto il pin; restituisce i primi punti del filo, che esce di lato a quota q."""
    x, y = POS[lato, n]; v = -1 if lato == 'SX' else 1
    scatola(f'Dupont_{lato}_{n}', (x - 1.2, y - 1.2, ALZA - 14), (x + 1.2, y + 1.2, ALZA - 0.1), PLAST, 'Fili', 0.15)
    cilindro(f'Anello_{lato}_{n}', (x, y, ALZA + 4.1), 'Z', 1.15, 0.7, m, 'Fili', 32)
    return [(x, y, ALZA - 13), (x, y, q), (x + v * 12, y, q)]


def a_terminale(t, q, dy):
    """Ultimi punti: arriva a quota q davanti al terminale, sale e si appoggia al piedino."""
    return [(t.x, t.y + dy * 9, q), (t.x, t.y + dy * 4, t.z + 0.9), (t.x, t.y - dy * 2, t.z + 0.9)]


QS, QR, QN = 2.0, 5.5, 9.0                                     # quote: segnali sotto, 3V3 in mezzo, GND sopra
for k, x in (('gas', -50), ('freno', -100)):
    n = f'D{PIN[k]}'; t = T[k, 'segnale']; y = POS['SX', n][1]
    filo(f'ESP32 {n}', f'{k} centrale', COL[k], dal_pin('SX', n, COL[k], QS) + [(t.x, y, QS)] + a_terminale(t, QS, -1))
for k in ('su', 'giu'):
    n = f'D{PIN[k]}'; t = T[k, 'segnale']; y = POS['SX', n][1]
    filo(f'ESP32 {n}', f'pulsante {k}', COL[k], dal_pin('SX', n, COL[k], QS) + [(t.x, y, QS)] + a_terminale(t, QS, 1))
# 3V3: pin destro -> morsetto rosso -> i due potenziometri
y = POS['DX', '3V3'][1]
filo('ESP32 3V3', 'morsetto 3V3', ROSSO, dal_pin('DX', '3V3', ROSSO, QR) + [(34, y, QR), (34, 46, QR), (M3[2].x, 46, QR), (M3[2].x, 58, 4.2), M3[2] + Vector((0, 3, 0))])
for i, k, lane in ((0, 'gas', 54), (1, 'freno', 47)):
    t = T[k, '3V3']
    filo('morsetto 3V3', f'{k} 3V3', ROSSO, [M3[i] + Vector((0, 3, 0)), (M3[i].x, 58, 4.2), (M3[i].x, lane, QR), (t.x, lane, QR)] + a_terminale(t, QR, -1))
# GND dei potenziometri: pin destro (accanto al 3V3) -> morsetto nero da 3 -> gas e freno
y = POS['DX', 'GND'][1]
filo('ESP32 GND destro', 'morsetto GND pot', NERO, dal_pin('DX', 'GND', NERO, QN) + [(MP[2].x, y, QN), (MP[2].x, 58, 4.2), MP[2] + Vector((0, 3, 0))])
for i, k, lane in ((0, 'gas', 40), (1, 'freno', 33)):
    t = T[k, 'GND']
    filo('morsetto GND pot', f'{k} GND', NERO, [MP[i] + Vector((0, 3, 0)), (MP[i].x, 58, 4.2), (MP[i].x, lane, QN), (t.x, lane, QN)] + a_terminale(t, QN, -1))
# GND dei pulsanti: pin sinistro -> morsetto nero da 3 -> marcia su e giu'
y = POS['SX', 'GND'][1]
filo('ESP32 GND sinistro', 'morsetto GND puls', NERO, dal_pin('SX', 'GND', NERO, QN) + [(-118, y, QN), (-118, MB[2].y, QN), (-136, MB[2].y, 4.2), MB[2] - Vector((3, 0, 0))])
for i, k, vx, lane in ((0, 'su', -132, -50), (1, 'giu', -125, -40)):
    t = T[k, 'GND']
    filo('morsetto GND puls', f'{k} GND', NERO, [MB[i] - Vector((3, 0, 0)), (-139, MB[i].y, 4.2), (vx, MB[i].y, QN), (vx, lane, QN), (t.x, lane, QN)] + a_terminale(t, QN, 1))

# ---------------------------------------------------------------- controllo: ogni terminale ha il suo filo, dal pin giusto
capi = {(f[1], f[2]) for f in FILI}
attesi = {(f'ESP32 D{PIN[k]}', f'{k} centrale') for k in ('gas', 'freno')} | {(f'ESP32 D{PIN[k]}', f'pulsante {k}') for k in ('su', 'giu')} \
    | {('ESP32 3V3', 'morsetto 3V3'), ('morsetto 3V3', 'gas 3V3'), ('morsetto 3V3', 'freno 3V3')} \
    | {('ESP32 GND destro', 'morsetto GND pot')} | {('morsetto GND pot', f'{k} GND') for k in ('gas', 'freno')} \
    | {('ESP32 GND sinistro', 'morsetto GND puls')} | {('morsetto GND puls', f'{k} GND') for k in ('su', 'giu')}
assert capi == attesi and len(FILI) == 13, capi ^ attesi
for n, da, a, _, _, p0, p1 in FILI:
    if da.startswith('ESP32'):
        x, yy = POS['DX' if da.endswith(('3V3', 'destro')) else 'SX', da.split()[1]]
        assert abs(p0.x - x) < .01 and abs(p0.y - yy) < .01, (da, p0)
    if not a.startswith('morsetto'):
        k = a.replace('pulsante ', '').split()[0]; r = a.split()[-1]; r = r if r in ('3V3', 'GND') else 'segnale'
        assert (p1.xy - T[k, r].xy).length < 2.5, (a, p1, T[k, r])

# ---------------------------------------------------------------- etichette
scatola('Piano', (-192, -122, -2), (60, 134, 0), mat('Piano', (0.6, 0.62, 0.65), 0.9), 'Base', 0.8)
z = 0.05
for t, p, s in (('GAS', (-50, 121, z), 9), ('FRENO', (-100, 121, z), 9),
                ('MARCIA SU', (-100, -108, z), 7), ('MARCIA GIÙ', (-50, -108, z), 7),
                ('ESP32 DevKit V1', (3, -42, z), 7), ('USB verso il PC', (3, -52, z), 5),
                ('3V3', (12, 90, z), 9), ('GND', (44, 90, z), 9), ('potenziometri', (28, 100, z), 5),
                ('GND', (-176, 6, z), 9), ('pulsanti', (-176, -4, z), 5)):
    testo(f'Nome_{t}_{p[0]:.0f}', t, p, s, SCURO)
for k in ('gas', 'freno'):
    for r, s in (('3V3', '3V3'), ('segnale', f'D{PIN[k]}'), ('GND', 'GND')):
        testo(f'Piedino_{k}_{r}', s, (T[k, r].x, T[k, r].y + 4.6, T[k, r].z + 1.1), 1.9, BIANCO)
for k in ('su', 'giu'):
    for r, s in (('GND', 'GND'), ('segnale', f'D{PIN[k]}')):
        testo(f'Piedino_{k}_{r}', s, (T[k, r].x, T[k, r].y - 13, 32.0), 3.2, BIANCO)
for lato, n, t, m in (('SX', f'D{PIN["gas"]}', 'GAS', COL['gas']), ('SX', f'D{PIN["freno"]}', 'FRENO', COL['freno']), ('SX', f'D{PIN["su"]}', 'SU', COL['su']),
                      ('SX', f'D{PIN["giu"]}', 'GIÙ', COL['giu']), ('SX', 'GND', 'PULS.', NERO), ('DX', 'GND', 'POT.', NERO), ('DX', '3V3', '3V3', ROSSO)):
    x, y = POS[lato, n]; v = -1 if lato == 'SX' else 1; w = 19
    a, b = sorted((x + v * 2.6, x + v * (2.6 + w)))
    scatola(f'Targa_{lato}_{n}', (a, y - 1.17, ALZA + 2.6), (b, y + 1.17, ALZA + 3.2), m, 'Etichette')
    testo(f'TargaT_{lato}_{n}', f'{n}  {t}' if t != n else n, ((a + b) / 2, y, ALZA + 3.3), 1.95, SCURO if t == 'SU' else BIANCO)

# ---------------------------------------------------------------- viste, luci
sc.world = D.worlds.new('Mondo'); sc.world.use_nodes = True
next(n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (0.42, 0.45, 0.5, 1)
for n, p, e, s in (('Luce principale', (-220, -160, 330), 1.5e6, 160), ('Luce riempimento', (180, 160, 300), 0.6e6, 220)):
    l = D.lights.new(n, 'AREA'); l.energy = e; l.size = s; o = D.objects.new(n, l); o.location = p
    o.rotation_euler = (Vector((-60, 0, 0)) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); coll('Viste').objects.link(o)
for n, p, t, f in (('Vista 1 dall alto', (-67, 6, 520), (-67, 6, 0), None), ('Vista 2 insieme', (-20, -235, 265), (-66, -2, 0), 43),
                   ('Vista 3 scheda', (-75, -62, 95), (-6, 0, 18), 50), ('Vista 4 sotto la scheda', (-95, -70, 22), (-2, 0, 14), 50)):
    c = D.cameras.new(n); c.clip_end = 2000; c.clip_start = 1
    if f: c.lens = f
    else: c.type = 'ORTHO'; c.ortho_scale = 264
    o = D.objects.new(n, c); o.location = p; coll('Viste').objects.link(o)
    d = Vector(t) - Vector(p); o.rotation_euler = (0, 0, 0) if not f else d.to_track_quat('-Z', 'Y').to_euler()
sc.camera = D.objects['Vista 2 insieme']
sc.render.resolution_x, sc.render.resolution_y = 1500, 1500

for scr in D.screens:                                          # apre il file gia' inquadrato e a colori
    for ar in scr.areas:
        if ar.type == 'VIEW_3D':
            sp = ar.spaces.active; sp.shading.type = 'SOLID'; sp.shading.color_type = 'MATERIAL'; sp.shading.show_cavity = True
            sp.clip_end = 5000; sp.overlay.show_floor = False; sp.region_3d.view_perspective = 'CAMERA'

righe = '\n'.join(f'{n:2d}  {da:18s} -> {a:18s} {m}' for n, da, a, m, *_ in FILI)
D.texts.new('Tabella fili').write('N   da                    a                     colore\n' + righe + '\n')
bpy.ops.wm.save_as_mainfile(filepath=os.path.normpath(USCITA), compress=True)
print('CABLAGGIO OK\n' + righe)
