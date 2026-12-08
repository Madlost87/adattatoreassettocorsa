"""Progetto v2 (8/12): freno a mano + acceleratore riprogettati da zero con i due ammortizzatori RC.

Si lancia sul file vecchio (che NON viene modificato) e salva accanto asnuovagen_v2.blend:
    blender -b asnuovagen.blend    --python scripts/build_v2.py -- salva     (prima volta)
    blender -b asnuovagen_v2.blend --python scripts/build_v2.py -- salva     (le volte dopo)

Restano identici (mesh, posizione, rotazione): Fre_Potenziometro + Fre_DadoPot. La manopola e' ridisegnata in
manopola_v2.py (girata in pianta da -25 a +16 gradi); Acc_Bottone1 (mignolo), Acc_SquadraBottone + Acc_Bottone2 +
Acc_VitiSquadra (bottone sul dorso sulla L) sono quelli della v1 e seguono la mano. Restano anche gli assi: perno del freno
(X, y 53.5 z -106.1, 0..-30 gradi) e asse del gas (Y, x 0 z 4.3, 0..40 gradi), e i punti degli ammortizzatori.

Pezzi stampati (mm, Z in alto, mano sul lato -Y):
  Base_Telaio      piastra + spalle dei cuscinetti del freno + finecorsa + parete del potenziometro + attacco basso
                   dell'ammortizzatore del freno, un solo pezzo
  Fre_Braccio      braccio del freno + supporto dell'albero del gas + parete del potenziometro del gas + attacchi dei
                   due ammortizzatori + denti di finecorsa del gas, un solo pezzo
  Acc_Mozzo        spinotto nella manopola + collo + manovella dell'ammortizzatore + dente di finecorsa, un solo pezzo
  Fre_Giunto, Acc_Giunto   manicotti dei potenziometri con il dado M8 incassato
  Fre_Distanziale, Acc_Distanziale   anelli fra gli anelli interni dei cuscinetti (serrati, non girano)
  Base_Pad (TPU)   battute del freno a riposo e a fine corsa, un pezzo a U
"""
import bpy, bmesh, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, 'v2_lib.py')).read())

# ------------------------------------------------------------------ parametri (mm)
PY, PZ = 53.5, -106.1            # perno freno (asse X)
AX, AZ = 0.0, 4.3                # asse acceleratore (asse Y)
PT = PZ - 30.0                   # faccia superiore della piastra
PIASTRA_T = 12.0
PB = PT - PIASTRA_T
FRENO_CORSA, ACC_CORSA = 30.0, 40.0
FRE_BRG = 23.0                   # facce interne dei cuscinetti del freno (|x|)
SPALLA = 9.75                    # raggio del foro degli spallamenti (solo l'anello esterno del 608 appoggia)

C_BASE = (0.90, 0.55, 0.20, 1)
C_FRE = (0.78, 0.50, 0.70, 1)
C_ACC = (0.25, 0.55, 0.90, 1)
C_PAD = (0.15, 0.15, 0.15, 1)

KEEP = ['Fre_Potenziometro', 'Fre_DadoPot']
# 8/12: manopola ridisegnata (manopola_v2.py). Squadra, bottoni e viti della v1 restano come riferimento (copie
# 'Rif_' nel mondo, collezione nascosta) e si rimettono al loro posto seguendo la rotazione della mano
RIF = ['Acc_Manopola', 'Acc_Bottone2', 'Acc_Bottone3', 'Acc_SquadraBottone', 'Acc_VitiSquadra']

# ------------------------------------------------------------------ 0. reset: restano solo i pezzi fissati
for en in ('Fre_Rotazione', 'Acc_Rotazione'):
    e = D.objects.get(en)
    if e:
        e.rotation_euler = (0, 0, 0)
bpy.context.view_layer.update()
for n in KEEP:
    o = D.objects[n]
    if o.parent:
        unparent_keep(o)
    o.constraints.clear()
bpy.context.view_layer.update()
_rc = coll('Riferimento_v1'); _rc.hide_viewport = True; _rc.hide_render = True
for n in RIF:
    if not D.objects.get('Rif_' + n):                       # solo la prima volta: dalla v1
        o = D.objects[n]
        r = D.objects.new('Rif_' + n, o.data.copy()); r.data.transform(o.matrix_world); _rc.objects.link(r)
        r.color = o.color; r['acquisto'] = bool(o.get('acquisto'))
KEEP += ['Rif_' + n for n in RIF]
for o in list(D.objects):
    if o.name not in KEEP:
        D.objects.remove(o)
for c in list(D.collections):
    if c.name not in ('Base', 'Freno', 'Acceleratore', 'Riferimento_v1'):
        D.collections.remove(c)
for blk in (D.meshes, D.curves):
    for m in list(blk):
        if m.users == 0:
            blk.remove(m)
for c in ('Base', 'Freno', 'Acceleratore'):
    coll(c)

# ------------------------------------------------------------------ punti degli ammortizzatori (come nel progetto 1)
AMM_RIPOSO = 88.5
_slot = OCC_B[1] / 2 + FORK_G                       # meta' fessura dell'occhiello (2.7)
FRE_ANG = math.radians(-46.0)
FE0 = (28.5, 47.0, -61.0)                           # occhiello del freno sul braccio
FA = (FE0[0], FE0[1] + AMM_RIPOSO * math.cos(FRE_ANG), FE0[2] + AMM_RIPOSO * math.sin(FRE_ANG))   # sulla base
MAN_R, MAN_PHI0, AMM_Y = 29.0, 20.0, 28.0
GC = (AX + MAN_R * math.cos(math.radians(MAN_PHI0)), AMM_Y, AZ + MAN_R * math.sin(math.radians(MAN_PHI0)))   # mozzo
GB = (GC[0], AMM_Y, GC[2] - AMM_RIPOSO)             # sul braccio


def sector(c, r0, r1, a0, a1, n=24):
    """Settore di corona nel piano (u, v) attorno a c, angoli in gradi da +u verso +v."""
    A = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    return [(c[0] + r1 * math.cos(a), c[1] + r1 * math.sin(a)) for a in A] + \
           [(c[0] + r0 * math.cos(a), c[1] + r0 * math.sin(a)) for a in reversed(A)]


def giu(phi, r):
    """Punto (y, z) a distanza r dal perno del freno, phi gradi da 'giu'' verso +Y."""
    p = math.radians(phi)
    return (PY + r * math.sin(p), PZ - r * math.cos(p))


