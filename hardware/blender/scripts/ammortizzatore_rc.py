"""Ammortizzatore coilover RC 1/10 (HSP 106004 / 166004), da acquistare: solo come riferimento nel modello.

Misure dalla scheda AliExpress: 90 mm fra i centri dei fori, 99 mm fuori tutto, molla Ø17 esterno,
occhielli larghi 8.5 (sopra) e 9 (sotto), spessi 5, fori Ø3 (sotto con boccola d'ottone).
Il resto (corpo Ø12, stelo Ø3, filo 1.2, corsa 22) e' stimato dalle foto.

Crea la collezione 'RC_Ammortizzatore' (ricreata ogni volta, non tocca nient'altro) con un empty
'RC_Ammortizzatore' come genitore: asse lungo Z locale, centro del foro inferiore nell'origine.
COMPR comprime l'ammortizzatore (0 = a riposo, CORSA = a fondo corsa): stelo e molla si aggiornano.

Uso: blender -b asnuovagen.blend --python scripts/ammortizzatore_rc.py --python-expr "import bpy; bpy.ops.wm.save_mainfile()"
"""
import bpy, bmesh, math
from mathutils import Vector, Matrix

D = bpy.data
MM = 0.001

# --- parametri (mm) ---
INTERASSE = 90.0        # fra i centri dei fori, a riposo
CORSA = 22.0            # corsa dello stelo (stimata)
COMPR = 0.0             # compressione attuale, 0..CORSA
POS = (150.0, 0.0, 0.0) # dove sta nella scena (fuori dal modello)

OCC_SOTTO = (9.0, 5.0, 3.0)   # occhiello inferiore: diametro esterno, spessore, foro
OCC_SOPRA = (8.5, 5.0, 3.0)   # occhiello superiore
BOCC = (5.0, 3.0, 5.6)        # boccola d'ottone: esterno, foro, lunghezza

STELO_R = 1.5
CORPO_R = 6.0                 # corpo Ø12
FILETTO_R = 6.4               # tratto filettato dove gira la ghiera
TAPPO_AF = 11.0               # tappo esagonale
GHIERA_R = 8.6                # ghiera zigrinata = piattello superiore della molla
PIATT_R = 8.7                 # piattello inferiore sullo snodo

MOLLA_DE = 17.0               # diametro esterno della molla
MOLLA_FILO = 1.2
MOLLA_SPIRE = 14.0            # spire totali (1 chiusa per parte)

# quote lungo l'asse (z, dal foro inferiore), a riposo
Z_SNODO = (3.0, 11.0)         # corpo dello snodo inferiore
Z_PIATT = (11.0, 12.5)        # piattello inferiore
Z_CORPO = (Z_PIATT[1] + CORSA + 2.0, INTERASSE - 12.0)   # canna dell'olio
Z_GHIERA = (Z_CORPO[0] + 20.0, Z_CORPO[0] + 23.0)
Z_TAPPO = (Z_CORPO[1], Z_CORPO[1] + 6.0)


# --- geometria ---
def ring(r, z, seg, phase=0.0):
    return [Vector((r * math.cos(phase + 2 * math.pi * i / seg), r * math.sin(phase + 2 * math.pi * i / seg), z)) * MM
            for i in range(seg)]


def cyl(bm, r, z0, z1, seg=48, phase=0.0, m=Matrix()):
    a = [bm.verts.new(m @ p) for p in ring(r, z0, seg, phase)]
    b = [bm.verts.new(m @ p) for p in ring(r, z1, seg, phase)]
    bm.faces.new(a[::-1]); bm.faces.new(b)
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((a[i], a[j], b[j], b[i]))


