"""v3: gli STL di tutti i pezzi da stampare, gia' orientati. Stesse cartelle della v2.

    blender -b hardware/blender/asnuovagen_v3.blend --python hardware/blender/scripts/export_piatto_v3.py

Ogni oggetto con la proprieta' 'stampa' (direzione verso il piatto, scritta da build_v3.py) viene ruotato con quella
direzione su -Z, girato attorno a Z per l'ingombro minimo, centrato in XY e appoggiato a z = 0. Millimetri.
Uscita in hardware/stl/v3/:
  stampante_grande/    i tre corpi grandi, un file per pezzo
  stampante_piccola/   i pezzi piccoli, un file per pezzo (_TPU = da stampare in TPU)
  piatto_v3.stl        tutti i pezzi su un piatto PIATTO x PIATTO (nello slicer "Dividi in oggetti" li separa)
Nessun supporto aggiunto: si usano quelli dello slicer. Gli STL di v1 e v2 non vengono toccati.

Alla fine ogni file viene riletto dal disco: deve essere un solo guscio chiuso, con il volume del modello e dentro il piatto.
Se qualcosa non torna lo script si ferma con un errore.
"""
import bpy, math, os, struct
import numpy as np
from mathutils import Vector, Matrix
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

PIATTO, PICCOLA = 320.0, 220.0
MARGINE, DISTANZA = 12.0, 20.0                                # bordo del piatto e spazio fra i pezzi: ci stanno brim e supporti
GRANDI = {'Base', 'Leva', 'Manopola'}                         # gli altri vanno sulla stampante piccola
SUFFISSO = {'Base_Pad': '_TPU'}
ATTESI = GRANDI | {'Innesto', 'Acc_Giunto', 'Fre_Giunto', 'Acc_Distanziale', 'Fre_Distanziale', 'Base_Pad'}
D = bpy.data
OUT = os.path.normpath(os.path.join(os.path.dirname(D.filepath), '..', 'stl', 'v3'))
GIU = Vector((0, 0, -1))
DT = np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
GRIGLIE = [2.0 ** -k for k in (13, 12, 14, 11, 10)]            # mm: passi che l'STL (precisione singola) scrive esatti, da 0.00006 a 0.001


def verso_piatto(d):
    """Rotazione (mai uno specchio) che porta la direzione d su -Z."""
    d = Vector(d).normalized(); c = d.dot(GIU)
    if c > 0.999999:
        return Matrix.Identity(4)
    if c < -0.999999:
        return Matrix.Rotation(math.pi, 4, 'X')
    return d.rotation_difference(GIU).to_matrix().to_4x4()


def rz(a):
    a = math.radians(a)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


def volume(tris):
    return np.einsum('ij,ij->i', tris[:, 0], np.cross(tris[:, 1], tris[:, 2])).sum() / 6


def salda(co, idx, g):
    """Vertici arrotondati alla griglia g e saldati, senza cio' che l'arrotondamento e la triangolazione lasciano di inutile:
    triangoli con due vertici uguali e coppie di triangoli identici e opposti. Il guscio resta chiuso."""
    P, q = np.unique(np.round(co / g).astype(np.int64), axis=0, return_inverse=True); i = q.reshape(-1)[idx]
    i = i[(i[:, 0] != i[:, 1]) & (i[:, 1] != i[:, 2]) & (i[:, 2] != i[:, 0])]
    i = np.take_along_axis(i, (np.argmin(i, axis=1)[:, None] + np.arange(3)) % 3, axis=1)                      # dal vertice piu' basso
    verso = np.where(i[:, 1] < i[:, 2], 1, -1); _, k, n = np.unique(np.sort(i, axis=1), axis=0, return_inverse=True, return_counts=True); k = k.reshape(-1)
    return P * g, i[~((n[k] == 2) & (np.bincount(k, weights=verso)[k] == 0))]