def inflate(bm, d):
    for v in bm.verts:
        v.co += v.normal * (d * MM) * v.calc_shell_factor()
    return bm


def bm_w(o):
    bm = bm_of(o); bmesh.ops.transform(bm, matrix=o.matrix_world.copy(), verts=bm.verts); return bm


# ------------------------------------------------------------------ 1. BRACCIO DEL FRENO
SUP_Z = (-18.0, AZ + 16.0)                   # supporto del gas (pezzo a parte): faccia d'incastro sotto, cima sopra
SUP_HW = 16.0
SEAT_A, SEAT_B = (28.0, 35.0), (63.0, 70.0)  # cuscinetti del gas
GIU_A = (70.0, 99.0)                         # manicotto del gas: dalla faccia del cuscinetto B
POT_A_TIP = 91.5                             # punta dell'albero del potenziometro del gas
POT_A_MOUNT = POT_A_TIP + POT_SH             # battuta (faccia posteriore della parete)
PAR_A = (POT_A_MOUNT - 4.0, POT_A_MOUNT)     # parete del potenziometro del gas
DADOPOT_A = (PAR_A[0] - 3.0, PAR_A[0])
DENTE = (12.0, 18.5)                         # denti di finecorsa del gas: raggi
LUG = (-10.0, 0.0)                           # dente del mozzo (gradi da +X verso +Z, a riposo)
Y_DENTI = (21.5, SEAT_A[0])
Y_LUG = (21.0, 27.4)

_col = soften([(PY - 14.0, PZ), (PY + 14.0, PZ), (71.0, -55.0), (71.0, SUP_Z[0]), (30.0, SUP_Z[0]),
               (33.0, -55.0)], 16.0, {3: 1.0, 4: 1.0})
# incastro del supporto del gas: tenone sotto il supporto (spigoli smussati) nella scanalatura in cima alla colonna,
# bloccato da due M5 trasversali (testa a SX in una lamatura, dado autobloccante incassato a DX). Il braccio si stampa
# capovolto sulla cima della colonna, con la scanalatura aperta sul piatto.
TEN_S = dict(y=(33.0, 68.0), hw=10.0, h=6.0)
VITI_SUP = [(40.5, SUP_Z[0] - 3.0), (60.5, SUP_Z[0] - 3.0)]           # (y, z)


def _tenone_sup(d):
    hw, z0, z1 = TEN_S['hw'] + d, SUP_Z[0] + 1.0, SUP_Z[0] - TEN_S['h'] - d
    return prism(soften([(-hw, z0), (-hw, z1 + 4.5), (-hw + 4.5, z1), (hw - 4.5, z1), (hw, z1 + 4.5), (hw, z0)], 0.6),
                 'Y', TEN_S['y'][0] - d, TEN_S['y'][1] + d)


_sup = soften([(-SUP_HW, SUP_Z[0]), (SUP_HW, SUP_Z[0]), (SUP_HW, SUP_Z[1]), (-SUP_HW, SUP_Z[1])], 8.0, {2: 1.0, 3: 1.0})
_tooth = [giu(p, r) for p, r in [(-15, 13), (-15, 26), (-5, 26.6), (5, 26.6), (15, 26), (15, 13)]]
# attacco degli ammortizzatori (pezzo a parte): tenone a rombo sul fianco DX della colonna (facce a 45 gradi, si
# stampa capovolto) + una M5x50 passante con la testa sul fianco SX e il dado nell'attacco
TEN_C, TEN_R, TEN_H = (47.0, -79.0), 7.0, 4.0       # centro (y, z), mezza diagonale, sporgenza
VITE_ATT = (41.5, -85.0)                             # M5 passante (y, z)
_rombo = lambda d: soften([(TEN_C[0] - TEN_R - d, TEN_C[1]), (TEN_C[0], TEN_C[1] - TEN_R - d),
                           (TEN_C[0] + TEN_R + d, TEN_C[1]), (TEN_C[0], TEN_C[1] + TEN_R + d)], 1.5)
# ---- linea unica: colonna del freno + supporto del gas nascono come UN corpo (campo di distanza, unioni morbide),
# poi si tagliano sul piano d'incastro z = SUP_Z[0]: la superficie passa da un pezzo all'altro senza scalini.
exec(open(os.path.join(HERE, 'sdf_lib.py')).read())
G = Griglia((-24.0, 14.0, -124.0), (24.0, 112.0, 25.0), 0.35)
# colonna: sezioni orizzontali a superellisse. Di lato una S (davanti concava verso il supporto), di fronte si
# rastrema dal mozzo (40 mm, come la rastremazione a 45 gradi di prima) alla vita, poi riprende 32 mm all'incastro
COL = dict(yf=[(PZ, 39.5), (-90, 37.6), (-75, 36.0), (-60, 36.4), (-45, 35.4), (-30, 33.0), (-18, 30.6), (-8, 30.0), (0, 33.0)],
           yb=[(PZ, 67.5), (-90, 68.5), (-75, 69.4), (-55, 70.3), (-40, 71.0), (-28, 72.6), (-18, 76.0), (-8, 86.0), (0, 93.0)],
           a=[(PZ, 20.0), (PZ + 9.0, 18.0), (PZ + 18.0, 16.0), (-62, 16.0), (-46, 13.0), (-34, 13.6), (-23, 16.0), (-18, 16.0), (-8, 12.5), (0, 8.0)],
           n=[(PZ, 6.0), (-88, 5.0), (-60, 5.0), (-44, 3.2), (-28, 4.4), (-20, 5.0), (0, 3.0)])
# supporto: fusoliera attorno all'asse del gas, vita fra i cuscinetti, si affusola verso il potenziometro
FUS = [(SEAT_A[0], 16.0), (SEAT_A[1] + 1.0, 15.6), (49.0, 13.6), (SEAT_B[0] - 1.0, 15.8), (SEAT_B[1] + 4.0, 16.0),
       (88.0, 15.2), (PAR_A[0], 13.4), (PAR_A[1], 12.6)]
