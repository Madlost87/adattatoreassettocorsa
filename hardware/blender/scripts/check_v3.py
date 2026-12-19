"""Collaudo del progetto v3 (asnuovagen_v3.blend), sempre a confronto con la v2.

    blender -b hardware/blender/asnuovagen_v3.blend --python hardware/blender/scripts/check_v3.py

 1 meccanica identica alla v2          6 giochi fra le parti in moto      11 sezioni resistenti
 2 collisioni su tutta la corsa        7 tolleranze di ogni accoppiamento 12 pareti e mesh
 3 battute                             8 montaggio, pezzo per pezzo       13 stampa
 4 corsa degli ammortizzatori          9 attrezzi: ci arriva la chiave?
 5 compenetrazioni a riposo           10 spazio per la mano
"""
import bpy, bmesh, math, os, itertools
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from scipy.ndimage import distance_transform_edt, label

D = bpy.data
QUI = os.path.dirname(os.path.abspath(__file__))
V2 = os.path.join(os.path.dirname(QUI), 'asnuovagen_v2.blend')
fre, acc = D.objects['Fre_Rotazione'], D.objects['Acc_Rotazione']
PY, PZ, AX, AZ = 53.5, -106.1, 0.0, 4.3
CORPI = ['Base', 'Leva', 'Manopola', 'Innesto']
problemi = []


def ko(t):
    problemi.append(t); print('   PROBLEMA:', t)


def discendenti(o):
    return [x for c in o.children for x in [c] + discendenti(c)]


def punti(o):
    """Vertici nel mondo (mm)."""
    me = o.data; co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    M = np.array(o.matrix_world)
    return (co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]) * 1000


def triangoli(o):
    me = o.data; me.calc_loop_triangles()
    idx = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', idx)
    return idx.reshape(-1, 3)


def posa(freno, gas):
    fre.rotation_euler.x = math.radians(-freno); acc.rotation_euler.y = math.radians(gas); bpy.context.view_layer.update()


TRI = {}


def tri(n):
    if n not in TRI:
        TRI[n] = triangoli(D.objects[n])
    return TRI[n]


def albero(n, sposta=(0, 0, 0)):
    return BVHTree.FromPolygons((punti(D.objects[n]) + np.array(sposta)).tolist(), tri(n).tolist())


TUTTI = [o.name for o in D.objects if o.type == 'MESH']
ACC_M = {o.name for o in discendenti(acc) if o.type == 'MESH'}
FRE_M = {o.name for o in discendenti(fre) if o.type == 'MESH'}
AMM = [n for n in TUTTI if '_Amm_' in n]
FC = -math.degrees(fre.constraints[0].min_x); AC = math.degrees(acc.constraints[0].max_y)
posa(0, 0)

# ================================================================== 1. confronto con la v2
print('1. MECCANICA IDENTICA ALLA V2')
mie = {o.name: (punti(o) if o.type == 'MESH' else np.array(o.matrix_world.translation) * 1000) for o in D.objects if o.type in ('MESH', 'EMPTY')}
prima = set(D.objects)
with D.libraries.load(V2) as (da, a):
    a.objects = [n for n in da.objects if not n.startswith('Rif_')]
tmp = D.collections.new('_v2'); bpy.context.scene.collection.children.link(tmp)
for o in a.objects:
    tmp.objects.link(o)
bpy.context.view_layer.update()
v2 = {}
for o in a.objects:
    n = o.name[:-4] if o.name[-4:-3] == '.' and o.name[-3:].isdigit() else o.name
    if o.type == 'MESH':
        v2[n] = (punti(o), triangoli(o))
    elif o.type == 'EMPTY':
        v2[n] = (np.array(o.matrix_world.translation) * 1000, None)
for o in list(D.objects):
    if o not in prima:
        D.objects.remove(o)
D.collections.remove(tmp); bpy.context.view_layer.update()
diversi = [n for n, (p, t) in sorted(v2.items()) if n in mie and not (mie[n].shape == p.shape and np.abs(mie[n] - p).max() < 0.01)]
print(f'   stessa forma e stessa posizione: {sum(n in mie for n in v2) - len(diversi)} pezzi e assi;  cambiati: {", ".join(diversi) or "nessuno"}')
print('   non servono piu\':', ', '.join(sorted(n for n in v2 if n not in mie)))
print('   nuovi:', ', '.join(sorted(n for n in mie if n not in v2)))
# Acc_Bottone1: girato di 37 gradi attorno a Z il 18/12, su richiesta (troppo vicino al palmo)
VOLUTI_ = {'Acc_Bottone1', 'Acc_ViteAmmC', 'Base_ViteAmm', 'Fre_Giunto', 'Acc_Giunto', 'Acc_Vite', 'Fre_Potenziometro', 'Acc_Potenziometro', 'Fre_DadoPot', 'Acc_DadoPot'}
if set(diversi) - VOLUTI_:
    ko(f'pezzi della v2 spostati o cambiati: {diversi}')
if abs(FC - 30) > 1e-4 or abs(AC - 40) > 1e-4:
    ko(f'corse {FC} {AC}')
_T2 = {}


def bvh2(n):
    if n not in _T2:
        _T2[n] = BVHTree.FromPolygons(v2[n][0].tolist(), v2[n][1].tolist())
    return _T2[n]


# ================================================================== 2. collisioni
P = lambda *a: {frozenset(p) for p in a}
CONTATTI = P(
    ('Fre_Perno', 'Fre_Cuscinetto_DX'), ('Fre_Perno', 'Fre_Cuscinetto_SX'), ('Fre_Distanziale', 'Fre_Cuscinetto_DX'), ('Fre_Giunto', 'Fre_Cuscinetto_SX'),
    ('Fre_Giunto', 'Fre_Potenziometro'), ('Acc_Vite', 'Acc_Cuscinetto_A'), ('Acc_Vite', 'Acc_Cuscinetto_B'), ('Innesto', 'Acc_Cuscinetto_A'),
    ('Acc_Distanziale', 'Acc_Cuscinetto_A'), ('Acc_Distanziale', 'Acc_Cuscinetto_B'), ('Acc_Giunto', 'Acc_Cuscinetto_B'), ('Acc_Giunto', 'Acc_Potenziometro'),
    ('Base', 'Fre_Cuscinetto_DX'), ('Base', 'Fre_Cuscinetto_SX'), ('Base', 'Base_Pad'), ('Base', 'Fre_Potenziometro'), ('Base', 'Fre_DadoPot'),
    ('Base', 'Base_ViteAmm'), ('Fre_Potenziometro', 'Fre_DadoPot'), ('Leva', 'Acc_DadoPot'), ('Leva', 'Acc_Potenziometro'), ('Leva', 'Fre_ViteAmm'),
    ('Leva', 'Acc_ViteAmmB'), ('Acc_Potenziometro', 'Acc_DadoPot'), ('Innesto', 'Acc_ViteAmmC'), ('Innesto', 'Acc_Vite'))
CONTATTI |= {frozenset((p + '_Stelo', p + '_Corpo')) for p in ('Fre_Amm', 'Acc_Amm')} | \
            {frozenset((p + '_Molla', p + s)) for p in ('Fre_Amm', 'Acc_Amm') for s in ('_Stelo', '_Corpo')} | \
    P(('Fre_Amm_Stelo', 'Fre_ViteAmm'), ('Fre_Amm_Corpo', 'Base_ViteAmm'), ('Acc_Amm_Stelo', 'Acc_ViteAmmB'), ('Acc_Amm_Corpo', 'Acc_ViteAmmC'))
BATTUTE = {frozenset(('Leva', 'Base_Pad')): 'freno', frozenset(('Innesto', 'Leva')): 'gas'}
gruppo = lambda n: 'A' if n in ACC_M else 'F' if n in FRE_M else 'B'
print('2. COLLISIONI')
tot = 0
for b, a in itertools.product((0, 5, 10, 15, 20, 25, FC), (0, 10, 20, 30, AC)):
    posa(b, a); T = {n: albero(n) for n in TUTTI}; bad = set(); tot += 1
    for m, s in itertools.combinations(TUTTI, 2):
        k = frozenset((m, s))
        if k in CONTATTI or (gruppo(m) == gruppo(s) and m not in AMM and s not in AMM):
            continue
        if k in BATTUTE and ((BATTUTE[k] == 'freno' and b in (0, FC)) or (BATTUTE[k] == 'gas' and a in (0, AC))):
            continue
        if T[m].overlap(T[s]):
            bad.add(f'{m} x {s}')
    if bad:
        ko(f'freno {b:.0f} gas {a:.0f}: ' + '; '.join(sorted(bad)))
print(f'   {tot} posizioni provate')

# ================================================================== 3. battute
print('3. BATTUTE')
for e in (fre, acc):
    e.constraints[0].mute = True
