"""Verifica del progetto v2 (asnuovagen_v2.blend): collisioni su tutta la corsa, battute, ammortizzatori,
compenetrazioni fra pezzi che girano insieme, pezzi difettosi, stampabilita'.

Uso: blender -b asnuovagen_v2.blend --python scripts/check_v2.py
"""
import bpy, bmesh, math, itertools
from mathutils import Vector
from mathutils.bvhtree import BVHTree

D = bpy.data
fre, acc = D.objects['Fre_Rotazione'], D.objects['Acc_Rotazione']


def descend(o):
    out = []
    for ch in o.children:
        out.append(ch); out += descend(ch)
    return out


def meshes(objs):
    return [o.name for o in objs if o.type == 'MESH']


ALL = [n for n in meshes(D.objects) if not n.startswith('Rif_')]
ACC_M = set(meshes(descend(acc)))
FRE_M = set(meshes(descend(fre)))
STATIC = set(ALL) - FRE_M
LINK = [n for n in ALL if n.startswith(('Fre_Amm_', 'Acc_Amm_'))]

P = lambda *a: [frozenset(p) for p in a]
OK = set(P(
    # perno del freno: vite, cuscinetti nella base, spallamenti del braccio, distanziale, manicotto con il dado
    ('Fre_Perno', 'Fre_Cuscinetto_DX'), ('Fre_Perno', 'Fre_Cuscinetto_SX'), ('Fre_Braccio', 'Fre_Cuscinetto_DX'),
    ('Fre_Braccio', 'Fre_Cuscinetto_SX'), ('Fre_Distanziale', 'Fre_Cuscinetto_DX'), ('Fre_Giunto', 'Fre_Cuscinetto_SX'),
    ('Fre_Giunto', 'Fre_Potenziometro'),
    # albero del gas
    ('Acc_Vite', 'Acc_Cuscinetto_A'), ('Acc_Vite', 'Acc_Cuscinetto_B'), ('Acc_Mozzo', 'Acc_Cuscinetto_A'),
    ('Acc_Distanziale', 'Acc_Cuscinetto_A'), ('Acc_Distanziale', 'Acc_Cuscinetto_B'), ('Acc_Giunto', 'Acc_Cuscinetto_B'),
    ('Acc_Giunto', 'Acc_Potenziometro'),
    # fissi fra loro
    ('Base_Telaio', 'Fre_Cuscinetto_DX'), ('Base_Telaio', 'Fre_Cuscinetto_SX'), ('Base_Telaio', 'Base_Pad'),
    ('Base_Telaio', 'Fre_Potenziometro'), ('Base_Telaio', 'Fre_DadoPot'), ('Base_Telaio', 'Base_ViteAmm'),
    ('Fre_Potenziometro', 'Fre_DadoPot'),
    # sul braccio
    ('Acc_Supporto', 'Acc_Cuscinetto_A'), ('Acc_Supporto', 'Acc_Cuscinetto_B'), ('Acc_Supporto', 'Acc_DadoPot'),
    ('Acc_Supporto', 'Acc_Potenziometro'), ('Acc_Supporto', 'Fre_Braccio'), ('Acc_Supporto', 'Acc_VitiSupporto'),
    ('Fre_Braccio', 'Acc_VitiSupporto'), ('Fre_Braccio', 'Fre_AttaccoAmm'), ('Fre_Braccio', 'Fre_ViteAttacco'),
    ('Fre_AttaccoAmm', 'Fre_ViteAttacco'), ('Fre_AttaccoAmm', 'Fre_ViteAmm'), ('Fre_AttaccoAmm', 'Acc_ViteAmmB'),
    ('Acc_Potenziometro', 'Acc_DadoPot'),
    # sulla manopola
    ('Acc_Mozzo', 'Acc_Manopola'), ('Acc_Mozzo', 'Acc_VitiManopola'), ('Acc_Mozzo', 'Acc_ViteAmmC'),
    ('Acc_VitiManopola', 'Acc_Manopola'), ('Acc_Mozzo', 'Acc_Vite'),
    ('Acc_SquadraBottone', 'Acc_Manopola'), ('Acc_SquadraBottone', 'Acc_Bottone2'),
    ('Acc_VitiSquadra', 'Acc_Manopola'), ('Acc_VitiSquadra', 'Acc_SquadraBottone')))