_d = smin(loft_z(G, COL, PZ, 0.0), rivoluzione(G, 'Y', (AX, AZ), FUS, SEAT_A[0], PAR_A[1], 2.5, 0.0), 9.0)
_d = smin(_d, cilindro(G, 'X', (PY, PZ), 14.0, -20.0, 20.0, 2.5), 8.0)                  # mozzo del perno
_z = G.z
# fianchi entro +-16 (ingombri, attacco), sul mozzo entro la rastremazione a 45 gradi che l'attacco sgombra
_d = np.maximum(_d, np.abs(G.x) - np.clip(20.0 - (_z - PZ) * 4.0 / 18.0, SUP_HW, 20.0))
_d = np.maximum(_d, np.maximum(SEAT_A[0] - G.y, G.y - PAR_A[1]))                         # facce piane davanti e dietro
# vicino al perno resta dentro la sagoma della colonna di prima (+ mozzo r14): la base la sgombra gia' su tutta la corsa
_al = np.minimum(_poly2(G.y, G.z, _col), np.sqrt((G.y - PY) ** 2 + (G.z - PZ) ** 2) - 14.0)
_d = np.maximum(_d, np.where(_z < -78.0, _al, -1e3))
# alleggerimenti a goccia (punta a 45 gradi verso il piatto di stampa: niente supporti)
GOCCIA_COL = ((53.0, -36.0), 9.0)                     # colonna: si stampa capovolta, punta in basso
GOCCIA_SUP = ((92.5, AZ), 4.6)                        # gabbia del manicotto: punta verso la mano; a DX scopre il grano
_gc_ = GOCCIA_COL[0]; _gs_ = GOCCIA_SUP[0]
_g1 = _hull(_circ(_gc_, GOCCIA_COL[1], 48) + [(_gc_[0], _gc_[1] - GOCCIA_COL[1] * 1.55)])
_g2 = _hull(_circ(_gs_, GOCCIA_SUP[1], 48) + [(_gs_[0] - GOCCIA_SUP[1] * 3.2, _gs_[1])])
_d = sottrai(_d, prisma(G, _g1, 'X', -30.0, 30.0), 2.0)
_d = sottrai(_d, prisma(G, _g2, 'X', -30.0, 30.0), 1.5)
_corpo = a_mesh(G, _d, 'corpo')
del _d, _z


def _meta(nome, z0, z1):
    o = put(nome, _corpo.copy(), 'Freno', C_FRE)
    apply_bool(o, [box(-40, 40, 0, 130, z0, z1)], 'INTERSECT', 'MANIFOLD')
    return o


arm = _meta('Fre_Braccio', -130.0, SUP_Z[0])
apply_bool(arm, [cyl('X', (PY, PZ), 6.0, -FRE_BRG, FRE_BRG, 32),                           # spallamenti sugli anelli interni
                 prism(_rombo(0), 'X', SUP_HW - 0.5, SUP_HW + TEN_H),
                 prism(soften(_tooth, 3.0), 'X', -12.0, 12.0)], 'UNION', 'MANIFOLD')
apply_bool(arm, [cyl('X', (PY, PZ), M8_HOLE, -30, 30, 32), _tenone_sup(0.2),
                 cyl('X', VITE_ATT, (5 + TOL) / 2, -SUP_HW - 5, SUP_HW + 1, 24)]
                + [cyl('X', v, (5 + TOL) / 2, -SUP_HW - 5, SUP_HW + 5, 24) for v in VITI_SUP]
                + [cyl('X', v, 4.8, -SUP_HW - 5, -SUP_HW + 2.5, 32) for v in VITI_SUP]                 # lamature delle teste
                + [cyl('X', VITE_ATT, 4.8, -SUP_HW - 5, -SUP_HW + 1.0, 32)]
                + [cyl('X', v, (8 + 0.4) / math.sqrt(3), SUP_HW - 3.0, SUP_HW + 5, 6) for v in VITI_SUP],   # dadi
           'DIFFERENCE', 'MANIFOLD')

# ------------------------------------------------------------------ 1a. SUPPORTO DEL GAS (pezzo a parte)
# Porta i due 608 dell'albero, il manicotto e il potenziometro del gas, e i denti di finecorsa davanti. Si stampa in
# piedi sulla parete del potenziometro: sedi dei cuscinetti verticali, scanalatura e asola con pareti dritte.
sup = _meta('Acc_Supporto', SUP_Z[0], 60.0)
_corpo.free()
apply_bool(sup, [_tenone_sup(0),
                 prism(soften(sector((AX, AZ), DENTE[0], DENTE[1], LUG[1], LUG[1] + 12), 1.0), 'Y', Y_DENTI[0], Y_DENTI[1] + 1.0),
                 prism(soften(sector((AX, AZ), DENTE[0], DENTE[1], LUG[0] - ACC_CORSA - 12, LUG[0] - ACC_CORSA), 1.0), 'Y', Y_DENTI[0], Y_DENTI[1] + 1.0)],
           'UNION', 'MANIFOLD')
apply_bool(sup, [cyl('X', v, (5 + TOL) / 2, -SUP_HW - 1, SUP_HW + 1, 24) for v in VITI_SUP] + [
                 cyl('Y', (AX, AZ), SEAT / 2, SEAT_A[0] - 1, SEAT_A[1], 64),
                 cyl('Y', (AX, AZ), SPALLA, SEAT_A[1] - 0.1, SEAT_B[0] + 0.1, 48),
                 cyl('Y', (AX, AZ), SEAT / 2, SEAT_B[0], PAR_A[0], 64),
                 prism(soften([(-SEAT / 2, SEAT_B[1] + 0.5), (SEAT / 2, SEAT_B[1] + 0.5), (SEAT / 2, PAR_A[0]),
                               (-SEAT / 2, PAR_A[0])], 6.0), 'Z', AZ, SUP_Z[1] + 1),
                 cyl('Y', (AX, AZ), (7 + TOL) / 2, PAR_A[0] - 1, PAR_A[1] + 1, 32)],
           'DIFFERENCE', 'MANIFOLD')

# ------------------------------------------------------------------ 1b. ATTACCO DEGLI AMMORTIZZATORI (pezzo a parte)
# Appoggia sul fianco DX della colonna (x 16), incastrato sul tenone a rombo e tirato dalla M5. Due forcelle:
#   - freno (perno X a FE0): M3x16 dall'esterno, filettata nell'orecchia interna
#   - gas (perno Y a GB): M3x20 da davanti, filettata nell'orecchia dietro; sopra resta libero per molla e piattello
# Si stampa sulla faccia che appoggia al braccio (x 16): tutte le forme salgono in X, niente supporti.
_fe = (FE0[1], FE0[2]); _gb = (GB[1], GB[2]); _gbx = (GB[0], GB[2])
XA = (SUP_HW, FE0[0] + _slot + 3.0)                  # 16 .. 34.2
_att = soften(_hull(_circ(_fe, 7.5) + _circ(_gb, 7.5) + _circ((GB[1] - 4.0, GB[2]), 7.0)
                    + _circ(VITE_ATT, 7.0) + _circ(TEN_C, 10.0) + _circ((53.0, -60.0), 5.0)), 8.0)
