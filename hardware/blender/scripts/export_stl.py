"""Esporta ogni parte stampata in un STL separato, gia' orientata per la stampa.

Esecuzione dentro Blender:  exec(open("/percorso/hardware/blender/scripts/export_stl.py").read())
Oppure headless:            blender -b hardware/blender/asnuovagen.blend --python hardware/blender/scripts/export_stl.py

Per ogni oggetto con la proprieta' 'stampa' (direzione che va verso il piatto, da STAMPA in build_meccanica.py):
ruota quella direzione su -Z, gira attorno a Z per l'ingombro minimo sul piatto, centra in XY e appoggia a z = 0.
Unita' in mm. Uscita: hardware/stl/<nome>.stl (i vecchi .stl della cartella vengono rimossi).

Microsupporti (per ugello 0.8, layer 0.67, linea 1.0: profilo Orca pla067ly): dove una superficie sospesa oltre SUP_ANG
dalla verticale si vede dal piatto, sotto il pezzo nasce una griglia di costole verticali da una linea (SUP_W), solo
dal piatto e mai appoggiate sul pezzo, che si fermano un layer sotto la superficie e a SUP_GAP_XY dalle pareti.
Sono gusci separati nello stesso STL: in Orca vanno stampati con i supporti dello slicer SPENTI. La versione senza
costole dei pezzi che le hanno resta in hardware/stl/senza_supporti/.
"""
import bpy, math, os, struct
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

D = bpy.data
OUT = os.path.normpath(os.path.join(os.path.dirname(D.filepath), '..', 'stl'))
SUFFISSO = {'Base_PadRiposo': '_TPU', 'Base_PadFinecorsa': '_TPU'}
GIU = Vector((0, 0, -1))
LAYER, LINEA = 0.67, 1.0          # profilo di stampa: altezza layer e larghezza linea (ugello 0.8)
SUP_W = 1.2                       # spessore costola: Arachne la stampa come una linea sola
SUP_PASSO = 5.0                   # passo della griglia di costole
SUP_DS = 0.5                      # campionamento lungo la costola
SUP_GAP_Z = LAYER                 # un layer vuoto fra la cima della costola e il pezzo
SUP_GAP_XY = LINEA                # distanza minima dalle pareti del pezzo
SUP_ANG = 50.0                    # si sostiene cio' che sporge oltre 50 gradi dalla verticale (le rampe a 45 no)
SUP_HMIN = 3.0                    # sotto questa quota (pieghe e raccordi vicino al piatto) il pezzo fa da se'
SUP_SVASO = 3.0                   # le costole alte si allargano verso il piatto: 1 mm ogni 3 di altezza
SUP_MIN_CAMP = 3                  # tratti di costola piu' corti (in campioni) si scartano
# pezzi che hanno bisogno di supporti: gli altri sono disegnati per stamparsi senza (rampe a 45, fori tondi, ponti
# corti come la forcella del braccio, che con l'ugello 0.8 viene bene)
SUPPORTI = {'Acc_Manopola'}


def verso_piatto(d):
    """Rotazione che porta la direzione d su -Z."""
    d = Vector(d).normalized()
    c = d.dot(GIU)
    if c > 0.999999:
        return Matrix.Identity(4)
    if c < -0.999999:
        return Matrix.Rotation(math.pi, 4, 'X')
    return d.rotation_difference(GIU).to_matrix().to_4x4()


