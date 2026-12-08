"""Manopola v2 (8/12): stessa presa della manopola stampata (faccia della mano, larghezza, spondina, bottoni) ma
ridisegnata come campo di distanza: lamina a bordi tondi pieni, spessore variabile, anello del pollice a ciambella,
spondina e orecchia del bottone 2 raccordate. In pianta e' girata di MAN_DROT gradi verso il parallelo rispetto alla v1
(-25 -> -17) attorno al punto dove il ricciolo incrocia l'asse del gas: manicotto e spinotto non cambiano.
Squadra del bottone 3, bottone 3 e viti seguono la mano (stessa rotazione); il bottone 2 resta perpendicolare a X.

Si esegue dentro build_v2.py (exec) prima del mozzo: usa AX, AZ, TOL, ADA_*, MAN_PAR_T, ecc.
"""
from mathutils import Matrix
from scipy.ndimage import map_coordinates

# ------------------------------------------------------------------ parametri della v1 (build_meccanica.py, sez. 4c)
SPESS_Y = 21.0
MAN_DY = -SPESS_Y
BTN_HOLE = 30.2
MAN_T = 5.0
MAN_W, MAN_CX = 112.0, -5.0
MAN_RC, MAN_RR = 14.0, 12.0
SP_Y, SP_RAMPA = (-30.0, 12.0), (3.0, 10.0)
BTN2_YZ = (-66.0, 23.0)
SP_XIN, SP_R = 56.0, 4.0
SP_INC = 18.0
MAN_BOMBA = 2.5
MAN_S_V1 = [(-24, 2.5), (-12, 12.5), (-2, 16), (8, 15.8), (14.5, 12.5), (18.8, 6), (20.4, -1.5), (20.2, -8), (19, -12)]
# taglia M (mano 185 mm): il ricciolo dove agganciano le dita scende fino a circa 36 mm dalla cresta (Kong & Lowe 2005:
# presa piu' comoda a circa il 19.7% della lunghezza della mano), richiudendosi sotto verso il palmo
MAN_S = MAN_S_V1[:-1] + [(19.4, -11.5), (17.6, -16.5), (14.4, -19.8)]
MAN_POLLICE = (32.0, 27.0)                # taglia M (v1: 30 x 23)
MAN_BORDO = 5.5
MAN_BORDO_P = 7.5
MAN_ROT_Z_V1 = -25.0
MAN_SPOST = (27.3, -12.8)
POL_XY_V1 = (-24.0, -45.0)
SQ_FORI_Z, SQ_FORI_S, SQ_YC = 36.0, 7.0, -64.0
# ------------------------------------------------------------------ v2
MAN_DROT = 41.0                           # gradi (antiorario visto da sopra): da -25 a +16, il lato destro va verso il braccio
MAN_ROT_Z = MAN_ROT_Z_V1 + MAN_DROT
MAN_ARR = 26.0                            # arretramento lungo l'asse del gas (verso la mano): spazio per le dita
                                          # davanti al ricciolo (manovella del mozzo e ammortizzatore), il gas non cambia
POL_REL = 115.0                           # asse lungo del foro del pollice rispetto alla paletta (come la v1, che si usa)
POL_C = 24.0                              # anello a C: apertura (>= spessore del pollice) dal lato opposto alla spinta
T_MID, T_RIC, T_BORDO = 4.5, 6.0, 5.0     # spessore della lamina: al centro, sul ricciolo (dita), sul retro
T_POL = 7.0                               # spessore dell'anello del pollice (ciambella)
T_SP = 5.0                                # spondina e orecchia del bottone 2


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


_prof = resample(catmull(MAN_S), 400)              # faccia della mano (y originale, z)
_sl = [0.0]
for _a, _b in zip(_prof, _prof[1:]):
    _sl.append(_sl[-1] + (_b - _a).length)
MAN_L = _sl[-1]
SP_ZTOP = BTN2_YZ[1] + BTN_HOLE / 2 + MAN_BORDO