for b, a, x, y, atteso in [(-.5, 0, 'Leva', 'Base_Pad', True), (.5, 0, 'Leva', 'Base_Pad', False), (FC - .5, 0, 'Leva', 'Base_Pad', False),
                           (FC + .5, 0, 'Leva', 'Base_Pad', True), (-.5, 0, 'Leva', 'Base', False), (FC + .5, 0, 'Leva', 'Base', False),
                           (0, -.5, 'Innesto', 'Leva', True), (0, .5, 'Innesto', 'Leva', False), (0, AC - .5, 'Innesto', 'Leva', False), (0, AC + .5, 'Innesto', 'Leva', True)]:
    posa(b, a); t = bool(albero(x).overlap(albero(y)))
    print(f"   freno {b:5.1f} gas {a:5.1f}: {x} / {y} -> {'tocca' if t else 'libero'}")
    if t != atteso:
        ko(f'battuta {x}/{y} a freno {b:.1f} gas {a:.1f}: atteso {"contatto" if atteso else "libero"}')
for e in (fre, acc):
    e.constraints[0].mute = False

# ================================================================== 4. ammortizzatori
print('4. AMMORTIZZATORI (lunghezza ammessa 68.2 .. 90.05 mm)')
lung = lambda p: (D.objects[p + '_PuntoB'].matrix_world.translation - D.objects[p + '_PuntoC'].matrix_world.translation).length * 1000
for b, a in ((0, 0), (15, 20), (FC, AC)):
    posa(b, a); lf, la = lung('Fre_Amm'), lung('Acc_Amm'); print(f'   freno {b:4.1f} gas {a:4.1f}: freno {lf:5.1f}   gas {la:5.1f}')
    if not (68.2 <= lf <= 90.05 and 68.2 <= la <= 90.05):
        ko('ammortizzatore fuori corsa')
posa(0, 0)


# ================================================================== 5. compenetrazioni
def gusci(n):
    """Le isole chiuse di un pezzo (un potenziometro e' fatto di tre cilindri incastrati): [(vertici, facce)]."""
    bm = bmesh.new(); bm.from_mesh(D.objects[n].data); bm.transform(D.objects[n].matrix_world); visti, out = set(), []
    for v in bm.verts:
        if v in visti:
            continue
        pila, isola = [v], {v}
        while pila:
            for e in pila.pop().link_edges:
                for w in e.verts:
                    if w not in isola:
                        isola.add(w); pila.append(w)
        visti |= isola; idx = {w: i for i, w in enumerate(isola)}
        out.append(([w.co.copy() for w in idx], [[idx[w] for w in f.verts] for f in {f for w in isola for f in w.link_faces}]))
    bm.free(); return out


def volume_comune(x, y):
    tot = 0.0
    me = D.objects[x].data.copy(); me.transform(D.objects[x].matrix_world); A = D.objects.new('_a', me); bpy.context.scene.collection.objects.link(A)
    for vs, fs in gusci(y):
        q = np.array(vs); c, s = (q.max(0) + q.min(0)) / 2, np.maximum(q.max(0) - q.min(0), 1e-5); q = c + (q - c) * (1 - 4e-5 / s)     # facce a contatto escluse
        mb = D.meshes.new('_b'); mb.from_pydata(q.tolist(), [], fs); B = D.objects.new('_b', mb); bpy.context.scene.collection.objects.link(B)
        m = A.modifiers.new('i', 'BOOLEAN'); m.object = B; m.operation = 'INTERSECT'; m.solver = 'EXACT'
        ev = A.evaluated_get(bpy.context.evaluated_depsgraph_get()); mm = ev.to_mesh(); bm = bmesh.new(); bm.from_mesh(mm)
        tot += abs(bm.calc_volume()) * 1e9; bm.free(); ev.to_mesh_clear(); A.modifiers.clear(); D.objects.remove(B); D.meshes.remove(mb)
    D.objects.remove(A); D.meshes.remove(me)
    return tot


print('5. COMPENETRAZIONI A RIPOSO (mm3)')
FILETTI = P(('Leva', 'Fre_ViteAmm'), ('Leva', 'Acc_ViteAmmB'), ('Innesto', 'Acc_ViteAmmC'))                                        # si avvitano nella plastica
BB = {n: (punti(D.objects[n]).min(0), punti(D.objects[n]).max(0)) for n in TUTTI}
for x in CORPI + ['Fre_Giunto', 'Acc_Giunto']:
    for y in TUTTI:
        if y == x or (y in CORPI and (x not in CORPI or CORPI.index(y) < CORPI.index(x))):
            continue
        if (BB[x][1] < BB[y][0]).any() or (BB[y][1] < BB[x][0]).any() or not albero(x).overlap(albero(y)):
            continue
        v = volume_comune(x, y); f = frozenset((x, y)) in FILETTI
        if v > 1.0 and {x, y} != {'Leva', 'Base_Pad'}:                             # dente e gomma si toccano: sono la battuta
            print(f'   {x} x {y}: {v:.0f}' + ('  (filetto nella plastica, voluto)' if f else ''))
            if not f:
                ko(f'compenetrazione {x} x {y} {v:.0f} mm3')

# ================================================================== 6. giochi in movimento
print('6. SPAZIO MINIMO FRA LE PARTI CHE SI MUOVONO (mm, su tutta la corsa)')
COPPIE = [('Leva', 'Base'), ('Innesto', 'Leva'), ('Manopola', 'Leva'), ('Fre_Giunto', 'Base'), ('Acc_Giunto', 'Leva')] + \
         [(f'Fre_Amm_{s}', n) for s in ('Corpo', 'Stelo', 'Molla') for n in ('Leva', 'Base')] + \
         [(f'Acc_Amm_{s}', n) for s in ('Corpo', 'Stelo', 'Molla') for n in ('Leva', 'Innesto', 'Manopola')]
VOLUTI = {'Leva/Base': lambda p: abs(np.hypot(p[1] - PY, p[2] - PZ)) < 6.6 and abs(p[0]) > 21.7,
          'Innesto/Leva': lambda p: math.hypot(p[0] - AX, p[2] - AZ) < 17.6 and 21.0 < p[1] < 27.0,          # dente di finecorsa
          'Fre_Amm_Corpo/Base': lambda p: np.linalg.norm(p - F_A) < 9.0, 'Fre_Amm_Stelo/Leva': lambda p: np.linalg.norm(p - F_E) < 8.5,
          'Acc_Amm_Stelo/Leva': lambda p: np.linalg.norm(p - G_B) < 8.5, 'Acc_Amm_Corpo/Innesto': lambda p: np.linalg.norm(p - G_C) < 8.5}
