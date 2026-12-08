"""Verifica collisioni della meccanica su tutta la corsa di freno e acceleratore.

Esecuzione dentro Blender:  exec(open("hardware/blender/scripts/check_meccanica.py").read())
Per ogni posa riporta le coppie (parte mobile, parte ferma) che si compenetrano, escluse
le battute progettate (contatti voluti). Alla fine riporta il gioco ai finecorsa.
"""
import bpy, math, itertools
from mathutils import Vector, Matrix
BAR_STOP = 9.5
from mathutils.bvhtree import BVHTree

D = bpy.data
fre, acc = D.objects['Fre_Rotazione'], D.objects['Acc_Rotazione']


def descend(o):
    out = []
    for ch in o.children:
        out.append(ch); out += descend(ch)
    return out


def meshes(objs):
    return [o.name for o in objs if o.type == 'MESH' and not o.name.startswith('CUT_')
            and not any(c.name == 'Archivio' for c in o.users_collection)]


ALL = meshes(D.objects)
ACC_M = set(meshes(descend(acc)))
FRE_M = set(meshes(descend(fre)))          # contiene anche ACC_M
STATIC = set(ALL) - FRE_M

# contatti voluti (coppie non ordinate)
OK = {frozenset(p) for p in [
    ('Fre_Perno', 'Fre_Cuscinetto_DX'), ('Fre_Perno', 'Fre_Cuscinetto_SX'),
    ('Fre_Distanziale_DX_int', 'Fre_Cuscinetto_DX'), ('Fre_Distanziale_SX_int', 'Fre_Cuscinetto_SX'),
    ('Fre_Distanziale_DX_est', 'Fre_Cuscinetto_DX'), ('Fre_Distanziale_SX_est', 'Fre_Cuscinetto_SX'),
    ('Fre_Giunto', 'Fre_Potenziometro'), ('Fre_Braccio', 'Base_PadRiposo'), ('Fre_Braccio', 'Base_PadFinecorsa'),
    ('Acc_Albero', 'Acc_Cuscinetto_A'), ('Acc_Albero', 'Acc_Cuscinetto_B'),
    ('Acc_Adattatore', 'Acc_Distanziale_A'), ('Acc_Adattatore', 'Acc_TestaVite'),
    ('Acc_VitiManopola', 'Acc_Manopola'), ('Acc_VitiManopola', 'Acc_Adattatore'),
    ('Acc_Distanziale_A', 'Acc_Cuscinetto_A'), ('Acc_Tamburo', 'Acc_Cuscinetto_A'), ('Acc_Tamburo', 'Acc_Cuscinetto_B'),
    ('Acc_Distanziale_B', 'Acc_Cuscinetto_B'), ('Acc_Giunto', 'Acc_Potenziometro'),
    ('Acc_Tamburo', 'Acc_Supporto'),
    # 7/12 ammortizzatori: manovella avvitata sotto la manopola, attacchi stretti dalla M8 sul braccio
    ('Acc_Manovella', 'Acc_Manopola'), ('Acc_Manovella', 'Acc_VitiManopola'), ('Fre_Braccio', 'Fre_VitePerno'),
    ('Fre_AttaccoAmm_DX', 'Fre_VitePerno'),
    # 7/12 squadretta a L sulla spondina: avvitata alla manopola, bottone 3 a scatto, viti nella manopola e nella gamba
    ('Acc_SquadraBottone', 'Acc_Manopola'), ('Acc_SquadraBottone', 'Acc_Bottone3'),
    ('Acc_VitiSquadra', 'Acc_Manopola'), ('Acc_VitiSquadra', 'Acc_SquadraBottone'),
    ('Acc_ViteManovella', 'Acc_Manopola'), ('Acc_ViteManovella', 'Acc_Manovella')]}
# leveraggi degli ammortizzatori: pezzi a contatto per costruzione (stelo nel corpo, molla sui piattelli, viti nei perni)
OK_AMM = {frozenset(p) for pre in ('Fre_Amm', 'Acc_Amm') for p in [(pre + '_Stelo', pre + '_Corpo'), (pre + '_Molla', pre + '_Stelo'),
                                                                   (pre + '_Molla', pre + '_Corpo')]} | \
         {frozenset(p) for p in [('Base_TorrettaAmm', 'Base_Piastra')]}