def scrivi_stl(path, tris, nome):
    v0, v1, v2 = tris[:, 0], tris[:, 1], tris[:, 2]
    n = np.cross(v1 - v0, v2 - v0)
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    n = np.divide(n, ln, out=np.zeros_like(n), where=ln > 0)
    rec = np.zeros(len(tris), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    rec['n'] = n; rec['v'] = tris
    with open(path, 'wb') as f:
        f.write(f'{nome} - mm, orientato per la stampa'.encode()[:80].ljust(80, b' '))
        f.write(struct.pack('<I', len(tris)))
        f.write(rec.tobytes())


def supporti(co, idx):
    """Costole verticali sotto le superfici sospese viste dal piatto. Restituisce i triangoli (n, 3, 3)."""
    bvh = BVHTree.FromPolygons([Vector(v) for v in co], idx.tolist(), all_triangles=True)
    soglia = math.sin(math.radians(SUP_ANG))
    su = Vector((0, 0, 1))

    def primo(x, y):                                         # prima superficie del pezzo sopra (x, y): quota, n.z
        loc, nor, _, _ = bvh.ray_cast(Vector((x, y, -1.0)), su)
        return (None, 0.0) if loc is None else (loc.z, nor.z)

    r2 = SUP_W / 2 + SUP_GAP_XY
    giro = [(r2 * math.cos(k * math.pi / 4), r2 * math.sin(k * math.pi / 4)) for k in range(8)]
    mn, mx = co.min(axis=0), co.max(axis=0)
    righe = []                                               # (a, c, posizioni, cima sotto sbalzo, limite)
    for asse in (0, 1):                                      # 0: costole lungo X, 1: lungo Y
        a, b = asse, 1 - asse                                # a: direzione della costola, b: trasversale
        n_l = int((mx[b] - mn[b]) // SUP_PASSO)
        linee = (mn[b] + mx[b]) / 2 + (np.arange(n_l + 1) - n_l / 2) * SUP_PASSO
        cs = np.arange(mn[a] - 20, mx[a] + 20, SUP_DS)       # oltre l'ingombro: spazio per lo svaso
        for c in linee:
            sb, lim = np.full(len(cs), -np.inf), np.full(len(cs), np.inf)
            for i, t in enumerate(cs):
                P = lambda da, db: (t + da, c + db) if a == 0 else (c + db, t + da)
                h, nz = primo(*P(0, 0))
                if h is not None:
                    if -nz >= soglia:                        # sbalzo: la costola arriva a un layer dalla superficie
                        hs = [h] + [primo(*P(da, db))[0] for da, db in ((SUP_DS / 2, 0), (-SUP_DS / 2, 0),
                                                                         (0, SUP_W / 2), (0, -SUP_W / 2))]
                        lim[i] = min(x for x in hs if x is not None) - SUP_GAP_Z
                        if h >= SUP_HMIN:
                            sb[i] = lim[i]
                    else:                                    # superficie che non va sostenuta: restarne lontani
                        lim[i] = h - SUP_GAP_Z - 2 * LAYER
                for da, db in giro:                          # pareti vicine: la costola resta sotto il loro inizio
                    h2, n2 = primo(*P(da, db))
                    if h2 is not None and -n2 < soglia:
                        lim[i] = min(lim[i], h2 - SUP_GAP_Z)
            righe.append((a, c, cs, sb, lim))
    # svaso: ogni punto di sbalzo regge un cono di costole che si allarga verso il piatto
    pts = np.array([(t, c, h) if a == 0 else (c, t, h) for a, c, cs, sb, _ in righe for t, h in zip(cs, sb) if h > -np.inf])
    gusci = []
    if len(pts) == 0:
        return np.zeros((0, 3, 3))
    for a, c, cs, sb, lim in righe:
        xy = np.stack([cs, np.full(len(cs), c)], 1) if a == 0 else np.stack([np.full(len(cs), c), cs], 1)
        dist = np.linalg.norm(xy[:, None, :] - pts[None, :, :2], axis=2)
        env = (pts[None, :, 2] - SUP_SVASO * dist).max(axis=1)
        tops = np.minimum(np.maximum(sb, env), lim)
        ok = tops >= 2 * LAYER
        k = 0
        while k < len(cs):                                   # tratti consecutivi validi -> un guscio ciascuno
            if not ok[k]:
                k += 1; continue
            j = k
            while j < len(cs) and ok[j]:
                j += 1
            if j - k >= SUP_MIN_CAMP:
                gusci.append((a, c, cs[k:j], tops[k:j]))
            k = j
    out = []
    for a, c, ts, hs in gusci:
        n = len(ts)
        v = np.zeros((n, 4, 3))
        for q, (db, top) in enumerate(((-1, False), (1, False), (1, True), (-1, True))):
            v[:, q, a] = ts; v[:, q, 1 - a] = c + db * SUP_W / 2; v[:, q, 2] = hs if top else 0.0
        V = v.reshape(-1, 3)
        F = []
        for i in range(n - 1):
            for q in range(4):
                a0, a1 = 4 * i + q, 4 * i + (q + 1) % 4
                F += [(a0, a1, a1 + 4), (a0, a1 + 4, a0 + 4)]
        F += [(0, 2, 1), (0, 3, 2)]
        e = 4 * (n - 1); F += [(e, e + 1, e + 2), (e, e + 2, e + 3)]
        T = V[np.array(F)]
        if np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() < 0:
            T = T[:, ::-1]
        out.append(T)
    return np.concatenate(out) if out else np.zeros((0, 3, 3))


SENZA = os.path.join(OUT, 'senza_supporti')
os.makedirs(SENZA, exist_ok=True)
for d_ in (OUT, SENZA):
    for f in os.listdir(d_):
        if f.lower().endswith('.stl'):
            os.remove(os.path.join(d_, f))

dg = bpy.context.evaluated_depsgraph_get()
parti = sorted([o for o in D.objects if o.type == 'MESH' and 'stampa' in o and not o.name.startswith('CUT_')
                and not any(c.name == 'Archivio' for c in o.users_collection)],
               key=lambda o: o.name)
print(f"{'file':34s} {'X':>6s} {'Y':>6s} {'Z':>6s}  {'cm3':>6s}  {'appoggio mm2':>12s}  note")
for o in parti:
    oe = o.evaluated_get(dg); me = oe.to_mesh(); me.calc_loop_triangles()
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co)
    idx = np.empty(len(me.loop_triangles) * 3, dtype=np.int64); me.loop_triangles.foreach_get('vertices', idx)
    oe.to_mesh_clear()
    idx = idx.reshape(-1, 3)
    M = np.array(Matrix.Scale(1000, 4) @ verso_piatto(o['stampa']) @ o.matrix_world)          # m -> mm
    co = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    tris = co[idx]
    # una trasformazione specchiata (scala negativa) rovescia le facce: si raddrizzano dal volume con segno
    vol = np.einsum('ij,ij->i', tris[:, 0], np.cross(tris[:, 1], tris[:, 2])).sum() / 6
    if vol < 0:
        idx = idx[:, ::-1]; tris = co[idx]; vol = -vol
    # tenuta: ogni lato orientato (a, b) deve avere tanti opposti (b, a) quante volte compare (niente buchi).
    # Due n-goni vicini con vertici allineati possono scegliere la stessa diagonale (listelli ad area ~0): resta chiuso
    lati = np.concatenate([idx[:, [0, 1]], idx[:, [1, 2]], idx[:, [2, 0]]])
    u, n_k = np.unique(lati[:, 0] * len(co) + lati[:, 1], return_counts=True)
    ur, n_r = np.unique(lati[:, 1] * len(co) + lati[:, 0], return_counts=True)
    aperti = 0 if np.array_equal(u, ur) and np.array_equal(n_k, n_r) else int(np.setxor1d(u, ur).size) or 1
    # rotazione attorno a Z con il rettangolo d'ingombro piu' piccolo sul piatto
    xy = co[:, :2]
    best = min(range(0, 90), key=lambda a: np.ptp(xy @ np.array([[math.cos(math.radians(a)), math.sin(math.radians(a))],
                                                                   [-math.sin(math.radians(a)), math.cos(math.radians(a))]]), axis=0).prod())
    a = math.radians(best); rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    co = co @ rz.T
    mn, mx = co.min(axis=0), co.max(axis=0)
    co -= np.array([(mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]])
    tris = co[idx]
    # superficie appoggiata al piatto: triangoli a z = 0 rivolti in basso
    nz = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    piatto = (np.abs(tris[:, :, 2]).max(axis=1) < 0.01) & (nz[:, 2] < 0)
    appoggio = np.linalg.norm(nz[piatto], axis=1).sum() / 2
    nome = o.name + SUFFISSO.get(o.name, '') + '.stl'
    sup = supporti(co, idx) if o.name in SUPPORTI else np.zeros((0, 3, 3))
    note = [] if not aperti else [f'NON CHIUSO: {aperti} lati']
    if len(sup):
        vs = np.einsum('ij,ij->i', sup[:, 0], np.cross(sup[:, 1], sup[:, 2])).sum() / 6
        note.append(f'supporti {vs / 1000:.2f} cm3, alti fino a {sup[:, :, 2].max():.0f} mm')
        scrivi_stl(os.path.join(SENZA, nome), tris.astype(np.float32), o.name)
        tris = np.concatenate([tris, sup])
    scrivi_stl(os.path.join(OUT, nome), tris.astype(np.float32), o.name)
    dim = mx - mn
    print(f"{nome:34s} {dim[0]:6.1f} {dim[1]:6.1f} {dim[2]:6.1f}  {vol / 1000:6.2f}  {appoggio:12.0f}  {' '.join(note)}")
print(f"{len(parti)} STL in {OUT}")
