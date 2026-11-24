"""Verifica collisioni della meccanica su tutta la corsa di freno e acceleratore.

Esecuzione dentro Blender:  exec(open("hardware/blender/scripts/check_meccanica.py").read())
Per ogni posa riporta le coppie (parte mobile, parte ferma) che si compenetrano, escluse
le battute progettate (contatti voluti). Alla fine riporta il gioco ai finecorsa.
"""
import bpy, math, itertools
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
    ('Fre_Giunto', 'Fre_Potenziometro'), ('Fre_Braccio', 'Fre_Molla'), ('Fre_Braccio', 'Base_FermoRiposo'),
    ('Acc_Albero', 'Acc_Cuscinetto_A'), ('Acc_Albero', 'Acc_Cuscinetto_B'),
    ('Acc_Distanziale_A', 'Acc_Cuscinetto_A'), ('Acc_Tubo', 'Acc_Cuscinetto_A'), ('Acc_Tubo', 'Acc_Cuscinetto_B'),
    ('Acc_Tamburo', 'Acc_Cuscinetto_B'), ('Acc_Giunto', 'Acc_Potenziometro'),
    ('Acc_Tamburo', 'Acc_Elastico'), ('Acc_Tamburo', 'Acc_Supporto')]}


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
for b, a in itertools.product((0, 10, 20, 30), (0, 30, 60, 90)):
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
    print(f"freno {b:2d}°  acc {a:2d}°: " + ("OK" if not bad else "; ".join(sorted(set(bad)))))

# finecorsa: con i vincoli disattivati le battute devono toccare solo appena oltre la corsa
for e in (fre, acc):
    for c in e.constraints:
        c.mute = True
FC = -math.degrees(fre.constraints[0].min_x)
AC = math.degrees(acc.constraints[0].max_y)
for b, a, x, y in [(-0.5, 0, 'Fre_Braccio', 'Base_FermoRiposo'), (0.5, 0, 'Fre_Braccio', 'Base_FermoRiposo'),
                   (FC - 0.5, 0, 'Fre_Braccio', 'Base_TorrettaMolla'), (FC + 0.5, 0, 'Fre_Braccio', 'Base_TorrettaMolla'),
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
             ('Acc_Coperchio', 'Acc_Tamburo'), ('Acc_Coperchio', 'Acc_Giunto'), ('Acc_Coperchio', 'Acc_DadoPosteriore'),
             ('Acc_Coperchio', 'Acc_Supporto'),
             ('Fre_Giunto', 'Fre_Perno'), ('Fre_Giunto', 'Fre_Dado_SX'), ('Fre_Giunto', 'Fre_DadoPot'),
             ('Fre_Potenziometro', 'Fre_Perno'), ('Fre_Potenziometro', 'Fre_Dado_SX')]:
    if T[x].overlap(T[y]):
        problems += 1; print(f"catena interna: {x} x {y}")
print("TOTALE collisioni impreviste:", problems)
