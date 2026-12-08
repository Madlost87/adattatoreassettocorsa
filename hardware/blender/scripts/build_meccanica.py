"""Genera la meccanica funzionante (base, cuscinetti, ritorni, finecorsa) nel file Blender.

Si esegue dentro Blender (anche ripetutamente: ricostruisce gli oggetti che genera):
    exec(open("hardware/blender/scripts/build_meccanica.py").read())
Tutte le misure sono in mm, Z in alto, mano dell'utente sul lato -Y.

Oggetti con prefisso:  Base_ = fissi (multistrato + parti stampate della base)
                       Fre_  = freno (ruota attorno all'asse X del perno)
                       Acc_  = acceleratore (ruota attorno all'asse Y, montato sul braccio freno)
Custom property "acquisto" = True sui componenti commerciali.
Per provare i movimenti ruota gli empty Fre_Rotazione (X, 0..-30°) e Acc_Rotazione (Y, 0..ACC_CORSA).
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

D = bpy.data
MM = 0.001

# ------------------------------------------------------------------ parametri (mm)
PY, PZ = 53.5, -106.1          # asse perno freno (parallelo a X): braccio alto 99.4 (mozzo r14 -> forcella z -20.7)
AX, AZ = 0.0, 4.3              # asse acceleratore (parallelo a Y)
PT = PZ - 30.0                 # faccia superiore del multistrato
TOL = 0.75                     # gioco sui fori (diametro)
SEAT = 23.15                   # sede cuscinetto 608: 22.15 non entrava stampata (ugello 0.8), +0.5 tutto intorno
FRENO_CORSA = 30.0             # gradi, in avanti
ACC_CORSA = 40.0               # gradi, orario visto dall'utente (oltre ~50 la manopola urta la barra sul dorso)
GX, TOR_T = 16.2, 4.0          # torretta del bottone: faccia interna delle guance (|x|) e spessore delle gambe
# ritorno freno: due molle a TRAZIONE dietro il braccio (lato utente), tirano il braccio verso l'utente
MOLLA_X = (-27.5, 27.5)        # molle ai lati del braccio, agganciate alle estremita' dei perni
MOLLA_R = 6.5                  # molla OD13 (foro dei ganci >= 9 per il perno M8)
MOLLA_K = 5.0                  # N/mm per molla: 5 kg alla manopola a fine corsa con REG_S = 0
REG_S, REG_MIN, REG_MAX = 0.0, -3.0, 5.0   # tendimolla: spostamento dell'ancoraggio (mm, + = piu' duro)
REG_WS = 8.5                   # vite di regolazione M5: distanza dall'asse del perno (passa sopra il perno)
PERNO_BR = (40.0, PZ + 27.6)   # (y, z) perno M8 sul braccio, zona piena sopra il mozzo
FRE_BRG = 23.0                 # faccia interna dei cuscinetti del freno (|x|)
M8_HOLE = (8 + TOL) / 2
MOLLA_L_RIPOSO = 52.0          # lunghezza gancio-gancio a riposo (molla L0 48 -> 4 mm di precarico)
CUL_Y0, CUL_Y1 = 6.0, 98.0     # culla: piede da y0 (dietro il fermo) a y1 (davanti al finecorsa)
LIP_HW = 19.0                  # semilarghezza dei labbri (le molle passano da |x| 21.25)
PAD_HW, PAD_DEG = 13.0, 5.0    # pad TPU: semilarghezza, spessore come rotazione (~2.5 mm a r 29)
M5_Y, M5_Z = 53.1, -25.9       # foro trasversale esistente in cima al braccio
SELLA_ZB = -23.5               # 7/12: fondo della manovella sotto il manicotto della manopola (vite 4x16 -> 4x20)
GIU_L, GIU_R = 16.0, 8.0       # manicotto stampato albero M8 -> potenziometro (al posto del giunto flessibile)
POT_SH, POT_BUSH = 15.0, 7.0   # potenziometro: albero 15 mm dalla battuta, boccola M7 lunga 7
FRE_G0, ACC_G0 = -42.1, 84.5   # inizio dei manicotti (subito dopo i dadi)

C_LEGNO = (0.76, 0.62, 0.45, 1)
C_BASE = (0.90, 0.55, 0.20, 1)
C_ACC = (0.25, 0.55, 0.90, 1)
C_ACQ = (0.55, 0.57, 0.60, 1)
C_MOLLA = (0.85, 0.80, 0.20, 1)
C_PAD = (0.15, 0.15, 0.15, 1)


# ------------------------------------------------------------------ helper geometria
def _ring(axis, c, r, a, seg, phase=0.0):
    pts = []
    for i in range(seg):
        t = phase + 2 * math.pi * i / seg
        u, v = r * math.cos(t), r * math.sin(t)
        p = {'X': (a, c[0] + u, c[1] + v), 'Y': (c[0] + u, a, c[1] + v), 'Z': (c[0] + u, c[1] + v, a)}[axis]
        pts.append(Vector(p) * MM)
    return pts


def cyl(axis, c, r, a0, a1, seg=48):
    bm = bmesh.new()
    r0 = [bm.verts.new(p) for p in _ring(axis, c, r, a0, seg)]
    r1 = [bm.verts.new(p) for p in _ring(axis, c, r, a1, seg)]
    bm.faces.new(r0); bm.faces.new(r1)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def tube(axis, c, ro, ri, a0, a1, seg=48):
    bm = bmesh.new()
    o0 = [bm.verts.new(p) for p in _ring(axis, c, ro, a0, seg)]
    o1 = [bm.verts.new(p) for p in _ring(axis, c, ro, a1, seg)]
    i0 = [bm.verts.new(p) for p in _ring(axis, c, ri, a0, seg)]
    i1 = [bm.verts.new(p) for p in _ring(axis, c, ri, a1, seg)]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((o0[i], o0[j], o1[j], o1[i]))
        bm.faces.new((i0[j], i0[i], i1[i], i1[j]))
        bm.faces.new((o0[j], o0[i], i0[i], i0[j]))
        bm.faces.new((o1[i], o1[j], i1[j], i1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def hexnut(axis, c, af, ri, a0, a1):
    return tube(axis, c, af / math.sqrt(3), ri, a0, a1, seg=6)


def box(x0, x1, y0, y1, z0, z1):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0),
                       (z0 + z1) / 2 + v.co.z * (z1 - z0))) * MM
    return bm


def rod(p0, p1, r, seg=16):
    p0, p1 = Vector(p0) * MM, Vector(p1) * MM
    d = p1 - p0
    bm = cyl('Z', (0, 0), r, 0, d.length / MM, seg)
    m = Matrix.Translation(p0) @ Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


def rot_about(bm, axis, center_mm, deg):
    c = Vector(center_mm) * MM
    m = Matrix.Translation(c) @ Matrix.Rotation(math.radians(deg), 4, axis) @ Matrix.Translation(-c)
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    return bm


def frustum(axis, sec0, a0, sec1, a1):
    """Tronco fra due rettangoli (u0, u1, v0, v1) perpendicolari ad axis, alle quote a0 e a1 (stessi (u,v) di prism)."""
    bm = bmesh.new()
    P = lambda u, v, a: Vector({'X': (a, u, v), 'Y': (u, a, v), 'Z': (u, v, a)}[axis]) * MM
    rings = [[bm.verts.new(P(u, v, a)) for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]
             for (u0, u1, v0, v1), a in ((sec0, a0), (sec1, a1))]
    bm.faces.new(rings[0]); bm.faces.new(rings[1])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def cone(axis, c, r0, r1, a0, a1, seg=48):
    """Tronco di cono: raggio r0 alla quota a0, r1 alla quota a1."""
    bm = bmesh.new()
    q0 = [bm.verts.new(p) for p in _ring(axis, c, r0, a0, seg)]
    q1 = [bm.verts.new(p) for p in _ring(axis, c, r1, a1, seg)]
    bm.faces.new(q0); bm.faces.new(q1)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((q0[i], q0[j], q1[j], q1[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def merge(*bms):
    out = bmesh.new()
    for b in bms:
        me = D.meshes.new('_tmp'); b.to_mesh(me); out.from_mesh(me); D.meshes.remove(me); b.free()
    return out


def coll(name):
    c = D.collections.get(name) or D.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def put(name, bm, coll_name, color, buy=False):
    me = D.meshes.new(name); bm.to_mesh(me); bm.free()
    o = D.objects.get(name)
    if o is None:
        o = D.objects.new(name, me)
    else:
        old = o.data
        o.data = me
        o.modifiers.clear(); o.constraints.clear()
        o.parent = None; o.matrix_world = Matrix.Identity(4)
        if old and old.users == 0:
            D.meshes.remove(old)
    me.name = name
    for cc in list(o.users_collection):
        cc.objects.unlink(o)
    coll(coll_name).objects.link(o)
    o.color = color
    o['acquisto'] = buy
    return o


def apply_bool(o, bms, op, solver='EXACT'):
    tmp = []
    for bm in bms:
        me = D.meshes.new('_bool'); bm.to_mesh(me); bm.free()
        t = D.objects.new('_bool', me); bpy.context.scene.collection.objects.link(t); tmp.append(t)
        m = o.modifiers.new('b', 'BOOLEAN'); m.operation = op; m.object = t; m.solver = solver
    dg = bpy.context.evaluated_depsgraph_get()
    new = D.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    o.modifiers.clear()
    old = o.data; o.data = new; new.name = o.name
    D.meshes.remove(old)
    for t in tmp:
        me = t.data; D.objects.remove(t); D.meshes.remove(me)


def printed(name, coll_name, color, body, union=(), cut=(), r=None, floor=None, post=(), solver='EXACT'):
    """Parte stampata: corpo + unioni -> raccordo organico r (facoltativo) -> unioni funzionali post -> tagli.
    solver 'MANIFOLD' per i pezzi con molte facce complanari (EXACT li puo' svuotare)."""
    o = put(name, body, coll_name, color)
    if union:
        apply_bool(o, list(union), 'UNION', solver)
    if r:
        fillet(o, r, floor=floor)
    if post:
        apply_bool(o, list(post), 'UNION', solver)
    if cut:
        apply_bool(o, list(cut), 'DIFFERENCE', solver)
    return o


def remove(name):
    o = D.objects.get(name)
    if o:
        me = o.data
        D.objects.remove(o)
        if me and me.users == 0:
            D.meshes.remove(me)


def unparent_keep(o):
    mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw


def parent_keep(ch, par):
    mw = ch.matrix_world.copy()
    ch.parent = par
    ch.matrix_parent_inverse = par.matrix_world.inverted()
    ch.matrix_world = mw


def pot_chain(g0, sgn):
    """Quote lungo l'asse a partire dall'inizio del manicotto (sgn = verso dal dado al potenziometro)."""
    q = lambda d: g0 + sgn * d
    mount = q(9.5 + POT_SH)                      # punta albero pot a g0+9.5
    return dict(g1=q(GIU_L), nut=(q(9.5 + POT_SH - POT_BUSH), q(9.5 + POT_SH - POT_BUSH + 3)),
                wall=(q(9.5 + POT_SH - 4), mount), mount=mount)


def sleeve(axis, c, g0, sgn):
    """Manicotto rigido stampato: foro 8 (prof. 8) + foro 6 (prof. 7), due grani M3 radiali."""
    q = lambda d: g0 + sgn * d
    a = lambda d0, d1: sorted((q(d0), q(d1)))
    holes = []
    for d in (4.0, 12.5):
        x, y = (q(d), c[0]) if axis == 'X' else (c[0], q(d))
        holes.append(cyl('Z', (x, y), 1.25, c[1], c[1] + GIU_R + 1, 16))      # foro per maschiare M3
    return cyl(axis, c, GIU_R, *a(0, GIU_L), 48), \
        [cyl(axis, c, M8_HOLE, *a(-1, 8), 32), cyl(axis, c, (6 + TOL) / 2, *a(9, GIU_L + 1), 32)] + holes


def pot_mesh(axis, c, mount, sgn):
    """Potenziometro 16 mm; sgn = verso dalla battuta al manicotto (albero), il corpo sta dall'altra parte."""
    a = lambda d0, d1: sorted((mount + sgn * d0, mount + sgn * d1))
    return merge(cyl(axis, c, 8, *a(-10, 0), 48), cyl(axis, c, 3.5, *a(0, POT_BUSH), 32),
                 cyl(axis, c, 3, *a(0, POT_SH), 32))


# ------------------------------------------------------------------ 0. reset rig e vecchi pezzi
for en in ('Fre_Rotazione', 'Acc_Rotazione'):
    e = D.objects.get(en)
    if e:
        e.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update()
for en in ('Acc_Rotazione', 'Fre_Rotazione'):
    e = D.objects.get(en)
    if e:
        for ch in list(e.children):
            unparent_keep(ch)
bpy.context.view_layer.update()

for n in ('Acc_VitePiede', 'Base_Spalla_DX', 'Base_Spalla_SX', 'Base_FinecorsaFreno', 'Base_FermoRiposo', 'Acc_Blocco', 'CUT_Acc_Blocco_Scasso', 'Acc_Tenone', 'CUT_Acc_SedeDado', 'Acc_DadoGiunto',
          'CUT_Acc_ForoPot', 'CUT_Fre_ForoPot', 'Acc_LevaRitorno', 'Acc_PernoMolla', 'Acc_MollaRitorno',
          'Acc_Tubo', 'Acc_Coperchio', 'Base_TorrettaMolla', 'Fre_Rondella_DX', 'Fre_Dado_DX'):
    remove(n)
if D.objects.get('Acc_DadoAnteriore') and not D.objects.get('Acc_TestaVite'):
    D.objects['Acc_DadoAnteriore'].name = 'Acc_TestaVite'

# ------------------------------------------------------------------ 0b. BRACCIO FRENO (hard surface, alleggerito)
# Profilo laterale (y, z) e semilarghezza frontale (z, x) in mm, braccio a riposo.
# Vincoli: mozzo sul perno (larghezza 40 = tra i distanziali), forcella per il tenone (22.2) con foro M5,
# battuta posteriore sul pad di riposo della culla (z PZ+9.6..PZ+33.6).
ARM_FRONT = [(67.5, PZ), (68.5, PZ + 20), (66, -64), (69, -42), (69, -20.7)]
ARM_BACK = [(38, -20.7), (38, -40), (40, -50), (31, PZ + 39), (30.5, PZ + 33.6), (30.5, PZ + 9.6), (36, PZ)]
ARM_HW = [(PZ - 20, 20), (PZ + 18, 20), (-68, 14), (-50, 13), (-38, 16), (-20.7, 16)]
ARM_HUB_R = 14.0
ARM_WALL, ARM_RIB = 5.0, 4.0           # spessore cornice e diagonali del traliccio
ARM_WIN = [(PZ + 38, -45)]       # asole: z0, z1 (rombo a 45 gradi: si stampa capovolto senza ponti)
ARM_GROOVE = [(ARM_BACK, PZ + 36, -44, +1), (ARM_FRONT, PZ + 18, -44, -1)]   # scanalature: profilo, z0, z1, lato
ARM_CHAMFER = 0.6                     # smusso dei soli tagli funzionali
ARM_SOFT, ARM_WIN_R, ARM_FILLET = 12.0, 5.0, 2.5   # raccordi del profilo, delle asole, degli spigoli
C_FRE = (0.78, 0.50, 0.70, 1)


def _edge_y(pts, z):
    pts = sorted(pts, key=lambda p: p[1])
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        if z0 <= z <= z1:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    raise ValueError(z)


def prism(poly, axis, a0, a1):
    """Prisma da poligono 2D (anche concavo). axis 'X': poly in (y,z); 'Y': (x,z); 'Z': (x,y)."""
    from mathutils.geometry import tessellate_polygon
    bm = bmesh.new()
    P = lambda u, v, a: Vector({'X': (a, u, v), 'Y': (u, a, v), 'Z': (u, v, a)}[axis]) * MM
    r0 = [bm.verts.new(P(u, v, a0)) for u, v in poly]
    r1 = [bm.verts.new(P(u, v, a1)) for u, v in poly]
    for tri in tessellate_polygon([[Vector((u, v, 0)) for u, v in poly]]):
        bm.faces.new([r0[i] for i in tri]); bm.faces.new([r1[i] for i in tri])
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def clip(poly, a, b, keep_left, off):
    """Taglia il poligono con la retta a->b spostata di off; tiene il lato sinistro o destro."""
    d = (b[0] - a[0], b[1] - a[1]); L = math.hypot(*d); nx, ny = -d[1] / L, d[0] / L
    sgn = 1 if keep_left else -1
    f = lambda p: sgn * ((p[0] - a[0]) * nx + (p[1] - a[1]) * ny) - off
    out = []
    for i, p in enumerate(poly):
        q = poly[(i + 1) % len(poly)]
        fp, fq = f(p), f(q)
        if fp >= 0:
            out.append(p)
        if (fp >= 0) != (fq >= 0):
            t = fp / (fp - fq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def chamfer(o, w=None):
    """Smusso hard surface (1 segmento) su tutti gli spigoli vivi, applicato."""
    bv = o.modifiers.new('Smusso', 'BEVEL'); bv.width = (w or ARM_CHAMFER) * MM; bv.segments = 1
    bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(30)
    dg = bpy.context.evaluated_depsgraph_get()
    new = D.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    o.modifiers.clear(); old_me = o.data; o.data = new; new.name = o.name; D.meshes.remove(old_me)


def soften(poly, t, tmap=None, min_deg=12.0, n=8):
    """Raccorda gli angoli del poligono (>= min_deg) con curve morbide di lunghezza t per lato.
    tmap: {indice vertice: t} per gli angoli funzionali da tenere quasi vivi."""
    P = [Vector(p) for p in poly]; N = len(P)
    seg = [(P[(i + 1) % N] - P[i]).length for i in range(N)]
    s_ = [0.0]
    for i in range(N - 1):
        s_.append(s_[-1] + seg[i])
    L = s_[-1] + seg[-1]

    def at(x):
        x %= L
        for i in range(N):
            if x <= s_[i] + seg[i] or i == N - 1:
                f = (x - s_[i]) / seg[i] if seg[i] > 0 else 0.0
                return P[i].lerp(P[(i + 1) % N], min(max(f, 0.0), 1.0))
    corners = []
    for i in range(N):
        a, b = P[i] - P[i - 1], P[(i + 1) % N] - P[i]
        if a.length > 1e-9 and b.length > 1e-9 and math.degrees(a.angle(b)) >= min_deg:
            corners.append(i)
    K = len(corners)
    zones = []
    for j, i in enumerate(corners):
        tp = (s_[i] - s_[corners[j - 1]]) % L if K > 1 else L
        tn = (s_[corners[(j + 1) % K]] - s_[i]) % L if K > 1 else L
        ti = min((tmap or {}).get(i, t), 0.45 * tp, 0.45 * tn)
        if ti > 1e-6:
            zones.append((s_[i] - ti, s_[i] + ti, i))

    def inside(x):
        return any(1e-9 < (x - a) % L < (b - a) - 1e-9 for a, b, _ in zones)
    items = [(s_[i] % L, [P[i]]) for i in range(N) if not inside(s_[i])]
    for a, b, i in zones:
        p0, p1, p2 = at(a), P[i], at(b)
        items.append((a % L, [(1 - u) ** 2 * p0 + 2 * (1 - u) * u * p1 + u * u * p2
                              for u in (k / n for k in range(n + 1))]))
    items.sort(key=lambda it: it[0])
    out = []
    for _, ps in items:
        for p in ps:
            if not out or (p - out[-1]).length > 1e-4:
                out.append(p)
    if (out[0] - out[-1]).length <= 1e-4:
        out.pop()
    return [(p.x, p.y) for p in out]


def rrect(x0, x1, y0, y1, z0, z1, t):
    """Piastra a pianta rettangolare con angoli raccordati."""
    return prism(soften([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], t), 'Z', z0, z1)


def fillet(o, r, seg=5, floor=None, ang=30.0):
    """Raccordo tondo su tutti gli spigoli vivi (convessi e concavi), applicato.
    Gli spigoli appoggiati al piano floor (faccia sul piatto di stampa) prendono solo 0.2 r."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    lay = bm.edges.layers.float.get('bevel_weight_edge') or bm.edges.layers.float.new('bevel_weight_edge')
    for e in bm.edges:
        w = 1.0 if len(e.link_faces) == 2 and e.calc_face_angle(0) > math.radians(ang) else 0.0
        if w and floor is not None and all(abs(v.co.z / MM - floor) < 0.01 for v in e.verts):
            w = 0.2
        e[lay] = w
    bm.to_mesh(o.data); bm.free()
    bv = o.modifiers.new('Raccordo', 'BEVEL'); bv.width = r * MM; bv.segments = seg
    bv.limit_method = 'WEIGHT'; bv.profile = 0.5; bv.use_clamp_overlap = True
    dg = bpy.context.evaluated_depsgraph_get()
    new = D.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    o.modifiers.clear(); old_me = o.data; o.data = new; new.name = o.name; D.meshes.remove(old_me)


def arm_grooves():
    out = []
    for pts, z0, z1, sd in ARM_GROOVE:
        zs = [z0 + (z1 - z0) * k / 16 for k in range(17)]
        # V: larga 2.4 in superficie, profonda 1.2
        band = [(_edge_y(pts, z) - sd * 2, z) for z in zs] + [(_edge_y(pts, z) + sd * 1.2, z) for z in reversed(zs)]
        bm = prism(band, 'X', -1.2, 1.2)
        for v in bm.verts:                       # restringe verso il fondo: sezione a V
            y_s = _edge_y(pts, v.co.z / MM)
            depth = max(0.0, sd * (v.co.y / MM - y_s))       # sd = verso l'interno del materiale
            v.co.x *= max(0.05, 1 - depth / 1.2)
        out.append(bm)
    return out


def arm_windows():
    wins = []
    for z0, z1 in ARM_WIN:
        zs = [z0 + (z1 - z0) * k / 12 for k in range(13)]
        reg = [(_edge_y(ARM_BACK, z) + ARM_WALL, z) for z in zs] + \
              [(_edge_y(ARM_FRONT, z) - ARM_WALL, z) for z in reversed(zs)]
        zm = (z0 + z1) / 2
        yc = (_edge_y(ARM_BACK, zm) + _edge_y(ARM_FRONT, zm)) / 2
        w = clip(reg, (yc, z0), (yc + 1, z0 + 1), True, 0)            # sotto e sopra: lati a 45 gradi
        w = clip(w, (yc, z0), (yc - 1, z0 + 1), False, 0)
        w = clip(w, (yc, z1), (yc + 1, z1 + 1), False, 0)
        w = clip(w, (yc, z1), (yc - 1, z1 + 1), True, 0)
        wins.append(prism(soften(w, 2.0), 'X', -30, 30))
    return wins


if not D.objects.get('Fre_Braccio_originale') and D.objects.get('Fre_Braccio'):
    old = D.objects['Fre_Braccio'].copy(); old.data = old.data.copy(); old.name = 'Fre_Braccio_originale'
    old.modifiers.clear(); old.parent = None; old.matrix_world = D.objects['Fre_Braccio'].matrix_world.copy()
    arch = coll('Archivio'); arch.objects.link(old); arch.hide_viewport = True; arch.hide_render = True
for n in ('CUT_Fre_ForoPerno', 'CUT_Fre_ForoM5'):
    remove(n)
# profili raccordati; restano quasi vivi solo gli angoli in cima, a filo del supporto (indici 7-8 e 6-7)
arm = put('Fre_Braccio', prism(soften(ARM_FRONT + ARM_BACK, ARM_SOFT, {len(ARM_FRONT) - 1: 1.5, len(ARM_FRONT): 1.5}), 'X', -25, 25), 'Freno', C_FRE)
apply_bool(arm, [cyl('X', (PY, PZ), ARM_HUB_R, -25, 25, 48)], 'UNION')
hw = [(x, z) for z, x in ARM_HW] + [(-x, z) for z, x in reversed(ARM_HW)]
apply_bool(arm, [prism(soften(hw, ARM_SOFT, {len(ARM_HW) - 1: 1.5, len(ARM_HW): 1.5}), 'Y', 0, 100)], 'INTERSECT')
apply_bool(arm, arm_windows(), 'DIFFERENCE')
fillet(arm, ARM_FILLET)
apply_bool(arm, [
    box(-11.1, 11.1, 20, 80, -36, -15),                                   # forcella per il tenone (22.2)
    cyl('X', PERNO_BR, M8_HOLE, -35, 35, 32),                              # perno M8 delle molle
    cyl('X', (PY, PZ), M8_HOLE, -30, 30, 32),                       # perno M8
    cyl('X', (M5_Y, M5_Z), (5 + TOL) / 2, -30, 30, 32)], 'DIFFERENCE')    # vite M5
chamfer(arm)

# ------------------------------------------------------------------ 1. misure dal braccio freno
# ancoraggio molle: perpendicolare al raggio perno->attacco, verso l'utente (massima coppia)
_ry, _rz = PERNO_BR[0] - PY, PERNO_BR[1] - PZ
_rl = math.hypot(_ry, _rz)
_ty, _tz = (-_rz / _rl, _ry / _rl) if -_rz / _rl < 0 else (_rz / _rl, -_ry / _rl)
ANCORA = (PERNO_BR[0] + MOLLA_L_RIPOSO * _ty, PERNO_BR[1] + MOLLA_L_RIPOSO * _tz)
_c, _s = math.cos(math.radians(-FRENO_CORSA)), math.sin(math.radians(-FRENO_CORSA))
PERNO_30 = (PY + _ry * _c - _rz * _s, PZ + _ry * _s + _rz * _c)
MOLLA_L_30 = math.hypot(PERNO_30[0] - ANCORA[0], PERNO_30[1] - ANCORA[1])
# (ANCORA serve ancora per la posizione della piastra; le molle non ci sono piu')

# ------------------------------------------------------------------ 2. BASE (fissa)
FC, AC_ = pot_chain(FRE_G0, -1), pot_chain(ACC_G0, 1)
VITI_BASE = []                                    # posizioni (x, y) delle viti 4x16 che fissano i pezzi alla piastra


def hole_wood(x, y):                              # passaggio della vite nel piede del pezzo
    VITI_BASE.append((x, y))
    return cyl('Z', (x, y), (4 + TOL) / 2, PT - 1, PT + 7, 24)

# Culla: spalle dei cuscinetti + ponte + labbro posteriore (riposo) + labbro anteriore (finecorsa), un solo pezzo.
# Le facce dei labbri sono il braccio stesso sottratto lungo la corsa: copie allargate (gioco ~0.8 mm) per il
# corpo, copie esatte per le tasche dei pad in TPU, che sono le sole parti che toccano (a 0° e a FRENO_CORSA).
def arm_at(deg, k=1.0, kx=1.0):
    bm = bmesh.new(); bm.from_mesh(arm.data)
    c = Vector((0, PY, PZ)) * MM
    S = Matrix.Diagonal(Vector((kx, k, k, 1.0)))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(c) @ Matrix.Rotation(math.radians(-deg), 4, 'X') @ S
                        @ Matrix.Translation(-c), verts=bm.verts)
    return bm


def bm_of(o):
    bm = bmesh.new(); bm.from_mesh(o.data); return bm


def pad_parts(lip, angs, zband):
    """Volume fra la faccia esatta del braccio (angs[0]) e la stessa spinta di PAD_DEG dentro il labbro."""
    t = put('_pad', arm_at(angs[1]), 'Base', C_PAD)
    apply_bool(t, [arm_at(angs[2])], 'UNION')
    apply_bool(t, [box(-PAD_HW, PAD_HW, -50, 200, *zband)], 'INTERSECT')
    pocket = bm_of(t)
    apply_bool(t, [lip()], 'INTERSECT')
    apply_bool(t, [arm_at(angs[0])], 'DIFFERENCE')
    pad = bm_of(t); remove('_pad')
    return pocket, pad


cul_rear = lambda: prism(soften([(CUL_Y0 + 10, PT), (44, PT), (44, PZ - 16), (33, PZ + 31), (CUL_Y0 + 13, PZ + 31)], 5.0),
                         'X', -LIP_HW, LIP_HW)
cul_front = lambda: prism(soften([(56, PT), (CUL_Y1, PT), (CUL_Y1 - 6, PZ + 22), (83.5, PZ + 22), (69, PZ)], 5.0, {3: 1.5}), 'X', -LIP_HW, LIP_HW)
body = [cul_rear(), cul_front(),
        rrect(-32, 32, CUL_Y0, CUL_Y1, PT, PT + 5, 8),                       # piede unico
        box(-FRE_BRG + 1, FRE_BRG - 1, PY - 16, PY + 16, PT, PZ - 16)]       # ponte sotto il mozzo
cuts = []
for s, nm in ((1, 'DX'), (-1, 'SX')):
    b0 = FRE_BRG
    xs = sorted(((b0 - 2) * s, (b0 + 7) * s))
    body += [box(xs[0], xs[1], PY - 16, PY + 16, PT, PZ), cyl('X', (PY, PZ), 16, xs[0], xs[1], 64)]
    cuts += [cyl('X', (PY, PZ), SEAT / 2, *sorted((b0 * s, (b0 + 7.5) * s)), 64),
             cyl('X', (PY, PZ), 8, *sorted(((b0 - 2.5) * s, (b0 + 0.5) * s)), 48),
             hole_wood((b0 + 3) * s, PY - 23), hole_wood(27 * s, CUL_Y1 - 8), hole_wood(12 * s, CUL_Y0 + 4)]
cuts.append(cyl('X', (PY, PZ), ARM_HUB_R + 1.5, -FRE_BRG + 0.5, FRE_BRG - 0.5, 64))   # gioco attorno al mozzo
# corpo: braccio allargato lungo tutta la corsa (oltre le battute di 1.5°)
cuts += [arm_at(a, 1.03, 1.1) for a in [-1.5] + [FRENO_CORSA * k / 12 for k in range(13)] + [FRENO_CORSA + 1.5]]
POCK_R, PAD_R = pad_parts(cul_rear, (0, -PAD_DEG / 2, -PAD_DEG), (PZ + 9, PZ + 30))
POCK_F, PAD_F = pad_parts(cul_front, (FRENO_CORSA, FRENO_CORSA + PAD_DEG / 2, FRENO_CORSA + PAD_DEG), (PZ + 4, PZ + 22))
printed('Base_Culla', 'Base', C_BASE, body[0], union=body[1:], r=3.0, floor=PT, cut=cuts + [POCK_R, POCK_F], solver='MANIFOLD')
put('Base_PadRiposo', PAD_R, 'Base', C_PAD)
put('Base_PadFinecorsa', PAD_F, 'Base', C_PAD)

printed('Base_SupportoPot_Freno', 'Base', C_BASE,
        box(*sorted(FC['wall']), PY - 16, PY + 16, PT, PZ),
        union=[cyl('X', (PY, PZ), 16, *sorted(FC['wall']), 64), rrect(FC['wall'][0], -48, PY - 16, PY + 16, PT, PT + 5, 5)],
        r=1.5, floor=PT,
        cut=[cyl('X', (PY, PZ), (7 + TOL) / 2, FC['mount'] - 1, FC['wall'][0] + 1, 32),   # boccola M7
             hole_wood(-56.5, PY - 10), hole_wood(-56.5, PY + 10)])

# Tendimolla: il perno M8 delle molle attraversa un carrello stampato che scorre in un tunnel lungo l'asse delle
# molle (u, verso l'utente). Una vite M5x40 dal retro, con pomello, tira il carrello: + u = piu' precarico.
NY, NZ = _tz, -_ty                                       # normale nel piano YZ, verso l'alto
L2W = lambda u, w: (ANCORA[0] + u * _ty + w * NY, ANCORA[1] + u * _tz + w * NZ)
lbox = lambda u0, u1, w0, w1, x0, x1: prism([L2W(u0, w0), L2W(u1, w0), L2W(u1, w1), L2W(u0, w1)], 'X', x0, x1)
lrod = lambda u0, u1, w, r, seg=32: rod((0, *L2W(u0, w)), (0, *L2W(u1, w)), r, seg)


def ltun(u0, u1, sec):
    """Prisma lungo l'asse delle molle: sezione [(x, w), ...] fra u0 e u1."""
    bm = prism(sec, 'Z', u0, u1)
    for v in bm.verts:
        x, w, u = v.co / MM
        v.co = Vector((x, *L2W(u, w))) * MM
    if bm.calc_volume(signed=True) < 0:                   # la mappa (x, w, u) -> mondo e' speculare
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    return bm


TUN = [(-11, -7.5), (11, -7.5), (11, 7.5), (5, 13.5), (-5, 13.5), (-11, 7.5)]   # tunnel: fianchi del tetto a 45 gradi
CAR = [(-10.6, -7), (10.6, -7), (10.6, 7.33), (4.83, 13.1), (-4.83, 13.1), (-10.6, 7.33)]   # carrello, 0.4 di gioco
CAR_U = (-8.0, 11.5)                                     # carrello rispetto al perno
WALL_U = REG_MAX + CAR_U[1] + 0.5                        # faccia interna della parete posteriore
HEAD_U = WALL_U + 6.2                                    # sotto la testa: parete 5, gioco 0.2, rondella 1
ay, az = L2W(REG_S, 0)                                   # perno delle molle nella regolazione attuale


# contorno: tunnel inclinato (u -12..parete, w -11..17); solo gli spigoli bassi scendono in verticale al legno
_ub = WALL_U + 5
hull = [L2W(-12.0, 17.0), L2W(_ub, 17.0), L2W(_ub, -11.0), (L2W(_ub, -11.0)[0], PT), (L2W(-12.0, -11.0)[0], PT),
        L2W(-12.0, -11.0)]
hull = clip(hull, (CUL_Y0 - 0.8, PT), (CUL_Y0 - 0.8, 0), True, 0)    # si ferma prima del piede della culla
HY0, HY1 = min(y for y, z in hull), max(y for y, z in hull)
# 7/12: ancora molle, carrello, tendimolla e pomello tolti (ritorno con ammortizzatori RC, sez. 8). Le misure qui
# sopra restano perche' danno il contorno della piastra, gia' stampata: i 4 fori dell'ancora restano nella piastra
# (stesso ordine di prima) e tre li usa il supporto dell'ammortizzatore del freno.
for _n in ('Base_AncoraMolle', 'Base_Carrello', 'Base_ViteTensione', 'Base_Pomello', 'Base_PernoMolle', 'Fre_PernoMolle', 'Fre_Molla'):
    remove(_n)
VITI_ANCORA = [(-24, HY0 + 4), (24, HY0 + 4), (-24, HY1 - 6), (24, HY1 - 6)]
VITI_BASE += VITI_ANCORA
POM_Y = L2W(HEAD_U + 8, REG_WS + 8.5)[0]

# Piastra di base stampata (al posto del multistrato): tutti i pezzi fissi ci si avvitano sopra con le stesse viti
# 4x16 (piede da 5 + 11 nella piastra, fori ciechi: sotto resta chiusa). Quattro fori svasati negli angoli per
# fissarla al banco/postazione.
PIASTRA_T = 12.0                                  # spessore: con le 4x16 servono 11 mm di presa + un layer di fondo
PIASTRA = (-84, 50, min(HY0 - 4, POM_Y - 3), CUL_Y1 + 4)
_ob = D.objects.get('Base_Multistrato')
if _ob:
    D.objects.remove(_ob)
_x0, _x1, _y0, _y1 = PIASTRA
_ang = [(x, y) for x in (_x0 + 7, _x1 - 7) for y in (_y0 + 7, _y1 - 7)]
printed('Base_Piastra', 'Base', C_BASE, rrect(_x0, _x1, _y0, _y1, PT - PIASTRA_T, PT, 8), r=1.5, floor=PT - PIASTRA_T,
        cut=[cyl('Z', xy, 3.4 / 2, PT - 11.3, PT + 1, 24) for xy in VITI_BASE]                       # fori pilota
            + [cyl('Z', xy, (4 + TOL) / 2, PT - PIASTRA_T - 1, PT + 1, 24) for xy in _ang]           # angoli
            + [cone('Z', xy, (4 + TOL) / 2, 4.6, PT - 2.5, PT + 0.01, 24) for xy in _ang],         # svasatura
        solver='MANIFOLD')
print(f"piastra {_x1 - _x0:.0f} x {_y1 - _y0:.0f} x {PIASTRA_T:.0f} mm, {len(VITI_BASE)} fori per le viti dei pezzi")

# ------------------------------------------------------------------ 3. FRENO
# vite M8x80 TE parz. filettata: testa sul lato DX, dado sul lato SX, punta nel manicotto (filetto da x -26)
B0 = FRE_BRG
put('Fre_Perno', cyl('X', (PY, PZ), 4, B0 + 9 - 80, B0 + 9, 32), 'Freno', C_ACQ, True)
put('Fre_TestaVite', hexnut('X', (PY, PZ), 13, 0.5, B0 + 9, B0 + 14), 'Freno', C_ACQ, True)
for s, nm in ((1, 'DX'), (-1, 'SX')):
    def X(a, b):
        return sorted((a * s, b * s))
    put(f'Fre_Cuscinetto_{nm}', tube('X', (PY, PZ), 11, 4.05, *X(B0, B0 + 7)), 'Freno', C_ACQ, True)
    put(f'Fre_Distanziale_{nm}_int', tube('X', (PY, PZ), 6, M8_HOLE, *X(20, B0)), 'Freno', C_BASE)
    put(f'Fre_Distanziale_{nm}_est', tube('X', (PY, PZ), 6, M8_HOLE, *X(B0 + 7, B0 + 9)), 'Freno', C_BASE)
put('Fre_Rondella_SX', tube('X', (PY, PZ), 8, 4.2, -(B0 + 10.6), -(B0 + 9)), 'Freno', C_ACQ, True)
put('Fre_Dado_SX', hexnut('X', (PY, PZ), 13, 4.1, -(B0 + 18.6), -(B0 + 10.6)), 'Freno', C_ACQ, True)
b_, c_ = sleeve('X', (PY, PZ), FRE_G0, -1)
printed('Fre_Giunto', 'Freno', C_BASE, b_, cut=c_)
put('Fre_DadoPot', hexnut('X', (PY, PZ), 10, 3.6, *sorted(FC['nut'])), 'Freno', C_ACQ, True)
put('Fre_Potenziometro', pot_mesh('X', (PY, PZ), FC['mount'], 1), 'Freno', C_ACQ, True)
# (7/12: perni e molle a trazione tolti, vedi sez. 8)

# ------------------------------------------------------------------ 4. ACCELERATORE
# Ritorno e finecorsa nel vano fra i cuscinetti (aperto sopra e sui lati):
#   - tamburo al posto del tubo distanziale (lavora anche da distanziale fra gli anelli interni)
#   - elastico ad anello (elastico per capelli / O-ring): nottolino nella gola del tamburo -> fungo sul fondo del vano
#   - chiavetta piena sul fondo del vano dentro una cava del tamburo: battute radiali a 0° e ACC_CORSA
SUP_TOP, SUP_BOT, SUP_END = AZ + 16, -20.7, AC_['mount']
VANO_Y = (39.0, 62.0)                     # vano aperto (dopo uno spallamento di 4 mm dietro il cuscinetto A)
TAM_R, TAM_GOLA_R = 12.5, 9.0             # raggio tamburo e fondo gola
TAM_GOLA = (44.3, 48.5)                   # gola dell'elastico (fianco anteriore a gradino, posteriore a 45 gradi)
TAM_CAVA = (49.0, 61.7)                   # tratto con la cava per la chiavetta
CHIAVE_W, CHIAVE_R = 36.0, 9.6            # larghezza angolare e raggio interno della chiavetta
FONDO_Z = -12.0
FUNGO = (-10.5, sum(TAM_GOLA) / 2)        # (x, y) del fungo di aggancio elastico
NOTT_PHI = -100.0                         # nottolino a riposo (gradi dal basso, + verso +X)
# profilo laterale (y, z): naso smussato, tetto continuo, parete pot smussata
SUP_SIDE = [(28, -11), (28, 16.5), (31, SUP_TOP), (SUP_END - 2.5, SUP_TOP), (SUP_END, SUP_TOP - 2.5),
            (SUP_END, SUP_BOT + 2.5), (SUP_END - 2.5, SUP_BOT), (38, SUP_BOT)]
# profilo frontale (x, z): fianchi a filo del braccio, tetto con spigoli tagliati
SUP_FRONT = [(16, SUP_BOT), (16, 15.5), (11, SUP_TOP), (-11, SUP_TOP), (-16, 15.5), (-16, SUP_BOT)]


def polar(phi, r):
    """Punto nel piano XZ attorno all'asse acceleratore; phi in gradi dal basso, positivo verso +X."""
    t = math.radians(phi)
    return (AX + r * math.sin(t), AZ - r * math.cos(t))


def arc(r, phi0, phi1, n=24):
    return [polar(phi0 + (phi1 - phi0) * k / n, r) for k in range(n + 1)]


def radial_bar(phi, r0, r1, w):
    t = math.radians(phi); ux, uz = math.sin(t), -math.cos(t); px, pz = -uz, ux
    return [(AX + ux * r + px * s_, AZ + uz * r + pz * s_) for r, s_ in ((r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2))]


def wall_windows():
    """Finestre a traliccio passanti sulle pareti alte della gabbia (y 86..103)."""
    reg = [(86, 1), (96, -9), (103, -9), (103, 11), (96, 11)]          # punta verso l'utente: niente soffitti in stampa
    return [prism(soften(clip(reg, (86, -9), (103, 11), keep, ARM_RIB / 2), 3.0), 'X', -20, 20) for keep in (True, False)]


# smussi del vano (verso l'utente) e della gabbia: lasciano solo gli anelli d'appoggio dei cuscinetti
smu = put('_Smussi', cone('Y', (AX, AZ), TAM_R + 0.6, TAM_R - 3.9, VANO_Y[0] + 0.5, VANO_Y[0] - 4), 'Acceleratore', C_ACC)
apply_bool(smu, [frustum('Y', (-12.5, 12.5, FONDO_Z, AZ), VANO_Y[0] + 0.5, (-8.5, 8.5, FONDO_Z + 4.5, AZ), VANO_Y[0] - 4),
                 frustum('Y', (10, 20, FONDO_Z + 3, AZ + 8.5), VANO_Y[0] + 0.5, (16, 20, FONDO_Z + 9, AZ + 2.5), VANO_Y[0] - 5.5),
                 frustum('Y', (-20, -10, FONDO_Z + 3, AZ + 8.5), VANO_Y[0] + 0.5, (-20, -16, FONDO_Z + 9, AZ + 2.5), VANO_Y[0] - 5.5),
                 frustum('Y', (-13, 13, FONDO_Z, AZ + 18.5), 71.0, (-7.5, 7.5, FONDO_Z + 5.5, AZ + 13), 65.5)],
           'UNION', 'MANIFOLD')
apply_bool(smu, [cyl('Y', (AX, AZ), 11.5, VANO_Y[0] - 5, VANO_Y[0] + 1, 64),       # spallamento del cuscinetto A
                 cyl('Y', (AX, AZ), 13.0, 63.5, 72, 64)], 'DIFFERENCE', 'MANIFOLD')  # sede del cuscinetto B
sup = put('Acc_Supporto', prism(soften(SUP_SIDE, 6.0, {7: 1.5}), 'X', -20, 20), 'Acceleratore', C_ACC)
apply_bool(sup, [prism(soften(SUP_FRONT, 6.0, {0: 1.5, 5: 1.5}), 'Y', 20, SUP_END + 5)], 'INTERSECT')
fillet(sup, 2.5)
apply_bool(sup, [prism([(41, -35.5), (50.7, -35.5), (66, SUP_BOT + 0.5), (41, SUP_BOT + 0.5)], 'X',
                       -(22.2 - TOL) / 2, (22.2 - TOL) / 2)], 'UNION')                     # tenone, testa a 45 gradi
apply_bool(sup, wall_windows() + [
    box(-13, 13, 70.5, AC_['wall'][0], FONDO_Z, 40),                                   # gabbia posteriore (aperta sopra)
    cyl('Y', (AX, AZ), TAM_R + 0.6, *VANO_Y, 64),                                      # vano del tamburo
    box(-12.5, 12.5, *VANO_Y, FONDO_Z, AZ),                                            # fondo piatto del vano
    box(-9, 9, *VANO_Y, AZ, 40),                                                       # finestra sopra
    box(10, 20, *VANO_Y, FONDO_Z + 3, AZ + 8.5),                                       # finestre laterali
    box(-20, -10, *VANO_Y, FONDO_Z + 3, AZ + 8.5),
    cyl('Y', (AX, AZ), 8, 27, 71, 48),
    cyl('Y', (AX, AZ), SEAT / 2, 27.5, 35, 64), cyl('Y', (AX, AZ), SEAT / 2, 63, 70.5, 64),
    cyl('Y', (AX, AZ), (7 + TOL) / 2, AC_['wall'][0] - 1, AC_['mount'] + 1, 32),
    cyl('X', (M5_Y, M5_Z), (5 + TOL) / 2, -12, 12, 32),
    prism([(-7, 102), (7, 102), (7, 87), (0, 80), (-7, 87)], 'Z', -30, -11),
    bm_of(smu)], 'DIFFERENCE')                                                         # finestra nel fondo gabbia (a punta)
remove('_Smussi')
# chiavetta di finecorsa (facce radiali) e fungo per l'elastico, pieni sul fondo del vano
rk = (AZ - FONDO_Z + 1) / math.cos(math.radians(CHIAVE_W / 2))
chiave = arc(CHIAVE_R, -CHIAVE_W / 2, CHIAVE_W / 2, 12) + [polar(CHIAVE_W / 2, rk), polar(-CHIAVE_W / 2, rk)]
apply_bool(sup, [prism(chiave, 'Y', TAM_CAVA[0] + 0.8, VANO_Y[1] + 0.5),            # fino alla parete: niente sbalzo
                 cyl('Z', FUNGO, 2.2, FONDO_Z - 0.5, -7.6, 24), cyl('Z', FUNGO, 3.2, -7.6, -6.0, 24)], 'UNION')
chamfer(sup, 0.6)

# vite M5x40 che blocca il tenone del supporto nella forcella del braccio: testa DX, rondella + dado autobloccante SX
# M5x50: stringe anche le gambe della torretta del bottone (sez. 4b) contro i fianchi del braccio
_xg = GX + TOR_T
put('Fre_ViteBlocco', merge(hexnut('X', (M5_Y, M5_Z), 8, 0.5, _xg, _xg + 3.5), cyl('X', (M5_Y, M5_Z), 2.5, _xg - 50, _xg, 24),
                            tube('X', (M5_Y, M5_Z), 5, 2.7, -_xg - 1, -_xg), hexnut('X', (M5_Y, M5_Z), 8, 2.6, -_xg - 6, -_xg - 1)),
    'Freno', C_ACQ, True)
put('Acc_Cuscinetto_A', tube('Y', (AX, AZ), 11, 4.05, 28, 35), 'Acceleratore', C_ACQ, True)
put('Acc_Cuscinetto_B', tube('Y', (AX, AZ), 11, 4.05, 63, 70), 'Acceleratore', C_ACQ, True)
# distanziale fra adattatore della manopola e distanziale A, per fare spazio alle dita: lungo quanto i 3 cuscinetti
# 608 provati il 5/12 (3 x 7 = 21), stesso Ø22. Manopola e testa della vite arretrano di SPESS_Y; vite M8x100.
SPESS_Y = 21.0
TESTA_Y = 11.8 - SPESS_Y                  # faccia d'appoggio della testa della vite
VITE_L = 100.0                            # M8x100 TE parz. filettata (b = 22)
put('Acc_TestaVite', hexnut('Y', (AX, AZ), 13, 0.5, TESTA_Y - 5, TESTA_Y), 'Acceleratore', C_ACQ, True)
put('Acc_Albero', cyl('Y', (AX, AZ), 4, TESTA_Y, TESTA_Y + VITE_L, 32), 'Acceleratore', C_ACQ, True)  # filetto da TESTA_Y + VITE_L - 22
put('Acc_Distanziale_A', tube('Y', (AX, AZ), 6, M8_HOLE, 25.6, 28), 'Acceleratore', C_ACC)
for _k in range(1, 4):
    remove(f'Acc_Spessore_{_k}')
# 7/12: il distanziale C (21 mm, a gola per le dita) e' fuso nell'adattatore (vedi ADATTATORE, sez. 4c)
DC_RE, DC_L = 10.0, 1.5                   # raggio e piatto dell'estremita' che appoggia sul distanziale A
remove('Acc_Distanziale_C')
# tamburo fra gli anelli interni: gola per l'elastico + cava per la chiavetta (estremi a -W/2 e ACC_CORSA+W/2)
tam = printed('Acc_Tamburo', 'Acceleratore', C_ACC,
              cyl('Y', (AX, AZ), 6, 35, 63, 48),
              union=[cone('Y', (AX, AZ), TAM_R - (TAM_GOLA[0] - VANO_Y[0] - 0.3), TAM_R, VANO_Y[0] + 0.3, TAM_GOLA[0], 64),
                     cyl('Y', (AX, AZ), TAM_GOLA_R, TAM_GOLA[0] - 0.5, TAM_GOLA[1] + 0.5, 48),
                     cone('Y', (AX, AZ), TAM_GOLA_R, TAM_R, TAM_GOLA[1], TAM_GOLA[1] + TAM_R - TAM_GOLA_R, 64),
                     cyl('Y', (AX, AZ), TAM_R, TAM_GOLA[1] + TAM_R - TAM_GOLA_R - 0.05, VANO_Y[1] - 0.3, 64),
                     prism(radial_bar(NOTT_PHI, TAM_GOLA_R - 0.5, 11.5, 3.0), 'Y', TAM_GOLA[0] - 0.3, TAM_GOLA[1] + 0.3)],
              cut=[cyl('Y', (AX, AZ), M8_HOLE, 34, 64, 32),
                   prism([(AX, AZ)] + arc(TAM_R + 3, -CHIAVE_W / 2, ACC_CORSA + CHIAVE_W / 2, 36), 'Y', *TAM_CAVA)])
# il fondo della cava (r 9) resta: si ripristina il cilindro interno
apply_bool(tam, [cyl('Y', (AX, AZ), TAM_GOLA_R, TAM_CAVA[0] - 0.1, TAM_CAVA[1] + 0.1, 48)], 'UNION')
apply_bool(tam, [cyl('Y', (AX, AZ), M8_HOLE, 34, 64, 32)], 'DIFFERENCE')
chamfer(tam, 0.5)
put('Acc_Distanziale_B', tube('Y', (AX, AZ), 6, M8_HOLE, 70, 76), 'Acceleratore', C_ACC)
put('Acc_DadoPosteriore', hexnut('Y', (AX, AZ), 13, 4.1, 76, 84), 'Acceleratore', C_ACQ, True)
b_, c_ = sleeve('Y', (AX, AZ), ACC_G0, 1)
printed('Acc_Giunto', 'Acceleratore', C_ACC, b_, cut=c_)
put('Acc_DadoPot', hexnut('Y', (AX, AZ), 10, 3.6, *AC_['nut']), 'Acceleratore', C_ACQ, True)
put('Acc_Potenziometro', pot_mesh('Y', (AX, AZ), AC_['mount'], -1), 'Acceleratore', C_ACQ, True)
remove('Acc_Elastico')                       # 7/12: elastico tolto, il ritorno lo fa l'ammortizzatore (sez. 8)

# ------------------------------------------------------------------ 4c. MANOPOLA (paletta a lama + mozzo conico)
# Paletta minimale: una lamina a sezione costante piegata a S (palmo dietro, cresta sotto le dita, bordo anteriore
# arrotolato fino al mozzo). In pianta e' una "D" disegnata sulla lamina distesa: dietro tonda, davanti dritta e larga,
# cosi' il bordo arrotolato prende tutte le dita. Avanzata di MAN_DY verso l'utente: fra il bordo e il supporto
# restano ~24 mm per le dita. Il mozzo conico va dal bordo al distanziale A e sostituisce flangia e rondella della
# manopola originale (conservate nell'Archivio); la testa della vite (M8x100) e' chiusa in una tasca esagonale.
MAN_DY = -SPESS_Y                         # spostamento della manopola lungo l'asse (- = lontano dal supporto)
BTN_HOLE = 30.2                           # foro a scatto Sanwa OBSF-30 (per entrambi i bottoni)
MAN_T = 5.0                               # spessore della lamina
MAN_W, MAN_CX = 112.0, -5.0               # larghezza e centro (x) della paletta
MAN_RC = 14.0                             # raggio degli angoli anteriori (sulla lamina distesa)
MAN_RR = 12.0                             # raggio degli angoli posteriori (manopola dritta, senza appoggio del palmo)
# spondina destra con il secondo bottone (Sanwa OBSF-30, asse X, pulsante verso la mano): spostando la mano a destra
# il lato del mignolo lo preme. E' la lamina stessa che sul bordo destro si arrotola in su (raggio SP_R) e diventa
# verticale; l'altezza sale dolcemente da dietro, e' massima al bottone e si spegne verso la cresta. y in coordinate
# della manopola originale.
SP_Y, SP_RAMPA = (-30.0, 12.0), (3.0, 10.0)   # tratto con la spondina e raccordi d'altezza (dietro, davanti)
BTN2_YZ = (-66.0, 23.0)                   # centro del bottone 2 (y, z mondo): 6/12, dietro e sotto la manopola dritta,
                                          # su un'orecchia piana della spondina che sporge dietro la lamina
SP_XIN, SP_R = 56.0, 4.0                  # faccia interna della spondina (verso la mano) e raggio della piega
SP_HMIN = 0.0                             # rialzo del bordo destro fuori dalla spondina: 0, perche' la piega va in +Z e
                                          # su cresta e arrotolamento (lamina verticale) si ripiega in un ricciolo
SP_INC = 18.0                             # raggio dell'incasso della ghiera (profondo 2: resta il pannello da 3)
MAN_BOMBA = 2.5                           # bombatura trasversale al centro
# profilo (y, z) della faccia superiore, nelle coordinate della manopola originale
# 6/12: tolto l'appoggio del palmo (prima partiva da (-60, -20)): resta solo la parte dritta dove si chiudono le dita
MAN_S = [(-24, 2.5), (-12, 12.5), (-2, 16),
         (8, 15.8), (14.5, 12.5), (18.8, 6), (20.4, -1.5), (20.2, -8), (19, -12)]
MAN_NS, MAN_NX = 90, 36
SP_NC = 14
MAN_POLLICE = (None, None, 30.0, 23.0)    # foro del pollice: x, y (calcolati sotto), larghezza, altezza (7/12: era 26x19)
MAN_BORDO = 5.5                           # 6/12 design unificato: bordo costante attorno al bottone 2
MAN_BORDO_P = 7.5                         # 7/12: bordo dell'anello del pollice, piu' robusto (era 5.5)
POL_COLL = (3.0, 2.0)                     # 7/12: collare sotto il foro del pollice: parete, sporgenza sotto la lamina
                                          # (l'anello passa da 5 a 7 mm di spessore)
# 7/12: vista da sopra la paletta (lamina, spondina, anello del pollice) e' ruotata attorno a Z e spostata a destra:
# il pollice resta a sinistra dell'adattatore, il resto della mano a destra. Il manicotto sullo spinotto resta fermo
# (l'adattatore non cambia) e l'orecchia del bottone 2 torna perpendicolare a X: il bottone si preme spostando la
# mano verso destra, perpendicolare alla leva del freno.
MAN_ROT_Z = -25.0                         # gradi attorno all'asse Z per (AX, 0), - = orario visto da sopra
MAN_SPOST = (27.3, -12.8)                 # spostamento (x, y) dopo la rotazione
# 7/12: foro del pollice arretrato verso l'utente (il pollice e' sfalsato rispetto alle dita) e girato: posizione e
# asse lungo dati in pianta, nel mondo. Sta oltre il retro della lamina, su un'orecchia che prosegue la lamina con la
# stessa pendenza (quindi scende un po').
POL_XY = (-24.0, -45.0)                   # centro del foro visto da sopra (x, y mondo)
POL_ANG = 90.0                            # direzione dell'asse lungo vista da sopra (gradi da +X): 90 = lungo Y


def catmull(pts, n=10):
    P = [Vector(p) for p in pts]; out = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(n):
            t = k / n
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(P[-1])
    return out


def resample(poly, m):
    L = [0.0]
    for a, b in zip(poly, poly[1:]):
        L.append(L[-1] + (b - a).length)
    out, i = [], 0
    for k in range(m):
        s_ = L[-1] * k / (m - 1)
        while i < len(L) - 2 and L[i + 1] < s_:
            i += 1
        f = (s_ - L[i]) / (L[i + 1] - L[i]) if L[i + 1] > L[i] else 0.0
        out.append(poly[i].lerp(poly[i + 1], min(max(f, 0.0), 1.0)))
    return out


_prof = resample(catmull(MAN_S), MAN_NS)
_sl = [0.0]
for _a, _b in zip(_prof, _prof[1:]):
    _sl.append(_sl[-1] + (_b - _a).length)


def _zp(yo):
    """(z della faccia superiore, pendenza) della lamina alla y originale yo."""
    for a_, b_ in zip(_prof, _prof[1:]):
        if a_.x <= yo <= b_.x:
            f = (yo - a_.x) / (b_.x - a_.x)
            return a_.y + f * (b_.y - a_.y), (b_.y - a_.y) / (b_.x - a_.x)
    return _prof[0].y, 0.0


SP_ZTOP = BTN2_YZ[1] + BTN_HOLE / 2 + MAN_BORDO           # bordo superiore della spondina: orizzontale, a filo dell'orecchia


def sp_peso(yo):
    f = lambda a, b, v: (lambda t: t * t * (3 - 2 * t))(min(max((v - a) / (b - a), 0.0), 1.0))
    return f(SP_Y[0], SP_Y[0] + SP_RAMPA[0], yo) * (1 - f(SP_Y[1] - SP_RAMPA[1], SP_Y[1], yo))




def man_sx(sv):
    """x del bordo sinistro: angoli raccordati come a destra (7/12: l'anello del pollice e' un'orecchia a parte)."""
    L = _sl[-1]
    if sv < MAN_RR:
        return MAN_CX - MAN_W / 2 + MAN_RR - math.sqrt(max(MAN_RR ** 2 - (MAN_RR - sv) ** 2, 0.0))
    if sv > L - MAN_RC:
        return MAN_CX - MAN_W / 2 + MAN_RC - math.sqrt(max(MAN_RC ** 2 - (sv - (L - MAN_RC)) ** 2, 0.0))
    return MAN_CX - MAN_W / 2


def man_semi(sv):
    """Mezza larghezza (lato destro) della paletta alla distanza sv lungo la lamina: angoli raccordati."""
    L, h = _sl[-1], MAN_W / 2
    if sv < MAN_RR:                                         # angoli posteriori (r MAN_RR: il bordo destro resta dritto)
        return max(h - MAN_RR + math.sqrt(max(MAN_RR ** 2 - (MAN_RR - sv) ** 2, 0.0)), 2.0)
    if sv > L - MAN_RC:
        return h - MAN_RC + math.sqrt(max(MAN_RC ** 2 - (sv - (L - MAN_RC)) ** 2, 0.0))
    return h


def man_guscio():
    bm = bmesh.new()
    L = _sl[-1]
    rows = []
    for k, (p, sv) in enumerate(zip(_prof, _sl)):
        hw = man_semi(sv)
        w_b = min(1.0, sv / 30.0) * min(1.0, max(0.0, (L - 25 - sv) / 15.0))   # niente bombatura su retro e bordo
        ws = sp_peso(p.x)
        xl, xe = man_sx(sv), MAN_CX + hw
        xb = xe + ws * (SP_XIN - SP_R - xe)                 # inizio della piega sul bordo destro
        h = SP_HMIN + max(0.0, SP_ZTOP - p.y - SP_HMIN) * ws  # altezza sopra la lamina (cima orizzontale)
        row = []
        for j in range(MAN_NX):                             # parte piana (con la bombatura)
            u = -1 + 2 * j / (MAN_NX - 1)
            x = xl + (xb - xl) * (u + 1) / 2
            row.append(Vector((x, p.y + MAN_BOMBA * w_b * (1 - u * u))))
        arc = SP_R * math.acos(max(-1.0, 1 - h / SP_R)) if h < SP_R else SP_R * math.pi / 2
        tot = arc + max(0.0, h - SP_R)
        for j in range(1, SP_NC):                           # piega in su e tratto verticale
            q = tot * j / (SP_NC - 1)
            if q <= arc:
                ph = q / SP_R
                row.append(Vector((xb + SP_R * math.sin(ph), p.y + SP_R * (1 - math.cos(ph)))))
            else:
                row.append(Vector((xb + SP_R, p.y + SP_R + (q - arc))))
        rows.append([bm.verts.new(Vector((c.x, p.x + MAN_DY, c.y)) * MM) for c in row])
    NC = MAN_NX + SP_NC - 1
    for k in range(MAN_NS - 1):
        for j in range(NC - 1):
            bm.faces.new((rows[k][j], rows[k][j + 1], rows[k + 1][j + 1], rows[k + 1][j]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.normal_update()
    if sum(f.normal.z for f in bm.faces) < 0:                 # normali verso la mano
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    o = put('Acc_Manopola', bm, 'Acceleratore', C_ACC)
    so = o.modifiers.new('Spessore', 'SOLIDIFY'); so.thickness = MAN_T * MM; so.offset = -1; so.use_even_offset = True
    so.use_rim = True
    ss = o.modifiers.new('Liscio', 'SUBSURF'); ss.levels = 2
    dg = bpy.context.evaluated_depsgraph_get()
    new = D.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg)
    o.modifiers.clear(); old_me = o.data; o.data = new; new.name = o.name; D.meshes.remove(old_me)
    return o


# la prima volta la manopola originale (e flangia e rondella, che il mozzo sostituisce) va nell'Archivio
for n in ('Acc_Manopola', 'Acc_Flangia', 'Acc_Rondella'):
    o = D.objects.get(n)
    if o and not D.objects.get(n + '_originale'):
        o.name = n + '_originale'
        for cc in list(o.users_collection):
            cc.objects.unlink(o)
        arch = coll('Archivio'); arch.objects.link(o); arch.hide_viewport = True; arch.hide_render = True
_cz = [p for p in _prof if p.x > 10]
MAN_PAR = min(_cz, key=lambda p: abs(p.y - AZ)).x + MAN_DY   # faccia anteriore (+Y) del bordo arrotolato, all'asse
man = man_guscio()
# ADATTATORE (pezzo a parte), 6/12: spinotto piatto verticale, stretto in X (le dita passano dietro la manopola) e
# lungo in Z. Infilato sulla M8, serrato fra la testa e il distanziale A. Davanti ha la sede esagonale della testa con i
# piani sopra e sotto (sono loro a bloccarla: gli spigoli escono di poco dai fianchi). Lo spinotto sta dentro il
# ricciolo della manopola (y fino a ADA_YT); dietro c'e' un collo tondo Ø14 lungo 21 mm (7/12: e' l'ex distanziale C,
# fuso qui: la gola dove passano le dita) che si allarga a 45 gradi fino a Ø20 sul distanziale A. La manopola lo
# abbraccia con un manicotto da 3 mm ed e' tenuta da una vite da legno 4x16 verticale da sotto, sotto la M8.
SEDE_AF, SEDE_H = 13 + TOL, 5.6                 # sede della testa M8 (13 sul piano, alta 5)
ADA_W = 15.5                                    # larghezza (X) dello spinotto
ADA_Z = (AZ - 20.3, AZ + 10.0)                  # estensione in Z (sotto e sopra l'asse)
ADA_R = 3.0                                     # raggio degli angoli della sezione
ADA_Y0, ADA_Y1 = TESTA_Y - SEDE_H, 25.6 - SPESS_Y   # dalla bocca della sede al distanziale C
ADA_YT = -1.0                                   # fine dello spinotto (bordo del ricciolo), poi collo tondo
ADA_YF = 25.6                                   # 7/12: fine del pezzo, sul distanziale A (distanziale C fuso)
ADA_COLLO = 7.0                                 # raggio del collo (foro M8 + 2.6)
MAN_PAR_T = 3.0                                 # parete del manicotto della manopola
ADA_VY = (TESTA_Y + ADA_YT) / 2                 # vite della manopola: sul tratto del gambo, x = 0
ADA_VTIP = AZ - M8_HOLE - 2.5                   # punta della vite: 2.5 sotto il foro della M8


def ada_sez(d):
    """Sezione (x, z) dello spinotto allargata di d."""
    return soften([(AX - ADA_W / 2 - d, ADA_Z[0] - d), (AX + ADA_W / 2 + d, ADA_Z[0] - d),
                   (AX + ADA_W / 2 + d, ADA_Z[1] + d), (AX - ADA_W / 2 - d, ADA_Z[1] + d)], ADA_R + d)


_vb = ADA_Z[0] - MAN_PAR_T                      # fondo del manicotto: testa svasata della vite a filo
ada = printed('Acc_Adattatore', 'Acceleratore', C_ACC,
              prism(ada_sez(0), 'Y', ADA_Y0, ADA_YT),
              union=[cyl('Y', (AX, AZ), ADA_COLLO, ADA_YT - 0.5, ADA_YF - DC_L - (DC_RE - ADA_COLLO), 48),  # collo = gola
                     cone('Y', (AX, AZ), ADA_COLLO, DC_RE, ADA_YF - DC_L - (DC_RE - ADA_COLLO) - 0.01, ADA_YF - DC_L + 0.01, 64),
                     cyl('Y', (AX, AZ), DC_RE, ADA_YF - DC_L, ADA_YF, 64)],                     # appoggio sul distanziale A
              cut=[cyl('Y', (AX, AZ), SEDE_AF / math.sqrt(3), ADA_Y0 - 1, TESTA_Y, 6),           # sede della testa
                   cyl('Y', (AX, AZ), M8_HOLE, TESTA_Y - 0.5, ADA_YF + 1, 32),                    # passaggio M8
                   cyl('Z', (AX, ADA_VY), 3.4 / 2, ADA_Z[0] - 1, ADA_VTIP + 0.5, 24)],            # preforo della vite
              solver='MANIFOLD')
chamfer(ada, 0.6)
remove('Acc_VitiManopola')
put('Acc_VitiManopola', merge(cyl('Z', (AX, ADA_VY), 2.0, SELLA_ZB + 2.0, ADA_VTIP, 16),          # 4x20: passa la manovella
                              cone('Z', (AX, ADA_VY), 4.0, 2.0, SELLA_ZB, SELLA_ZB + 2.0, 16)), 'Acceleratore', C_ACQ, True)
# manicotto fuso nel ricciolo: sezione con angoli r 7 (parete >= 2.2 sugli angoli dell'incastro) e, di fianco, un
# mento che sale verso il davanti; dietro resta piatto dove appoggia la testa della vite
_ms = soften([(AX - ADA_W / 2 - MAN_PAR_T, ADA_Z[0] - MAN_PAR_T), (AX + ADA_W / 2 + MAN_PAR_T, ADA_Z[0] - MAN_PAR_T),
              (AX + ADA_W / 2 + MAN_PAR_T, ADA_Z[1] + MAN_PAR_T), (AX - ADA_W / 2 - MAN_PAR_T, ADA_Z[1] + MAN_PAR_T)], 7.0)
_mf = soften([(ADA_Y0 - 3, ADA_Z[0] - MAN_PAR_T), (ADA_YT - 0.5, ADA_Z[0] - MAN_PAR_T),
              (ADA_YT - 0.5, ADA_Z[1] + MAN_PAR_T), (ADA_Y0 - 3, ADA_Z[1] + MAN_PAR_T)], 3.0, {0: 9.0, 1: 1.5})
_tmp = D.objects.new('_manicotto', D.meshes.new('_manicotto')); bpy.context.scene.collection.objects.link(_tmp)
prism(_ms, 'Y', ADA_Y0 - 3, ADA_YT - 0.5).to_mesh(_tmp.data)
apply_bool(_tmp, [prism(_mf, 'X', -30, 30)], 'INTERSECT', 'MANIFOLD')
_manic = bmesh.new(); _manic.from_mesh(_tmp.data); _me = _tmp.data; D.objects.remove(_tmp); D.meshes.remove(_me)


def bm_bool(bm, others, op):
    """Booleana fra bmesh (MANIFOLD) tramite un oggetto temporaneo; restituisce una bmesh nuova."""
    t = D.objects.new('_tmpbool', D.meshes.new('_tmpbool')); bpy.context.scene.collection.objects.link(t)
    bm.to_mesh(t.data); apply_bool(t, others, op, 'MANIFOLD')
    out = bmesh.new(); out.from_mesh(t.data); me_ = t.data; D.objects.remove(t); D.meshes.remove(me_)
    return out


# foro del pollice (a sinistra, sulla rampa), ovale e perpendicolare alla lamina, con il bordo raccordato
# 7/12: piano dell'orecchia = tangente alla lamina sul retro, prolungato indietro. Il centro e l'asse lungo, dati
# in pianta nel mondo, si riportano nelle coordinate della paletta (prima di rotazione e spostamento)
_tg = (_prof[1] - _prof[0]).normalized()                   # tangente sul retro nel piano (y, z)
_e1, _e2, _nrm = Vector((1, 0, 0)), Vector((0, _tg.x, _tg.y)), Vector((0, -_tg.y, _tg.x))
_aw = math.radians(MAN_ROT_Z)
_qx, _qy = POL_XY[0] - MAN_SPOST[0] - AX, POL_XY[1] - MAN_SPOST[1]
_cx = AX + _qx * math.cos(_aw) + _qy * math.sin(_aw); _cy = -_qx * math.sin(_aw) + _qy * math.cos(_aw)
_czp = _prof[0].y + (_cy - (_prof[0].x + MAN_DY)) / _tg.x * _tg.y
_dx = math.cos(math.radians(POL_ANG - MAN_ROT_Z)); _dy = math.sin(math.radians(POL_ANG - MAN_ROT_Z))
_psi = math.atan2(_dy / _tg.x, _dx)                         # angolo dell'asse lungo nel piano dell'orecchia
_pM = (Matrix.Translation(Vector((_cx, _cy, _czp)) * MM) @ Matrix((_e1, _e2, _nrm)).transposed().to_4x4()
       @ Matrix.Rotation(_psi, 4, 'Z'))
_pol = cyl('Z', (0, 0), 1.0, -20, 20, 48)
bmesh.ops.transform(_pol, matrix=_pM @ Matrix.Diagonal(Vector((MAN_POLLICE[2] / 2, MAN_POLLICE[3] / 2, 1, 1))), verts=_pol.verts)
# collare sotto la lamina attorno al foro (anello piu' spesso): parte 3.5 sotto la faccia superiore (non affiora)
_col = cyl('Z', (0, 0), 1.0, -(MAN_T + POL_COLL[1]), -3.5, 48)
bmesh.ops.transform(_col, matrix=_pM @ Matrix.Diagonal(Vector((MAN_POLLICE[2] / 2 + POL_COLL[0],
                                                                 MAN_POLLICE[3] / 2 + POL_COLL[0], 1, 1))), verts=_col.verts)
# orecchia del pollice: piastra da MAN_T nel piano del retro, inviluppo convesso dell'anello (bordo MAN_BORDO_P) e del
# retro della lamina: dal bordo sinistro e dal retro si arriva all'anello con due tratti tangenti, senza colli.
# Coordinate nel piano: u = x, v = lungo la tangente dal retro (v < 0 dietro la lamina)
from mathutils.geometry import convex_hull_2d
_R0 = Vector((0, _prof[0].x + MAN_DY, _prof[0].y))
_uc, _vc = _cx, (_cy - _R0.y) / _tg.x
_A, _B = MAN_POLLICE[2] / 2 + MAN_BORDO_P, MAN_POLLICE[3] / 2 + MAN_BORDO_P
_pts = [(_uc + _A * math.cos(t) * math.cos(_psi) - _B * math.sin(t) * math.sin(_psi),
         _vc + _A * math.cos(t) * math.sin(_psi) + _B * math.sin(t) * math.cos(_psi))
        for t in (2 * math.pi * k / 72 for k in range(72))]
_VJ = MAN_RR + 2.0                                          # fin dove l'orecchia entra nella lamina (lamina e piano
_pts += [(MAN_CX - MAN_W / 2, _VJ), (_uc + 28.0, _VJ)]       # tangente differiscono < 0.1 mm): oltre l'angolo raccordato
_lob = prism([_pts[i] for i in convex_hull_2d(_pts)], 'Z', -MAN_T, 0)
bmesh.ops.transform(_lob, matrix=Matrix.Translation(_R0 * MM) @ Matrix((_e1, _e2, _nrm)).transposed().to_4x4(), verts=_lob.verts)
_lob = bm_bool(_lob, [box(-300, 300, -300, _R0.y + _VJ * _tg.x, -300, 300)], 'INTERSECT')
# orecchia del bottone 2: piastra nel piano della spondina (x SP_XIN..SP_XIN+MAN_T). Contorno: arco concentrico al bottone (bordo MAN_BORDO attorno al foro) dalla cima (a filo della spondina) giu' fino
# a 300 gradi, poi una curva morbida che rientra sotto il retro della lamina
_re = BTN_HOLE / 2 + MAN_BORDO
_y0 = BTN2_YZ[0] + _re
_arc = [(BTN2_YZ[0] + _re * math.cos(math.radians(a)), BTN2_YZ[1] + _re * math.sin(math.radians(a))) for a in range(90, 301, 6)]
# l'orecchia prosegue lungo tutta la spondina seguendone la cima (stesso raccordo d'altezza): il bordo superiore e'
# un pezzo solo con lo stesso raccordo da 1.5 dall'anello al punto in cui la spondina si spegne
_bot, _top = [], []
for _p in _prof:
    _ws = sp_peso(_p.x)
    _h = SP_HMIN + max(0.0, SP_ZTOP - _p.y - SP_HMIN) * _ws
    if _ws > 0 and _h > SP_R + 2.0:
        _bot.append((_p.x + MAN_DY, _p.y + SP_R + 0.8)); _top.append((_p.x + MAN_DY, _p.y + _h))
_ear = _arc + _bot + _top[::-1]
_ear = soften(_ear, 2.0, {len(_arc): 8.0}, min_deg=12.0)
# 7/12: l'orecchia si divide sul retro della lamina (y _YJ). Davanti la fascia segue la spondina (ruota con la
# paletta); dietro il disco del bottone si piega attorno a uno spigolo verticale (perno _PJ) di -MAN_ROT_Z, cosi'
# a paletta ruotata resta perpendicolare a X. Un cilindro sullo spigolo chiude la piega.
_YJ = _prof[0].x + MAN_DY
_PJ = (SP_XIN + MAN_T / 2, _YJ)
_ear_bm = prism(_ear, 'X', SP_XIN, SP_XIN + MAN_T)
_fascia = bm_bool(_ear_bm, [box(SP_XIN - 5, SP_XIN + MAN_T + 5, _YJ, 50, -40, 80)], 'INTERSECT')
_disco = bm_bool(_ear_bm, [box(SP_XIN - 5, SP_XIN + MAN_T + 5, -150, _YJ, -40, 80)], 'INTERSECT')
_zj = [v.co.z / MM for v in _fascia.verts if abs(v.co.y / MM - _YJ) < 0.05]
_az = math.radians(MAN_ROT_Z)
_rz2 = lambda x, y: (AX + (x - AX) * math.cos(_az) - y * math.sin(_az), (x - AX) * math.sin(_az) + y * math.cos(_az))
_TB = (MAN_SPOST[0] + _rz2(*_PJ)[0] - _PJ[0], MAN_SPOST[1] + _rz2(*_PJ)[1] - _PJ[1])   # traslazione netta del disco
BTN2_W = (BTN2_YZ[0] + _TB[1], BTN2_YZ[1])                # centro del bottone 2 (y, z mondo)
BTN2_X = SP_XIN + _TB[0]                                  # faccia interna dell'orecchia del bottone 2 (x mondo)
bmesh.ops.transform(_disco, matrix=Matrix.Translation(Vector((_PJ[0], _PJ[1], 0)) * MM) @ Matrix.Rotation(-_az, 4, 'Z')
                    @ Matrix.Translation(-Vector((_PJ[0], _PJ[1], 0)) * MM), verts=_disco.verts)
apply_bool(man, [_col, _lob, _fascia, _disco, cyl('Z', _PJ, MAN_T / 2, min(_zj), max(_zj), 24)], 'UNION', 'MANIFOLD')
apply_bool(man, [_pol], 'DIFFERENCE', 'MANIFOLD')   # (il vecchio foro Ø18 per infilare la vite non serve piu': c'e' l'adattatore)
# paletta ruotata e spostata; poi il manicotto, fermo sullo spinotto
man.data.transform(Matrix.Translation(Vector((MAN_SPOST[0] + AX, MAN_SPOST[1], 0)) * MM) @ Matrix.Rotation(_az, 4, 'Z')
                   @ Matrix.Translation(Vector((-AX, 0, 0)) * MM))
apply_bool(man, [_manic], 'UNION', 'MANIFOLD')
fillet(man, 1.5)
apply_bool(man, [cyl('X', BTN2_W, BTN_HOLE / 2, BTN2_X - 1, BTN2_X + MAN_T + 1, 64),  # bottone 2
                 cyl('X', BTN2_W, SP_INC, BTN2_X - 3, BTN2_X + MAN_T - 3, 64),     # incasso ghiera
                 prism(ada_sez(TOL / 2), 'Y', ADA_Y0 - 0.3, ADA_Y1 + 1),                          # incastro sullo spinotto
                 cyl('Z', (AX, ADA_VY), (4 + TOL) / 2, _vb - 1, ADA_Z[0] + 1, 24),                 # vite
                 cone('Z', (AX, ADA_VY), 4.4, 2.0, _vb - 0.01, _vb + 2.4, 24)],                    # svasatura
           'DIFFERENCE', 'MANIFOLD')

# ------------------------------------------------------------------ 4b. BARRA SUL DORSO + BOTTONE ARCADE
# Alzando il dorso della mano si spinge in su una barra curva (concentrica all'asse acceleratore, quindi alla
# stessa distanza dal dorso a ogni angolo di gas). La barra e' una leva incernierata su una torretta del supporto
# (asse X, vite M5x40 avvitata nella guancia DX): la costola dietro la cerniera preme il pulsante di un bottone
# Sanwa OBSF-30 montato a scatto, asse Y, nel pannello della torretta (pezzo a parte, il supporto resta intatto).
#   - riposo: per gravita' e molla del bottone la leva appoggia la faccia anteriore sul traversino della torretta
#   - fine corsa: due orecchie della leva battono su due battute della torretta (la spinta non va nel bottone)
BTN_Z, BTN_PAN = 48.0, 44.0               # asse del bottone (z) e faccia anteriore del pannello (y), pannello 3 mm
CER = (32.5, 28.0)                        # cerniera della leva (y, z)
BAR_R, BAR_T = 48.0, 5.0                  # raggio della faccia sotto la barra dall'asse acceleratore, spessore
BAR_Y = (-28.0 + MAN_DY, -4.0 + MAN_DY)   # estensione della barra (sopra le nocche, segue la manopola)
BAR_PHI = (-25.0, 50.0)                   # gradi dalla verticale, + verso +X (dove va il dorso dando gas)
BAR_STOP = 9.5                            # gradi di corsa della leva fino alle battute (pulsante premuto ~3 mm)
C_BTN = (0.85, 0.15, 0.15, 1)
BAR_X0 = 15.6                             # fianco sinistro della leva (x = -BAR_X0): tutto complanare, si stampa li' sopra


def ring_sector(r0, r1, t0, t1, n=40):
    """Settore di corona nel piano XZ attorno all'asse acceleratore; t in gradi dalla verticale, + verso +X."""
    pt = lambda r, t: (AX + r * math.sin(math.radians(t)), AZ + r * math.cos(math.radians(t)))
    return [pt(r1, t0 + (t1 - t0) * k / n) for k in range(n + 1)] + [pt(r0, t1 - (t1 - t0) * k / n) for k in range(n + 1)]


# torretta: pezzo stampato a parte, il supporto resta intatto. Fissaggio:
#   - le gambe scendono lungo i fianchi fino alla vite M5 che blocca il tenone del supporto nella forcella del braccio
#     (Fre_ViteBlocco, M5x50): la stessa vite stringe braccio, supporto e torretta
#   - suola sul tetto + dentino nella finestra superiore del vano: impediscono la rotazione attorno alla vite
#   - le gambe stanno dietro y 47: dalle finestre laterali si raggiunge ancora l'elastico
G = 0.2                                   # gioco fra torretta e supporto
GUA = soften([(26, 15), (26, 50), (30, 57), (41, 70), (50.7, 70), (52.5, 32), (M5_Y + 5.5, 14), (M5_Y + 6, M5_Z),
              (M5_Y, M5_Z - 6.5), (M5_Y - 6, M5_Z), (M5_Y - 4.8, 10), (39.6, 14.1)], 5.0, {0: 1.5, 11: 1.5})
PANNELLO = soften([(-GX - TOR_T, SUP_TOP + G), (GX + TOR_T, SUP_TOP + G), (GX + TOR_T, 70), (-GX - TOR_T, 70)], 7.0,
                  {0: 0.5, 1: 0.5})
def tetto(y0, y1, z0, z1):
    """Sezione (y, z) di una trave con tetto a capanna a 45 gradi: capovolta in stampa non fa ponte."""
    return [(y0, z0), (y1, z0), (y1, z1), ((y0 + y1) / 2, z1 + (y1 - y0) / 2), (y0, z1)]


# battute di fine corsa: la faccia posteriore delle orecchie della leva ruotata di BAR_STOP attorno alla cerniera
_r = lambda p: (CER[0] + (p[0] - CER[0]) * math.cos(math.radians(BAR_STOP)) + (p[1] - CER[1]) * math.sin(math.radians(BAR_STOP)),
                CER[1] - (p[0] - CER[0]) * math.sin(math.radians(BAR_STOP)) + (p[1] - CER[1]) * math.cos(math.radians(BAR_STOP)))
ORE = (CER[0] + 0.0, 54.0, 62.0)                        # orecchie della leva: faccia posteriore y, z0, z1
FC_BAT = [_r((ORE[0], ORE[1])), _r((ORE[0], ORE[2])), (40.5, ORE[2] + 1), (40.5, ORE[1] - 1)]
tor = printed('Acc_Torretta', 'Acceleratore', C_BTN,
              prism(GUA, 'X', GX, GX + TOR_T),
              union=[prism(GUA, 'X', -GX - TOR_T, -GX),
                     prism(PANNELLO, 'Y', BTN_PAN, BTN_PAN + 3),
                     prism(tetto(39.5, BTN_PAN + 1, SUP_TOP + G, SUP_TOP + G + 2.5), 'X', -GX - 0.5, GX + 0.5),  # suola
                     prism(tetto(26, CER[0] - 3.2, 40, 47), 'X', -GX - 0.5, GX + 0.5),                          # traversino
                     prism(FC_BAT, 'X', 12.8, GX + 0.5), prism(FC_BAT, 'X', -GX - 0.5, -12.8)],                # battute
              post=[box(-8.6, 8.6, 39.3, 43.5, 17.6, SUP_TOP + G + 0.5)],                              # dentino
              r=2.0,
              cut=[cyl('Y', (AX, BTN_Z), BTN_HOLE / 2, BTN_PAN - 1, BTN_PAN + 4, 64),
                   cyl('Y', (AX, BTN_Z), 17.0, BTN_PAN - 3.5, BTN_PAN, 64),                          # ghiera del bottone
                   cyl('X', CER, (5 + TOL) / 2, -GX - 5, -GX + 1, 24),                               # cerniera: passaggio (SX)
                   cyl('X', CER, 4.2 / 2, GX - 1, GX + 5, 24),                                       # cerniera: da filettare M5 (DX)
                   cyl('X', (M5_Y, M5_Z), (5 + TOL) / 2, -GX - 5, GX + 5, 24)], solver='MANIFOLD')  # vite del tenone

# leva: mozzo + costola (faccia posteriore inclinata, non tocca il pulsante a fine corsa) + orecchie di fine corsa
#       + braccio + barra. Tutte le battute sono sulla torretta: la spinta della mano non va nel bottone.
cy, cz = CER
SPINA = [(cy - 3.0, cz - 2), (cy + 0.2, cz - 2), (cy + 0.2, 52), (cy - 1.5, 62), (cy - 3.0, 62)]
COLLO = soften([(cy - 3.0, 48), (cy - 1.5, 63), (18, 64.5), (-2, 62), (BAR_Y[0] + 3, 58.5), (BAR_Y[0] + 3, 55),
                (-2, 55.5), (18, 57.5)], 6.0)                      # braccio a collo di cigno, si assottiglia verso la barra
barra = printed('Acc_Barra', 'Acceleratore', C_BTN,
                cyl('X', CER, 6.5, -BAR_X0, BAR_X0, 48),
                union=[prism(SPINA, 'X', -BAR_X0, 12),
                       cyl('X', (cy - 0.8, BTN_Z), 2.0, -BAR_X0, 7, 32),                          # costola sul pulsante
                       prism(COLLO, 'X', -BAR_X0, 8),                                             # braccio
                       prism(clip(soften(ring_sector(BAR_R, BAR_R + BAR_T, *BAR_PHI), 2.4), (-BAR_X0, 0), (-BAR_X0, 1),
                                  False, 0), 'Y', *BAR_Y)],                                       # barra sul dorso
                post=[box(11.5, 15.4, cy - 3.0, ORE[0], ORE[1], ORE[2]),                          # orecchie (fuori dal
                      box(-BAR_X0, -11.5, cy - 3.0, ORE[0], ORE[1], ORE[2])],                       # pulsante, vive)
                r=2.0,
                cut=[cyl('X', CER, (5 + TOL) / 2, -17, 17, 24)], solver='MANIFOLD')
# bottone Sanwa OBSF-30 a riposo: pulsante 24, ghiera 33, corpo a scatto e microswitch dietro al pannello
put('Acc_Bottone', merge(cyl('Y', (AX, BTN_Z), 12, BTN_PAN - 10, BTN_PAN - 3, 48),
                         cyl('Y', (AX, BTN_Z), 16.5, BTN_PAN - 3, BTN_PAN, 48),
                         cyl('Y', (AX, BTN_Z), 14.5, BTN_PAN + 3, BTN_PAN + 24, 48),
                         box(-6, 6, BTN_PAN + 24, BTN_PAN + 36, BTN_Z - 10, BTN_Z + 10)), 'Acceleratore', C_BTN, True)
_c2 = BTN2_W                                             # bottone 2, sull'orecchia della spondina (gira con la manopola)
_pf = BTN2_X + MAN_T - 3                                  # faccia interna del pannello da 3 mm
put('Acc_Bottone2', merge(cyl('X', _c2, 12, _pf - 10, _pf - 3, 48), cyl('X', _c2, 16.5, _pf - 3, _pf, 48),
                          cyl('X', _c2, 14.5, _pf + 3, _pf + 24, 48),
                          box(_pf + 24, _pf + 36, _c2[0] - 6, _c2[0] + 6, _c2[1] - 10, _c2[1] + 10)),
    'Acceleratore', C_BTN, True)
put('Acc_PernoBarra', merge(hexnut('X', CER, 8, 0.5, -GX - 7.5, -GX - 4), cyl('X', CER, 2.5, -GX - 4, -GX + 36, 24)),
    'Acceleratore', C_ACQ, True)                                                                 # vite M5x40

# ------------------------------------------------------------------ 5. rig di prova movimenti
def empty(name, loc):
    e = D.objects.get(name) or D.objects.new(name, None)
    for cc in list(e.users_collection):
        cc.objects.unlink(e)
    coll('Base').objects.link(e)
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.03
    e.parent = None; e.location = Vector(loc) * MM; e.rotation_euler = (0, 0, 0)
    e.constraints.clear()
    return e

fre = empty('Fre_Rotazione', (0, PY, PZ))
acc = empty('Acc_Rotazione', (AX, 0, AZ))
fre.lock_rotation = (False, True, True); acc.lock_rotation = (True, False, True)
c = fre.constraints.new('LIMIT_ROTATION'); c.use_limit_x = True; c.min_x = math.radians(-FRENO_CORSA); c.max_x = 0; c.owner_space = 'LOCAL'
c = acc.constraints.new('LIMIT_ROTATION'); c.use_limit_y = True; c.min_y = 0; c.max_y = math.radians(ACC_CORSA); c.owner_space = 'LOCAL'
bpy.context.view_layer.update()

ACC_ROT = ['Acc_Manopola', 'Acc_Adattatore', 'Acc_VitiManopola', 'Acc_Bottone2', 'Acc_TestaVite', 'Acc_Albero', 'Acc_Distanziale_A',
           'Acc_Tamburo', 'Acc_Distanziale_B', 'Acc_DadoPosteriore', 'Acc_Giunto']
FRE_ROT = ['Fre_Braccio', 'Fre_Perno', 'Fre_Distanziale_DX_int', 'Fre_Distanziale_SX_int', 'Fre_Distanziale_DX_est',
           'Fre_Distanziale_SX_est', 'Fre_TestaVite', 'Fre_ViteBlocco', 'Fre_Rondella_SX', 'Fre_Dado_SX', 'Fre_Giunto',
           'Acc_Supporto', 'Acc_Cuscinetto_A', 'Acc_Cuscinetto_B', 'Acc_DadoPot', 'Acc_Potenziometro',
           'Acc_Torretta', 'Acc_Barra', 'Acc_Bottone', 'Acc_PernoBarra']
for n in ACC_ROT:
    parent_keep(D.objects[n], acc)
for n in FRE_ROT:
    parent_keep(D.objects[n], fre)
parent_keep(acc, fre)
bpy.context.view_layer.update()
# ------------------------------------------------------------------ 8. AMMORTIZZATORI RC (7/12, al posto di molle ed elastico)
# Due coilover RC 1/10 uguali (HSP 106004: 90 mm fra i fori a riposo, corsa 22, molla Ø17, occhielli spessi 5 con foro
# Ø3). Ogni occhiello lavora su un perno perpendicolare al piano in cui l'ammortizzatore si muove.
#   - FRENO (lato DX): dall'attacco DX sulla vite M8 del braccio (foro del vecchio perno delle molle), inclinato di 46
#     gradi in giu'-avanti fino a un tassello basso sull'angolo anteriore DX della piastra (solo la vite d'angolo).
#   - ACCELERATORE (lato DX): da una manovella fissata sotto il manicotto con la vite della manopola (piu' lunga),
#     verticale fino allo stesso attacco DX. Viaggia tutto con il braccio del freno.
import numpy as np
AMM_L, AMM_CORSA = 90.0, 22.0
OCC_B = (9.0, 5.0)                       # occhiello in basso (stelo): diametro, spessore
OCC_T = (8.5, 5.0)                       # occhiello in alto (corpo)
AMM_PIN = 3.0
C_AMM = (0.80, 0.80, 0.83, 1)
C_MOLLA_RC = (0.08, 0.08, 0.08, 1)
FORK_T, FORK_R, FORK_G = 3.0, 5.5, 0.2   # forcelle degli occhielli: spessore, raggio (< collo piatto), gioco per lato


def amm_pezzi():
    """Ammortizzatore lungo +Z locale: (stelo con origine nell'occhiello basso, corpo con origine nell'occhiello alto,
    molla lungo +Y da 0 a lm, quota della sede bassa sullo stelo, quota della sede alta sul corpo, lm)."""
    def occ(zc, de, sp, verso, collo):
        # occhiello piatto (spesso sp) con un collo piatto fino a 'collo' mm dal perno: le forcelle (raggio 5.5) non
        # toccano mai la parte tonda, a qualunque angolo
        rx = Matrix.Translation(Vector((0, 0, zc)) * MM) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
        b = tube('Z', (0, 0), de / 2, AMM_PIN / 2, -sp / 2, sp / 2, 32)
        bmesh.ops.transform(b, matrix=rx, verts=b.verts)
        z0, z1 = sorted((zc - verso * de * 0.3, zc - verso * collo))
        return merge(b, box(-sp / 2, sp / 2, -de * 0.3, de * 0.3, z0, z1))
    zp = (11.0, 12.5); zc0 = zp[1] + AMM_CORSA + 2.0; zc1 = AMM_L - 12.0; zg = (zc0 + 20.0, zc0 + 23.0)
    stelo = merge(occ(0, *OCC_B, -1, 6.6), cyl('Z', (0, 0), 3.5, 6.5, zp[0], 24), cyl('Z', (0, 0), 8.7, *zp, 48),
                  cyl('Z', (0, 0), 1.5, zp[1], zc0 + 18, 16))
    corpo = merge(cyl('Z', (0, 0), 6.0, zc0, zc1, 48), cyl('Z', (0, 0), 6.4, zg[0] - 4, zc1 - 2, 48),
                  cyl('Z', (0, 0), 8.6, *zg, 60), hexnut('Z', (0, 0), 11.0, 0.01, zc1, zc1 + 6),
                  occ(AMM_L, *OCC_T, 1, AMM_L - zc1 - 6 + 0.1))
    bmesh.ops.translate(corpo, vec=Vector((0, 0, -AMM_L * MM)), verts=corpo.verts)
    lm = zg[0] - zp[1]
    # molla: elica con una spira chiusa per parte, lungo +Y
    fil, de, nsp = 1.2, 17.0, 14.0
    rm = (de - fil) / 2; att = nsp - 2.0; n = int(nsp * 32); seg = 8
    pts = []
    for i in range(n + 1):
        t = nsp * i / n
        if t <= 1:
            y = fil / 2 + t * fil
        elif t >= nsp - 1:
            y = lm - fil / 2 - (nsp - t) * fil
        else:
            y = 1.5 * fil + (t - 1) / att * (lm - 3 * fil)
        pts.append(Vector((rm * math.cos(2 * math.pi * t), y, rm * math.sin(2 * math.pi * t))))
    molla = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        tg = (pts[min(i + 1, n)] - pts[max(i - 1, 0)]).normalized()
        ra = Vector((p.x, 0, p.z)).normalized(); bi = tg.cross(ra).normalized(); ra = bi.cross(tg)
        rings.append([molla.verts.new((p + (ra * math.cos(2 * math.pi * k / seg) + bi * math.sin(2 * math.pi * k / seg)) * fil / 2) * MM)
                      for k in range(seg)])
    for a, b in zip(rings, rings[1:]):
        for k in range(seg):
            molla.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k]))
    molla.faces.new(rings[0][::-1]); molla.faces.new(rings[-1])
    return stelo, corpo, molla, zp[1], zg[0] - AMM_L, lm


