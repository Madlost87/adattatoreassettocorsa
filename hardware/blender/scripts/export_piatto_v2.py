"""v2: tutti i pezzi stampati in un unico STL, gia' orientati e disposti su un piatto PIATTO x PIATTO mm.

    blender -b hardware/blender/asnuovagen_v2.blend --python hardware/blender/scripts/export_piatto_v2.py

Ogni oggetto con la proprieta' 'stampa' (direzione verso il piatto, da STAMPA in build_v2.py) viene ruotato con quella
direzione su -Z, girato attorno a Z per l'ingombro minimo e appoggiato a z = 0; poi i rettangoli d'ingombro vengono
disposti sul piatto (angolo in basso a sinistra = 0, 0) con DISTANZA mm fra i pezzi e MARGINE dal bordo.
Uscita: hardware/stl/v2/piatto_v2.stl (i corpi sono separati: nello slicer "Dividi in oggetti" li rende singoli).
Inoltre ogni pezzo in un STL a parte (stessa orientazione, centrato in XY, z = 0) in hardware/stl/v2/stampante_grande/
(piatto 320) o hardware/stl/v2/stampante_piccola/ (piatto PICCOLA) secondo GRANDI.
Nessun supporto aggiunto: si usano quelli dello slicer. Gli STL della v1 in hardware/stl/ non vengono toccati.
"""
import bpy, math, os, struct
import numpy as np
from mathutils import Vector, Matrix

PIATTO, MARGINE, DISTANZA = 320.0, 8.0, 10.0
PICCOLA = 220.0
GRANDI = {'Base_Telaio', 'Acc_Manopola', 'Fre_Braccio', 'Acc_Supporto'}      # gli altri vanno sulla stampante piccola
SUFFISSO = {'Base_Pad': '_TPU'}
D = bpy.data
OUT = os.path.normpath(os.path.join(os.path.dirname(D.filepath), '..', 'stl', 'v2'))
GIU = Vector((0, 0, -1))


def verso_piatto(d):
    d = Vector(d).normalized()
    c = d.dot(GIU)
    if c > 0.999999:
        return Matrix.Identity(4)
    if c < -0.999999:
        return Matrix.Rotation(math.pi, 4, 'X')
    return d.rotation_difference(GIU).to_matrix().to_4x4()


def rz(a):
    a = math.radians(a)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])


dg = bpy.context.evaluated_depsgraph_get()
parti = []
for o in sorted([o for o in D.objects if o.type == 'MESH' and 'stampa' in o and not o.name.startswith(('CUT_', 'Rif_'))],
                key=lambda o: o.name):
    oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    idx = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', idx)
    oe.to_mesh_clear()
    idx = idx.reshape(-1, 3)
    M = np.array(Matrix.Scale(1000, 4) @ verso_piatto(o['stampa']) @ o.matrix_world)
    co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    tris = co[idx]
    vol = np.einsum('ij,ij->i', tris[:, 0], np.cross(tris[:, 1], tris[:, 2])).sum() / 6
    if vol < 0:
        idx = idx[:, ::-1]; vol = -vol
    lati = np.concatenate([idx[:, [0, 1]], idx[:, [1, 2]], idx[:, [2, 0]]])
    k = lati[:, 0] * len(co) + lati[:, 1]; kr = lati[:, 1] * len(co) + lati[:, 0]
    chiuso = np.array_equal(np.sort(k), np.sort(kr))
    best = min(range(0, 90), key=lambda a: np.ptp((co @ rz(a).T)[:, :2], axis=0).prod())
    co = co @ rz(best).T
    co -= co.min(axis=0)
    parti.append(dict(nome=o.name, co=co, idx=idx, vol=vol, chiuso=chiuso, dim=co.max(axis=0)))

# disposizione: dal piu' grande, primo posto libero dal basso a sinistra, anche ruotato di 90 gradi
posti = []                                                   # (x0, y0, x1, y1) gia' occupati, distanza inclusa