OK |= OK_AMM
LINK = [n for n in ('Fre_Amm_Stelo', 'Fre_Amm_Corpo', 'Fre_Amm_Molla', 'Acc_Amm_Stelo', 'Acc_Amm_Corpo', 'Acc_Amm_Molla') if n in D.objects]
OK_BARRA = {frozenset(p) for p in [('Acc_Barra', 'Acc_PernoBarra'), ('Acc_Torretta', 'Acc_PernoBarra'),
                                   ('Acc_Torretta', 'Acc_Bottone'), ('Acc_Torretta', 'Fre_ViteBlocco')]}
# cerniera, vite avvitata nella torretta, bottone a scatto, vite del tenone (testa e rondella sulle gambe)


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
AC0 = math.degrees(acc.constraints[0].max_y)
for b, a in itertools.product((0, 10, 20, 30), [round(AC0 * k / 3, 1) for k in range(4)]):
    pose(b, a)
    T = trees()
    bad = []
    for m in FRE_M:
        others = STATIC if m not in ACC_M else STATIC | (FRE_M - ACC_M)
        for s in others:
            if frozenset((m, s)) in OK:
                continue
            if T[m].overlap(T[s]):
                bad.append(f"{m} x {s}")
    for m in LINK:                                    # leveraggi (mossi da driver e vincoli): contro tutto il resto
        for s in ALL:
            if s == m or frozenset((m, s)) in OK or frozenset((m, s)) in OK_AMM or (s in LINK and s < m):
                continue
            if T[m].overlap(T[s]):
                bad.append(f"{m} x {s}")
    problems += len(bad)
    print(f"freno {b:2d}°  acc {a:4.1f}°: " + ("OK" if not bad else "; ".join(sorted(set(bad)))))

# finecorsa: con i vincoli disattivati le battute devono toccare solo appena oltre la corsa
for e in (fre, acc):
    for c in e.constraints:
        c.mute = True
FC = -math.degrees(fre.constraints[0].min_x)
AC = math.degrees(acc.constraints[0].max_y)
for b, a, x, y in [(-0.5, 0, 'Fre_Braccio', 'Base_PadRiposo'), (0.5, 0, 'Fre_Braccio', 'Base_PadRiposo'),
                   (FC - 0.5, 0, 'Fre_Braccio', 'Base_PadFinecorsa'), (FC + 0.5, 0, 'Fre_Braccio', 'Base_PadFinecorsa'),
                   (-0.5, 0, 'Fre_Braccio', 'Base_Culla'), (FC + 0.5, 0, 'Fre_Braccio', 'Base_Culla'),
                   (0, -0.5, 'Acc_Tamburo', 'Acc_Supporto'), (0, 0.5, 'Acc_Tamburo', 'Acc_Supporto'),
                   (0, AC - 0.5, 'Acc_Tamburo', 'Acc_Supporto'), (0, AC + 0.5, 'Acc_Tamburo', 'Acc_Supporto')]:
    pose(b, a)
    T = trees()
    print(f"finecorsa freno {b:5.1f}° acc {a:5.1f}°: {x} / {y} -> {'tocca' if T[x].overlap(T[y]) else 'libero'}")
for e in (fre, acc):
    for c in e.constraints:
        c.mute = False
pose(0, 0)
# catene interne (stesso gruppo, non viste sopra): manicotti e potenziometri non devono toccare viti e dadi
T = trees()
for x, y in [('Acc_Giunto', 'Acc_Albero'), ('Acc_Giunto', 'Acc_DadoPosteriore'), ('Acc_Giunto', 'Acc_DadoPot'),
             ('Acc_Potenziometro', 'Acc_Albero'), ('Acc_Potenziometro', 'Acc_DadoPosteriore'),
             ('Fre_Giunto', 'Fre_Perno'), ('Fre_Giunto', 'Fre_Dado_SX'), ('Fre_Giunto', 'Fre_DadoPot'),
             ('Fre_Potenziometro', 'Fre_Perno'), ('Fre_Potenziometro', 'Fre_Dado_SX')]:
    if T[x].overlap(T[y]):
        problems += 1; print(f"catena interna: {x} x {y}")