def frame(p0, p1, xax):
    """Matrice con origine p0 (mm), +Z verso p1, +X lungo xax (perpendicolare)."""
    z = (Vector(p1) - Vector(p0)).normalized(); x = Vector(xax).normalized(); x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    m = Matrix((x, y, z)).transposed().to_4x4(); m.translation = Vector(p0) * MM
    return m


def place(o, m, parent=None):
    """Porta l'origine dell'oggetto (mesh gia' in coordinate mondo) nella matrice m senza spostare la geometria."""
    o.data.transform(m.inverted()); o.matrix_world = m
    if parent is not None:
        parent_keep(o, parent)


def punto(name, m, parent):
    e = D.objects.get(name) or D.objects.new(name, None)
    for cc in list(e.users_collection):
        cc.objects.unlink(e)
    (parent.users_collection[0] if parent else coll('Base')).objects.link(e)
    e.empty_display_type = 'PLAIN_AXES'; e.empty_display_size = 0.004
    e.parent = None; e.constraints.clear(); e.matrix_world = m
    if parent is not None:
        parent_keep(e, parent)
    return e


def ammortizzatore(pref, pb, pc, xax, coll_name, par_b, par_c):
    """Ammortizzatore dall'occhiello basso pb (stelo, segue par_b) all'alto pc (corpo, segue par_c), mm mondo a riposo."""
    stelo, corpo, molla, zs0, zs1, lm = amm_pezzi()
    mb, mc = frame(pb, pc, xax), frame(pc, Vector(pc) + (Vector(pc) - Vector(pb)), xax)
    bmesh.ops.transform(stelo, matrix=mb, verts=stelo.verts); bmesh.ops.transform(corpo, matrix=mc, verts=corpo.verts)
    # la molla e' costruita lungo +Y: la si porta sull'asse (Y locale -> Z del telaio) con origine sulla sede bassa
    mm_ = mb @ Matrix.Translation(Vector((0, 0, zs0)) * MM) @ Matrix.Rotation(math.pi / 2, 4, 'X')
    bmesh.ops.transform(molla, matrix=mm_, verts=molla.verts)
    os_ = put(pref + '_Stelo', stelo, coll_name, C_AMM, True)
    oc = put(pref + '_Corpo', corpo, coll_name, C_AMM, True)
    om = put(pref + '_Molla', molla, coll_name, C_MOLLA_RC, True)
    place(os_, mb, par_b); place(oc, mc, par_c); place(om, mm_, os_)
    eb = punto(pref + '_PuntoB', mb, par_b); ec = punto(pref + '_PuntoC', mc, par_c)
    es = punto(pref + '_Sede', mc @ Matrix.Translation(Vector((0, 0, zs1)) * MM), oc)
    c = os_.constraints.new('LOCKED_TRACK'); c.target = ec; c.track_axis = 'TRACK_Z'; c.lock_axis = 'LOCK_X'
    c = oc.constraints.new('LOCKED_TRACK'); c.target = eb; c.track_axis = 'TRACK_NEGATIVE_Z'; c.lock_axis = 'LOCK_X'
    c = om.constraints.new('STRETCH_TO'); c.target = es; c.rest_length = lm * MM; c.volume = 'NO_VOLUME'; c.keep_axis = 'SWING_Y'
    return os_, oc, om