OK_AMM = set(P(*[(p + '_Stelo', p + '_Corpo') for p in ('Fre_Amm', 'Acc_Amm')],
               *[(p + '_Molla', p + s) for p in ('Fre_Amm', 'Acc_Amm') for s in ('_Stelo', '_Corpo')],
               ('Fre_Amm_Stelo', 'Fre_ViteAmm'), ('Fre_Amm_Corpo', 'Base_ViteAmm'),
               ('Acc_Amm_Stelo', 'Acc_ViteAmmB'), ('Acc_Amm_Corpo', 'Acc_ViteAmmC')))
# battute: si toccano solo agli estremi della corsa
BATTUTE = {frozenset(('Fre_Braccio', 'Base_Pad')): 'freno', frozenset(('Acc_Mozzo', 'Acc_Supporto')): 'gas'}


def trees():
    dg = bpy.context.evaluated_depsgraph_get()
    t = {}
    for n in ALL:
        o = D.objects[n].evaluated_get(dg); me = o.to_mesh()
        t[n] = BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [p.vertices[:] for p in me.polygons])
        o.to_mesh_clear()
    return t


def pose(b, a):
    fre.rotation_euler.x = math.radians(-b); acc.rotation_euler.y = math.radians(a)
    bpy.context.view_layer.update()


problems = 0
FC = -math.degrees(fre.constraints[0].min_x)
AC = math.degrees(acc.constraints[0].max_y)
for b, a in itertools.product((0, 10, 20, FC), (0, AC / 3, 2 * AC / 3, AC)):
    pose(b, a)
    T = trees(); bad = []
    for m in FRE_M:
        others = STATIC if m not in ACC_M else STATIC | (FRE_M - ACC_M)
        for s in others:
            k = frozenset((m, s))
            if k in OK or k in OK_AMM:
                continue
            if k in BATTUTE and ((BATTUTE[k] == 'freno' and b in (0, FC)) or (BATTUTE[k] == 'gas' and a in (0, AC))):
                continue
            if T[m].overlap(T[s]):
                bad.append(f"{m} x {s}")
    for m in LINK:
        for s in ALL:
            if s == m or frozenset((m, s)) in OK_AMM or (s in LINK and s < m):
                continue
            if T[m].overlap(T[s]):
                bad.append(f"{m} x {s}")
    problems += len(bad)
    print(f"freno {b:4.1f}  gas {a:4.1f}: " + ("OK" if not bad else "; ".join(sorted(set(bad)))))

# battute: oltre la corsa devono toccare, appena dentro no
for e in (fre, acc):
    for c in e.constraints:
        c.mute = True
for b, a, x, y, atteso in [(-0.5, 0, 'Fre_Braccio', 'Base_Pad', True), (0.5, 0, 'Fre_Braccio', 'Base_Pad', False),
                           (FC - 0.5, 0, 'Fre_Braccio', 'Base_Pad', False), (FC + 0.5, 0, 'Fre_Braccio', 'Base_Pad', True),
                           (-0.5, 0, 'Fre_Braccio', 'Base_Telaio', False), (FC + 0.5, 0, 'Fre_Braccio', 'Base_Telaio', False),
                           (0, -0.5, 'Acc_Mozzo', 'Acc_Supporto', True), (0, 0.5, 'Acc_Mozzo', 'Acc_Supporto', False),
                           (0, AC - 0.5, 'Acc_Mozzo', 'Acc_Supporto', False), (0, AC + 0.5, 'Acc_Mozzo', 'Acc_Supporto', True)]:
    pose(b, a); T = trees(); t = T[x].overlap(T[y]) != []
    ok = t == atteso; problems += 0 if ok else 1
    print(f"battuta freno {b:5.1f} gas {a:5.1f}: {x} / {y} -> {'tocca' if t else 'libero'}" + ("" if ok else "  ERRORE"))
for e in (fre, acc):
    for c in e.constraints:
        c.mute = False