# pezzi stampati che girano insieme (stesso gruppo): sopra non si confrontano, ma non devono compenetrarsi. Volume
# dell'intersezione a riposo (> 1 mm3 = errore); i contatti a faccia piana danno volume ~0.
def _vol_inter(x, y):
    tmp = []
    for n in (x, y):
        o = D.objects[n]; me = o.data.copy(); me.transform(o.matrix_world)
        t = D.objects.new('_vi_' + n, me); bpy.context.scene.collection.objects.link(t); tmp.append(t)
    m = tmp[0].modifiers.new('i', 'BOOLEAN'); m.object = tmp[1]; m.operation = 'INTERSECT'; m.solver = 'EXACT'
    dg = bpy.context.evaluated_depsgraph_get(); ev = tmp[0].evaluated_get(dg); me = ev.to_mesh()
    import bmesh as _b
    bm = _b.new(); bm.from_mesh(me); v = abs(bm.calc_volume()) * 1e9; bm.free(); ev.to_mesh_clear()
    for t in tmp:
        md = t.data; D.objects.remove(t); D.meshes.remove(md)
    return v


def _bb(n):
    o = D.objects[n]; vs = [o.matrix_world @ v.co for v in o.data.vertices]
    return [min(v[i] for v in vs) for i in range(3)], [max(v[i] for v in vs) for i in range(3)]


_stampati = [n for n in ALL if not D.objects[n].get('acquisto') and n not in LINK]
for grp in (ACC_M, FRE_M - ACC_M, STATIC):
    g = sorted(n for n in _stampati if n in grp); B = {n: _bb(n) for n in g}
    for x, y in itertools.combinations(g, 2):
        if any(B[x][1][i] < B[y][0][i] or B[y][1][i] < B[x][0][i] for i in range(3)):
            continue
        v = _vol_inter(x, y)
        if v > 1.0:
            problems += 1; print(f"compenetrazione a riposo: {x} x {y} ({v:.0f} mm3)")
# ammortizzatori: lunghezza fra i centri degli occhielli lungo le corse (a riposo 88.5, corsa 22 -> mai sotto 68)
def _amm(pre):
    return (D.objects[pre + '_PuntoB'].matrix_world.translation - D.objects[pre + '_PuntoC'].matrix_world.translation).length * 1000
for b, a in [(b_, 0) for b_ in (0, 10, 20, 30)] + [(0, a_) for a_ in (round(AC0 / 2, 1), AC0)] + [(30, AC0)]:
    pose(b, a)
    lf, la = _amm('Fre_Amm'), _amm('Acc_Amm')
    bad = [n for n, l in (('freno', lf), ('gas', la)) if not 68.2 <= l <= 90.05]
    problems += len(bad)
    print(f"ammortizzatori freno {b:2d}° gas {a:4.1f}°: freno {lf:5.1f} mm  gas {la:5.1f} mm" + ("" if not bad else "  FUORI CORSA " + ", ".join(bad)))
pose(0, 0)
# parti stampate: un booleano fallito lascia un pezzo vuoto o quasi, che nessun controllo di collisione vede
import bmesh
for n in ALL:
    o = D.objects[n]
    if o.get('acquisto'):
        continue
    bm = bmesh.new(); bm.from_mesh(o.data); v = bm.calc_volume() * 1e6
    nm = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
    if v < 0.05 or nm:
        problems += 1; print(f"pezzo difettoso: {n} volume {v:.2f} cm3, spigoli aperti {nm}")
# parti fisse fra loro (i pad stanno nelle tasche della culla: contatto voluto)
T = trees()
FIX = sorted(n for n in STATIC if not D.objects[n].get('acquisto') and n != 'Base_Piastra')
OK_FIX = {frozenset(p) for p in [('Base_Culla', 'Base_PadRiposo'), ('Base_Culla', 'Base_PadFinecorsa')]}
for x, y in itertools.combinations(FIX, 2):
    if frozenset((x, y)) not in OK_FIX and T[x].overlap(T[y]):
        problems += 1; print(f"parti fisse sovrapposte: {x} x {y}")