def lati(i, nv):
    """Lati aperti e lati doppi (con piu' di due facce) di una mesh saldata."""
    a = np.concatenate([i[:, 0], i[:, 1], i[:, 2]]); b = np.concatenate([i[:, 1], i[:, 2], i[:, 0]])
    u, k = np.unique(a * nv + b, return_counts=True); ur, kr = np.unique(b * nv + a, return_counts=True)
    aperti = 0 if np.array_equal(u, ur) and np.array_equal(k, kr) else max(int(np.setxor1d(u, ur).size), 1)
    return aperti, int((k > 1).sum()), connected_components(coo_matrix((np.ones(len(a), dtype=np.int8), (a, b)), shape=(nv, nv)), directed=False)[0]


def scrivi_stl(path, tris, titolo):
    w = tris.astype(np.float64); n = np.cross(w[:, 1] - w[:, 0], w[:, 2] - w[:, 0]); ln = np.linalg.norm(n, axis=1, keepdims=True)
    rec = np.zeros(len(tris), dtype=DT); rec['n'] = np.divide(n, ln, out=np.zeros_like(n), where=ln > 0); rec['v'] = tris
    with open(path, 'wb') as f:
        f.write(titolo.encode('ascii')[:80].ljust(80, b' ')); f.write(struct.pack('<I', len(tris))); f.write(rec.tobytes())


def rileggi(path):
    """Cio' che vedra' lo slicer: vertici saldati solo se identici. Restituisce triangoli, lati aperti, lati doppi, gusci."""
    with open(path, 'rb') as f:
        f.seek(80); n = struct.unpack('<I', f.read(4))[0]; rec = np.frombuffer(f.read(), dtype=DT)
    if len(rec) != n:
        raise SystemExit(f'{path}: file troncato')
    tris = rec['v'].astype(np.float64)
    P, i = np.unique(rec['v'].reshape(-1, 3), axis=0, return_inverse=True)
    return (tris, *lati(i.reshape(-1, 3), len(P)))


# ------------------------------------------------------------------ pezzi: geometria nel mondo, ruotata verso il piatto
D.objects['Fre_Rotazione'].rotation_euler = D.objects['Acc_Rotazione'].rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); parti = []
for o in sorted([o for o in D.objects if o.type == 'MESH' and 'stampa' in o], key=lambda o: o.name):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    idx = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', idx); oe.to_mesh_clear()
    idx = idx.reshape(-1, 3); M = np.array(Matrix.Scale(1000, 4) @ verso_piatto(o['stampa']) @ o.matrix_world)      # m -> mm
    co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]; v = volume(co[idx])
    if v < 0:
        idx = idx[:, ::-1]; v = -v
    giro = min(range(90), key=lambda a: np.ptp((co @ rz(a).T)[:, :2], axis=0).prod())
    co = co @ rz(giro).T; mn, mx = co.min(axis=0), co.max(axis=0); co -= (mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]
    for g in GRIGLIE:                                         # la prima griglia che lascia una mesh senza lati doppi
        P, i = salda(co, idx, g)
        if lati(i, len(P))[:2] == (0, 0):
            break
    parti.append(dict(nome=o.name, co=P, idx=i, vol=v, dim=mx - mn, lato=PIATTO if o.name in GRANDI else PICCOLA))
if {p['nome'] for p in parti} != ATTESI:
    raise SystemExit(f"Pezzi diversi da quelli attesi: {sorted({p['nome'] for p in parti} ^ ATTESI)}")

# ------------------------------------------------------------------ piatto unico: dal piu' grande, primo posto libero in basso a sinistra
posti = []
libero = lambda x, y, w, h: max(x + w, y + h) <= PIATTO - MARGINE + 1e-6 and \
    all(x + w + DISTANZA <= a or c + DISTANZA <= x or y + h + DISTANZA <= b or d + DISTANZA <= y for a, b, c, d in posti)