def tube(bm, ro, ri, z0, z1, seg=48, m=Matrix()):
    o0, o1 = [[bm.verts.new(m @ p) for p in ring(ro, z, seg)] for z in (z0, z1)]
    i0, i1 = [[bm.verts.new(m @ p) for p in ring(ri, z, seg)] for z in (z0, z1)]
    for i in range(seg):
        j = (i + 1) % seg
        bm.faces.new((o0[i], o0[j], o1[j], o1[i]))
        bm.faces.new((i0[j], i0[i], i1[i], i1[j]))
        bm.faces.new((o0[j], o0[i], i0[i], i0[j]))
        bm.faces.new((o1[i], o1[j], i1[j], i1[i]))


def occhiello(bm, zc, de, sp, foro, verso):
    """Occhiello con l'asse del foro lungo X, centrato in z = zc; verso = -1 (gambo sopra) o +1 (gambo sotto)."""
    rx = Matrix.Translation(Vector((0, 0, zc)) * MM) @ Matrix.Rotation(math.pi / 2, 4, 'Y')
    tube(bm, de / 2, foro / 2, -sp / 2, sp / 2, 40, rx)
    # collo dal bordo dell'occhiello al gambo: prisma largo sp in X, de in Y
    z0, z1 = sorted((zc - verso * de * 0.35, zc - verso * (de / 2 + 1.0)))
    v = [bm.verts.new(Vector(p) * MM) for p in
         [(x, y, z) for z in (z0, z1) for (x, y) in ((-sp / 2, -de * 0.32), (sp / 2, -de * 0.32), (sp / 2, de * 0.32), (-sp / 2, de * 0.32))]]
    bm.faces.new(v[3::-1]); bm.faces.new(v[4:])
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((v[i], v[j], v[4 + j], v[4 + i]))


def molla(z0, z1):
    """Elica con una spira chiusa a ogni estremita', poggiata sui piattelli z0 (sotto) e z1 (sopra)."""
    rm = (MOLLA_DE - MOLLA_FILO) / 2
    att = MOLLA_SPIRE - 2.0
    pts, n = [], int(MOLLA_SPIRE * 36)
    for i in range(n + 1):
        t = MOLLA_SPIRE * i / n                        # giri
        if t <= 1:
            z = z0 + MOLLA_FILO / 2 + t * MOLLA_FILO
        elif t >= MOLLA_SPIRE - 1:
            z = z1 - MOLLA_FILO / 2 - (MOLLA_SPIRE - t) * MOLLA_FILO
        else:
            z = z0 + 1.5 * MOLLA_FILO + (t - 1) / att * (z1 - z0 - 3 * MOLLA_FILO)
        pts.append((rm * math.cos(2 * math.pi * t), rm * math.sin(2 * math.pi * t), z))
    cu = D.curves.new('RC_Molla', 'CURVE'); cu.dimensions = '3D'
    sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
    for p, c in zip(sp.points, pts):
        p.co = (c[0] * MM, c[1] * MM, c[2] * MM, 1.0)
    cu.bevel_depth = MOLLA_FILO / 2 * MM; cu.bevel_resolution = 3; cu.use_fill_caps = True
    tmp = D.objects.new('_molla', cu); bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = D.meshes.new_from_object(tmp.evaluated_get(dg))
    D.objects.remove(tmp); D.curves.remove(cu)
    return me


def materiale(nome, rgb, metal, rough):
    m = D.materials.get(nome) or D.materials.new(nome)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Metallic'].default_value = metal
    b.inputs['Roughness'].default_value = rough
    m.diffuse_color = (*rgb, 1)
    return m


def oggetto(nome, me, mat, col, par):
    o = D.objects.new(nome, me); col.objects.link(o)
    me.materials.append(mat); o.parent = par; o['acquisto'] = True
    for p in me.polygons:
        p.use_smooth = False
    return o


def da_bm(nome, bm):
    me = D.meshes.new(nome); bm.to_mesh(me); bm.free(); return me


# --- costruzione ---
old = D.collections.get('RC_Ammortizzatore')
if old:
    for o in list(old.objects):
        me = o.data; D.objects.remove(o)
        if me and me.users == 0:
            (D.meshes if isinstance(me, bpy.types.Mesh) else D.curves).remove(me)
    D.collections.remove(old)