def forcella(c, axis, pin_r=(AMM_PIN + TOL) / 2):
    """Due dischi (forcella) attorno all'occhiello: c = centro (x, y, z) mm, axis = asse del perno ('X' o 'Y')."""
    i = 'XYZ'.index(axis); h = OCC_B[1] / 2 + FORK_G
    uv = [c[k] for k in range(3) if k != i]
    return [cyl(axis, uv, FORK_R, c[i] + s * h, c[i] + s * (h + FORK_T), 32) for s in (-1, 1)], \
        cyl(axis, uv, pin_r, c[i] - h - FORK_T - 1, c[i] + h + FORK_T + 1, 16)


for _n in ('RC_Ammortizzatore',):                       # anteprima isolata del 6/12: sostituita dai due montati
    _c = D.collections.get(_n)
    if _c:
        for _o in list(_c.objects):
            D.objects.remove(_o)
        D.collections.remove(_c)

# ---- 8a/8b (7/12, terza versione "piu' solida"): ammortizzatori diretti, solo i due occhielli per ammortizzatore.
# La vite M8x70 nel foro del vecchio perno delle molle stringe sul lato DX un solo attacco stampato, chiavettato nella
# meta' posteriore dell'asola a rombo del braccio (non gira sulla vite), con i due occhielli: freno (perno lungo X) e
# acceleratore (perno lungo Y). Il freno spinge in giu'-avanti verso un tassello basso sull'angolo della piastra.
# Gli occhielli stanno in fessure ricavate nel pieno (niente forcelle a dischi).
for _n in ('Fre_AttaccoAmm_SX', 'Base_SupportoAmm', 'Base_PernoBilanciere', 'Fre_Bilanciere', 'Fre_Tirante', 'Fre_ViteTirante',
           'Fre_PuntoTirante', 'Acc_StaffaAmm'):
    remove(_n)