for p in sorted(parti, key=lambda p: -p['dim'][0] * p['dim'][1]):
    X = sorted({MARGINE} | {c + DISTANZA for _, _, c, _ in posti}); Y = sorted({MARGINE} | {d + DISTANZA for _, _, _, d in posti})
    sol = [(y, x, g) for g in (0, 90) for y in Y for x in X if libero(x, y, *(p['dim'][:2] if g == 0 else p['dim'][1::-1]))]
    if not sol:
        raise SystemExit(f"{p['nome']} non entra nel piatto unico")
    y, x, g = min(sol); w, h = p['dim'][:2] if g == 0 else p['dim'][1::-1]
    q = p['co'] if g == 0 else p['co'][:, [1, 0, 2]] * (-1.0, 1.0, 1.0)                    # copia identica: giro e spostamento senza arrotondamenti
    p['sul_piatto'] = q + (round(x + w / 2), round(y + h / 2), 0.0); posti.append((x, y, x + w, y + h))

# ------------------------------------------------------------------ scrittura (solo dentro stl/v3)
for c in ('stampante_grande', 'stampante_piccola'):
    os.makedirs(os.path.join(OUT, c), exist_ok=True)
    for f in os.listdir(os.path.join(OUT, c)):
        if f.lower().endswith('.stl'):
            os.remove(os.path.join(OUT, c, f))
for p in parti:
    p['file'] = os.path.join('stampante_grande' if p['nome'] in GRANDI else 'stampante_piccola', p['nome'] + SUFFISSO.get(p['nome'], '') + '.stl')
    scrivi_stl(os.path.join(OUT, p['file']), p['co'][p['idx']], f"{p['nome']} v3 - mm, orientato per la stampa")
scrivi_stl(os.path.join(OUT, 'piatto_v3.stl'), np.concatenate([p['sul_piatto'][p['idx']] for p in parti]), f'v3 piatto {PIATTO:.0f}x{PIATTO:.0f} mm, orientato per la stampa')

# ------------------------------------------------------------------ rilettura
guai = []
print(f"\n{'file':40s} {'X':>6s} {'Y':>6s} {'Z':>6s} {'cm3':>7s} {'triangoli':>10s} {'MB':>6s}  lati aperti / doppi / gusci")
for nome, vol, lato, n_g, centrato in [(p['file'], p['vol'], p['lato'], 1, True) for p in parti] + [('piatto_v3.stl', sum(p['vol'] for p in parti), PIATTO, len(parti), False)]:
    f = os.path.join(OUT, nome); t, aperti, doppi, gusci = rileggi(f); v = t.reshape(-1, 3); mn, mx = v.min(axis=0), v.max(axis=0); d = mx - mn
    print(f'{nome:40s} {d[0]:6.1f} {d[1]:6.1f} {d[2]:6.1f} {volume(t) / 1000:7.2f} {len(t):10d} {os.path.getsize(f) / 1e6:6.1f}  {aperti} / {doppi} / {gusci}')
    for brutto, perche in ((aperti, f'{aperti} lati aperti'), (doppi, f'{doppi} lati doppi'), (gusci != n_g, f'{gusci} gusci invece di {n_g}'), (abs(volume(t) / vol - 1) > 1e-4, 'volume diverso dal modello'),
                           (abs(mn[2]) > 1e-4, 'non appoggia a z = 0'), (max(d[:2]) > lato - 2 * MARGINE, f'non entra in {lato:.0f} mm'),
                           (centrato and np.abs(mn[:2] + mx[:2]).max() > 1e-3, 'non centrato'), (not centrato and (mn[:2].min() < 0 or mx[:2].max() > lato), 'fuori dal piatto')):
        if brutto:
            guai.append(f'{nome}: {perche}')
if guai:
    raise SystemExit('STL DA NON USARE:\n  ' + '\n  '.join(guai))
print(f'{len(parti)} pezzi + piatto unico in {OUT}: tutti chiusi, un solo guscio per pezzo, volume uguale al modello')