pose(0, 0)


def _amm(pre):
    return (D.objects[pre + '_PuntoB'].matrix_world.translation - D.objects[pre + '_PuntoC'].matrix_world.translation).length * 1000


for b, a in [(b_, 0) for b_ in (0, 10, 20, FC)] + [(0, AC / 2), (0, AC), (FC, AC)]:
    pose(b, a)
    lf, la = _amm('Fre_Amm'), _amm('Acc_Amm')
    bad = [n for n, l in (('freno', lf), ('gas', la)) if not 68.2 <= l <= 90.05]
    problems += len(bad)
    print(f"ammortizzatori freno {b:4.1f} gas {a:4.1f}: freno {lf:5.1f}  gas {la:5.1f}" + ("" if not bad else "  FUORI CORSA"))
pose(0, 0)


# stessi gruppi: volume d'intersezione a riposo fra pezzi stampati
def _vol_inter(x, y):
    tmp = []
    for n in (x, y):
        o = D.objects[n]; me = o.data.copy(); me.transform(o.matrix_world)
        t = D.objects.new('_vi_' + n, me); bpy.context.scene.collection.objects.link(t); tmp.append(t)
    m = tmp[0].modifiers.new('i', 'BOOLEAN'); m.object = tmp[1]; m.operation = 'INTERSECT'; m.solver = 'EXACT'
    dg = bpy.context.evaluated_depsgraph_get(); ev = tmp[0].evaluated_get(dg); me = ev.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); v = abs(bm.calc_volume()) * 1e9; bm.free(); ev.to_mesh_clear()
    for t in tmp:
        md = t.data; D.objects.remove(t); D.meshes.remove(md)
    return v


def _bb(n):
    o = D.objects[n]; vs = [o.matrix_world @ v.co for v in o.data.vertices]
    return [min(v[i] for v in vs) for i in range(3)], [max(v[i] for v in vs) for i in range(3)]


stampati = [n for n in ALL if not D.objects[n].get('acquisto')]
for grp in (ACC_M, FRE_M - ACC_M, STATIC):
    g = sorted(n for n in stampati if n in grp); B = {n: _bb(n) for n in g}
    for x, y in itertools.combinations(g, 2):
        if any(B[x][1][i] < B[y][0][i] or B[y][1][i] < B[x][0][i] for i in range(3)):
            continue
        v = _vol_inter(x, y)
        if v > 1.0:
            problems += 1; print(f"compenetrazione a riposo: {x} x {y} ({v:.0f} mm3)")
for n in stampati:
    bm = bmesh.new(); bm.from_mesh(D.objects[n].data); v = bm.calc_volume() * 1e6
    nm = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
    if v < 0.05 or nm:
        problems += 1; print(f"pezzo difettoso: {n} volume {v:.2f} cm3, spigoli aperti {nm}")

C45 = math.cos(math.radians(45)) + 1e-3
print("stampa (mm2):  pezzo                     sporgenze   di cui ponti   ingombro sul piatto")
for n in sorted(stampati):
    o = D.objects[n]
    if 'stampa' not in o:
        print(f"   {n}: orientamento di stampa non dichiarato"); problems += 1; continue
    d = Vector(o['stampa']).normalized()
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    bed = max(v.co.dot(d) for v in bm.verts)
    ov = pt = 0.0
    for f in bm.faces:
        c = f.normal.dot(d)
        if c > C45 and bed - f.calc_center_median().dot(d) > 0.0003:
            a_ = f.calc_area() * 1e6; ov += a_
            if c > 0.98:
                pt += a_
    # ingombro: proiezione sul piano del piatto (assi del mondo, se d e' un asse)
    ax = [i for i in range(3) if abs(d[i]) < 0.5]
    ext = [(max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts)) * 1000 for i in range(3)]
    bm.free()
    print(f"               {n:26s} {ov:7.0f}   {pt:7.0f}      " + " x ".join(f"{ext[i]:.0f}" for i in ax)
          + f"  h {ext[[i for i in range(3) if i not in ax][0]]:.0f}" if len(ax) == 2 else "")
print("TOTALE problemi:", problems)