# torretta: appoggiata al supporto con gioco, non deve toccare nulla tranne le sue viti e il bottone
T = trees()
for x in ('Acc_Torretta',):
    tocca = sorted(n for n in ALL if n != x and frozenset((x, n)) not in OK_BARRA and T[x].overlap(T[n]))
    problems += len(tocca)
    print(f"{x}: " + ("libera" if not tocca else "tocca " + ", ".join(tocca)))
# barra sul dorso: leva attorno alla cerniera (non e' nel rig). A riposo libera; a BAR_STOP le orecchie toccano le
# battute della torretta, appena prima no; il pulsante viene premuto di ~3 mm (qui il bottone e' rigido: deve toccare)
bar = D.objects['Acc_Barra']; mw0 = bar.matrix_world.copy()
CERN = Vector((0, 32.5, 28.0)) * 0.001
def leva(deg):
    bar.matrix_world = (Matrix.Translation(CERN) @ Matrix.Rotation(math.radians(-deg), 4, 'X') @ Matrix.Translation(-CERN)) @ mw0
    bpy.context.view_layer.update()
from mathutils import Matrix
for deg, attesi in ((0, set()), (BAR_STOP - 0.5, {'Acc_Bottone'}), (BAR_STOP + 0.5, {'Acc_Bottone', 'Acc_Torretta'})):
    leva(deg); T = trees()
    tocca = {n for n in ALL if n != 'Acc_Barra' and frozenset(('Acc_Barra', n)) not in OK_BARRA and T['Acc_Barra'].overlap(T[n])}
    ok = tocca == attesi
    problems += 0 if ok else 1
    print(f"barra {deg:4.1f}°: tocca {sorted(tocca) or 'niente'} " + ("OK" if ok else f"ATTESO {sorted(attesi) or 'niente'}"))
leva(0); bar.matrix_world = mw0
# fin dove puo' girare la manopola prima di urtare la barra
pose(0, 0)
for c in acc.constraints:
    c.mute = True
lim = None
for a in range(0, 91, 2):
    pose(0, a); T = trees()
    if T['Acc_Manopola'].overlap(T['Acc_Barra']):
        lim = a; break
for c in acc.constraints:
    c.mute = False
pose(0, 0)
print(f"manopola contro barra: {'urta a ' + str(lim) + '°' if lim is not None else 'mai fino a 90°'} (corsa gas {AC0:.0f}°)")
if lim is not None and lim <= AC0:
    problems += 1
# stampabilita': nell'orientamento di stampa di ogni pezzo, superfici rivolte in basso oltre 45 gradi (sporgenze)
# e quelle parallele al piatto (ponti). I fori tondi orizzontali sono accettati e contano nelle sporgenze.
import bmesh
C45 = math.cos(math.radians(45)) + 1e-3
print("stampa (mm2):  pezzo                     sporgenze   di cui ponti")
for n in sorted(ALL):
    o = D.objects[n]
    if 'stampa' not in o:
        if not o.get('acquisto'):
            print(f"   {n}: orientamento di stampa non dichiarato"); problems += 1
        continue
    d = Vector(o['stampa']).normalized()
    oe = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = oe.to_mesh()
    bm = bmesh.new(); bm.from_mesh(me); oe.to_mesh_clear(); bm.transform(o.matrix_world)
    bed = max(v.co.dot(d) for v in bm.verts)
    ov = pt = 0.0
    for f in bm.faces:
        c = f.normal.dot(d)
        if c > C45 and bed - f.calc_center_median().dot(d) > 0.0003:
            a_ = f.calc_area() * 1e6; ov += a_
            if c > 0.98:
                pt += a_
    bm.free()
    print(f"               {n:26s} {ov:7.0f}   {pt:7.0f}")
print("TOTALE collisioni impreviste:", problems)