# foglia: lamina sottile sul fianco della colonna (x 16..22) da cui crescono tre bozze raccordate: forcella del freno,
# forcella del gas, dado della M5. Resta dentro l'ingombro di prima (stessi sgomberi su tutta la corsa)
GA = Griglia((15.0, 8.0, -101.0), (36.0, 68.0, -44.0), 0.25)
_d = smax(prisma(GA, _att, 'X', XA[0] - 1.0, 22.0), GA.x - 22.0, 3.0)
_d = smin(_d, cilindro(GA, 'X', _fe, 8.0, XA[0] - 1.0, XA[1], 3.0), 9.0)                     # forcella del freno
_d = smin(_d, cilindro(GA, 'X', VITE_ATT, 7.0, XA[0] - 1.0, XA[1], 3.0), 9.0)                # dado M5
_d = smin(_d, cilindro(GA, 'Y', _gbx, 7.5, GB[1] - 9.0, GB[1] + 9.0, 3.0), 9.0)             # forcella del gas
_d = smin(_d, cilindro(GA, 'X', TEN_C, 9.0, XA[0] - 1.0, 24.0, 3.0), 7.0)                   # sede del tenone
_d = smax(_d, prisma(GA, _att, 'X', XA[0] - 5.0, XA[1]), 2.5)                                # dentro l'ingombro di prima,
_d = np.maximum(_d, XA[0] - GA.x)                                                            # bordo tondo; faccia piana sul braccio
att = put('Fre_AttaccoAmm', a_mesh(GA, _d, 'att'), 'Freno', C_FRE)
del _d
apply_bool(att, [prism(_rombo(0.2), 'X', XA[0] - 1, SUP_HW + TEN_H + 0.3),                      # sede del tenone
                   cyl('X', VITE_ATT, (5 + TOL) / 2, XA[0] - 1, XA[1] + 1, 24),
                   cyl('X', VITE_ATT, (8 + 0.4) / math.sqrt(3), XA[1] - 5.5, XA[1] + 1, 6),          # dado M5 dall'esterno
                   # freno
                   prism(soften(fan(_fe, 0.0, 30, -100, 25), 2.0), 'X', FE0[0] - _slot, FE0[0] + _slot),
                   cyl('X', _fe, OCC_B[0] / 2 + 0.25, FE0[0] - _slot, FE0[0] + _slot, 32),
                   prism(soften(fan(_fe, 6.1, 40, -100, 25), 2.0), 'X', 19.0, 38.5),
                   cyl('X', _fe, 1.25, XA[0] + 0.8, FE0[0], 16),
                   cyl('X', _fe, (3 + TOL) / 2, FE0[0], 40, 16),
                   # gas: fessura aperta in alto, spazio per molla e piattello sopra l'orecchia
                   prism(soften([(GB[1] - _slot, GB[2]), (GB[1] + _slot, GB[2]), (GB[1] + _slot, 0), (GB[1] - _slot, 0)], 0.5),
                         'X', XA[0] + 2.0, 40.0),
                   cyl('Y', _gbx, OCC_B[0] / 2 + 0.25, GB[1] - _slot, GB[1] + _slot, 32),
                   prism(soften([(10.0, GB[2] + 10.0), (GB[1] + 11.0, GB[2] + 10.0), (GB[1] + 11.0, 0), (10.0, 0)], 2.0),
                         'X', 18.3, 40.0),
                   cyl('Z', (GB[0], GB[1]), 4.5, GB[2] + 5.0, GB[2] + 30, 32),
                   cyl('Y', _gbx, (3 + TOL) / 2, 10.0, GB[1] - _slot, 16),
                   cyl('Y', _gbx, 1.25, GB[1] + _slot, GB[1] + _slot + 12.0, 16),
                   prism([(10.0, PZ - 5.0), (20.4, PZ - 5.0), (20.4, PZ), (16.4, PZ + 18.0), (10.0, PZ + 18.0)], 'Y', 0.0, 80.0)],  # raccordo del mozzo
              'DIFFERENCE', 'MANIFOLD')

# ------------------------------------------------------------------ 2. MOZZO DEL GAS (adattatore + manovella)
ADA_W, ADA_Z, ADA_R = 15.5, (AZ - 20.3, AZ + 10.0), 3.0
TESTA_Y, SEDE_AF, SEDE_H = -9.2, 13 + TOL, 5.6
ADA_Y0, ADA_YT = TESTA_Y - SEDE_H, -1.0
ADA_VY = (TESTA_Y + ADA_YT) / 2
MAN_PAR_T = 3.0
ADA_VTIP = AZ - M8_HOLE - 2.5
COLLO = 7.0


def ada_sez(d):
    return soften([(AX - ADA_W / 2 - d, ADA_Z[0] - d), (AX + ADA_W / 2 + d, ADA_Z[0] - d),
                   (AX + ADA_W / 2 + d, ADA_Z[1] + d), (AX - ADA_W / 2 - d, ADA_Z[1] + d)], ADA_R + d)


_gc = (GC[0], GC[2])
exec(open(os.path.join(HERE, 'manopola_v2.py')).read())
_cut_man = bm_w(D.objects['Acc_Manopola']); inflate(_cut_man, 0.15)
# manovella (anima + testa dell'occhiello) e dente di finecorsa. Si stampa in piedi sullo spinotto: la faccia davanti
# della manovella sale a 45 gradi dallo spinotto (y >= x - 8.75) e il dente sale a cono dal collo, niente supporti
_SM = ADA_W / 2                                   # lo smusso parte dal fianco dello spinotto
_manov = bm_bool(prism(soften(_hull(_circ((AX, AZ), COLLO) + _circ(_gc, 5.5)), 2.0), 'Y', ADA_YT, 21.0),
                 [prism(soften(_hull(_circ(_gc, 5.5) + _circ((_gc[0], _gc[1] + 2.0), 5.5)), 1.0), 'Y', ADA_YT, GC[1] + _slot + 3.0)],
                 'UNION')
_manov = bm_bool(_manov, [prism([(_SM, ADA_YT), (80.0, ADA_YT + 80.0 - _SM), (80.0, -40.0), (_SM, -40.0)], 'Z', -40.0, 40.0)],
                 'DIFFERENCE')