AMM_RIPOSO = 88.5                          # a riposo gia' compressi di 1.5 mm: tengono il freno sul pad e il gas in battuta
XF = dict(rond=(19.2, 20.8), dx=(20.8, 36.2))    # attacco DX spesso 15.4: parete esterna dell'occhiello freno da 5
_slot = OCC_B[1] / 2 + FORK_G
_gp = lambda xa: (xa - _slot - FORK_T, xa + _slot + FORK_T)
FRE_ANG = math.radians(-46.0)                                  # direzione dell'ammortizzatore a riposo (giu' in avanti)
FE0 = (28.5, 47.0, -61.0)
FA = (FE0[0], FE0[1] + AMM_RIPOSO * math.cos(FRE_ANG), FE0[2] + AMM_RIPOSO * math.sin(FRE_ANG))


def _ruota_freno(p, deg):
    a = math.radians(deg); ry, rz = p[1] - PY, p[2] - PZ
    return (p[0], PY + ry * math.cos(a) + rz * math.sin(a), PZ - ry * math.sin(a) + rz * math.cos(a))


_lf = [math.dist(_ruota_freno(FE0, d), FA) for d in (0, 10, 20, 30)]
print("freno: ammortizzatore " + " -> ".join(f"{l:.1f}" for l in _lf) + f" mm a 0/10/20/30 gradi (corsa {AMM_CORSA:.0f})")
_hull = lambda pts: [pts[i] for i in convex_hull_2d(pts)]
_circ = lambda c, r, n=24: [(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def fan(c, r0, r1, a0, a1, n=16):
    """Settore di corona (y,z) attorno a c fra gli angoli a0..a1 (gradi da +Y verso +Z)."""
    A = np.radians(np.linspace(a0, a1, n))
    return [(c[0] + r1 * math.cos(a), c[1] + r1 * math.sin(a)) for a in A] + \
           [(c[0] + r0 * math.cos(a), c[1] + r0 * math.sin(a)) for a in A[::-1]]


# -- tassello fisso (Base_TorrettaAmm): un blocco basso sull'angolo anteriore DX della piastra, fissato solo dalla vite
# d'angolo del banco (6 mm piu' lunga, in una lamatura). Il fianco interno sta a 0.25 dal piede della culla: la spinta
# dell'ammortizzatore (a x 28.5, dentro la vite a x 43) lo farebbe girare verso la culla, che lo ferma.
PD = PT - PIASTRA_T
_ang_av = (_x1 - 7, _y1 - 7)
_fy, _fz = FA[1], FA[2]
_ty1 = _fy + 6.0                      # muso: 6 davanti al perno
_top = _fz + 6.5
_prof_out = soften([(80.0, PT), (_ty1, PT), (_ty1, _top), (_y1 - 6, _top), (80.0, PT + 8.0)], 3.0)   # x 32.6..50
_prof_in = soften([(98.5, PT), (_ty1, PT), (_ty1, _top), (98.5, PT + 9.0)], 2.0)                       # x 22.8..32.6
_sw = (FA[0] - _slot, FA[0] + _slot)
# il corpo dell'ammortizzatore (r 6.4, dado 6.35) ruota verso dietro-alto: vuoto oltre 5.8 mm dal perno su x 21.5..35.5
_fan_t = prism(fan((_fy, _fz), 5.9, 60, 65, 195), 'X', 21.0, 36.0)
_slot_t = prism(fan((_fy, _fz), 0.0, 60, 95, 170), 'X', *_sw)
tor_amm = printed('Base_TorrettaAmm', 'Base', C_BASE,
                  prism(_prof_out, 'X', 32.25, _x1),
                  union=[prism(_prof_in, 'X', _gp(FA[0])[0], 32.7)],
                  r=1.5, floor=PT,
                  cut=[_fan_t, _slot_t,
                       cyl('X', (_fy, _fz), OCC_T[0] / 2 + 0.25, *_sw, 32),
                       cyl('X', (_fy, _fz), (AMM_PIN + TOL) / 2, _gp(FA[0])[0] - 1, _x1 + 1, 16),         # M3x25 passante
                       cyl('X', (_fy, _fz), 5.9 / math.sqrt(3), _x1 - 5.0, _x1 + 0.01, 6),                 # dado M3 dal fianco esterno
                       cyl('Z', _ang_av, (4 + TOL) / 2, PT - 1, _top + 1, 24),
                       cyl('Z', _ang_av, 5.0, PT + 6.0, _top + 1, 32),                                     # lamatura: vite +6
                       cone('Z', _ang_av, (4 + TOL) / 2, 4.6, PT + 6 - 2.5, PT + 6.01, 24)],
                  solver='MANIFOLD')

# ACCELERATORE: perno della manovella sul lato DX (scende girando il gas), ammortizzatore verticale fino all'attacco
MAN_R, MAN_PHI0, AMM_Y = 29.0, 20.0, 28.0   # raggio, angolo a riposo (gradi da +X verso +Z, visto dall'utente), piano
_phi = math.radians(MAN_PHI0)
GC = (AX + MAN_R * math.cos(_phi), AMM_Y, AZ + MAN_R * math.sin(_phi))
GB = (GC[0], AMM_Y, GC[2] - AMM_RIPOSO)
_phi1 = math.radians(MAN_PHI0 - ACC_CORSA)
_gc1 = (AX + MAN_R * math.cos(_phi1), AZ + MAN_R * math.sin(_phi1))
print(f"acceleratore: ammortizzatore {AMM_RIPOSO:.1f} -> {math.dist((_gc1[0], _gc1[1]), (GB[0], GB[2])):.1f} mm")
# -- attacco sul braccio: stretto dalla M8, chiavettato nella meta' posteriore dell'asola a rombo (la coppia dei due
# ammortizzatori attorno alla M8 va sulle pareti a 45 gradi dell'asola, non sull'attrito). Il lato interno attorno alla
# M8 copia il fianco inclinato del braccio (0.25 di gioco) e prende il posto della rondella DX.
_key = [(42.4, -57.0), (51.0, -47.1), (51.0, -66.6)]           # meta' posteriore del rombo, 0.5 di gioco
_e = FE0[1:]
_arm_off = arm_at(0)
bmesh.ops.translate(_arm_off, vec=Vector((0.25 * MM, 0, 0)), verts=_arm_off.verts)
att_dx = printed('Fre_AttaccoAmm_DX', 'Freno', C_FRE,
                 prism(soften(_hull(_circ(PERNO_BR, 8.0) + _circ(_e, 6.5) + _circ((GB[1], GB[2]), 5.5) + _circ((GB[1] - 2.2, GB[2]), 5.5)
                                    + _circ((44.5, -55.5), 2.0) + _circ((50.0, -49.0), 2.0)), 2.0), 'X', *XF['dx']),
                 union=[prism(soften(_key, 1.5), 'X', 6.0, XF['dx'][0] + 0.5),                    # chiave nel rombo
                        cyl('X', PERNO_BR, 8.0, 14.0, XF['dx'][0] + 0.5, 48)],                    # appoggio sul braccio
                 r=1.0,
                 cut=[_arm_off, cyl('X', PERNO_BR, M8_HOLE, 13.0, XF['dx'][1] + 1, 32),
                      box(13.0, XF['dx'][0] - 0.01, PERNO_BR[0] - 9, PERNO_BR[0] - 6.5, PERNO_BR[1] - 9, PERNO_BR[1] + 9),  # labbro culla
                      cyl('X', _e, (AMM_PIN + TOL) / 2, FE0[0] + _slot - 0.01, XF['dx'][1] + 1.0, 16),   # M3x20 dall'esterno,
                      cyl('X', _e, 1.25, 13.0, FE0[0] - _slot + 0.01, 16),                              # filettata nel pieno
                      cyl('X', _e, OCC_B[0] / 2 + 0.25, FE0[0] - _slot, FE0[0] + _slot, 32),
                      prism(fan(_e, 0.0, 30, -100, 25), 'X', FE0[0] - _slot, FE0[0] + _slot),
                      prism(fan(_e, 6.1, 40, -100, 25), 'X', 19.0, 38.5),
                      box(15.0, 40.0, 0.0, GB[1] + 9.3, GB[2] + 10.5, 0.0),   # colonna dell'ammortizzatore del gas
                      cyl('Y', (GB[0], GB[2]), (AMM_PIN + TOL) / 2, GB[1] - _slot - 6.0, GB[1] + _slot, 16),
                      cyl('Y', (GB[0], GB[2]), 1.25, GB[1], GB[1] + _slot + 7.0, 16),   # M3x16 da dietro, filettata (davanti c'e' la M8)
                      cyl('Y', (GB[0], GB[2]), OCC_B[0] / 2 + 0.25, GB[1] - _slot, GB[1] + _slot, 32),
                      box(XF['dx'][0] - 1, XF['dx'][1] + 1, GB[1] - _slot, GB[1] + _slot, GB[2], GB[2] + 30),
                      cyl('Z', (GB[0], GB[1]), 4.5, GB[2] + 6.0, GB[2] + 30, 32)],
                 solver='MANIFOLD')
_xh = XF['dx'][1] + 1.6                                   # sotto la testa: rondella M8 (16 x 1.6)
put('Fre_VitePerno', merge(cyl('X', PERNO_BR, 4, _xh - 70.0, _xh, 32),                                   # M8x70
                           hexnut('X', PERNO_BR, 13, 0.5, _xh, _xh + 5.3),
                           tube('X', PERNO_BR, 8, 4.2, XF['dx'][1], _xh),
                           tube('X', PERNO_BR, 8, 4.2, -XF['rond'][1], -XF['rond'][0]),
                           hexnut('X', PERNO_BR, 13, 4.1, -XF['rond'][1] - 8.0, -XF['rond'][1])), 'Freno', C_ACQ, True)
for _o in (att_dx, D.objects['Fre_VitePerno']):
    parent_keep(_o, fre)

# -- manovella piena (mobile con la manopola): suola sotto il manicotto (vite della manopola) + una sola anima
# triangolare fino alla testa con la fessura dell'occhiello; M3x25 da davanti, dado in una sede sul retro.
# Secondo attacco dietro: la suola prosegue sotto la lamina fino a un pilastrino (MAN_AN) che sale al fondo della
# lamina; una M3x20 svasata scende dal lato del palmo attraverso la lamina in un dado infilato di lato nel pilastrino.
# L'ammortizzatore spinge in su la testa (y 28): senza questo attacco la manovella farebbe leva sul bordo del manicotto
# (lungo 8) e la vite da legno, 3 mm dietro, lavorerebbe a ~10 volte la forza dell'ammortizzatore.
MAN_AN, MAN_AN_Z = (10.0, -27.0), 14.5        # attacco posteriore (x, y) e cima del pilastrino prima del taglio


def _bm_w(o):
    bm = bm_of(o); bmesh.ops.transform(bm, matrix=o.matrix_world.copy(), verts=bm.verts); return bm

_tb = SELLA_ZB
_ymax = GC[1] - 8.5 - 1.6
_man_obj = D.objects['Acc_Manopola']
_cut_man = bmesh.new(); _cut_man.from_mesh(_man_obj.data)
bmesh.ops.transform(_cut_man, matrix=_man_obj.matrix_world.copy(), verts=_cut_man.verts)
_cut_man.normal_update()
for _v in _cut_man.verts:                     # sagoma della manopola gonfiata di 0.15: gioco di montaggio
    _v.co += _v.normal * (0.15 * MM) * _v.calc_shell_factor()
_hx = (GC[0] - 5.5, GC[0] + 5.5)
# forma morbida: una sola suola sagomata (sotto il manicotto, avanti fino all'anima, indietro fino al pilastrino),
# pilastrino tondo un po' conico, anima con il fianco sinistro raccordato largo, testa tonda sopra il perno
_web = soften([(-4.0, _tb), (_hx[1], _tb), (_hx[1], GC[2] + 2.0), (_hx[0], GC[2] + 2.0), (13.0, -4.0), (-4.0, _tb + 7.0)],
              6.0, {0: 3.0, 1: 3.0, 2: 1.0, 3: 6.0, 4: 12.0, 5: 6.0})          # fianco sinistro concavo
_head_y = (8.0, GC[1] + _slot + FORK_T + 0.5)
_testa = soften(_hull(_circ((GC[0], GC[2]), 5.5, 32) + _circ((GC[0], GC[2] + 2.0), 5.5, 32)), 1.0)
_suola = soften([(-13.0, ADA_VY - 5.0), (2.0, -14.0), (MAN_AN[0] - 6, MAN_AN[1] - 4), (MAN_AN[0] + 6, MAN_AN[1] - 4),
                 (18.0, -14.0), (_hx[1], -4.0), (_hx[1], 8.5), (-4.0, 8.5), (-4.0, -1.8), (-13.0, -1.8)], 5.0,
                {8: 2.0, 9: 2.0})
manov = printed('Acc_Manovella', 'Acceleratore', C_ACC,
                box(-13.0, 8.0, ADA_VY - 5.0, -1.8, _tb, -12.0),                           # linguetta sotto il manicotto
                union=[prism(_suola, 'Z', _tb, _tb + 6.0),                                   # suola
                       prism(_web, 'Y', 8.0, _ymax),                                         # anima piena
                       prism(_testa, 'Y', *_head_y),                                         # testa attorno al perno
                       cone('Z', MAN_AN, 8.0, 6.0, _tb, MAN_AN_Z, 48)],                     # pilastrino
                r=2.0, floor=_tb,
                cut=[_cut_man, _bm_w(D.objects['Acc_Adattatore']),
                     prism(ada_sez(TOL / 2 + 0.3), 'Y', ADA_Y0 - 1, ADA_YT + 0.5),         # niente pellicola nel manicotto
                     cyl('Z', MAN_AN, (3 + TOL) / 2, _tb - 1, MAN_AN_Z + 1, 16),             # M3x20 dall'alto
                     cyl('Z', MAN_AN, 5.9 / math.sqrt(3), -1.0, 1.6, 6),                      # dado M3 ...
                     box(MAN_AN[0], MAN_AN[0] + 8, MAN_AN[1] - 2.95, MAN_AN[1] + 2.95, -1.0, 1.6),   # ... infilato da DX
                     cyl('Z', (AX, ADA_VY), (4 + TOL) / 2, _tb - 1, -10, 24),
                     cone('Z', (AX, ADA_VY), 4.4, 2.0, _tb - 0.01, _tb + 2.4, 24),
                     cyl('Y', (GC[0], GC[2]), (AMM_PIN + TOL) / 2, _head_y[0] - 1, _head_y[1] + 1, 16),
                     cyl('Y', (GC[0], GC[2]), 5.9 / math.sqrt(3), _head_y[0] - 0.01, _head_y[0] + 5.0, 6),
                     cyl('Y', (GC[0], GC[2]), OCC_T[0] / 2 + 0.25, GC[1] - _slot, GC[1] + _slot, 32),
                     box(GC[0] - 10, GC[0] + 10, GC[1] - _slot, GC[1] + _slot, GC[2] - 30, GC[2])],
                solver='MANIFOLD')
parent_keep(manov, acc)
# foro nella lamina per la M3 dell'attacco posteriore (su quella gia' stampata: si fora dal basso attraverso il
# pilastrino, poi si svasa dal lato del palmo)
apply_bool(D.objects['Acc_Manopola'], [cyl('Z', MAN_AN, (3 + TOL) / 2, MAN_AN_Z - 8, MAN_AN_Z + 10, 16),
                                       cone('Z', MAN_AN, (3 + TOL) / 2, 3.2, 16.4, 18.0, 24),
                                       cyl('Z', MAN_AN, 3.2, 18.0 - 0.01, 30, 24)], 'DIFFERENCE', 'MANIFOLD')
put('Acc_ViteManovella', merge(cone('Z', MAN_AN, 1.5, 2.9, 16.5, 18.0, 16), cyl('Z', MAN_AN, 1.5, -2.0, 16.6, 16),   # M3x20
                               hexnut('Z', MAN_AN, 5.5, 1.5, -0.9, 1.5)), 'Acceleratore', C_ACQ, True)
parent_keep(D.objects['Acc_ViteManovella'], acc)

ammortizzatore('Fre_Amm', FE0, FA, (1, 0, 0), 'Freno', att_dx, None)
ammortizzatore('Acc_Amm', GB, GC, (0, 1, 0), 'Acceleratore', att_dx, manov)
bpy.context.view_layer.update()

# ---- 4d (7/12): SQUADRETTA A L CON UN BOTTONE SUL DORSO, avvitata alla spondina della manopola (prova: la barra sul
# dorso con il bottone nella torretta resta com'e', poi si sceglie quale tenere). Gamba verticale sulla faccia esterna
# della spondina (tratto piano: y -76..-52, z 16..42), due viti M3 svasate dal lato della mano in asole verticali
# (+-SQ_REG mm di regolazione dell'altezza), braccio orizzontale sopra il dorso con un Sanwa OBSF-30 rivolto in giu':
# alzando il dorso lo si preme. Gira e frena con la manopola, quindi resta sempre sopra la mano. Il bottone sta
# dietro la barra (verso il polso): le due soluzioni non si toccano a nessun angolo di gas e freno.
SQ_YC = -64.0                              # centro della gamba sulla spondina (y mondo)
SQ_BTN = (22.0, -74.0)                     # centro del bottone 3 (x, y mondo)
SQ_PAN = 62.0                              # faccia sotto del pannello: pulsante a z SQ_PAN - 10 (circa la barra)
SQ_FORI_Z, SQ_FORI_S = 36.0, 7.0           # viti nella spondina: quota e distanza dal centro della gamba
SQ_REG = 6.0                               # regolazione in altezza (+-) con le asole
SQ_T, SQ_W, SQ_Z0 = 6.0, 22.0, 26.0        # gamba: spessore, larghezza, fondo (resta sopra la piega della lamina)
_sa = math.radians(MAN_ROT_Z)
_es = Vector((-math.sin(_sa), math.cos(_sa), 0))           # lungo la spondina (verso +y)
_em = Vector((-math.cos(_sa), -math.sin(_sa), 0))          # dalla faccia esterna verso la mano
_xf = 67.9 + (SQ_YC + 70.0) * math.tan(-_sa)               # faccia esterna rilevata: x 67.9 a y -70, inclinata di 25 gradi
_M_sq = Matrix(((_es.x, _em.x, 0, _xf * MM), (_es.y, _em.y, 0, SQ_YC * MM), (0, 0, 1, 0), (0, 0, 0, 1)))


def _loc(bm):
    """Da coordinate locali della spondina (s lungo la faccia, m verso la mano da fuori, z) al mondo."""
    bmesh.ops.transform(bm, matrix=_M_sq, verts=bm.verts)
    return bm


_wl = lambda s_, m_: tuple((Vector((_xf, SQ_YC, 0)) + _es * s_ + _em * m_)[:2])
_zt = SQ_PAN + 5.0
# forma: gamba rastremata con il fondo tondo (contorno nel piano della spondina), piega curva verso il braccio (raccordo
# interno r ~9 al posto del fazzoletto), braccio a goccia che si allarga attorno al bottone; raccordi da 2
_LW0, _LW1 = 12.0, 8.0                     # mezza larghezza della gamba: in basso (alle viti) e in cima
_gamba = prism(soften([(-_LW0, SQ_Z0), (_LW0, SQ_Z0), (_LW1 + 1.0, SQ_PAN - 6.0), (_LW1, _zt), (-_LW1, _zt),
                       (-_LW1 - 1.0, SQ_PAN - 6.0)], 6.0, {2: 12.0, 5: 12.0}), 'Y', -SQ_T - 1.5, 17.0)
_piega = prism(soften([(-SQ_T - 0.2, SQ_Z0 - 1), (-0.2, SQ_Z0 - 1), (-0.2, SQ_PAN), (16.0, SQ_PAN), (16.0, _zt),
                       (-SQ_T - 0.2, _zt)], 2.0, {2: 9.0, 5: 4.0}), 'X', -_LW0 - 1, _LW0 + 1)
_arm_poly = [_wl(sv, mv) for sv in (-_LW1, _LW1) for mv in (-SQ_T - 0.2, 14.0)] + \
            _circ(SQ_BTN, BTN_HOLE / 2 + MAN_BORDO, 32)
_asola = lambda s_: merge(box(s_ - (3 + TOL) / 2, s_ + (3 + TOL) / 2, -SQ_T - 1, 0.5, SQ_FORI_Z - SQ_REG, SQ_FORI_Z + SQ_REG),
                         *[cyl('Y', (s_, SQ_FORI_Z + d), (3 + TOL) / 2, -SQ_T - 1, 0.5, 16) for d in (-SQ_REG, SQ_REG)])
squadra = printed('Acc_SquadraBottone', 'Acceleratore', C_ACC,
                  _loc(bm_bool(_piega, [_gamba], 'INTERSECT')),                                          # gamba + piega
                  union=[prism(soften(_hull(_arm_poly), 12.0), 'Z', SQ_PAN, _zt)],                         # braccio a goccia
                  r=2.0, floor=_zt,
                  cut=[_loc(_asola(-SQ_FORI_S)), _loc(_asola(SQ_FORI_S)),
                       cyl('Z', SQ_BTN, BTN_HOLE / 2, SQ_PAN - 1, _zt + 1, 64),                        # foro a scatto
                       cyl('Z', SQ_BTN, SP_INC, SQ_PAN + 3, _zt + 1, 64)],                             # incasso: pannello da 3
                  solver='MANIFOLD')
# fori nella manopola (nel modello; su quella gia' stampata si fanno a mano usando la squadretta come dima)
apply_bool(D.objects['Acc_Manopola'],
           [_loc(merge(cyl('Y', (sv, SQ_FORI_Z), (3 + TOL) / 2, -1.0, MAN_T + 1.0, 16),
                       cone('Y', (sv, SQ_FORI_Z), (3 + TOL) / 2, 3.2, MAN_T - 1.8, MAN_T + 0.01, 24)))   # svasatura lato mano
            for sv in (-SQ_FORI_S, SQ_FORI_S)], 'DIFFERENCE', 'MANIFOLD')
_c3 = SQ_BTN
put('Acc_Bottone3', merge(cyl('Z', _c3, 12, SQ_PAN - 10, SQ_PAN - 3, 48), cyl('Z', _c3, 16.5, SQ_PAN - 3, SQ_PAN, 48),
                          cyl('Z', _c3, 14.5, SQ_PAN + 3, SQ_PAN + 24, 48),
                          box(_c3[0] - 6, _c3[0] + 6, _c3[1] - 10, _c3[1] + 10, SQ_PAN + 24, SQ_PAN + 36)),
    'Acceleratore', C_BTN, True)
put('Acc_VitiSquadra', merge(*[_loc(merge(cone('Y', (sv, SQ_FORI_Z), 1.5, 2.9, MAN_T - 1.6, MAN_T, 16),     # M3x16 svasate
                                          cyl('Y', (sv, SQ_FORI_Z), 1.5, MAN_T - 16.0, MAN_T - 1.6, 16),
                                          hexnut('Y', (sv, SQ_FORI_Z), 5.5, 1.5, -SQ_T - 0.2 - 4.0, -SQ_T - 0.2)))
                               for sv in (-SQ_FORI_S, SQ_FORI_S)]), 'Acceleratore', C_ACQ, True)
for _n in ('Acc_SquadraBottone', 'Acc_Bottone3', 'Acc_VitiSquadra'):
    parent_keep(D.objects[_n], acc)
bpy.context.view_layer.update()

# orientamento di stampa: direzione (nel modello a riposo) che va verso il piatto. check_meccanica.py misura le sporgenze
STAMPA = {'Fre_Braccio': (0, 0, 1), 'Acc_Supporto': (0, 1, 0), 'Acc_Torretta': (0, 0, 1), 'Acc_Barra': (-1, 0, 0),
          'Acc_Tamburo': (0, -1, 0), 'Acc_Giunto': (0, 1, 0), 'Fre_Giunto': (-1, 0, 0), 'Acc_Distanziale_A': (0, 1, 0), 'Acc_Adattatore': (0, -1, 0), 'Acc_Distanziale_B': (0, 1, 0),
          'Acc_Manopola': (0.663, -0.383, 0.643),  # 7/12: inclinata, meno sporgenze (supporti ad albero)
          'Base_Culla': (0, 0, -1), 'Base_SupportoPot_Freno': (0, 0, -1),
          'Base_PadRiposo': (1, 0, 0), 'Base_PadFinecorsa': (1, 0, 0), 'Base_Piastra': (0, 0, -1)}
for n in ('Fre_Distanziale_DX_int', 'Fre_Distanziale_SX_int', 'Fre_Distanziale_DX_est', 'Fre_Distanziale_SX_est'):
    STAMPA[n] = (1, 0, 0)
STAMPA.update({'Base_TorrettaAmm': (0, 0, -1), 'Fre_AttaccoAmm_DX': (1, 0, 0),
               'Acc_Manovella': (0, 0, -1), 'Acc_SquadraBottone': (0, 0, 1)})
for n, d in STAMPA.items():
    D.objects[n]['stampa'] = [float(c) for c in d]
print("meccanica generata")
