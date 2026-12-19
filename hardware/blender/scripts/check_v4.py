"""Collaudo del progetto v4 (asnuovagen_v4.blend): tutti i controlli della v3, piu' i fili.

    blender -b hardware/blender/asnuovagen_v4.blend --python hardware/blender/scripts/check_v4.py

14 fili: ogni tunnel e' libero da un capo all'altro (ci passa il filo guida), quanta plastica gli resta attorno, raggio
   di curvatura dei fili, e nei due tratti liberi (asse del gas e asse del freno) l'aria attorno al fascio in ogni
   posizione della corsa: il fascio si piega ma non tocca niente.
"""
import os, json
QUI_V4 = os.path.dirname(os.path.abspath(__file__))
_S = open(os.path.join(QUI_V4, 'check_v3.py')).read()
exec(compile(_S[:_S.index("print(f'\\nTOTALE PROBLEMI")], os.path.join(QUI_V4, 'check_v3.py'), 'exec'))

# ================================================================== 14. fili
print('14. FILI')
CV = json.loads(D.texts['cavi_v4.json'].as_string())
FILO = CV['CV_FILO']
FASCIO = {CV['CV_R2']: FILO, CV['CV_R3']: FILO * 1.077, CV['CV_R6']: FILO * 1.35}    # raggio del fascio di 2, 3 e 6 fili
NFILI = {CV['CV_R2']: 2, CV['CV_R3']: 3, CV['CV_R6']: 6}
PARETE_MIN, LUCE_MIN, R_FERMO, R_MOBILE = 1.6, 0.25, 5.0, 12.0


def lungo(P):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def ricampiona(P, passo=1.0):
    s = lungo(P); t = np.arange(0, s[-1], passo)
    return np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1)


def raggio_min(P, passo=2.0):
    """Raggio di curvatura minimo (cerchio per tre punti a 'passo' mm l'uno dall'altro)."""
    Q = ricampiona(P, passo)
    if len(Q) < 3:
        return 999.0, Q[0]
    a, b, c = Q[:-2], Q[1:-1], Q[2:]
    ab, bc, ca = np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    R = ab * bc * ca / np.maximum(4 * area, 1e-9); i = int(np.argmin(R))
    return float(R[i]), b[i]


def normali(t):
    t = t / np.linalg.norm(t); u = np.cross(t, (0, 0, 1) if abs(t[2]) < .9 else (1, 0, 0)); u /= np.linalg.norm(u)
    return u, np.cross(t, u)


def vicini(P, pad=12.0):
    """Le mesh che possono stare vicino alla polilinea P (nella posa attuale)."""
    lo, hi = P.min(0) - pad, P.max(0) + pad; out = []
    for n in TUTTI:
        q = punti(D.objects[n])
        if (q.max(0) >= lo).all() and (q.min(0) <= hi).all():
            out.append(n)
    return out


def luce(P, r, alberi):
    """Aria minima fra un fascio di raggio r lungo P e le mesh: (mm, punto, mesh). Negativo se il punto e' nel pieno."""
    best = (99.0, None, None)
    for q in P:
        for n, B in alberi.items():
            h = B.find_nearest(Vector(q))
            if h[0] is None:
                continue
            d = h[3] - r
            if d < 2.0 and dentro(B, q):
                d = -h[3] - r
            if d < best[0]:
                best = (d, q, n)
    return best


posa(0, 0)
print(f'   {"tunnel":16s} {"lungo":>6s} {"diam":>5s} {"fili":>4s} {"aria":>6s} {"parete":>7s} {"curva R":>8s}   dove la parete e\' piu\' sottile')
for nome, (pezzo, r, P) in CV['tunnel'].items():
    P = np.array(P); Q = ricampiona(P, 0.8); s = lungo(Q); L = s[-1]
    al = {n: B3[n] for n in vicini(Q)}
    l_, lq, ln = luce(Q, FASCIO[r], al)
    # parete: raggi perpendicolari al tunnel, dalla linea d'asse: primo colpo = parete del tunnel, secondo = fuori
    pm, pq = 99.0, None
    B = B3[pezzo]
    for i in range(len(Q)):
        if s[i] < 3.0 or s[i] > L - 3.0:                                     # le bocche si aprono apposta
            continue
        t = Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]; t = t / np.linalg.norm(t); u, v = normali(t)
        dirs = [u * math.cos(a) + v * math.sin(a) for a in np.radians(np.arange(0, 360, 30))]
        su = np.array(CV['su'][pezzo]); uu = su - (su @ t) * t
        if np.linalg.norm(uu) > 0.35:
            dirs.append(uu / np.linalg.norm(uu))                                # verso la punta della goccia
        for dd in dirs:
            d = Vector(dd); h1 = B.ray_cast(Vector(Q[i]), d)
            if h1[0] is None:
                continue
            h2 = B.ray_cast(h1[0] + d * 1e-3, d)
            w = h2[3] if h2[0] is not None else 99.0
            if w < pm:
                pm, pq = w, Q[i] + np.array(d) * (h1[3] + w / 2)
    R, rq = raggio_min(P)
    print(f'   {nome:16s} {L:6.1f} {2 * r:5.1f} {NFILI[r]:4d} {l_:6.2f} {pm:7.2f} {R:8.1f}   '
          f'{tuple(np.round(pq, 1).tolist()) if pq is not None else "-"}')
    if l_ < LUCE_MIN:
        ko(f'tunnel {nome}: aria {l_:.2f} mm in {tuple(np.round(lq, 1).tolist())} contro {ln}')
    if pm < PARETE_MIN:
        ko(f'tunnel {nome}: parete {pm:.2f} mm in {tuple(np.round(pq, 1).tolist())}')
    if R < R_FERMO:
        ko(f'tunnel {nome}: curva stretta, raggio {R:.1f} mm in {tuple(np.round(rq, 1).tolist())}')


