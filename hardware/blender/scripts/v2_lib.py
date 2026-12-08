"""Helper geometrici condivisi dal progetto v2 (copiati da build_meccanica.py, che resta intatto).
Si carica con exec(open(...).read()) dentro build_v2.py."""
import bpy, bmesh, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d

D = bpy.data
MM = 0.001
TOL = 0.75
SEAT = 23.15
M8_HOLE = (8 + TOL) / 2
GIU_L, GIU_R = 16.0, 8.0
POT_SH, POT_BUSH = 15.0, 7.0
ARM_CHAMFER = 0.6
C_ACQ = (0.55, 0.57, 0.60, 1)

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



def bm_of(o):
    bm = bmesh.new(); bm.from_mesh(o.data); return bm


def bm_bool(bm, others, op):
    """Booleana fra bmesh (MANIFOLD) tramite un oggetto temporaneo; restituisce una bmesh nuova."""
    t = D.objects.new('_tmpbool', D.meshes.new('_tmpbool')); bpy.context.scene.collection.objects.link(t)
    bm.to_mesh(t.data); apply_bool(t, others, op, 'MANIFOLD')
    out = bmesh.new(); out.from_mesh(t.data); me_ = t.data; D.objects.remove(t); D.meshes.remove(me_)
    return out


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
_hull = lambda pts: [pts[i] for i in convex_hull_2d(pts)]
_circ = lambda c, r, n=24: [(c[0] + r * math.cos(t), c[1] + r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, n, endpoint=False)]


def fan(c, r0, r1, a0, a1, n=16):
    """Settore di corona (y,z) attorno a c fra gli angoli a0..a1 (gradi da +Y verso +Z)."""
    A = np.radians(np.linspace(a0, a1, n))
    return [(c[0] + r1 * math.cos(a), c[1] + r1 * math.sin(a)) for a in A] + \
           [(c[0] + r0 * math.cos(a), c[1] + r0 * math.sin(a)) for a in A[::-1]]