def _ss(a, b, v):
    t = min(max((v - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)


def sp_peso(yo):
    return _ss(SP_Y[0], SP_Y[0] + SP_RAMPA[0], yo) * (1 - _ss(SP_Y[1] - SP_RAMPA[1], SP_Y[1], yo))


def man_sx(sv):
    if sv < MAN_RR:
        return MAN_CX - MAN_W / 2 + MAN_RR - math.sqrt(max(MAN_RR ** 2 - (MAN_RR - sv) ** 2, 0.0))
    if sv > MAN_L - MAN_RC:
        return MAN_CX - MAN_W / 2 + MAN_RC - math.sqrt(max(MAN_RC ** 2 - (sv - (MAN_L - MAN_RC)) ** 2, 0.0))
    return MAN_CX - MAN_W / 2


def man_dx(sv, yo):
    """Bordo destro: dove c'e' la spondina la lamina arriva al piano medio della spondina."""
    h = MAN_W / 2
    if sv < MAN_RR:
        hw = max(h - MAN_RR + math.sqrt(max(MAN_RR ** 2 - (MAN_RR - sv) ** 2, 0.0)), 2.0)
    elif sv > MAN_L - MAN_RC:
        hw = h - MAN_RC + math.sqrt(max(MAN_RC ** 2 - (sv - (MAN_L - MAN_RC)) ** 2, 0.0))
    else:
        hw = h
    xe = MAN_CX + hw
    ws = sp_peso(yo)
    return xe + ws * (SP_XIN + T_SP / 2 - xe)


# trasformazioni: paletta (coordinate della v1 prima della rotazione: x, y = y originale + MAN_DY, z) -> mondo
def _m_v1(rot):
    a = math.radians(rot)
    return (Matrix.Translation(Vector((MAN_SPOST[0] + AX, MAN_SPOST[1], 0)) * MM) @ Matrix.Rotation(a, 4, 'Z')
            @ Matrix.Translation(Vector((-AX, 0, 0)) * MM))


_M1 = _m_v1(MAN_ROT_Z_V1)
# perno della correzione: il ricciolo (faccia davanti, y originale max) all'asse del gas x = AX
# perno della rotazione = centro dell'anello del pollice: il pollice resta dove spinge nella v1 (24 mm a sinistra
# dell'asse del gas: dando gas lo si alza), la lamina gira attorno al pollice
PERNO_MAN = Vector((POL_XY_V1[0], POL_XY_V1[1], 0.0))
ROT_MAN = (Matrix.Translation(Vector((0, -MAN_ARR, 0)) * MM) @ Matrix.Translation(Vector((PERNO_MAN.x, PERNO_MAN.y, 0)) * MM) @ Matrix.Rotation(math.radians(MAN_DROT), 4, 'Z')
           @ Matrix.Translation(-Vector((PERNO_MAN.x, PERNO_MAN.y, 0)) * MM))
M_PAL = ROT_MAN @ _M1                     # paletta -> mondo (v2), in metri
M_PAL_INV = M_PAL.inverted()
# dove il ricciolo (faccia davanti) incrocia l'asse del gas: li' finisce il collo dal manicotto (dentro la parete)
_yric = max(p.x for p in _prof) + MAN_DY
_xq = (AX * MM - M_PAL[0][1] * _yric * MM - M_PAL[0][3]) / M_PAL[0][0] / MM
Y_RIC_ASSE = (M_PAL[1][0] * _xq * MM + M_PAL[1][1] * _yric * MM + M_PAL[1][3]) / MM
print(f"  manopola: ricciolo all'asse a y {Y_RIC_ASSE:.1f}")
print(f"  manopola: perno della correzione ({PERNO_MAN.x:.1f}, {PERNO_MAN.y:.1f}), rotazione {MAN_ROT_Z:.0f} gradi")

# ------------------------------------------------------------------ campi 2D (raster fini)
_pyz = [(p.x + MAN_DY, p.y) for p in _prof]
_R0 = Vector((_pyz[0][0], _pyz[0][1]))                      # retro della lamina (y, z)
_tg = (Vector(_pyz[8]) - Vector(_pyz[0])).normalized()      # tangente sul retro
YJ = _R0.x                                                  # piega dell'orecchia del bottone 2
XW = SP_XIN + T_SP / 2                                      # piano medio della spondina
PJ = (XW, YJ)
RP = Raster((-80.0, -40.0), (30.0, 40.0), 0.15)
DN, SS = RP.curva(_pyz, 30.0)                               # distanza dalla faccia della mano (+ verso la mano), ascissa
_s1 = np.linspace(0.0, MAN_L, 160)
_yo = np.interp(_s1, _sl, [p.x for p in _prof])
_xl = np.array([man_sx(s) for s in _s1])
_xr = np.array([man_dx(s, y) for s, y in zip(_s1, _yo)])
RO = Raster((-75.0, -30.0), (70.0, MAN_L + 30.0), 0.2)
EO = RO.poligono(list(zip(_xl, _s1)) + list(zip(_xr[::-1], _s1[::-1])))     # contorno sulla lamina distesa (x, s)

# anello del pollice: nel piano tangente al retro, centro e asse lungo che seguono la mano (come nella v1 + rotazione)
_a1 = math.radians(MAN_ROT_Z_V1)
_qx, _qy = POL_XY_V1[0] - MAN_SPOST[0] - AX, POL_XY_V1[1] - MAN_SPOST[1]
_uc = AX + _qx * math.cos(_a1) + _qy * math.sin(_a1)
_cyp = -_qx * math.sin(_a1) + _qy * math.cos(_a1)
_vc = (_cyp - _R0.x) / _tg.x
_psi = math.atan2(math.sin(math.radians(POL_REL)) / _tg.x, math.cos(math.radians(POL_REL)))
_ell = lambda a, b, n=96: [(_uc + a * math.cos(t) * math.cos(_psi) - b * math.sin(t) * math.sin(_psi),
                            _vc + a * math.cos(t) * math.sin(_psi) + b * math.sin(t) * math.cos(_psi))
                           for t in (2 * math.pi * k / n for k in range(n))]
_VJ = MAN_RR + 2.0
_hp = _hull(_ell(MAN_POLLICE[0] / 2 + MAN_BORDO_P, MAN_POLLICE[1] / 2 + MAN_BORDO_P)
            + [(MAN_CX - MAN_W / 2, _VJ), (_uc + 28.0, _VJ)])
RT = Raster((-80.0, -70.0), (25.0, 25.0), 0.15)
# foro a C: ovale + fessura larga POL_C verso -v (verso il polso, in basso): il pollice spinge sul lato alto (+v)
# quando da' gas, la molla riporta; dalla fessura esce sempre, senza sfilarlo
_fes = [(_uc - POL_C / 2, _vc - 60.0), (_uc + POL_C / 2, _vc - 60.0), (_uc + POL_C / 2, _vc), (_uc - POL_C / 2, _vc)]
EH = np.minimum(RT.poligono(_ell(MAN_POLLICE[0] / 2, MAN_POLLICE[1] / 2)), RT.poligono(_fes))   # (+ fuori dal foro)
EP = np.maximum(RT.poligono(_ell(MAN_POLLICE[0] / 2 + MAN_BORDO_P, MAN_POLLICE[1] / 2 + MAN_BORDO_P)), -EH)   # fascia attorno al foro                                       # orecchia meno il foro

# spondina + orecchia del bottone 2 (piano x = XW): arco attorno al bottone, poi lungo la lamina fino a dove si spegne
_re = BTN_HOLE / 2 + MAN_BORDO
_arc = [(BTN2_YZ[0] + _re * math.cos(math.radians(a)), BTN2_YZ[1] + _re * math.sin(math.radians(a))) for a in range(90, 301, 6)]
_bot, _top = [], []
for _p in _prof[::4]:
    _ws = sp_peso(_p.x)
    _h = max(0.0, SP_ZTOP - _p.y) * _ws
    if _ws > 0 and _h > 0.8:
        _bot.append((_p.x + MAN_DY, _p.y - 2.0)); _top.append((_p.x + MAN_DY, _p.y + _h))
_ear = soften(_arc + _bot + _top[::-1], 2.0, {len(_arc): 8.0}, min_deg=12.0)
RW = Raster((-95.0, -10.0), (5.0, 50.0), 0.15)
EW = RW.poligono(_ear)

# ------------------------------------------------------------------ campo 3D, a fette lungo X
_Mi = M_PAL_INV
_c = [[_Mi[i][j] for j in range(4)] for i in range(2)]      # paletta = c . (mondo in metri)
_az = math.radians(MAN_ROT_Z)
_ca, _sa_ = math.cos(_az), math.sin(_az)
_ys = (ADA_Z[0] - MAN_PAR_T, ADA_Z[1] + MAN_PAR_T)          # manicotto: z
_my = (ADA_Y0 - 3.0, ADA_YT - 0.5)                          #            y


def _rbox(px, py, hx, hy, r):
    qx, qy = np.abs(px) - hx + r, np.abs(py) - hy + r
    return np.sqrt(np.maximum(qx, 0) ** 2 + np.maximum(qy, 0) ** 2) + np.minimum(np.maximum(qx, qy), 0) - r


def _campo(X, Y, Z):
    XL = _c[0][0] * X + _c[0][1] * Y + _c[0][3] / MM
    YL = _c[1][0] * X + _c[1][1] * Y + _c[1][3] / MM
    # lamina: bordi tondi pieni, faccia della mano come la v1 (+ bombatura), spessore verso l'interno
    dn = RP.leggi(DN, YL, Z); s = RP.leggi(SS, YL, Z)
    e2 = RO.leggi(EO, XL, s)
    sc = np.clip(s, 0.0, MAN_L)
    xl, xr = np.interp(sc, _s1, _xl), np.interp(sc, _s1, _xr)
    u = np.clip((XL - xl) / (xr - xl) * 2 - 1, -1, 1)
    bomb = MAN_BOMBA * np.clip(sc / 30, 0, 1) * np.clip((MAN_L - 25 - sc) / 15, 0, 1) * (1 - u * u)
    t = np.interp(sc, [0, 15, MAN_L - 30, MAN_L], [T_BORDO, T_MID, T_MID, T_RIC]).astype(np.float32)
    d = np.sqrt(np.maximum(e2, 0) ** 2 + (dn - bomb + t / 2) ** 2) - t / 2
    del dn, s, e2, sc, xl, xr, u, bomb, t
    # anello del pollice a ciambella (piu' spesso vicino al foro, verso sotto)
    V = (YL - _R0.x) * _tg.x + (Z - _R0.y) * _tg.y
    W = -(YL - _R0.x) * _tg.y + (Z - _R0.y) * _tg.x
    ep, eh = RT.leggi(EP, XL, V), RT.leggi(EH, XL, V)
    ep = np.maximum(ep, (_vc - 15.0) - V)                   # bracci della C: girano attorno al foro e finiscono tondi
    k = np.clip(1 - eh / 7.0, 0, 1)
    tp = T_BORDO + (T_POL - T_BORDO) * k * k * (3 - 2 * k)
    d = smin(d, np.sqrt(np.maximum(ep, 0) ** 2 + (W + tp / 2) ** 2) - tp / 2, 9.0)   # raccordo ampio con la lamina
    d = smax(d, -eh, 2.0)                                   # il foro passa anche nel retro della lamina (come la v1)
    del V, W, ep, eh, k, tp
    # spondina (davanti alla piega) e disco del bottone 2 (dietro, girato per restare perpendicolare a X nel mondo)
    ew = RW.leggi(EW, YL, Z)
    d = smin(d, np.sqrt(np.maximum(np.maximum(ew, YJ - YL), 0) ** 2 + (XL - XW) ** 2) - T_SP / 2, 4.0)
    XQ = PJ[0] + _ca * (XL - PJ[0]) - _sa_ * (YL - PJ[1])
    YQ = PJ[1] + _sa_ * (XL - PJ[0]) + _ca * (YL - PJ[1])
    ew = RW.leggi(EW, YQ, Z)
    d = smin(d, np.sqrt(np.maximum(np.maximum(ew, YQ - YJ), 0) ** 2 + (XQ - XW) ** 2) - T_SP / 2, 1.5)
    del ew, XQ, YQ
    # manicotto sullo spinotto (mondo, fermo): sezione r 7 in (x, z), mento in (y, z)
    zc, hz = (_ys[0] + _ys[1]) / 2, (_ys[1] - _ys[0]) / 2
    yc, hy = (_my[0] + _my[1]) / 2, (_my[1] - _my[0]) / 2
    r_yz = np.where(Y < yc, np.where(Z < zc, 9.0, 3.0), np.where(Z < zc, 1.5, 3.0))
    dm = np.maximum(_rbox(X - AX, Z - zc, ADA_W / 2 + MAN_PAR_T, hz, 10.0), _rbox(Y - yc, Z - zc, hy, hz, r_yz))
    # collo snello fra il manicotto e il ricciolo arretrato (sezione ovale attorno all'asse)
    y0n, y1n = Y_RIC_ASSE - 2.0, _my[0] + 3.0
    dn_ = np.maximum(_rbox(X - AX, Z - (AZ - 2.0), 8.0, 12.5, 7.5), np.abs(Y - (y0n + y1n) / 2) - (y1n - y0n) / 2)
    dm = smin(dm, dn_, 5.0)
    return smin(d, dm, 6.0).astype(np.float32)


# ingombro nel mondo
_pts = [M_PAL @ (Vector((x, y, 0)) * MM) / MM for x in (-75, 70) for y in (-100, 5)]
_lo = (min(min(p.x for p in _pts), AX - 12) - 2, min(p.y for p in _pts) - 2, -24.0)
_hi = (max(p.x for p in _pts) + 2, max(max(p.y for p in _pts), 2.0) + 2, SP_ZTOP + 4)
GMAN = Griglia(_lo, _hi, 0.3)
_dman = np.empty(GMAN.n, dtype=np.float32)
for _i in range(0, GMAN.n[0], 24):
    _dman[_i:_i + 24] = _campo(GMAN.x[_i:_i + 24], GMAN.y, GMAN.z)
print(f"  manopola: griglia {GMAN.n}, ingombro {[round(v) for v in _lo]} .. {[round(v) for v in _hi]}")

# ------------------------------------------------------------------ mesh e tagli tecnici
man = put('Acc_Manopola', a_mesh(GMAN, _dman, 'manopola'), 'Acceleratore', C_ACC)
del _dman
_PJw = M_PAL @ (Vector((PJ[0], PJ[1], 0)) * MM) / MM
_PJw1 = _M1 @ (Vector((PJ[0], PJ[1], 0)) * MM) / MM
BTN2_W = (_PJw.y + (BTN2_YZ[0] - PJ[1]), BTN2_YZ[1])          # centro del bottone 2 (y, z mondo)
BTN2_X = _PJw.x + (SP_XIN - PJ[0])                           # faccia interna (verso la mano) dell'orecchia
DELTA_B2 = _PJw - _PJw1                                      # spostamento del bottone 2 rispetto alla v1
# fori delle viti della squadra del bottone 3 (come nella v1, poi la stessa correzione della mano)
_sq = math.radians(MAN_ROT_Z_V1)
_es = Vector((-math.sin(_sq), math.cos(_sq), 0)); _em = Vector((-math.cos(_sq), -math.sin(_sq), 0))
_xf = 67.9 + (SQ_YC + 70.0) * math.tan(-_sq)
M_SQ = ROT_MAN @ Matrix(((_es.x, _em.x, 0, _xf * MM), (_es.y, _em.y, 0, SQ_YC * MM), (0, 0, 1, 0), (0, 0, 0, 1)))


def _sqloc(bm):
    bmesh.ops.transform(bm, matrix=M_SQ, verts=bm.verts); return bm


_vbm = ADA_Z[0] - MAN_PAR_T
apply_bool(man, [cyl('X', BTN2_W, BTN_HOLE / 2, BTN2_X - 1, BTN2_X + T_SP + 1, 64),            # bottone 2 a scatto
                 cyl('X', BTN2_W, SP_INC, BTN2_X - 3, BTN2_X + T_SP - 3, 64),                 # incasso della ghiera
                 prism(ada_sez(TOL / 2), 'Y', ADA_Y0 - 0.3, 25.6 - SPESS_Y + 1),              # incastro sullo spinotto
                 cyl('Z', (AX, ADA_VY), (4 + TOL) / 2, _vbm - 1, ADA_Z[0] + 1, 24),            # vite 4x16
                 cone('Z', (AX, ADA_VY), 4.4, 2.0, _vbm - 0.01, _vbm + 2.4, 24)]               # svasatura
                + [_sqloc(merge(cyl('Y', (sv, SQ_FORI_Z), (3 + TOL) / 2, -1.0, MAN_T + 1.0, 16),
                                cone('Y', (sv, SQ_FORI_Z), (3 + TOL) / 2, 3.2, MAN_T - 1.8, MAN_T + 0.01, 24)))
                   for sv in (-SQ_FORI_S, SQ_FORI_S)], 'DIFFERENCE', 'MANIFOLD')

# ------------------------------------------------------------------ pezzi che seguono la mano (dalla v1)
# numerazione v2 (il bottone 1 della v1, sulla barra, non c'e' piu'): Bottone1 = mignolo, Bottone2 = sul dorso
for _n, _rn, _M in (('Acc_Bottone2', 'Acc_Bottone3', ROT_MAN),
                    ('Acc_VitiSquadra', 'Acc_VitiSquadra', ROT_MAN),
                    ('Acc_Bottone1', 'Acc_Bottone2', Matrix.Translation(DELTA_B2 * MM))):
    _r = D.objects['Rif_' + _rn]
    _bm = bm_of(_r); bmesh.ops.transform(_bm, matrix=_M @ _r.matrix_world, verts=_bm.verts)
    put(_n, _bm, 'Acceleratore', tuple(_r.color), bool(_r.get('acquisto')))
STAMPA_MAN = tuple(ROT_MAN.to_3x3() @ Vector((0.663, -0.383, 0.643)))
print(f"  manopola: bottone 2 spostato di ({DELTA_B2.x:.1f}, {DELTA_B2.y:.1f}), pollice ({_uc:.1f}, {_vc:.1f}) nel piano")
# dati per la verifica con la mano virtuale (scratch: mano MPFB)
_rc_l = Vector((_uc, _R0.x + _vc * _tg.x, _R0.y + _vc * _tg.y)) + Vector((0, -_tg.y, _tg.x)) * (-T_POL / 2)
man['anello_c'] = list((M_PAL @ (_rc_l * MM)) / MM)
man['anello_n'] = list((M_PAL.to_3x3() @ Vector((0, -_tg.y, _tg.x))).normalized())
man['M_PAL'] = [v for r in M_PAL for v in r]
man['profilo'] = [v for p in _prof[::5] for v in (p.x, p.y)]

# ------------------------------------------------------------------ squadretta del Bottone2 (sul dorso), stessa linea
# Gamba sulla faccia esterna della spondina (2 viti M3 fisse, asole +-6 in altezza), piega curva e braccio a goccia
# sopra il dorso con il Sanwa rivolto in giu'. Stesse quote della v1 (coordinate della v1, poi segue la mano).
SQ_BTN, SQ_PAN, SQ_REG = (22.0, -74.0), 62.0, 6.0
SQ_T, SQ_Z0 = 6.0, 26.0
_zt = SQ_PAN + 5.0
_LW0, _LW1 = 12.0, 8.0
_Msq1 = Matrix(((_es.x, _em.x, 0, _xf * MM), (_es.y, _em.y, 0, SQ_YC * MM), (0, 0, 1, 0), (0, 0, 0, 1)))   # v1
_wl = lambda s_, m_: tuple((Vector((_xf, SQ_YC, 0)) + _es * s_ + _em * m_)[:2])
_gam = soften([(-_LW0, SQ_Z0), (_LW0, SQ_Z0), (_LW1 + 1.0, SQ_PAN - 6.0), (_LW1, _zt + 3), (-_LW1, _zt + 3),
               (-_LW1 - 1.0, SQ_PAN - 6.0)], 6.0, {2: 12.0, 5: 12.0})
_brc = soften(_hull([_wl(sv, mv) for sv in (-_LW1, _LW1) for mv in (-SQ_T - 0.2, 14.0)] +
                    _circ(SQ_BTN, BTN_HOLE / 2 + MAN_BORDO, 48)), 12.0)
_Ri = ROT_MAN.inverted()
_cs = [M_SQ @ (Vector(c) * MM) / MM for c in [(-30, -20, 0), (30, -20, 0), (-30, 50, 0), (30, 50, 0)]]
_cb = [ROT_MAN @ (Vector((x, y, 0)) * MM) / MM for x, y in _brc]
_xs = [p.x for p in _cs + _cb]; _ys = [p.y for p in _cs + _cb]
GSQ = Griglia((min(_xs) - 4, min(_ys) - 4, SQ_Z0 - 4), (max(_xs) + 4, max(_ys) + 4, _zt + 1), 0.3)
RG = Raster((-20.0, 15.0), (20.0, 75.0), 0.15); EG = RG.poligono(_gam)
_bx = [p[0] for p in _brc]; _by = [p[1] for p in _brc]
RB = Raster((min(_bx) - 5, min(_by) - 5), (max(_bx) + 5, max(_by) + 5), 0.15); EB = RB.poligono(_brc)
_r = [[_Ri[i][j] for j in range(4)] for i in range(2)]
_X1 = _r[0][0] * GSQ.x + _r[0][1] * GSQ.y + _r[0][3] / MM          # coordinate della v1
_Y1 = _r[1][0] * GSQ.x + _r[1][1] * GSQ.y + _r[1][3] / MM
_S = (_X1 - _xf) * _es.x + (_Y1 - SQ_YC) * _es.y
_Mm = (_X1 - _xf) * _em.x + (_Y1 - SQ_YC) * _em.y
_eg = RG.leggi(EG, _S, GSQ.z)
_dsq = np.sqrt(np.maximum(_eg, 0) ** 2 + (_Mm + SQ_T / 2 + 0.2) ** 2) - SQ_T / 2           # gamba (fuori dalla spondina)
_eb = RB.leggi(EB, _X1, _Y1)
_db = np.sqrt(np.maximum(_eb, 0) ** 2 + (GSQ.z - (SQ_PAN + 3.5)) ** 2) - 3.5                # braccio (sotto tondo)
_dsq = smin(_dsq, _db, 9.0)
_dsq = np.maximum(_dsq, GSQ.z - _zt)                                                         # faccia sul piatto: piana
squ = put('Acc_SquadraBottone', a_mesh(GSQ, _dsq.astype(np.float32), 'squadra'), 'Acceleratore', C_ACC)
del _dsq, _eg, _eb, _db, _S, _Mm
_asola = lambda s_: merge(box(s_ - (3 + TOL) / 2, s_ + (3 + TOL) / 2, -SQ_T - 1, 0.5, SQ_FORI_Z - SQ_REG, SQ_FORI_Z + SQ_REG),
                         *[cyl('Y', (s_, SQ_FORI_Z + d), (3 + TOL) / 2, -SQ_T - 1, 0.5, 16) for d in (-SQ_REG, SQ_REG)])
_bc = (ROT_MAN @ (Vector((SQ_BTN[0], SQ_BTN[1], 0)) * MM)) / MM
apply_bool(squ, [_sqloc(_asola(-SQ_FORI_S)), _sqloc(_asola(SQ_FORI_S)),
                 cyl('Z', (_bc.x, _bc.y), BTN_HOLE / 2, SQ_PAN - 4, _zt + 1, 64),              # foro a scatto
                 cyl('Z', (_bc.x, _bc.y), SP_INC, SQ_PAN + 3, _zt + 1, 64)],                    # incasso: pannello da 3
           'DIFFERENCE', 'MANIFOLD')