_dente = bm_bool(prism(soften(sector((AX, AZ), 5.0, DENTE[1], LUG[0], LUG[1], 6), 1.0), 'Y', 5.0, Y_LUG[1]),
                 [cone('Y', (AX, AZ), 1.0, DENTE[1] + 10.0, Y_LUG[0] - DENTE[1] + 1.0, Y_LUG[0] + 10.0, 48)], 'INTERSECT')
# pinna: collo e manovella come un corpo solo che si rastrema dal mozzo all'occhiello, spigoli tondi; la faccia
# davanti resta a 45 gradi (si stampa in piedi sullo spinotto). Spinotto, battuta sul cuscinetto e dente restano esatti
GM = Griglia((-12.0, -2.0, -14.0), (40.0, 36.0, 30.0), 0.25)
_d = cilindro(GM, 'Y', (AX, AZ), COLLO, ADA_YT - 0.5, SEAT_A[0] - 1.5, 1.0)
_d = smin(_d, prisma(GM, _hull(_circ((AX, AZ), COLLO + 1.5) + _circ(_gc, 5.5)), 'Y', ADA_YT - 0.5, 21.0, 3.0), 5.0)
_d = smin(_d, prisma(GM, _hull(_circ(_gc, 5.5) + _circ((_gc[0], _gc[1] + 2.0), 5.5)), 'Y', ADA_YT - 0.5, GC[1] + _slot + 3.0, 2.0), 4.0)
_d = np.maximum(_d, (GM.x - GM.y - (_SM - ADA_YT)) / math.sqrt(2))                           # faccia a 45 gradi
_d = np.maximum(_d, ADA_YT - 0.5 - GM.y)
mozzo = put('Acc_Mozzo', a_mesh(GM, _d, 'mozzo'), 'Acceleratore', C_ACC)
del _d
apply_bool(mozzo, [prism(ada_sez(0), 'Y', ADA_Y0, ADA_YT), _dente,
                   cyl('Y', (AX, AZ), 6.0, SEAT_A[0] - 2.0, SEAT_A[0], 32)], 'UNION', 'MANIFOLD')    # spinotto, dente, battuta
apply_bool(mozzo, [_cut_man,
                     cyl('Y', (AX, AZ), SEDE_AF / math.sqrt(3), ADA_Y0 - 1, TESTA_Y, 6),          # sede della testa M8
                     cyl('Y', (AX, AZ), M8_HOLE, TESTA_Y - 0.5, SEAT_A[0] + 1, 32),
                     cyl('Z', (AX, ADA_VY), 3.4 / 2, ADA_Z[0] - 1, ADA_VTIP + 0.5, 24),             # preforo vite 4x16
                     prism(fan(_gc, 0.0, 30, -125, -12), 'Y', GC[1] - _slot, GC[1] + _slot),        # fessura dell'occhiello
                     cyl('Y', _gc, OCC_T[0] / 2 + 0.25, GC[1] - _slot, GC[1] + _slot, 32),
                     prism(fan(_gc, 6.1, 40, -125, -12), 'Y', 17.0, 40.0),
                     cyl('Y', _gc, 1.25, 8.5, GC[1], 16),                                           # M3x25 da dietro
                     cyl('Y', _gc, (3 + TOL) / 2, GC[1], 40, 16)],
                'DIFFERENCE', 'MANIFOLD')

# ------------------------------------------------------------------ 3. BASE (un pezzo)
FA_YZ = (FA[1], FA[2])
_pl = soften([(-84.0, -45.2), (50.0, -45.2), (50.0, FA[1] + 10.0), (14.0, FA[1] + 10.0), (6.0, 102.0), (-84.0, 102.0)],
             8.0, {3: 6.0, 4: 6.0})
_ang = [(x, y) for x in (-77.0, 43.0) for y in (-38.2, 95.0)]                    # fori sul banco (come prima)
# sella: le due spalle e il blocco sotto il mozzo sono un solo corpo simmetrico (x -33..33), scavato dentro
_sella = soften(_hull(_circ((PY, PZ), 17.0, 48) + [(PY - 31.0, PT - 3.0), (PY + 25.0, PT - 3.0)]), 6.0)
_parete = prism(soften([(PY - 14, PT - 3.0), (PY + 14, PT - 3.0), (PY + 10, PZ + 6), (PY, PZ + 11), (PY - 10, PZ + 6)], 6.0),
                'X', -66.6, -62.6)
_rinforzo = prism(soften([(-62.7, PT - 3.0), (-45.0, PT - 3.0), (-62.7, PZ - 10.0)], 2.0), 'Y', PY - 3.0, PY + 3.0)
# attacco dell'ammortizzatore del freno (perno X a FA): fessura, ventaglio per il corpo, M3x25 + dado
_ty1, _top = FA[1] + 6.0, FA[2] + 6.5
_amm = prism(soften([(75.0, PT - 3.0), (_ty1, PT - 3.0), (_ty1, _top), (98.0, _top)], 6.0, {0: 2.0, 1: 2.0}), 'X', 22.8, 38.0)
# pad: due pareti (battute a 0 e 30 gradi) unite da un fondo, nella tasca sotto il mozzo
PAD_T, PAD_HW = 2.5, 13.0


def _pt(phi, r, off):
    p = math.radians(phi)
    return (PY + r * math.sin(p) + off * math.cos(p), PZ - r * math.cos(p) + off * math.sin(p))


def _env(r0, r1, t):
    a, b = 15.0, -15.0 - FRENO_CORSA
    A1, A2, B2, B1 = _pt(a, r0, t), _pt(a, r1, t), _pt(b, r1, -t), _pt(b, r0, -t)
    ang = lambda q, r: math.degrees(math.atan2(q[0] - PY, -(q[1] - PZ)))
    arc = lambda r, f0, f1, n=20: [giu(f0 + (f1 - f0) * k / n, r) for k in range(1, n)]
    return [A1, A2] + arc(r1, ang(A2, r1), ang(B2, r1)) + [B2, B1] + arc(r0, ang(B1, r0), ang(A1, r0))


_tasca = prism(_env(14.5, 30.5, PAD_T), 'X', -PAD_HW, PAD_HW)


def _freno(p, deg):
    """Punto (y, z) del braccio dopo deg gradi di frenata."""
    a = math.radians(deg); ry, rz = p[0] - PY, p[1] - PZ
    return (PY + ry * math.cos(a) + rz * math.sin(a), PZ - ry * math.sin(a) + rz * math.cos(a))


