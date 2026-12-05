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
    ('Fre_Giunto', 'Fre_Potenziometro'), ('Fre_Braccio', 'Fre_Molla'), ('Fre_PernoMolle', 'Fre_Molla'), ('Fre_Braccio', 'Base_PadRiposo'), ('Fre_Braccio', 'Base_PadFinecorsa'),
    ('Acc_Albero', 'Acc_Cuscinetto_A'), ('Acc_Albero', 'Acc_Cuscinetto_B'),
    ('Acc_Distanziale_C', 'Acc_Distanziale_A'), ('Acc_Adattatore', 'Acc_Distanziale_C'), ('Acc_Adattatore', 'Acc_TestaVite'),
    ('Acc_VitiManopola', 'Acc_Manopola'), ('Acc_VitiManopola', 'Acc_Adattatore'),
    ('Acc_Distanziale_A', 'Acc_Cuscinetto_A'), ('Acc_Tamburo', 'Acc_Cuscinetto_A'), ('Acc_Tamburo', 'Acc_Cuscinetto_B'),
    ('Acc_Distanziale_B', 'Acc_Cuscinetto_B'), ('Acc_Giunto', 'Acc_Potenziometro'),
    ('Acc_Tamburo', 'Acc_Elastico'), ('Acc_Tamburo', 'Acc_Supporto')]}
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
             ('Fre_Potenziometro', 'Fre_Perno'), ('Fre_Potenziometro', 'Fre_Dado_SX'),
             ('Base_Carrello', 'Base_AncoraMolle'), ('Base_Carrello', 'Base_PernoMolle'), ('Base_Carrello', 'Base_ViteTensione'),
             ('Base_AncoraMolle', 'Base_PernoMolle'), ('Base_AncoraMolle', 'Base_ViteTensione'), ('Base_Pomello', 'Base_AncoraMolle'),
             ('Base_PernoMolle', 'Base_ViteTensione')]:
    if T[x].overlap(T[y]):
        problems += 1; print(f"catena interna: {x} x {y}")
# molle del freno: nel modello sono rigide; qui si ricostruiscono dal perno del braccio (che ruota)
# all'ancoraggio (fisso) e si verifica che restino libere lungo la corsa
def _centro(n):
    o = D.objects[n]
    return sum((o.matrix_world @ Vector(c) for c in o.bound_box), Vector()) / 8


mv = [D.objects['Fre_Molla'].matrix_world @ v.co for v in D.objects['Fre_Molla'].data.vertices]
MX = [sum(v.x for v in mv if v.x * s > 0) / sum(1 for v in mv if v.x * s > 0) for s in (1, -1)]
MR = (max(v.x for v in mv) - min(v.x for v in mv if v.x > 0)) / 2
SKIP = {'Fre_Molla', 'Fre_PernoMolle', 'Base_PernoMolle'}
for b in (0, 10, 20, 30):
    pose(b, 0)
    T = trees()
    h, a_ = _centro('Fre_PernoMolle'), _centro('Base_PernoMolle')
    bad = []
    for mx in MX:
        p0, p1 = Vector((mx, h.y, h.z)), Vector((mx, a_.y, a_.z))
        d = (p1 - p0).normalized(); u = d.orthogonal().normalized(); w = d.cross(u)
        ring = lambda p: [p + (u * math.cos(2 * math.pi * k / 16) + w * math.sin(2 * math.pi * k / 16)) * MR for k in range(16)]
        vs = ring(p0) + ring(p1)
        fs = [(k, (k + 1) % 16, 16 + (k + 1) % 16, 16 + k) for k in range(16)]
        tm = BVHTree.FromPolygons(vs, fs)
        bad += [n for n in ALL if n not in SKIP and tm.overlap(T[n])]
    problems += len(bad)
    L = (h - a_).length * 1000
    print(f"molle freno {b:2d}°: gancio-gancio {L:.1f} mm  " + ("libere" if not bad else "toccano " + ", ".join(sorted(set(bad)))))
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