mini = {}
for b, a in ((0, 0), (10, 10), (20, 20), (FC, AC), (0, AC), (FC, 0)):
    posa(b, a); T = {n: albero(n) for n in {q for c in COPPIE for q in c}}
    W = lambda n: np.array(D.objects[n].matrix_world.translation) * 1000
    F_E, F_A, G_B, G_C = W('Fre_Amm_PuntoB'), W('Fre_Amm_PuntoC'), W('Acc_Amm_PuntoB'), W('Acc_Amm_PuntoC')
    R = np.array(fre.matrix_world.inverted())
    for x, y in COPPIE:
        p = punti(D.objects[x]); q = punti(D.objects[y]); k = (p > q.min(0) - 6).all(1) & (p < q.max(0) + 6).all(1); p = p[k][::max(1, k.sum() // 9000)]
        for v in p:
            h = T[y].find_nearest(Vector(v), 6.0)
            if h[0] is None:
                continue
            w = (R[:3, :3] @ (v / 1000) + R[:3, 3]) * 1000 + np.array([0, PY, PZ])                             # punto riportato a freno 0
            f = VOLUTI.get(f'{x}/{y}')
            if f and f(w if y == 'Leva' and x == 'Innesto' else v):
                continue
            if h[3] < mini.get((x, y), (99,))[0]:
                mini[(x, y)] = (h[3], b, a, tuple(v.round(0)))
for (x, y), m in sorted(mini.items(), key=lambda kv: kv[1][0]):
    print(f'   {x:14s} - {y:9s} {m[0]:4.1f}   (freno {m[1]:.0f}, gas {m[2]:.0f}, in {tuple(int(c) for c in m[3])})')
    if m[0] < 0.5:
        ko(f'gioco in movimento {x} - {y}: {m[0]:.2f} mm in {tuple(float(c) for c in m[3])}')
posa(0, 0)

# ================================================================== 7. tolleranze
print('7. TOLLERANZE (diametri e larghezze in mm, misurati sui pezzi)')
B3 = {n: albero(n) for n in TUTTI}


def foro(t, asse, c, q):
    """Diametro utile di un foro (0 se non c'e'): doppio del raggio minimo visto dall'asse alla quota q."""
    i = 'XYZ'.index(asse); u, v = [k for k in range(3) if k != i]; o = [0.0] * 3; o[i], o[u], o[v] = q, *c; best = 1e9
    for k in range(120):
        d = [0.0] * 3; d[u], d[v] = math.cos(math.pi * k / 60 + .01), math.sin(math.pi * k / 60 + .01)
        h = t.ray_cast(Vector(o), Vector(d), 40.0)
        if h[0] is not None:
            best = min(best, h[3])
    return 2 * best if best < 1e8 else 0.0


def larghezza(t, p, asse):
    """Distanza fra le due pareti attorno al punto p lungo un asse."""
    d = Vector([1.0 if 'XYZ'[k] == asse else 0.0 for k in range(3)]); a, b = t.ray_cast(Vector(p), d, 60), t.ray_cast(Vector(p), -d, 60)
    return (a[3] if a[0] else 99) + (b[3] if b[0] else 99)


FB, FCc, GBb, GCc = (np.array(D.objects[n].matrix_world.translation) * 1000 for n in ('Fre_Amm_PuntoB', 'Fre_Amm_PuntoC', 'Acc_Amm_PuntoB', 'Acc_Amm_PuntoC'))
fc, gc = (PY, PZ), (AX, AZ)
print(f'   {"accoppiamento":46s} {"foro v3":>8s} {"foro v2":>8s} {"pezzo":>7s} {"gioco":>6s}')


def riga(nome, v3_, v2_, pezzo, minimo, massimo=99.0, nota=''):
    g = v3_ - pezzo; s2 = f'{v2_:8.2f}' if v2_ else '       -'
    print(f'   {nome:46s} {v3_:8.2f} {s2} {pezzo:7.2f} {g:6.2f}  {nota}')
    if not minimo - 0.03 <= g <= massimo + 0.03:
        ko(f'tolleranza {nome}: gioco {g:.2f}, atteso {minimo}..{massimo}')


F = lambda n, asse, c, q: foro(B3[n], asse, c, q)
F2 = lambda n, asse, c, q: foro(bvh2(n), asse, c, q)
riga('608 del freno, destra: sede nella base', F('Base', 'X', fc, 26.5), F2('Base_Telaio', 'X', fc, 26.5), 22, 1.0, 1.3)
riga('608 del freno, sinistra: sede nella base', F('Base', 'X', fc, -26.5), F2('Base_Telaio', 'X', fc, -26.5), 22, 1.0, 1.3)
riga('608 del gas, davanti: sede nella leva', F('Leva', 'Y', gc, 32.0), F2('Acc_Supporto', 'Y', gc, 32.0), 22, 1.0, 1.3)
riga('608 del gas, dietro: sede nella leva', F('Leva', 'Y', gc, 66.5), F2('Acc_Supporto', 'Y', gc, 66.5), 22, 1.0, 1.3)
riga('M8x80 nella leva', F('Leva', 'X', fc, 5.0), F2('Fre_Braccio', 'X', fc, 5.0), 8, 0.7, 0.8)
riga('M8x100 nell\'innesto', F('Innesto', 'Y', gc, 5.0), F2('Acc_Mozzo', 'Y', gc, 5.0), 8, 0.7, 0.8)
riga('testa della M8x100 (esagono 13) nell\'innesto', F('Innesto', 'Y', gc, -12.0), F2('Acc_Mozzo', 'Y', gc, -12.0), 13, 0.7, 0.8, 'incastrata: non gira')
riga('M8x80 nel giunto', F('Fre_Giunto', 'X', fc, -32.0), F2('Fre_Giunto', 'X', fc, -32.0), 8, 0.7, 0.8)
riga('M8x100 nel giunto', F('Acc_Giunto', 'Y', gc, 81.5), F2('Acc_Giunto', 'Y', gc, 81.5), 8, 0.7, 0.8)
riga('dado M8 nel giunto del freno', F('Fre_Giunto', 'X', fc, -38.0), F2('Fre_Giunto', 'X', fc, -38.0), 13, 0.35, 0.5, 'incastrato: non gira')
riga('dado M8 nel giunto del gas', F('Acc_Giunto', 'Y', gc, 76.0), F2('Acc_Giunto', 'Y', gc, 76.0), 13, 0.35, 0.5, 'incastrato: non gira')
riga('alberino del potenziometro freno nel giunto', F('Fre_Giunto', 'X', fc, -56.8), F2('Fre_Giunto', 'X', fc, -57.5), 6, 0.7, 0.8, 'lo stringono i grani')
riga('alberino del potenziometro gas nel giunto', F('Acc_Giunto', 'Y', gc, 97.5), F2('Acc_Giunto', 'Y', gc, 97.5), 6, 0.7, 0.8, 'lo stringono i grani')
riga('boccola M7 del potenziometro freno', F('Base', 'X', fc, -64.6), F2('Base_Telaio', 'X', fc, -64.6), 7, 0.7, 0.8)
riga('boccola M7 del potenziometro gas', F('Leva', 'Y', gc, 104.5), F2('Acc_Supporto', 'Y', gc, 104.5), 7, 0.7, 0.8)
riga('corpo del potenziometro freno nella carenatura', F('Base', 'X', fc, -67.2), 0, 17, 1.0)
riga('corpo del potenziometro gas nella carenatura', F('Leva', 'Y', gc, 107.2), 0, 17, 1.0)
riga('M3x16 occhiello freno, testa / filetto', F('Leva', 'X', FB[1:], FB[0] + 4.5), F2('Fre_AttaccoAmm', 'X', FB[1:], FB[0] + 4.5), 3, 0.6, 0.8, f"filetto: foro {F('Leva', 'X', FB[1:], FB[0] - 5.5):.2f}")
riga('M3x20 occhiello gas sulla leva, testa / filetto', F('Leva', 'Y', (GBb[0], GBb[2]), GBb[1] - 4.2), F2('Fre_AttaccoAmm', 'Y', (GBb[0], GBb[2]), GBb[1] - 4.2), 3, 0.6, 0.8,
     f"filetto: foro {F('Leva', 'Y', (GBb[0], GBb[2]), GBb[1] + 5.5):.2f}")
riga('M3x16 occhiello gas sull\'innesto, testa / filetto', F('Innesto', 'Y', (GCc[0], GCc[2]), GCc[1] + 4.5), F2('Acc_Mozzo', 'Y', (GCc[0], GCc[2]), GCc[1] + 4.5), 3, 0.6, 0.8,
     f"filetto: foro {F('Innesto', 'Y', (GCc[0], GCc[2]), GCc[1] - 4.5):.2f}")
riga('M3x16 occhiello freno sulla base', F('Base', 'X', FCc[1:], FCc[0] + 4.0), F2('Base_Telaio', 'X', FCc[1:], FCc[0] + 4.0), 3, 0.6, 0.8)
riga('dado M3 nella base (esagono 5.5)', F('Base', 'X', FCc[1:], 35.2), F2('Base_Telaio', 'X', FCc[1:], 36.5), 5.5, 0.35, 0.5, 'incastrato: non gira')
for nome, n3, n2, p, asse in (('fessura occhiello freno sulla leva', 'Leva', 'Fre_AttaccoAmm', FB + (0, 0, 0), 'X'), ('fessura occhiello freno sulla base', 'Base', 'Base_Telaio', FCc + (0, 0, 0), 'X'),
                              ('fessura occhiello gas sulla leva', 'Leva', 'Fre_AttaccoAmm', GBb, 'Y'), ('fessura occhiello gas sull\'innesto', 'Innesto', 'Acc_Mozzo', GCc, 'Y')):
    i = 'XYZ'.index(asse); lat = [k for k in range(3) if k != i]
    q = np.array(p, float); q[lat[0]] += 2.6; q[lat[1]] += 0.6                                    # fuori dal foro della vite, dentro l'occhiello
    riga(nome, larghezza(B3[n3], q, asse), larghezza(bvh2(n2), q, asse), 5, 0.35, 0.5)
FORI_TAVOLO, PB_ = [(x, y) for x in (-45.0, 45.0) for y in (18.0, 88.0)], -148.1      # tavolino del simulatore: 90 x 70, M6 da sotto
for x, y in FORI_TAVOLO:
    riga(f'vite M6 dal tavolino ({x:.0f}, {y:.0f})', F('Base', 'Z', (x, y), PB_ + 4.0), 0, 6, 0.7, 0.8)
    riga(f'dado M6 nel mozzo ({x:.0f}, {y:.0f}), esagono 10', F('Base', 'Z', (x, y), PB_ + 12.0), 0, 10, 0.35, 0.5, 'incastrato: non gira')
_B1 = D.objects['Acc_Bottone1']; B1_GIRO = math.radians(_B1.get('giro_z', 0.0)); B1_PERNO = tuple(_B1.get('perno', (61.73, -45.67)))
B1_ASSE = Vector((math.cos(B1_GIRO), math.sin(B1_GIRO), 0.0))                     # asse del pulsante del mignolo, verso fuori


def foro_obliquo(t, c, asse):
    """Come foro(), ma lungo un asse qualunque passante per c."""
    u = asse.cross(Vector((0, 0, 1))).normalized(); v = asse.cross(u).normalized(); best = 1e9
    for k in range(120):
        a = math.pi * k / 60 + .01; h = t.ray_cast(Vector(c), u * math.cos(a) + v * math.sin(a), 40.0)
        if h[0] is not None:
            best = min(best, h[3])
    return 2 * best if best < 1e8 else 0.0


_dx, _dy = 63.2 - B1_PERNO[0], -61.17 - B1_PERNO[1]
_c1 = (B1_PERNO[0] + math.cos(B1_GIRO) * _dx - math.sin(B1_GIRO) * _dy, B1_PERNO[1] + math.sin(B1_GIRO) * _dx + math.cos(B1_GIRO) * _dy, 23.0)
riga(f'pulsante del mignolo (Sanwa 30), girato di {math.degrees(B1_GIRO):.0f} gradi', foro_obliquo(B3['Manopola'], _c1, B1_ASSE),
     F2('Acc_Manopola', 'X', (-61.17, 23.0), 63.2), 30, 0.15, 0.3)
riga('pulsante sul dorso (Sanwa 30)', F('Manopola', 'Z', (29.74, -62.71), 63.5), F2('Acc_SquadraBottone', 'Z', (29.74, -62.71), 63.5), 30, 0.15, 0.3)
riga('grano M3x5 nella manopola', F('Manopola', 'Y', (6.6, -10.5), -26.0), 0, 3, 0.6, 0.8)
riga('dado M3 nella manopola (esagono 5.5)', F('Manopola', 'Y', (6.6, -10.5), -22.5), 0, 5.5, 0.35, 0.5, 'incastrato: non gira')


# coda di rondine: distanza fra le facce affacciate, lungo la normale del maschio
def gioco_coda():
    p, t = punti(D.objects['Innesto']), tri('Innesto'); c = p[t].mean(1); e = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); ar = np.linalg.norm(e, axis=1); n = e / np.maximum(ar, 1e-9)[:, None]
    out = {}
    for nome, k in (('fianchi', (np.abs(n[:, 2]) < .2) & (np.abs(n[:, 0]) > .5) & (n[:, 1] > .3) & (c[:, 1] < -13.6) & (c[:, 1] > -19.7) & (c[:, 2] < 2)),
                    ('dietro', (n[:, 1] < -.98) & (c[:, 1] < -20.3)), ('in cima (battuta)', (n[:, 2] > .9) & (c[:, 1] < -10.5) & (c[:, 1] > -19.5) & (c[:, 2] > 12.5))):
        idx = np.where(k & (ar > 1e-4))[0]; v = []
        for i in idx[::max(1, len(idx) // 400)]:
            for s in (p[t[i]].mean(0), (p[t[i][0]] * 2 + c[i]) / 3, (p[t[i][1]] * 2 + c[i]) / 3):
                h = B3['Manopola'].ray_cast(Vector(s + n[i] * 1e-3), Vector(n[i]), 3.0)
                if h[0] is not None:
                    v.append(h[3])
        out[nome] = (min(v), float(np.median(v))) if v else (0, 0)
    return out


for k, (mn, md) in gioco_coda().items():
    print(f'   coda di rondine, {k:20s} gioco {md:.2f} (minimo {mn:.2f})')
    if not (0.15 if 'cima' in k else 0.3) < md < 0.5:
        ko(f'gioco della coda di rondine {k}: {md:.2f}')
mm = lambda n, i, f: f(punti(D.objects[n])[:, i])
raggio = lambda n, o, d: B3[n].ray_cast(Vector(o), Vector(d))[3]
lv = punti(D.objects['Leva']); pr = lv[(np.hypot(lv[:, 1] - PY, lv[:, 2] - PZ) < 6.2)]
jf, ja = punti(D.objects['Fre_Giunto']), punti(D.objects['Acc_Giunto'])
sf, sa = jf[np.hypot(jf[:, 1] - PY, jf[:, 2] - PZ) > 8][:, 0].min(), ja[np.hypot(ja[:, 0] - AX, ja[:, 2] - AZ) > 8][:, 1].max()       # spalle dei giunti
wf, wa = -58.0 - raggio('Base', (-58.0, PY + 5, PZ), (-1, 0, 0)), 100.0 + raggio('Leva', (5.0, 100.0, AZ), (0, 1, 0))                    # parete, lato dadino
assiali = [('leva fra i due 608 del freno', 46.0 - (pr[:, 0].max() - pr[:, 0].min()), 0.2, 0.4, ''),
           ("distanziale del gas piu' lungo degli spallamenti", 28.0 - (98.0 - raggio('Leva', (10.6, 0.0, AZ - 1), (0, 1, 0)) - raggio('Leva', (10.6, 98.0, AZ - 1), (0, -1, 0))), 0.1, 0.3, 'stringe i cuscinetti, non la plastica'),
           ('punta M8x80 - alberino del potenziometro', mm('Fre_Perno', 0, np.min) - mm('Fre_Potenziometro', 0, np.max), 0.8, 9, "la vite puo' essere 0.6 piu' lunga"),
           ('punta M8x100 - alberino del potenziometro', mm('Acc_Potenziometro', 1, np.min) - mm('Acc_Vite', 1, np.max), 1.95, 9, "la vite puo' essere 1.75 piu' lunga"),
           ('punta M8x80 - fondo del foro nel giunto', raggio('Fre_Giunto', (-47.9, PY + 3.9, PZ), (-1, 0, 0)) - 0.1, 0.8, 9, ''),
           ('punta M8x100 - fondo del foro nel giunto', raggio('Acc_Giunto', (3.9, 89.2, AZ), (0, 1, 0)) - 0.1, 1.75, 9, ''),
           ('alberino del freno dentro il giunto', mm('Fre_Potenziometro', 0, np.max) - mm('Fre_Giunto', 0, np.min), 6.0, 12, 'tutta la zigrinatura (7)'),
           ('alberino del gas dentro il giunto', mm('Acc_Giunto', 1, np.max) - mm('Acc_Potenziometro', 1, np.min), 6.0, 12, 'tutta la zigrinatura (7)'),
           ('posto per dadino e chiave, freno', sf - wf, 5.4, 9, 'chiave fino a 5 mm'), ('posto per dadino e chiave, gas', wa - sa, 5.4, 9, 'chiave fino a 5 mm'),
           ('filetto oltre la parete, freno', 6.2 - (wf + 66.6), 2.7, 9, 'rondella 0.5 + dado 2'), ('filetto oltre la parete, gas', 6.2 - (106.5 - wa), 2.7, 9, 'rondella 0.5 + dado 2'),
           ('sede del dentino antirotazione, freno (sporge 1.9)', raggio('Base', (-70.0, PY, PZ + 7.8), (1, 0, 0)) - 3.4, 2.0, 3, ''),
           ('sede del dentino antirotazione, gas (sporge 1.9)', raggio('Leva', (7.8, 110.0, AZ), (0, -1, 0)) - 3.5, 2.0, 3, '')]
print('   in lunghezza (mm):')
for n, g, lo, hi, nota in assiali:
    print(f'      {n:52s} {g:5.2f}   {nota}')
    if not lo - 0.03 <= g <= hi:
        ko(f'{n}: {g:.2f}')

print('   viti M6 dal tavolino: plastica stretta fra dado e tavolino, sede del dado aperta in alto')
for x, y in FORI_TAVOLO:
    giu = [B3['Base'].ray_cast(Vector((x + 4.2 * math.cos(k * math.pi / 3 + .3), y + 4.2 * math.sin(k * math.pi / 3 + .3), PB_ + 8.95)), Vector((0, 0, -1)), 30) for k in range(6)]
    sotto = [r[3] + 0.05 if r[0] is not None and r[1][2] < 0 else 0 for r in giu]      # dal fondo della sede alla faccia sul tavolino
    sopra = [B3['Base'].ray_cast(Vector((x + 3.0 * math.cos(k * math.pi / 3), y + 3.0 * math.sin(k * math.pi / 3), PB_ + 10.0)), Vector((0, 0, 1)), 80)[0] for k in range(6)]
    pieno = min(v or 0 for v in sotto)
    print(f'      ({x:.0f}, {y:.0f}): sotto il dado {pieno:.2f} mm di PLA, sede {"aperta" if not any(sopra) else "CHIUSA"} verso l\'alto')
    if pieno < 8.5 or any(sopra):
        ko(f'mozzo M6 ({x:.0f}, {y:.0f})')

# ================================================================== 8. montaggio
print('8. MONTAGGIO')


def sposta(p, s):
    """Punti p spostati di s: (dx, dy, dz), oppure (asse, (u, v), gradi) = rotazione attorno a un asse, oppure una lista dei due."""
    if isinstance(s, list):
        for q in s:
            p = sposta(p, q)
        return p
    if isinstance(s[0], str):
        i = 'XYZ'.index(s[0]); u, v = [k for k in range(3) if k != i]; a = math.radians(s[2]); q = p.copy(); U, V = p[:, u] - s[1][0], p[:, v] - s[1][1]
        q[:, u], q[:, v] = s[1][0] + U * math.cos(a) - V * math.sin(a), s[1][1] + U * math.sin(a) + V * math.cos(a); return q
    return p + np.array(s)


def percorso(nome, mobili, ostacoli, passi, freno=0, gas=0, ignora=None, scarto=None):
    """Sposta i pezzi lungo i passi (mm) e cerca contatti. scarto = {pezzo: spostamento} per gli ostacoli che si toccano di taglio."""
    posa(freno, gas); scarto = scarto or {}; OS = {n: albero(n, scarto.get(n, (0, 0, 0))) for n in ostacoli}; urti = {}
    for s in passi:
        for m in mobili:
            pm = sposta(punti(D.objects[m]), s); A = BVHTree.FromPolygons(pm.tolist(), tri(m).tolist())
            for n in ostacoli:
                for i, _ in A.overlap(OS[n]):
                    c = pm[tri(m)[i]].mean(0)
                    if not (ignora and ignora(c, s)):
                        urti.setdefault((m, n), []).append((s, c.round(1).tolist()))
    posa(0, 0)
    print(f'   {nome}: ' + ('OK' if not urti else '; '.join(f'{m} x {n} ({len(v)} contatti, il primo spostando di {v[0][0]} in {v[0][1]})' for (m, n), v in urti.items())))
    if urti:
        ko('montaggio: ' + nome)
    return not urti


su = lambda *z: [(0, 0, v) for v in z]
Z = (.5, 1, 2, 4, 7, 10, 14, 18, 24, 30, 40, 60)
CUS = ['Fre_Cuscinetto_DX', 'Fre_Cuscinetto_SX']; GAS = ['Acc_Cuscinetto_A', 'Acc_Cuscinetto_B', 'Acc_Distanziale']
RAGGI = [Vector(v).normalized() for v in ((.0123, .0071, 1), (.31, .17, -.9), (-.57, .43, .61))]


def dentro(B, p):
    """Il punto e' nel solido? Parita' dei colpi su tre raggi, a maggioranza."""
    s = 0
    for d in RAGGI:
        n, q = 0, Vector(p)
        while (h := B.ray_cast(q, d))[0] is not None:
            n += 1; q = h[0] + d * 1e-3
        s += n % 2
    return s >= 2


def bocca(pezzo, c, asse, r=20.0, h=0.2):
    """Diametro del tondo piu' grande che dal perno riesce a uscire dalla forcella restando fra le guance."""
    g = np.arange(-r, r + h / 2, h); B = albero(pezzo); k = len(g) // 2
    p = (lambda s, u, v: (c[0] + s, c[1] + u, c[2] + v)) if asse == 'X' else (lambda s, u, v: (c[0] + u, c[1] + s, c[2] + v))
    pieno = np.array([[any(dentro(B, p(s, u, v)) for s in (0, -2.3, 2.3)) for v in g] for u in g])
    dist = distance_transform_edt(~pieno) * h; lo, hi = 0.0, r
    for _ in range(20):
        m = (lo + hi) / 2; L = label(dist >= m)[0]; z = L[k, k]
        if z and (z in L[0] or z in L[-1] or z in L[:, 0] or z in L[:, -1]):
            lo = m
        else:
            hi = m
    return 2 * lo


print('   -- bocca delle forcelle: diametro che ci passa, contro quello dell\'occhiello')
for n_, pz_, pt_, as_, d_ in (('freno, sulla leva', 'Leva', 'Fre_Amm_PuntoB', 'X', 9.0), ('freno, sulla base', 'Base', 'Fre_Amm_PuntoC', 'X', 8.5),
                              ('gas, sulla leva', 'Leva', 'Acc_Amm_PuntoB', 'Y', 9.0), ("gas, sull'innesto", 'Innesto', 'Acc_Amm_PuntoC', 'Y', 8.5)):
    v_ = bocca(pz_, np.array(D.objects[pt_].matrix_world.translation) * 1000, as_)
    print(f'   {n_}: {v_:.1f} per {d_}')
    if v_ < d_:
        ko(f'bocca della forcella: {n_}')
print('   -- sul banco, il gruppo della leva')
percorso('608 davanti, dal naso', ['Acc_Cuscinetto_A'], ['Leva'], [(0, -y, 0) for y in (.2, 1, 3, 7, 12, 20)])
percorso('distanziale, dal dietro', ['Acc_Distanziale'], ['Leva', 'Acc_Cuscinetto_A'], [(0, y, 0) for y in (.2, 4, 12, 20, 28, 35)] + [(0, 35, z) for z in (3, 8, 14, 20, 30)], ignora=lambda c, s: s[1] > 34)
percorso('608 dietro, dalla finestra', ['Acc_Cuscinetto_B'], ['Leva', 'Acc_Cuscinetto_A', 'Acc_Distanziale'], [(0, y, 0) for y in (.2, 4, 8, 12, 16)] + [(0, 16, z) for z in (2, 5, 8, 12, 16, 20, 30)])
percorso('giunto con il dado M8, dalla finestra', ['Acc_Giunto', 'Acc_Dado'], ['Leva'] + GAS, [(0, 1.2, z) for z in (0, 2, 4, 7, 10, 14, 20, 30)])
percorso('innesto con la M8x100, da davanti (a meta\' corsa)', ['Innesto', 'Acc_Vite'], ['Leva', 'Acc_Cuscinetto_A', 'Acc_Cuscinetto_B', 'Acc_Distanziale', 'Acc_Giunto'],
         [(0, -y, 0) for y in (.3, 1, 2, 4, 7, 10, 15, 25, 50, 100)], gas=20)
percorso('dadino del potenziometro del gas, dalla finestra', ['Acc_DadoPot'], ['Leva', 'Acc_Giunto'], [(0, -.25, z) for z in (0, 2, 4, 7, 10, 14, 20, 30)])
percorso('potenziometro del gas, da dietro', ['Acc_Potenziometro'], ['Leva', 'Acc_Giunto', 'Acc_Vite'], [(0, y, 0) for y in (.2, 2, 5, 10, 20, 30)])
AG, AF = ['Acc_Amm_Corpo', 'Acc_Amm_Stelo', 'Acc_Amm_Molla'], ['Fre_Amm_Corpo', 'Fre_Amm_Stelo', 'Fre_Amm_Molla']
via = lambda g, k, piano: (k * math.cos(math.radians(g)), 0, k * math.sin(math.radians(g))) if piano == 'XZ' else (0, k * math.cos(math.radians(g)), k * math.sin(math.radians(g)))
K_ = (.4, 1, 1.6, 2.3, 3, 4, 6, 9, 13, 20)
G_ = (.3, .7, 1.2, 2, 3, 4, 5, 6, 7.5, 9, 11, 14)
percorso("ammortizzatore del gas: prima l'occhiello sull'innesto (ammortizzatore girato in fuori)", AG, ['Innesto', 'Leva'], [[('Y', (GCc[0], GCc[2]), 14.0), via(-68.5, k, 'XZ')] for k in K_])
percorso("ammortizzatore del gas: poi quello sulla leva, spinto dentro da destra", AG, ['Innesto', 'Leva'], [('Y', (GCc[0], GCc[2]), g) for g in G_])
print('   -- la base')
for n, v in (('Fre_Cuscinetto_DX', -1), ('Fre_Cuscinetto_SX', 1)):
    percorso(f'608 del freno ({n[-2:]}), dalla fessura', [n], ['Base', 'Base_Pad'], [(v * x, 0, 0) for x in (.2, 2, 4, 7.4)] + [(v * 7.4, 0, z) for z in Z])
percorso('giunto con il dado M8, dalla finestra', ['Fre_Giunto', 'Fre_Dado'], ['Base'] + CUS, [(-x, 0, 0) for x in (.2, 1, 2, 3.4)] + [(-3.4, 0, z) for z in Z])
GRUPPO = sorted(n for n in FRE_M if n not in ('Fre_Perno', 'Fre_Distanziale', 'Fre_Giunto', 'Fre_Dado') and '_Amm_' not in n) + [n for n in AMM if n.startswith('Acc')]
percorso('gruppo leva completo nella base, dall\'alto (inclinato di 15 gradi)', GRUPPO, ['Base', 'Base_Pad', 'Fre_Giunto', 'Fre_Dado'] + CUS, [(0, .2588 * k, .9659 * k) for k in Z], freno=15)
percorso('perno M8x80 con il distanziale, da destra', ['Fre_Perno', 'Fre_Distanziale'], ['Base', 'Leva', 'Fre_Giunto'] + CUS + [n for n in TUTTI if n.startswith('Acc_')],
         [(x, 0, 0) for x in (.5, 2, 5, 10, 20, 40, 85)], ignora=lambda c, s: False)
percorso('dadino del potenziometro del freno, dalla finestra', ['Fre_DadoPot'], ['Base', 'Fre_Giunto'], [(.25, 0, z) for z in (0, 2, 4, 7, 10, 14, 20, 30)])
percorso('potenziometro del freno, da sinistra', ['Fre_Potenziometro'], ['Base', 'Fre_Giunto', 'Fre_Perno'], [(-x, 0, 0) for x in (.2, 2, 5, 10, 20, 30)])
percorso("ammortizzatore del freno: prima l'occhiello sulla leva (ammortizzatore alzato)", AF, ['Leva', 'Base', 'Fre_Perno'], [[('X', tuple(FB[1:]), 14.0), via(-37.5 + 14 * 0, k, 'YZ')] for k in K_])
percorso("ammortizzatore del freno: poi quello sulla base, spinto dentro dall'alto", AF, ['Leva', 'Base', 'Fre_Perno'], [('X', tuple(FB[1:]), g) for g in G_])
print('   -- la manopola')
percorso('pulsante del mignolo, dal lato mano', ['Acc_Bottone1'], ['Manopola'], [tuple(-x * B1_ASSE) for x in (.3, 2, 5, 10, 20, 30, 40, 50)])
percorso('pulsante sul dorso, dal lato mano', ['Acc_Bottone2'], ['Manopola'], su(-.3, -2, -5, -10, -20, -30, -40))
MOB = ['Manopola', 'Acc_Bottone1', 'Acc_Bottone2']
percorso('manopola completa sull\'innesto, dall\'alto', MOB, [n for n in TUTTI if n not in MOB + ['Acc_GranoManopola']], su(.35, .7, 1.2, 2, 4, 6, 8, 11, 14, 17, 20, 24, 28, 32, 36, 40, 50),
         ignora=lambda c, s: -12.6 < c[0] < -2.2 and -21.2 < c[1] < -18.3 and c[2] - s[2] < -11)                          # la linguetta si flette: il suo dente striscia
for n, v in (('Base_ViteAmm', (-1, 0, 0)), ('Fre_ViteAmm', (1, 0, 0)), ('Acc_ViteAmmB', (0, -1, 0)), ('Acc_ViteAmmC', (0, 1, 0))):
    casa = {'Base_ViteAmm': 'Base', 'Fre_ViteAmm': 'Leva', 'Acc_ViteAmmB': 'Leva', 'Acc_ViteAmmC': 'Innesto'}[n]          # li' si avvita
    altri = [m for m in TUTTI if m != n and m != casa and not (m.endswith('_Stelo') or m.endswith('_Corpo'))]
    altri = [m for m in altri if m not in MOB + ['Acc_GranoManopola']]
    percorso(f'{n}', [n], altri, [tuple(c * k for c in v) for k in (.3, 2, 6, 12, 20, 30, 45)])


print('   -- scatto della manopola')
DENTE = lambda c: -12.6 < c[0] < -2.2 and -21.6 < c[1] < -18.3 and c[2] < -10


def tocca(dz, dy=0.0):
    """Il dente della linguetta tocca l'innesto se la manopola si sposta di (dy, dz)?"""
    p = punti(D.objects['Manopola']) + np.array([0, dy, dz]); t = tri('Manopola'); k = [i for i, _ in BVHTree.FromPolygons(p.tolist(), t.tolist()).overlap(B3['Innesto'])]
    return any(DENTE(p[t[i]].mean(0)) for i in k)


gl, gi = punti(D.objects['Manopola']), punti(D.objects['Innesto'])
k = (gl[:, 0] > -12.3) & (gl[:, 0] < -2.5) & (gl[:, 2] < -11.4) & (gl[:, 2] > -15.2) & (gl[:, 1] > -22) & (gl[:, 1] < -16)
presa = gl[k][:, 1].max() - gi[:, 1].min(); libero = raggio('Manopola', (-7.4, -23.1, -12.5), (0, -1, 0)); lungo = 9.5 + 11.5
print(f'   alzata di 0.1: {"tocca" if tocca(.1) else "libera"};  alzata di 0.6: {"trattenuta" if tocca(.6) else "SFUGGE"};  presa del dente {presa:.2f} mm;  spazio dietro la linguetta {libero:.1f} mm;  '
      f'allungamento del PLA allo scatto {150 * 2.0 * presa / lungo ** 2:.2f}%')
if tocca(.1) or not tocca(.6) or presa < 1.2 or libero < presa + 1 or 150 * 2.0 * presa / lungo ** 2 > 1.5:
    ko('scatto della manopola')

# ================================================================== 9. attrezzi
def solido(pezzi):
    """BVH di un attrezzo: ('c', p0, p1, r) cilindro, ('b', centro, assi u v w, semilati) scatola."""
    V, Q = [], []
    for s in pezzi:
        if s[0] == 'c':
            p0, p1, r = Vector(s[1]), Vector(s[2]), s[3]; e = (p1 - p0).normalized(); u = e.orthogonal().normalized(); v = e.cross(u); k = len(V); n = 20
            for p in (p0, p1):
                V += [p + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * r for i in range(n)]
            Q += [[k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i] for i in range(n)] + [[k + i for i in range(n)], [k + n + i for i in range(n)]]
        elif s[0] == 'p':                                              # poligono convesso (u, w) estruso lungo A per +- s
            o, A, u, w, sp, P = s[1:]; k, n = len(V), len(P)
            V += [o + A * e * sp + u * a + w * b for e in (-1, 1) for a, b in P]
            Q += [[k + i, k + (i + 1) % n, k + n + (i + 1) % n, k + n + i] for i in range(n)] + [[k + i for i in range(n)], [k + n + i for i in range(n)]]
        else:
            c, (u, v, w), (a, b, h) = Vector(s[1]), [Vector(x) for x in s[2]], s[3]; k = len(V)
            V += [c + u * a * i + v * b * j + w * h * l for i in (-1, 1) for j in (-1, 1) for l in (-1, 1)]
            Q += [[k + i for i in f] for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))]
    return BVHTree.FromPolygons([tuple(p) for p in V], Q)


def attrezzo(nome, forme, presenti, freno=0, gas=0):
    """forme = [(descrizione, pezzi)]: basta che una posizione sia libera."""
    posa(freno, gas); OS = {n: albero(n) for n in presenti}; liberi, colpe = [], []
    for d, f in forme:
        T = solido(f); u = [n for n in presenti if T.overlap(OS[n])]
        (liberi if not u else colpe).append(d if not u else f'{d}: {", ".join(u)}')
    posa(0, 0); print(f'   {nome}: ' + (f'OK ({len(liberi)} posizioni su {len(forme)}: {", ".join(liberi)})' if liberi else 'NON ENTRA: ' + '; '.join(colpe)))
    if not liberi:
        ko(f'attrezzo: {nome}')
    return len(liberi)


def ruota(asse, g):
    """Versori (asse, u, w): w = 'verso il manico', g gradi dalla verticale."""
    a = math.radians(g); A = Vector((1, 0, 0)) if asse == 'X' else Vector((0, 1, 0)); lat = Vector((0, 1, 0)) if asse == 'X' else Vector((1, 0, 0))
    w = Vector((0, 0, 1)) * math.cos(a) + lat * math.sin(a); return A, A.cross(w), w


def chiave_aperta(asse, c, q0, q1, af, testa, g, manico=110.0, largo=5.0):
    """Chiave aperta: testa tonda di raggio 'testa' attorno al dado e manico lungo w. q0..q1 = spessore lungo l'asse."""
    A, u, w = ruota(asse, g); m = (q0 + q1) / 2; s = abs(q1 - q0) / 2; o = Vector((m, *c)) if asse == 'X' else Vector((c[0], m, c[1]))
    f = lambda a0, a1: [(testa * math.cos(t), testa * math.sin(t)) for t in np.linspace(math.radians(a0), math.radians(a1), 14)]
    b = math.degrees(math.acos((af / 2 + 0.05) / testa)); c_ = math.degrees(math.asin(af * 0.6 / testa))             # ganasce ai lati del dado, fondo dietro
    return [('p', o, A, u, w, s, f(-b, b)), ('p', o, A, u, w, s, f(180 - b, 180 + b)), ('p', o, A, u, w, s, f(c_, 180 - c_)),
            ('b', o + w * (testa * 0.8 + manico / 2), (A, u, w), (s, largo, manico / 2))]


def brugola(asse, c, q, r0, r, corto, g, lungo=60.0, verso=1):
    """Chiave a L infilata radialmente in un giunto: braccio corto da r0, poi il lungo parallelo all'asse."""
    A, u, w = ruota(asse, g); o = Vector((q, *c)) if asse == 'X' else Vector((c[0], q, c[1])); p = o + w * (r0 + corto)
    return [('c', o + w * r0, p, r), ('c', p, p + A * lungo * verso, r)]


print('9. ATTREZZI (ingombri di chiavi normali)')
B0 = ['Base', 'Base_Pad'] + CUS
con_leva = B0 + ['Leva', 'Innesto', 'Fre_Giunto', 'Fre_Dado', 'Acc_Potenziometro']
attrezzo('M8x80, testa: chiave aperta da 13 (spessore 6)', [(f'{g:+d}', chiave_aperta('X', fc, 33.2, 39.2, 13.0, 14.5, g, 130, 7.0)) for g in range(-180, 180, 15)], con_leva)
attrezzo('M8x80, testa: bussola da 13', [('da destra', [('c', (32.4, PY, PZ), (100, PY, PZ), 9.2)])], con_leva)
attrezzo('M8x80, giunto fermo con brugola da 4', [(f'{g:+d}', brugola('X', fc, -46.4, 5.2, 2.15, 25, g, verso=-1)) for g in (-30, -15, 0, 15, 30)], B0 + ['Leva', 'Fre_Dado', 'Fre_Potenziometro'])
n4 = attrezzo('M8x100, giunto girato con brugola da 4', [(f'{g:+d}', brugola('Y', gc, 85.8, 5.2, 2.15, 25, g)) for g in (-36, -30, -20, -10, 0, 10, 20, 30, 36)], ['Leva', 'Acc_Cuscinetto_B', 'Acc_Dado', 'Innesto'])
if n4 < 7:
    ko('brugola da 4 nel giunto del gas: meno di 60 gradi per corsa')
attrezzo('dadino potenziometro freno: chiave aperta da 10 (spessore 5)', [(f'{g:+d}', chiave_aperta('X', fc, wf + 0.5, wf + 5.5, 10.0, 11.5, g, 80)) for g in (-15, 0, 15)], B0 + ['Fre_Giunto', 'Leva'])
attrezzo('dadino potenziometro gas: chiave aperta da 10 (spessore 5)', [(f'{g:+d}', chiave_aperta('Y', gc, wa - 0.5, wa - 5.5, 10.0, 11.5, g, 80)) for g in (-15, 0, 15)], ['Leva', 'Acc_Giunto', 'Innesto'])
attrezzo('grani del giunto freno: brugola da 1.5', [(f'{g:+d}', brugola('X', fc, -54.1, 7.0, 0.9, 14, g, 45, -1)) for g in (-40, -20, 0, 20, 40)], B0 + ['Leva'])
attrezzo('grani del giunto gas: brugola da 1.5', [(f'{g:+d}', brugola('Y', gc, 94.2, 7.0, 0.9, 14, g, 45)) for g in (-40, -20, 0, 20, 40)], ['Leva', 'Innesto'])
tutto = [n for n in TUTTI if n not in MOB + ['Acc_GranoManopola']]
dritto = lambda p, d, r, L0, L: [('c', Vector(p) + Vector(d) * L0, Vector(p) + Vector(d) * L, r)]
for nome, n, p, d in (('M3x16 ammortizzatore freno sulla leva', 'Fre_ViteAmm', (FB[0] + 8.7, FB[1], FB[2]), (1, 0, 0)), ('M3x20 ammortizzatore gas sulla leva', 'Acc_ViteAmmB', (GBb[0], GBb[1] - 8.7, GBb[2]), (0, -1, 0)),
                      ('M3x16 ammortizzatore gas sull\'innesto', 'Acc_ViteAmmC', (GCc[0], 38.5, GCc[2]), (0, 1, 0)), ('M3x16 ammortizzatore freno sulla base', 'Base_ViteAmm', (19.8, FCc[1], FCc[2]), (-1, 0, 0))):
    attrezzo(nome + ': cacciavite a brugola', [('dritto', dritto(p, d, 2.6, 0.3, 120))], [m for m in tutto if m != n])
for x, y in FORI_TAVOLO:
    attrezzo(f'dado M6 ({x:.0f}, {y:.0f}): si infila dall\'alto, a leva montata', [('dritto', dritto((x, y, PB_ + 9.0), (0, 0, 1), 4.9, 0.3, 120))], tutto)
attrezzo('grano della manopola: brugola da 1.5 dal palmo', [('dritta', dritto((6.6, -25.5, -10.5), (0, -1, 0), 0.9, 0.2, 60))], [n for n in TUTTI if n != 'Acc_GranoManopola'])
attrezzo('dado M3 nella pinna della base: si infila da destra', [('dritto', [('c', (36.6, FCc[1], FCc[2]), (62, FCc[1], FCc[2]), 2.95)])], [m for m in tutto if m != 'Base_ViteAmm'])

# ================================================================== 10. mano
print('10. SPAZIO PER LA MANO')


def davanti(sup, ost, x, z):
    """Distanza lungo Y fra la faccia davanti del ricciolo e il primo ostacolo."""
    h = sup.ray_cast(Vector((x, 60.0, z)), Vector((0, -1, 0)))
    if h[0] is None:
        return None
    q = [t.ray_cast(Vector((x, h[0].y + 0.3, z)), Vector((0, 1, 0)))[3] for t in ost]; q = [v for v in q if v is not None]
    return min(q) if q else None


o2 = [bvh2(n) for n in v2 if v2[n][1] is not None and n not in ('Acc_Manopola', 'Acc_Bottone1', 'Acc_Bottone2', 'Acc_VitiManopola')]
o3 = [B3[n] for n in TUTTI if n not in MOB + ['Acc_GranoManopola']]
print('   davanti al ricciolo (mm liberi); x = -48 e\' il mignolo del lato pollice, 40 il lato pulsanti'); print('   x    ' + ''.join(f'{x:7d}' for x in range(-48, 41, 8)))
R_ = {}
for nome, m, os_ in (('v2', bvh2('Acc_Manopola'), o2), ('v3', B3['Manopola'], o3)):
    r = []
    for x in range(-48, 41, 8):
        vals = [v for v in (davanti(m, os_, x, z) for z in range(-14, 13, 2)) if v is not None]; r.append(min(vals) if vals else None)
    R_[nome] = r; print(f'   {nome}   ' + ''.join(' libero' if v is None else f'{v:7.1f}' for v in r))
for x, a, b in zip(range(-48, 41, 8), R_['v2'], R_['v3']):
    if b is not None and abs(x) > 11 and b < min(a or 99, 20.0) - 1.0:
        ko(f'dita a x {x}: {b:.1f} mm liberi, la v2 ne aveva {"tutto" if a is None else round(a, 1)}')
M = np.array(v2['Acc_Rotazione'][0]) * 0
p2, t2 = v2['Acc_Manopola']; c2 = p2[t2].mean(1); e = np.cross(p2[t2[:, 1]] - p2[t2[:, 0]], p2[t2[:, 2]] - p2[t2[:, 0]]); ar = np.linalg.norm(e, axis=1); n2 = e / np.maximum(ar, 1e-12)[:, None]
# faccia su cui poggia la mano: normale verso l'alto, dietro la cresta, lontano dalla spondina
k = np.where((n2[:, 2] > .55) & (c2[:, 0] > -50) & (c2[:, 0] < 44) & (c2[:, 1] < -22) & (c2[:, 2] > 0) & (c2[:, 2] < 19))[0]; k = np.random.default_rng(2).choice(k, 1500, p=ar[k] / ar[k].sum())
sc = []
for i in k:
    h = B3['Manopola'].find_nearest(Vector(c2[i]), 6.0); sc.append((np.array(h[0]) - c2[i]) @ n2[i] if h[0] is not None else 9.0)
sc = np.array(sc); print(f'   appoggio di palmo e dita: scarto dalla v2 medio {np.abs(sc).mean():.2f} mm, 95% entro {np.percentile(np.abs(sc), 95):.2f}, massimo {sc.max():+.2f} / {sc.min():+.2f}')
if np.percentile(np.abs(sc), 95) > 0.7:
    ko('la faccia della mano non coincide con la v2')
# anello del pollice: le facce della v2 che guardano il centro del foro; + = la v3 stringe il foro
c_ = np.array((-24.0, -71.0, -2.6)); u_ = c_ - c2; r_ = np.linalg.norm(u_, axis=1); k_ = np.where((r_ < 19) & ((n2 * u_).sum(1) > .8 * r_) & (ar > 1e-6))[0]
k_ = np.random.default_rng(3).choice(k_, 800, p=ar[k_] / ar[k_].sum()); pl = []
for i in k_:
    h = B3['Manopola'].find_nearest(Vector(c2[i]), 8.0); pl.append((np.array(h[0]) - c2[i]) @ n2[i] if h[0] is not None else -9.0)
pl = np.array(pl); print(f'   anello del pollice: scarto dalla v2 medio {np.abs(pl).mean():.2f} mm, al massimo {max(pl.max(), 0):.2f} mm piu\' stretto')
if pl.max() > 0.5:
    ko("l'anello del pollice e' piu' stretto della v2")


def dentro(t, p):
    n, o, d = 0, Vector(p), Vector((0.1234, 0.2345, 0.9643)).normalized()
    while True:
        h = t.ray_cast(o, d)
        if h[0] is None:
            return n % 2 == 1
        n += 1; o = h[0] + d * 1e-3


inv = 0
for i in k[:500]:
    for h in (4.0, 9.0, 15.0, 22.0, 28.0):
        q = c2[i] + n2[i] * h
        if dentro(B3['Manopola'], q) and not any(dentro(bvh2(n), q) for n in ('Acc_Manopola', 'Acc_SquadraBottone')):
            inv += 1
print(f'   volume della mano (fino a 28 mm sopra l\'appoggio) invaso da materiale nuovo: {100 * inv / 2500:.1f}%')
if inv > 25:
    ko('materiale nuovo dove sta la mano')


# ================================================================== 11. sezioni
def sezione(p, t, asse, q, finestra=None, h=0.25):
    """Area e moduli a flessione (per fibra estrema) della sezione asse = q, sui pixel pieni dentro la finestra."""
    u, v = [i for i in range(3) if i != asse]; s = p[:, asse] - q; s = np.where(np.abs(s) < 1e-9, 1e-9, s); S = s[t] > 0; m = S.any(1) & ~S.all(1); T = t[m]; SS = S[m]
    if len(T) == 0:
        return None
    su_ = SS.sum(1) == 1; solo = np.where(su_, SS.argmax(1), (~SS).argmax(1)); r = np.arange(len(T)); a, b, c = T[r, solo], T[r, (solo + 1) % 3], T[r, (solo + 2) % 3]
    f = lambda i, j: p[i] + (p[j] - p[i]) * (s[i] / (s[i] - s[j]))[:, None]
    P1, P2 = f(a, b), f(a, c); x0, y0, x1, y1 = P1[:, u], P1[:, v], P2[:, u], P2[:, v]
    lo, hi = (min(x0.min(), x1.min()), min(y0.min(), y1.min())), (max(x0.max(), x1.max()), max(y0.max(), y1.max()))
    X = np.arange(lo[0], hi[0] + h, h) + h / 2; Y = np.arange(lo[1], hi[1] + h, h) + h / 2; pieno = np.zeros((len(X), len(Y)), bool)
    for j, y in enumerate(Y):
        k = (y0 <= y) != (y1 <= y)
        if k.any():
            xs = np.sort(x0[k] + (x1[k] - x0[k]) * (y - y0[k]) / (y1[k] - y0[k])); pieno[:, j] = np.searchsorted(xs, X) % 2 == 1
    XX, YY = np.meshgrid(X, Y, indexing='ij')
    if finestra:
        pieno &= finestra(XX, YY)
    if pieno.sum() < 10:
        return None
    x, y = XX[pieno], YY[pieno]; A = len(x) * h * h; cx, cy = x.mean(), y.mean()
    return A, ((x - cx) ** 2).sum() * h * h / np.abs(x - cx).max(), ((y - cy) ** 2).sum() * h * h / np.abs(y - cy).max()


def tabella(titolo, vecchio, nuovo, asse, quote, nomi, finestra=None):
    n3 = [nuovo] if isinstance(nuovo, str) else nuovo; print(f'   {titolo}'); R = []
    for q in quote:
        a = sezione(*v2[vecchio], asse, q, finestra); b = sezione(punti(D.objects[nuovo]), tri(nuovo), asse, q, finestra)
        if a and b:
            R.append((q, *a, *b))
    R = np.array(R); m2, m3 = R[:, 1:4].min(0), R[:, 4:7].min(0)
    print(f'      punto piu\' debole   area {m2[0]:.0f} -> {m3[0]:.0f} mm2    resistenza {nomi[0]} {m2[1]:.0f} -> {m3[1]:.0f} mm3    {nomi[1]} {m2[2]:.0f} -> {m3[2]:.0f} mm3')
    peggio = [(int(r[0]), nomi[i], r[2 + i], r[5 + i]) for r in R for i in (0, 1) if r[5 + i] < r[2 + i] * .95 and r[5 + i] < m2[1 + i] * 1.5]
    if peggio:
        print('      sezioni singole sotto la v2: ' + '; '.join(f'a {q}: {n} {x:.0f} -> {y:.0f}' for q, n, x, y in peggio))
    for i, n in ((0, 'area'), (1, nomi[0]), (2, nomi[1])):
        if m3[i] < m2[i] * 0.97:
            ko(f'{titolo}: {n} minima piu\' bassa della v2 ({m2[i]:.0f} -> {m3[i]:.0f})')


print('11. SEZIONI RESISTENTI, v2 -> v3')
tabella('gambe della leva (nella v2: colonna)', 'Fre_Braccio', 'Leva', 2, range(-92, -19, 4), ('laterale', 'in frenata'))
tabella('siluro del gas fra i cuscinetti', 'Acc_Supporto', 'Leva', 1, range(30, 70, 4), ('laterale', 'verticale'), lambda x, z: np.hypot(x - AX, z - AZ) < 19)
tabella('collo dell\'innesto (nella v2: mozzo)', 'Acc_Mozzo', 'Innesto', 1, range(-8, 26, 2), ('orizzontale', 'verticale'), lambda x, z: np.hypot(x - AX, z - AZ) < 23)
tabella('braccio dell\'ammortizzatore sull\'innesto', 'Acc_Mozzo', 'Innesto', 0, (11, 13, 15, 17, 19, 21), ('in Y', 'in Z'), lambda y, z: y > -4)
tabella('spalla destra della base', 'Base_Telaio', 'Base', 2, range(-132, -91, 4), ('lungo X', 'lungo Y'), lambda x, y: (x > 22.5) & (x < 45) & (np.abs(y - PY) < 34))
tabella('spalla sinistra della base', 'Base_Telaio', 'Base', 2, range(-132, -91, 4), ('lungo X', 'lungo Y'), lambda x, y: (x < -22.5) & (x > -45) & (np.abs(y - PY) < 34))
tabella('pinna dell\'ammortizzatore sulla base, sotto la vite', 'Base_Telaio', 'Base', 2, range(-134, -125, 2), ('lungo X', 'lungo Y'), lambda x, y: (x > 20) & (x < 41) & (y > 88))
tabella('lamina della manopola', 'Acc_Manopola', 'Manopola', 0, (-46, -38, -30, 25, 33, 41), ('lungo Y', 'verticale'), lambda y, z: y > -58)

# ================================================================== 12. pareti e mesh
print('12. PARETI E MESH')
rng = np.random.default_rng(1)
for n in CORPI + ['Fre_Giunto', 'Acc_Giunto']:
    o = D.objects[n]; p = punti(o); t = tri(n); T = B3[n]
    e1, e2 = p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]; nn = np.cross(e1, e2); ar = np.linalg.norm(nn, axis=1); nn = nn / np.maximum(ar, 1e-12)[:, None]
    i = rng.choice(len(t), 12000, p=ar / ar.sum()); u, v = rng.random((2, 12000)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    c = p[t[i, 0]] + e1[i] * u[:, None] + e2[i] * v[:, None]; sp = []
    for q, k in zip(c, nn[i]):
        h = T.ray_cast(Vector(q - k * 0.02), Vector(-k)); sp.append(h[3] if h[0] is not None else 99.0)
    sp = np.array(sp); sott = c[sp < 1.6]
    bm = bmesh.new(); bm.from_mesh(o.data); ap = sum(1 for e in bm.edges if not e.is_manifold); vol = bm.calc_volume() * 1e6; bm.free(); isole = len(gusci(n))
    d = (p.max(0) - p.min(0)).round(0)
    print(f'   {n:10s} {vol:6.1f} cm3  ingombro {d[0]:.0f} x {d[1]:.0f} x {d[2]:.0f}  spigoli aperti {ap}  corpi {isole}  parete sotto 1.6 mm sul {100 * (sp < 1.6).mean():.2f}% della superficie')
    if len(sott):
        g = {}
        for q in sott:
            g.setdefault(tuple((q // 12 * 12).astype(int)), []).append(q)
        print('              zone sottili: ' + '; '.join(f'{tuple(np.mean(v, 0).round(0).astype(int).tolist())} ({len(v)})' for _, v in sorted(g.items(), key=lambda kv: -len(kv[1]))[:6]))
    if ap or vol < 1 or isole != 1:
        ko(f'{n}: spigoli aperti {ap}, volume {vol:.1f}, corpi {isole}')

# ================================================================== 13. stampa
print('13. STAMPA (superficie che chiede supporti, cm2)')
for n in CORPI + ['Fre_Giunto', 'Acc_Giunto']:
    o = D.objects[n]; d = np.array(o['stampa'], float); d /= np.linalg.norm(d); p = punti(o); t = tri(n)
    nn = np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]); ar = np.linalg.norm(nn, axis=1) / 2; nn = nn / np.maximum(2 * ar, 1e-12)[:, None]
    q = p @ d; bed = q.max(); c = q[t].mean(1); so = (nn @ d > math.cos(math.radians(42))) & (bed - c > 0.5); sul = (nn @ d > .98) & (bed - c < 0.2)
    print(f'   {n:10s} verso il piatto {tuple(round(float(x), 2) for x in d)}  alto {q.max() - q.min():.0f}  appoggio {ar[sul].sum() / 100:.1f}  sporgenze {ar[so].sum() / 100:.1f}')

print(f'\nTOTALE PROBLEMI: {len(problemi)}')
for q in problemi:
    print('  -', q)