# incrocio J1: un filo guida spinto dalla bocca del dorso deve uscire da sola da quella del mignolo
T_ = np.array(CV['tunnel']['manopola_tronco'][2]); B2_ = np.array(CV['tunnel']['manopola_b2'][2])
i_ = int(np.argmin(np.linalg.norm(T_ - B2_[0], axis=1)))
vb = T_[max(i_ - 4, 0)] - T_[min(i_ + 4, len(T_) - 1)]; vb /= np.linalg.norm(vb)
ar = B2_[0] - B2_[8]; ar /= np.linalg.norm(ar)
ang_ = math.degrees(math.acos(float(np.clip(ar @ vb, -1, 1))))
print(f'   incrocio J1: un filo guida che scende dal dorso devia di {ang_:.0f} gradi per uscire dalla bocca del mignolo')
if ang_ > 50:
    ko(f'incrocio J1: {ang_:.0f} gradi')


def rot_x(P, g):
    a = math.radians(g); y, z = P[:, 1] - PY, P[:, 2] - PZ; Q = P.copy()
    Q[:, 1] = PY + y * math.cos(a) + z * math.sin(a); Q[:, 2] = PZ - y * math.sin(a) + z * math.cos(a); return Q


print('   tratti liberi: il fascio si piega senza strisciare; aria minima attorno in ogni posizione')
for nome, (r, pose) in CV['campate'].items():
    Ls, Rs, peggio = [], [], (99.0, None, None, None)
    for g, P in pose:
        P = np.array(P)
        if nome == 'gas':
            posa(0, g); W = P
        else:
            posa(g, 0); W = P
        al = {n: albero(n) for n in vicini(W)}
        Q = ricampiona(W, 0.5)
        l_, lq, ln = luce(Q, r, al)
        Ls.append(lungo(W)[-1]); Rs.append(raggio_min(W)[0])
        if l_ < peggio[0]:
            peggio = (l_, lq, ln, g)
    print(f'   {nome:6s} lungo {min(Ls):.1f}..{max(Ls):.1f} mm   curva R minima {min(Rs):.1f} mm   aria minima {peggio[0]:.2f} mm '
          f'(a {peggio[3]:.0f} gradi, contro {peggio[2]})')
    if peggio[0] < LUCE_MIN:
        ko(f'tratto libero {nome}: aria {peggio[0]:.2f} mm a {peggio[3]:.0f} gradi in {tuple(np.round(peggio[1], 1).tolist())} contro {peggio[2]}')
    if min(Rs) < R_MOBILE:
        ko(f'tratto libero {nome}: curva stretta, raggio {min(Rs):.1f} mm')
    if max(Ls) - min(Ls) > 1.5:
        ko(f'tratto libero {nome}: la lunghezza cambia di {max(Ls) - min(Ls):.1f} mm, il filo tirerebbe')
posa(0, 0)

# le due estremita' di ogni tratto libero devono stare sulle bocche dei tunnel, anche con i pezzi in movimento
for nome, curva_, spl, pose in (('gas', 'Cavo_Innesto', 0, CV['campate']['gas'][1]), ('freno', 'Cavo_Leva', 2, CV['campate']['freno'][1])):
    o = D.objects[curva_]; err = 0.0
    for g, P in pose:
        posa(0, g) if nome == 'gas' else posa(g, 0)
        e = np.array((o.matrix_world @ o.data.splines[spl].points[-1].co.xyz)[:]) * 1000
        err = max(err, float(np.linalg.norm(e - np.array(P[0]))))
    print(f'   {nome}: bocca che si muove e inizio del tratto libero coincidono entro {err:.2f} mm')
    if err > 0.1:
        ko(f'tratto libero {nome}: non parte dalla bocca del tunnel ({err:.2f} mm)')
posa(0, 0)

# tasca del connettore: vuota; aperta sotto (per infilare il connettore) e davanti (escono i fili della manopola)
A, al = np.array(CV['CV_TASCA_A']), math.radians(CV['CV_TASCA_ALFA']); w_, L_, h_ = CV['CV_TASCA_DIM']
eu, ew = np.array((0.0, math.cos(al), math.sin(al))), np.array((0.0, -math.sin(al), math.cos(al)))
B = B3['Innesto']; pieni = []; n_ = 0
for x in np.linspace(-w_ / 2 + .25, w_ / 2 - .25, 7):
    for u in np.linspace(.25, L_ - .25, 18):
        for w in np.linspace(-h_ / 2 + .25, h_ / 2 - .25, 3):
            q = A + (x, 0, 0) + eu * u + ew * w; n_ += 1
            if dentro(B, q):
                pieni.append(q)
c_ = A + eu * (L_ / 2)
sotto = B.ray_cast(Vector(c_), Vector(-ew))[0] is None
davanti = B.ray_cast(Vector(A + eu * 1.0), Vector(-eu))
davanti = davanti[0] is None or davanti[3] > 12.0
print(f'   tasca del connettore {w_:.2f} x {L_:.2f} x {h_:.2f} mm, inclinata di {CV["CV_TASCA_ALFA"]:.0f} gradi: punti nel pieno {len(pieni)}/{n_}, '
      f'aperta sotto: {"si" if sotto else "NO"}, uscita davanti libera: {"si" if davanti else "NO"}')
if pieni:
    print('      nel pieno: ' + '; '.join(str(tuple(np.round(q, 1).tolist())) for q in pieni[:6]))
if pieni or not sotto or not davanti:
    ko('tasca del connettore')

print(f'\nTOTALE PROBLEMI: {len(problemi)}')
for q in problemi:
    print('  -', q)