col = D.collections.new('RC_Ammortizzatore'); bpy.context.scene.collection.children.link(col)

c = max(0.0, min(COMPR, CORSA))
top = INTERASSE - c                   # la parte alta (corpo) scende verso lo snodo inferiore

root = D.objects.new('RC_Ammortizzatore', None); col.objects.link(root)
root.empty_display_type = 'ARROWS'; root.empty_display_size = 20 * MM
root.location = Vector(POS) * MM

nero = materiale('RC_Nero', (0.02, 0.02, 0.02), 0.0, 0.5)
allu = materiale('RC_Alluminio', (0.8, 0.8, 0.82), 1.0, 0.25)
acc = materiale('RC_Acciaio', (0.6, 0.6, 0.62), 1.0, 0.15)
ott = materiale('RC_Ottone', (0.85, 0.6, 0.25), 1.0, 0.3)
molla_mat = materiale('RC_Molla', (0.03, 0.03, 0.03), 0.6, 0.4)

# parte bassa (si muove con il foro inferiore): snodo + piattello + stelo
bm = bmesh.new()
occhiello(bm, 0.0, *OCC_SOTTO, verso=-1)
cyl(bm, 3.5, Z_SNODO[0], Z_SNODO[1], 32)
cyl(bm, PIATT_R, *Z_PIATT, 48)
oggetto('RC_Snodo', da_bm('RC_Snodo', bm), nero, col, root)

bm = bmesh.new(); cyl(bm, STELO_R, Z_PIATT[1], Z_CORPO[0] + 18.0, 24)
oggetto('RC_Stelo', da_bm('RC_Stelo', bm), acc, col, root)

bm = bmesh.new()
tube(bm, BOCC[0] / 2, BOCC[1] / 2, -BOCC[2] / 2, BOCC[2] / 2, 32, Matrix.Rotation(math.pi / 2, 4, 'Y'))
oggetto('RC_Boccola', da_bm('RC_Boccola', bm), ott, col, root)

# parte alta (scende di c): canna, filetto, ghiera, tappo, occhiello superiore
dz = -c
bm = bmesh.new()
cyl(bm, CORPO_R, Z_CORPO[0] + dz, Z_CORPO[1] + dz, 48)
cyl(bm, FILETTO_R, Z_GHIERA[0] - 4 + dz, Z_CORPO[1] - 2 + dz, 48)
cyl(bm, TAPPO_AF / math.sqrt(3), Z_TAPPO[0] + dz, Z_TAPPO[1] + dz, 6, math.pi / 6)
oggetto('RC_Corpo', da_bm('RC_Corpo', bm), allu, col, root)

bm = bmesh.new()
cyl(bm, GHIERA_R, Z_GHIERA[0] + dz, Z_GHIERA[1] + dz, 60)
oggetto('RC_Ghiera', da_bm('RC_Ghiera', bm), allu, col, root)

bm = bmesh.new()
occhiello(bm, top, *OCC_SOPRA, verso=+1)
cyl(bm, OCC_SOPRA[0] / 2, Z_TAPPO[1] + dz - 0.01, top - OCC_SOPRA[0] * 0.35, 32)
oggetto('RC_Attacco', da_bm('RC_Attacco', bm), nero, col, root)

me = molla(Z_PIATT[1], Z_GHIERA[0] + dz)
oggetto('RC_Molla', me, molla_mat, col, root)

lib = Z_GHIERA[0] - Z_PIATT[1]
print(f'RC ammortizzatore: interasse {top:.1f} (riposo {INTERASSE}), fuori tutto {top + OCC_SOTTO[0] / 2 + OCC_SOPRA[0] / 2:.1f}, '
      f'molla libera {lib:.1f} -> {lib - c:.1f}, a pacco {MOLLA_SPIRE * MOLLA_FILO:.1f}')