# ingombro della colonna del braccio lungo la corsa (inviluppo convesso, +1 mm): si toglie dal blocco sotto il mozzo
_sw = _hull([_freno(p, FRENO_CORSA * k / 12) for k in range(13) for p in _col])
_cx, _cz = sum(p[0] for p in _sw) / len(_sw), sum(p[1] for p in _sw) / len(_sw)
_sw = [(_cx + (p[0] - _cx) * (1 + 1.0 / math.hypot(p[0] - _cx, p[1] - _cz)),
        _cz + (p[1] - _cz) * (1 + 1.0 / math.hypot(p[0] - _cx, p[1] - _cz))) for p in _sw]
_spazzata = [prism(_sw, 'X', -FRE_BRG + 0.01, FRE_BRG - 0.01)]
# ---- linea unica: la base e' una foglia. Pelle sottile a ciottolo + nervature dalla sella alle 4 viti del banco, alla
# pinna del potenziometro e (a dorso) all'occhiello dell'ammortizzatore; fra le nervature finestre organiche.
# La sella e' una duna: guance piatte dove appoggiano i cuscinetti, che si allargano in basso come contrafforti.
GB_ = Griglia((-92.0, -52.0, PB - 0.6), (60.0, 127.0, PZ + 21.0), 0.4)
_X, _Y, _Z = GB_.x, GB_.y, GB_.z
PELLE = 4.0


def _vena(p0, p1, w0, h0, w1, h1):
    """Nervatura appoggiata al piano: sezione a mezza ellisse (larga w, alta h) che si rastrema da p0 a p1."""
    ex, ey = p1[0] - p0[0], p1[1] - p0[1]
    t = np.clip(((_X - p0[0]) * ex + (_Y - p0[1]) * ey) / (ex * ex + ey * ey), 0.0, 1.0)
    dp = np.sqrt((_X - p0[0] - ex * t) ** 2 + (_Y - p0[1] - ey * t) ** 2)
    w, h = w0 + (w1 - w0) * t, h0 + (h1 - h0) * t
    dz = _Z - PB
    rho = np.sqrt((dp / w) ** 2 + (dz / h) ** 2)
    return (np.sqrt(dp * dp + dz * dz) * (1.0 - 1.0 / np.maximum(rho, 1e-4))).astype(np.float32), (dp - w)


def _box2(x0, x1, y0, y1):
    qx = np.abs(_X - (x0 + x1) / 2) - (x1 - x0) / 2
    qy = np.abs(_Y - (y0 + y1) / 2) - (y1 - y0) / 2
    return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0)


VENE = [((-26.0, 28.0), _ang[0]), ((-26.0, 76.0), _ang[1]), ((26.0, 28.0), _ang[2]), ((26.0, 76.0), _ang[3])]
_v = [_vena(p0, p1, 9.0, 20.0, 6.5, 12.0) for p0, p1 in VENE]
_v.append(_vena((-30.0, PY), (-64.0, PY), 8.0, 17.0, 6.0, 12.0))                          # verso la pinna del pot
# pianta a ciottolo: inviluppo delle viti, della pinna e dell'attacco dell'ammortizzatore
# contorno a membrana: lati concavi tesi fra le torrette (e l'attacco dell'ammortizzatore), offset 11 mm