def libero(x, y, w, h):
    if x + w > PIATTO - MARGINE + 1e-6 or y + h > PIATTO - MARGINE + 1e-6:
        return False
    return all(x + w + DISTANZA <= a or c + DISTANZA <= x or y + h + DISTANZA <= b or d + DISTANZA <= y
               for a, b, c, d in posti)


fuori = []
for p in sorted(parti, key=lambda p: -p['dim'][0] * p['dim'][1]):
    cand = sorted({MARGINE} | {c + DISTANZA for _, _, c, _ in posti})
    cand_y = sorted({MARGINE} | {d + DISTANZA for _, _, _, d in posti})
    sol = None
    for ruota in (False, True):
        w, h = (p['dim'][1], p['dim'][0]) if ruota else (p['dim'][0], p['dim'][1])
        for y in cand_y:
            for x in cand:
                if libero(x, y, w, h):
                    if sol is None or (y, x) < (sol[1], sol[0]):
                        sol = (x, y, ruota, w, h)
                    break
    if sol is None:
        fuori.append(p['nome']); continue
    x, y, ruota, w, h = sol
    if ruota:
        p['co'] = p['co'] @ rz(90).T
        p['co'] -= p['co'].min(axis=0)
    p['co'] += np.array([x, y, 0.0])
    posti.append((x, y, x + w, y + h))
    p['xy'] = (x, y, w, h)

if fuori:
    raise SystemExit(f"Non entrano nel piatto: {fuori}")

os.makedirs(OUT, exist_ok=True)


def scrivi_stl(path, tris, titolo):
    tris = tris.astype(np.float32)
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    n = np.cross(v1 - v0, v2 - v0); ln = np.linalg.norm(n, axis=1, keepdims=True)
    n = np.divide(n, ln, out=np.zeros_like(n), where=ln > 0)
    rec = np.zeros(len(tris), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    rec['n'] = n; rec['v'] = tris
    with open(path, 'wb') as f:
        f.write(titolo.encode()[:80].ljust(80, b' '))
        f.write(struct.pack('<I', len(tris)))
        f.write(rec.tobytes())


tris = np.concatenate([p['co'][p['idx']] for p in parti])
path = os.path.join(OUT, 'piatto_v2.stl')
scrivi_stl(path, tris, f'v2 piatto {PIATTO:.0f}x{PIATTO:.0f} mm, orientato per la stampa')
for cart, lato in (('stampante_grande', PIATTO), ('stampante_piccola', PICCOLA)):
    d_ = os.path.join(OUT, cart); os.makedirs(d_, exist_ok=True)
    for f in os.listdir(d_):
        if f.lower().endswith('.stl'):
            os.remove(os.path.join(d_, f))
for p in parti:
    grande = p['nome'] in GRANDI
    co = p['co'] - p['co'].min(axis=0)
    co -= np.array([co[:, 0].max() / 2, co[:, 1].max() / 2, 0.0])
    p['cart'] = 'grande' if grande else 'piccola'
    if not grande and max(p['xy'][2], p['xy'][3]) > PICCOLA - 2 * MARGINE:
        raise SystemExit(f"{p['nome']} non entra nella stampante piccola")
    scrivi_stl(os.path.join(OUT, 'stampante_' + p['cart'], p['nome'] + SUFFISSO.get(p['nome'], '') + '.stl'),
               co[p['idx']], f"{p['nome']} - mm, orientato per la stampa")

print(f"{'pezzo':20s} {'X':>6s} {'Y':>6s} {'L':>6s} {'P':>6s} {'H':>6s} {'cm3':>6s}  stampante")
for p in sorted(parti, key=lambda p: p['nome']):
    x, y, w, h = p['xy']
    print(f"{p['nome']:20s} {x:6.1f} {y:6.1f} {w:6.1f} {h:6.1f} {p['dim'][2]:6.1f} {p['vol'] / 1000:6.2f}"
          f"  {p['cart']}{'' if p['chiuso'] else '  NON CHIUSO'}")
tutto = tris.reshape(-1, 3)
print(f"ingombro {tutto.min(axis=0).round(1)} .. {tutto.max(axis=0).round(1)}  totale {sum(p['vol'] for p in parti) / 1000:.1f} cm3")
print(f"-> {path}")