def _lato(p0, p1, sag, n=16):
    mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
    ex, ey = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(ex, ey)
    cx, cy = mx - ey / L * sag * 2, my + ex / L * sag * 2          # controllo verso l'interno (giro antiorario)
    return [((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * cx + u * u * p1[0],
             (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * cy + u * u * p1[1]) for u in (k / n for k in range(n))]


_FAP = (30.0, FA[1] + 4.0)
_peb = (_lato(_ang[0], _ang[2], 10.0) + _lato(_ang[2], _ang[3], 8.0) + _lato(_ang[3], _FAP, 0.0, 4)
        + _lato(_FAP, _ang[1], 8.0) + _lato(_ang[1], _ang[0], 10.0))
_pd = _poly2(_X, _Y, _peb) - 11.0
_d = smax(_pd, _Z - (PB + PELLE), 2.0)
# finestre: dentro il ciottolo (bordo 7), lontano dalle nervature, dalla sella, dalle viti, dalla pinna e dal dorso
_w = _pd + 7.0
for _, dpw in _v:
    _w = smax(_w, 5.0 - dpw, 5.0)
_w = smax(_w, 7.0 - _box2(-42.0, 42.0, PY - 31.0, PY + 25.0), 5.0)
_w = smax(_w, 7.0 - _box2(-95.0, -55.0, PY - 20.0, PY + 20.0), 5.0)
_w = smax(_w, 7.0 - _box2(22.0, 39.0, 76.0, FA[1] + 12.0), 5.0)
for xy in _ang:
    _w = smax(_w, 15.0 - np.sqrt((_X - xy[0]) ** 2 + (_Y - xy[1]) ** 2), 5.0)
_d = smax(_d, -_w, 1.5)
del _w
for dv, _ in _v:
    _d = smin(_d, dv, 5.0)
del _v
for xy in _ang:                                                                          # torrette delle viti (alte 12)
    _d = smin(_d, cilindro(GB_, 'Z', xy, 9.0, PB - 1.0, PT, 3.0), 4.0)
# sella a duna: sezione come prima (perno r17 + piedi), fianchi a x 33 sul perno che si allargano in basso
_xo = curva([(PT - 3.0, 41.0), (PZ - 20.0, 36.0), (PZ - 11.0, FRE_BRG + 10.0), (PZ + 20.0, FRE_BRG + 10.0)], _Z)
_sella_b = _hull(_circ((PY, PZ), 17.0, 48) + [(PY - 31.0, PB), (PY + 25.0, PB)])
_sd = smax(_poly2(_Y, _Z, _sella_b), np.abs(_X) - _xo, 4.0)
_d = smin(_d, _sd, 8.0)
del _sd
# pinna del potenziometro del freno (facce piane x -66.6 / -62.6) e dorso fino all'occhiello dell'ammortizzatore
_pin = _hull(_circ((PY, PZ), 12.0, 48) + [(PY - 18.0, PB), (PY + 18.0, PB)])
_d = smin(_d, prisma(GB_, _pin, 'X', -66.6, -62.6, 1.5), 4.0)
_dor = _hull(_circ(FA_YZ, 7.5, 48) + [(PY + 22.0, PB), (FA[1] + 7.0, PB)])
_d = smin(_d, prisma(GB_, _dor, 'X', 22.8, 38.0, 2.0), 6.0)
_d = np.maximum(_d, PB - _Z)                                                             # fondo piatto sul banco
_bm = a_mesh(GB_, _d, 'base')
del _d
base = put('Base_Telaio', _bm, 'Base', C_BASE)
apply_bool(base, _spazzata + [
               cyl('X', (PY, PZ), 15.5, -FRE_BRG + 0.01, FRE_BRG - 0.01, 64),
               _tasca,
               cyl('X', (PY, PZ), SEAT / 2, FRE_BRG - 0.01, FRE_BRG + 7.0, 64),
               cyl('X', (PY, PZ), SEAT / 2, -FRE_BRG - 7.0, -FRE_BRG + 0.01, 64),
               cyl('X', (PY, PZ), SPALLA, -FRE_BRG - 20, FRE_BRG + 20, 48),
               cyl('X', (PY, PZ), (7 + TOL) / 2, -67.6, -61.6, 32),                     # boccola del pot freno
               prism(soften(fan(FA_YZ, 5.9, 24, 65, 195), 2.0), 'X', 21.0, 40.0),
               prism(soften(fan(FA_YZ, 0.0, 24, 80, 175), 2.0), 'X', FA[0] - _slot, FA[0] + _slot),
               cyl('X', FA_YZ, OCC_T[0] / 2 + 0.25, FA[0] - _slot, FA[0] + _slot, 32),
               cyl('X', FA_YZ, (3 + TOL) / 2, 21.8, 40.0, 16),
               cyl('X', FA_YZ, 5.9 / math.sqrt(3), 34.0, 38.01, 6)]
           + [cyl('Z', xy, (4 + TOL) / 2, PB - 1, PT + 1, 24) for xy in _ang]
           + [cone('Z', xy, (4 + TOL) / 2, 4.6, PT - 2.5, PT + 0.01, 24) for xy in _ang],
           'DIFFERENCE', 'MANIFOLD')
_corsa_dente = [giu(15.0, 0.0)] + [giu(15.0 - 60.0 * k / 24, 28.5) for k in range(25)]   # spazzata del dente (r < 28.5)
pad = put('Base_Pad', bm_bool(prism(_env(14.5, 30.5, PAD_T), 'X', -PAD_HW, PAD_HW),
                              [prism(_corsa_dente, 'X', -PAD_HW - 1, PAD_HW + 1)], 'DIFFERENCE'), 'Base', C_PAD)

# ------------------------------------------------------------------ 4. assi, cuscinetti, manicotti, viteria
B0 = FRE_BRG
for s, nm in ((1, 'DX'), (-1, 'SX')):
    put(f'Fre_Cuscinetto_{nm}', tube('X', (PY, PZ), 11, 4.05, *sorted((s * B0, s * (B0 + 7)))), 'Freno', C_ACQ, True)
put('Fre_Perno', merge(cyl('X', (PY, PZ), 4, B0 + 9 - 80, B0 + 9, 32),                       # M8x80
                       hexnut('X', (PY, PZ), 13, 0.5, B0 + 9, B0 + 14.3)), 'Freno', C_ACQ, True)
printed('Fre_Distanziale', 'Freno', C_FRE, tube('X', (PY, PZ), 6, M8_HOLE, B0 + 7, B0 + 9))
FG = (-(B0 + 7), -58.6)                                                                     # manicotto del freno
FN = (-42.2, -34.0)                                                                         # dado M8 autobloccante
printed('Fre_Giunto', 'Freno', C_FRE,
        cyl('X', (PY, PZ), 6.0, FG[1], FG[0], 32),
        union=[cyl('X', (PY, PZ), 10.0, FG[1], -(B0 + 10.6), 48)],
        cut=[cyl('X', (PY, PZ), M8_HOLE, -49.0, FG[0] + 1, 32),
             cyl('X', (PY, PZ), (13 + 0.4) / math.sqrt(3), *FN, 6),
             box(FN[0], FN[1], PY - (13 + 0.4) / 2, PY + (13 + 0.4) / 2, PZ, PZ + 11),            # il dado entra da sopra
             cyl('X', (PY, PZ), (6 + TOL) / 2, FG[1] - 1, -51.1, 32),
             cyl('Z', (-55.0, PY), 1.25, PZ, PZ - 11, 16), cyl('Y', (-55.0, PZ), 1.25, PY, PY - 11, 16)])
put('Fre_Dado', hexnut('X', (PY, PZ), 13, 4.1, FN[0] + 0.1, FN[1] - 0.1), 'Freno', C_ACQ, True)

for nm, (a0, a1) in (('A', SEAT_A), ('B', SEAT_B)):
    put(f'Acc_Cuscinetto_{nm}', tube('Y', (AX, AZ), 11, 4.05, a0, a1), 'Freno', C_ACQ, True)
put('Acc_Vite', merge(cyl('Y', (AX, AZ), 4, TESTA_Y, TESTA_Y + 100, 32),                     # M8x100
                      hexnut('Y', (AX, AZ), 13, 0.5, TESTA_Y - 5.3, TESTA_Y)), 'Acceleratore', C_ACQ, True)
printed('Acc_Distanziale', 'Acceleratore', C_ACC, tube('Y', (AX, AZ), 6, M8_HOLE, SEAT_A[1], SEAT_B[0]))
AN = (GIU_A[0] + 2.0, GIU_A[0] + 10.2)
printed('Acc_Giunto', 'Acceleratore', C_ACC,
        cyl('Y', (AX, AZ), 6.0, GIU_A[0], GIU_A[1], 32),
        union=[cyl('Y', (AX, AZ), 10.0, GIU_A[0] + 1.0, GIU_A[1], 48)],
        cut=[cyl('Y', (AX, AZ), M8_HOLE, GIU_A[0] - 1, TESTA_Y + 100.5, 32),
             cyl('Y', (AX, AZ), (13 + 0.4) / math.sqrt(3), *AN, 6),
             box(AX - (13 + 0.4) / 2, AX + (13 + 0.4) / 2, *AN, AZ, AZ + 11),
             cyl('Y', (AX, AZ), (6 + TOL) / 2, POT_A_TIP - 0.5, GIU_A[1] + 1, 32),
             cyl('Z', (AX, 95.5), 1.25, AZ, AZ + 11, 16), cyl('X', (95.5, AZ), 1.25, AX, AX + 11, 16)])
put('Acc_Dado', hexnut('Y', (AX, AZ), 13, 4.1, AN[0] + 0.1, AN[1] - 0.1), 'Acceleratore', C_ACQ, True)
put('Acc_DadoPot', hexnut('Y', (AX, AZ), 10, 3.6, *DADOPOT_A), 'Freno', C_ACQ, True)
put('Acc_Potenziometro', pot_mesh('Y', (AX, AZ), POT_A_MOUNT, -1), 'Freno', C_ACQ, True)
_vb = ADA_Z[0] - MAN_PAR_T
put('Acc_VitiManopola', merge(cyl('Z', (AX, ADA_VY), 2.0, _vb + 2.0, _vb + 16.0, 16),          # 4x16
                              cone('Z', (AX, ADA_VY), 4.0, 2.0, _vb, _vb + 2.0, 16)), 'Acceleratore', C_ACQ, True)
# viti degli occhielli (testa + gambo)
put('Acc_VitiSupporto', merge(*[merge(cyl('X', v, 2.5, -SUP_HW + 2.5, -SUP_HW + 42.5, 16),            # M5x40
                                      hexnut('X', v, 8, 0.5, -SUP_HW - 1.0, -SUP_HW + 2.5),
                                      hexnut('X', v, 8, 2.6, SUP_HW - 2.8, SUP_HW + 2.2)) for v in VITI_SUP]), 'Freno', C_ACQ, True)
put('Fre_ViteAttacco', merge(cyl('X', VITE_ATT, 2.5, -SUP_HW, -SUP_HW + 50, 16), hexnut('X', VITE_ATT, 8, 0.5, -SUP_HW - 3.5, -SUP_HW),
                             hexnut('X', VITE_ATT, 8, 2.6, XA[1] - 5.0, XA[1] - 1.0)), 'Freno', C_ACQ, True)
put('Fre_ViteAmm', merge(cyl('X', (FE0[1], FE0[2]), 1.5, FE0[0] + _slot + 3 - 16, FE0[0] + _slot + 3, 12),
                         cyl('X', (FE0[1], FE0[2]), 2.75, FE0[0] + _slot + 3, FE0[0] + _slot + 6, 16)), 'Freno', C_ACQ, True)
put('Acc_ViteAmmB', merge(cyl('Y', _gbx, 1.5, GB[1] - _slot - 3.0, GB[1] - _slot - 3.0 + 20, 12),        # M3x20 da davanti
                          cyl('Y', _gbx, 2.75, GB[1] - _slot - 6.0, GB[1] - _slot - 3.0, 16)), 'Freno', C_ACQ, True)
put('Acc_ViteAmmC', merge(cyl('Y', _gc, 1.5, GC[1] + _slot + 3 - 25, GC[1] + _slot + 3, 12),
                          cyl('Y', _gc, 2.75, GC[1] + _slot + 3, GC[1] + _slot + 6, 16)), 'Acceleratore', C_ACQ, True)
put('Base_ViteAmm', merge(cyl('X', FA_YZ, 1.5, 22.8, 22.8 + 25, 12),
                          cyl('X', FA_YZ, 2.75, 19.8, 22.8, 16),
                          hexnut('X', FA_YZ, 5.5, 1.5, 35.0, 37.4)), 'Base', C_ACQ, True)

# ------------------------------------------------------------------ 5. rig di prova movimenti
def empty(name, loc):
    e = D.objects.new(name, None); coll('Base').objects.link(e)
    e.empty_display_type = 'ARROWS'; e.empty_display_size = 0.03; e.location = Vector(loc) * MM
    return e


fre = empty('Fre_Rotazione', (0, PY, PZ))
acc = empty('Acc_Rotazione', (AX, 0, AZ))
fre.lock_rotation = (False, True, True); acc.lock_rotation = (True, False, True)
c = fre.constraints.new('LIMIT_ROTATION'); c.use_limit_x = True; c.min_x = math.radians(-FRENO_CORSA); c.max_x = 0; c.owner_space = 'LOCAL'
c = acc.constraints.new('LIMIT_ROTATION'); c.use_limit_y = True; c.min_y = 0; c.max_y = math.radians(ACC_CORSA); c.owner_space = 'LOCAL'
bpy.context.view_layer.update()
ACC_ROT = ['Acc_Manopola', 'Acc_Bottone1', 'Acc_Bottone2', 'Acc_SquadraBottone', 'Acc_VitiSquadra', 'Acc_Mozzo',
           'Acc_Vite', 'Acc_Distanziale', 'Acc_Giunto', 'Acc_Dado', 'Acc_VitiManopola', 'Acc_ViteAmmC']
FRE_ROT = ['Fre_Braccio', 'Fre_AttaccoAmm', 'Fre_ViteAttacco', 'Acc_Supporto', 'Acc_VitiSupporto', 'Fre_Perno', 'Fre_Distanziale', 'Fre_Giunto', 'Fre_Dado', 'Fre_ViteAmm',
           'Acc_Cuscinetto_A', 'Acc_Cuscinetto_B', 'Acc_DadoPot', 'Acc_Potenziometro', 'Acc_ViteAmmB']
for n in ACC_ROT:
    parent_keep(D.objects[n], acc)
for n in FRE_ROT:
    parent_keep(D.objects[n], fre)
parent_keep(acc, fre)
bpy.context.view_layer.update()
ammortizzatore('Fre_Amm', FE0, FA, (1, 0, 0), 'Freno', att, None)
ammortizzatore('Acc_Amm', GB, GC, (0, 1, 0), 'Acceleratore', att, mozzo)
bpy.context.view_layer.update()

STAMPA = {'Base_Telaio': (0, 0, -1), 'Fre_Braccio': (0, 0, 1), 'Acc_Mozzo': (0, -1, 0), 'Base_Pad': (1, 0, 0), 'Fre_AttaccoAmm': (-1, 0, 0), 'Acc_Supporto': (0, 1, 0),
          'Fre_Giunto': (-1, 0, 0), 'Acc_Giunto': (0, 1, 0), 'Fre_Distanziale': (1, 0, 0), 'Acc_Distanziale': (0, 1, 0),
          'Acc_Manopola': STAMPA_MAN, 'Acc_SquadraBottone': (0, 0, 1)}
for n, d in STAMPA.items():
    D.objects[n]['stampa'] = [float(c) for c in d]
for o in D.objects:
    if o.type == 'MESH' and not o.get('acquisto'):
        bm = bm_of(o); print(f"  {o.name:20s} {bm.calc_volume() * 1e6:6.1f} cm3"); bm.free()
print("v2 generato")
if 'salva' in sys.argv:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(HERE), 'asnuovagen_v2.blend'))
