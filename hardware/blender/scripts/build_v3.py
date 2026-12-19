"""Progetto v3 "idrodinamico": la meccanica della v2 dentro tre corpi nuovi, disegnati da zero come campi di distanza.

    blender -b hardware/blender/asnuovagen_v2.blend --python hardware/blender/scripts/build_v3.py -- salva

Parte dal file v2 (che NON viene modificato), tiene cio' che e' comprato e i pezzi di servizio, sostituisce i pezzi grandi
e salva accanto asnuovagen_v3.blend. Opzioni dopo "--": salva | salva=/percorso.blend, h=0.7 (bozza veloce),
pezzi=leva,innesto,manopola,base.

  Base       un telaio a quattro mozzi (viti M6 da sotto il tavolino, 90 x 70) che regge un siluro: dentro perno, giunto e
             potenziometro del freno
  Leva       una forcella a pinna (due gambe e un vuoto a goccia) che regge il siluro del gas; la pinna laterale porta i
             due ammortizzatori. Sostituisce Fre_Braccio + Acc_Supporto + Fre_AttaccoAmm: spariscono 3 viti M5
  Manopola   un'onda: la lamina dove sta la mano (stessa superficie della v2) sale sul lato destro e si chiude in due anelli,
             uno per pulsante. Sostituisce Acc_Manopola + Acc_SquadraBottone
  Innesto    il maschio dell'attacco rapido (ex Acc_Mozzo). Gira con l'albero del gas: non puo' essere fuso con la leva

Restano identici alla v2: assi, corse, cuscinetti, ammortizzatori, potenziometri, pulsanti, giunti, distanziali, pad in TPU.

Attacco rapido: coda di rondine verticale e conica. La manopola scende dall'alto sull'Innesto, si ferma in cima e una linguetta
scatta in una gola. Un grano M3x5 nella parete della manopola (brugola da 1.5, dal palmo) spinge il maschio contro i due fianchi
inclinati: lavora a cuneo e toglie ogni gioco. Per togliere: mezzo giro di grano, si tira la linguetta verso il palmo e si alza.
La testa della M8x100 resta coperta dalla manopola.
"""
import bpy, bmesh, math, os, sys, time
from types import SimpleNamespace
QUI = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(QUI, 'v2_lib.py')).read())
exec(open(os.path.join(QUI, 'sdf_lib.py')).read())
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter, map_coordinates

_arg = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
_opz = dict(a.split('=', 1) if '=' in a else (a, '') for a in _arg)
BOZZA = float(_opz['h']) if 'h' in _opz else None
PEZZI = _opz['pezzi'].split(',') if 'pezzi' in _opz else ['leva', 'innesto', 'manopola', 'base', 'giunti']
_t0 = time.time()

# ================================================================== quote meccaniche (identiche a build_v2.py)
PY, PZ = 53.5, -106.1                     # perno del freno (asse X), 0..30 gradi in avanti
AX, AZ = 0.0, 4.3                         # asse del gas (asse Y), 0..40 gradi
PT = PZ - 30.0; PB = PT - 12.0            # fondo della base (PT: quota della v2 sotto le teste delle viti da legno)
FRENO_CORSA, ACC_CORSA = 30.0, 40.0
FRE_BRG, SPALLA = 23.0, 9.75
SEAT_A, SEAT_B = (28.0, 35.0), (63.0, 70.0)
POT_A_TIP = 91.5; POT_A_MOUNT = POT_A_TIP + POT_SH; POT_F_MOUNT = -66.6                          # facce d'appoggio dei potenziometri
PAR_T, POT_FIL = 3.2, 6.2                 # parete e filetto della boccola: quella vera (WH148) e' 6.2, restano 3 mm per rondella e dado
PAR_A, PAR_F = (POT_A_MOUNT - PAR_T, POT_A_MOUNT), (POT_F_MOUNT, POT_F_MOUNT + PAR_T)
LUG, R_LUG, Y_LUG, Y_DENTI = (-22.0, 0.0), 16.7, 25.6, 21.5          # dente del gas: largo il doppio della v2, stessa corsa
AGIO_F, AGIO_A = 0.15, 0.1                # agio assiale per lato: leva fra i 608 del freno, spallamenti dei 608 del gas
SLOT = OCC_B[1] / 2 + FORK_G              # meta' fessura degli occhielli
AMM_RIPOSO, FRE_ANG = 88.5, math.radians(-46.0)
FE0 = (28.5, 47.0, -61.0)                 # ammortizzatore del freno: occhiello sulla leva e sulla base
FA = (FE0[0], FE0[1] + AMM_RIPOSO * math.cos(FRE_ANG), FE0[2] + AMM_RIPOSO * math.sin(FRE_ANG))
GC = (AX + 29.0 * math.cos(math.radians(20.0)), 28.0, AZ + 29.0 * math.sin(math.radians(20.0)))   # gas: sull'innesto
GB = (GC[0], 28.0, GC[2] - AMM_RIPOSO)                                                              # e sulla leva
AVANTI = 1.5                              # M8x100 piu' avanti che nella v2: per norma puo' essere 1.75 mm piu' lunga, non deve toccare l'alberino
TESTA_Y, SEDE_AF = -9.2 - AVANTI, 13 + TOL         # testa della M8x100
Y_VITE_C = GC[1] + SLOT + 4.8              # appoggio della testa della M3x16 sull'occhiello dell'innesto
# Fissaggio sul tavolino di ferro del simulatore (18/12): 4 fori da 8 a 90 x 70, centrati sotto la leva e sul perno del freno.
# Viti M6 da sotto, con rondella larga, nei dadi M6 incastrati nei mozzi della base: fra dado e tavolino restano 9 mm di PLA.
FORI_TAVOLO = [(x, y) for x in (-45.0, 45.0) for y in (18.0, 88.0)]
DADO_M6, SOTTO_DADO, R_MOZZO, H_MOZZO, H_TELAIO = 10.0 + 0.4, 9.0, 11.5, 16.0, 7.0
PAD_T, PAD_HW = 2.5, 13.0
B1 = (61.73, -61.17, 23.0)                # pulsante del mignolo: centro della faccia d'appoggio (asse X, mano verso -X)
B2 = (29.74, -62.71, 62.0)                # pulsante sul dorso: centro della faccia d'appoggio (asse Z, mano sotto)
# Pulsante del mignolo girato attorno a Z (visto dall'alto, antiorario) dopo la prova della mano del 18/12: il bordo della faccia
# verso le dita resta dov'era, quello verso il polso si allontana dalla mano di circa 20 mm. Il pulsante sul dorso non si muove.
B1_GIRO = 37.0
B1_PERNO = (B1[0], B1[1] + 15.5)


def gira_b1(x, y, verso=1):
    """Coordinate (x, y) girate attorno a B1_PERNO di B1_GIRO (verso=-1: indietro, cioe' nel riferimento del pulsante dritto)."""
    a = math.radians(B1_GIRO) * verso; c, s_ = math.cos(a), math.sin(a); dx, dy = x - B1_PERNO[0], y - B1_PERNO[1]
    return B1_PERNO[0] + c * dx - s_ * dy, B1_PERNO[1] + s_ * dx + c * dy


def gira_b1_3(p):
    return (*gira_b1(p[0], p[1]), p[2])


def gira_b1_bm(bm):
    """Gira una bmesh (in metri) come il pulsante del mignolo."""
    bmesh.ops.rotate(bm, verts=bm.verts[:], cent=(B1_PERNO[0] * MM, B1_PERNO[1] * MM, 0.0), matrix=Matrix.Rotation(math.radians(B1_GIRO), 3, 'Z'))
    return bm


def b1_piano_x(y):
    """x del piano medio dell'anello del mignolo (girato) alla quota y."""
    qx, qy = gira_b1(B1[0] + 1.2, B1[1]); return qx - math.tan(math.radians(B1_GIRO)) * (y - qy)

C_LEVA, C_MAN, C_BASE, C_INN = (0.86, 0.89, 0.90, 1), (0.96, 0.30, 0.10, 1), (0.03, 0.20, 0.28, 1), (0.10, 0.12, 0.14, 1)


def _w(n):
    return D.objects[n].matrix_world.translation / MM


def verifica_quote():
    """Le quote scritte qui devono essere quelle del file v2 aperto."""
    bpy.context.view_layer.update()
    for nome, p in (('Fre_Rotazione', (0, PY, PZ)), ('Acc_Rotazione', (AX, 0, AZ)), ('Fre_Amm_PuntoB', FE0), ('Fre_Amm_PuntoC', FA),
                    ('Acc_Amm_PuntoB', GB), ('Acc_Amm_PuntoC', GC)):
        assert (_w(nome) - Vector(p)).length < 0.01, (nome, tuple(_w(nome)), p)
    for nome, i, j, c in (('Acc_Bottone1', 1, 2, B1), ('Acc_Bottone2', 0, 1, B2)):
        v = [D.objects[nome].matrix_world @ q.co / MM for q in D.objects[nome].data.vertices]
        for k in (i, j):
            assert abs((min(q[k] for q in v) + max(q[k] for q in v)) / 2 - c[k]) < 0.02, nome


# ================================================================== attrezzi
def passo(h):
    return BOZZA or h


def liscia(d, s=1.3):
    return gaussian_filter(d, s, mode='nearest')


def giu(phi, r):
    """Punto (y, z) a distanza r dal perno del freno, phi gradi da 'giu'' verso +Y."""
    p = math.radians(phi)
    return (PY + r * math.sin(p), PZ - r * math.cos(p))


def sector(c, r0, r1, a0, a1, n=24):
    A = [math.radians(a0 + (a1 - a0) * k / n) for k in range(n + 1)]
    return [(c[0] + r1 * math.cos(a), c[1] + r1 * math.sin(a)) for a in A] + \
           [(c[0] + r0 * math.cos(a), c[1] + r0 * math.sin(a)) for a in reversed(A)]


def frena(y, z, gradi):
    """Coordinate (y, z) di un punto della leva dopo una frenata di tot gradi (funziona anche su griglie)."""
    a = math.radians(gradi)
    return PY + (y - PY) * math.cos(a) + (z - PZ) * math.sin(a), PZ - (y - PY) * math.sin(a) + (z - PZ) * math.cos(a)


def linea(pts, n=90):
    """Curva morbida (spline cubica) per i punti dati."""
    P = np.array(pts, dtype=float)
    t = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return CubicSpline(t / t[-1], P, bc_type='natural')(np.linspace(0, 1, n))


def vicino(coord, P):
    """Distanza dalla polilinea P (n x k) e parametro 0..1 lungo di essa, per k coordinate broadcast."""
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); L /= L[-1]
    forma = np.broadcast(*coord).shape
    best = np.full(forma, 1e12, dtype=np.float32); T = np.zeros(forma, dtype=np.float32)
    for i in range(len(P) - 1):
        a, e = P[i], P[i + 1] - P[i]
        w = [c - v for c, v in zip(coord, a)]
        t = np.clip(sum(q * v for q, v in zip(w, e)) / (e @ e), 0.0, 1.0)
        dd = sum((q - v * t) ** 2 for q, v in zip(w, e))
        m = dd < best
        best = np.where(m, dd, best).astype(np.float32); T = np.where(m, L[i] + t * (L[i + 1] - L[i]), T).astype(np.float32)
    return np.sqrt(best), T


def nastro(G, pts, a, b, n=2.3):
    """Corpo a sezione ellittica lungo una curva del piano YZ: a(t) = meta' larghezza in X, b(t) = meta' spessore nel piano."""
    dist, t = vicino((G.y, G.z), linea(pts))
    A, B = curva(a, t), curva(b, t)
    X = np.abs(G.x)
    rho = ((X / A) ** n + (dist / B) ** n) ** (1.0 / n)
    return (np.sqrt(X * X + dist * dist) * (1.0 - 1.0 / np.maximum(rho, 1e-4))).astype(np.float32)


def tubo(G, pts, r, n=40):
    """Corno a sezione tonda lungo una curva 3D: r(t) = raggio."""
    dist, t = vicino((G.x, G.y, G.z), linea(pts, n))
    return dist - curva(r, t)


def capsula(G, p0, p1, r0, r1=None):
    r1 = r0 if r1 is None else r1
    e = [q - p for p, q in zip(p0, p1)]; L2 = sum(v * v for v in e)
    t = np.clip(((G.x - p0[0]) * e[0] + (G.y - p0[1]) * e[1] + (G.z - p0[2]) * e[2]) / L2, 0.0, 1.0)
    return (np.sqrt((G.x - p0[0] - e[0] * t) ** 2 + (G.y - p0[1] - e[1] * t) ** 2 + (G.z - p0[2] - e[2] * t) ** 2)
            - (r0 + (r1 - r0) * t)).astype(np.float32)


def scia(G, p0, p1, r, a0, a1, tondo=1.0):
    """Cilindro r sull'asse p0->p1, da a0 a a1 mm da p0: lo spazio di un ammortizzatore."""
    e = (Vector(p1) - Vector(p0)).normalized()
    t = (G.x - p0[0]) * e.x + (G.y - p0[1]) * e.y + (G.z - p0[2]) * e.z
    q = np.sqrt(np.maximum((G.x - p0[0]) ** 2 + (G.y - p0[1]) ** 2 + (G.z - p0[2]) ** 2 - t * t, 0.0)) - r
    return _estrudi(q.astype(np.float32), t, a0, a1, tondo)


def ellissoide(G, c, r):
    q = [(G.x - c[0]) / r[0], (G.y - c[1]) / r[1], (G.z - c[2]) / r[2]]
    k0 = np.sqrt(sum(v * v for v in q)); k1 = np.sqrt(sum((v / s) ** 2 for v, s in zip(q, r)))
    return (k0 * (k0 - 1.0) / np.maximum(k1, 1e-6)).astype(np.float32)


def fuso(G, asse, c, prof, a0, a1, r0=0.0, r1=0.0):
    return rivoluzione(G, asse, c, prof, a0, a1, r0, r1)


def quadrello(u0, u1, v0, v1, n=5.0, k=72):
    """Superellisse inscritta in un rettangolo: la forma di tutte le finestre."""
    cu, cv, a, b = (u0 + u1) / 2, (v0 + v1) / 2, (u1 - u0) / 2, (v1 - v0) / 2
    s = lambda w: math.copysign(abs(w) ** (2 / n), w)
    return [(cu + a * s(math.cos(t)), cv + b * s(math.sin(t))) for t in (2 * math.pi * i / k for i in range(k))]


def attorno(p, c, gradi):
    """Punto (u, v) ruotato di tot gradi attorno a c."""
    a = math.radians(gradi); u, v = p[0] - c[0], p[1] - c[1]
    return (c[0] + u * math.cos(a) - v * math.sin(a), c[1] + u * math.sin(a) + v * math.cos(a))


def canale(c, r, gradi, lungo=26.0):
    """Via d'ingresso dritta di un occhiello: larga quanto lui, dal centro della forcella verso fuori."""
    a = math.radians(gradi)
    return _hull(_circ(c, r, 48) + _circ((c[0] + lungo * math.cos(a), c[1] + lungo * math.sin(a)), r, 48))


def altalena(c, perno, r, gradi, n=4):
    """Via d'ingresso di un occhiello che entra girando attorno all'altro, gia' avvitato: lista di poligoni."""
    P = [attorno(c, perno, gradi * k / n) for k in range(n + 1)]
    return [_hull(_circ(p, r, 48) + _circ(q, r, 48)) for p, q in zip(P, P[1:])]


def svaso(c, r, gradi):
    """Apre la bocca di un canale d'ingresso dal lato del fondo (a destra di chi esce), cosi' non resta un labbro sottile."""
    a = math.radians(gradi); u, n = (math.cos(a), math.sin(a)), (math.sin(a), -math.cos(a))
    return [(c[0] + s * u[0] + v * n[0], c[1] + s * u[1] + v * n[1]) for s, v in ((3.6, r), (24.0, r), (24.0, r + 10.0), (6.4, r + 10.0))]


def goccia(c, r, punta, rp=1.4):
    return _hull(_circ(c, r, 48) + _circ(punta, rp, 16))


def chiudi(nome, G, d, collezione, colore):
    o = put(nome, a_mesh(G, d, nome), collezione, colore)
    print(f'  {nome}: {len(o.data.vertices)} vertici, {time.time() - _t0:.0f} s')
    return o


GUSCIO = 9.4                              # carenatura dei potenziometri (corpo r 8): raggio dentro
R_CHIAVE = 12.4                           # vano del dadino dei potenziometri: ci gira una chiave aperta da 10
VISIERA = [(-60.0, 0.2), (-6.0, 0.2), (-2.0, 1.2), (14.5, 11.5), (60.0, 40.0)]   # cappuccio sul potenziometro: quanto sporge oltre la parete, dal
                                          # lato dei terminali (aperto) al lato opposto
R_OB, R_OT = OCC_B[0] / 2 + 0.25, OCC_T[0] / 2 + 0.25                            # occhielli degli ammortizzatori, con il gioco

# ================================================================== 1. LEVA
GAMBA_A = [(53.5, -106.1), (49.0, -92.0), (42.5, -75.0), (38.6, -56.0), (38.0, -36.0), (41.5, -15.0), (48.0, 4.0)]     # davanti (mano)
GAMBA_P = [(53.5, -106.1), (59.5, -94.0), (71.5, -80.0), (84.5, -62.0), (93.5, -41.0), (97.0, -20.0), (95.0, -2.0)]    # dietro
SIL_GAS = [(21.5, 17.6), (27.0, 18.7), (36.0, 18.8), (50.0, 17.8), (66.0, 17.3), (82.0, 17.2), (96.0, 16.6), (106.0, 15.6), (118.0, 14.0)]


def campo_leva(G):
    ant = nastro(G, GAMBA_A, [(0, 20.0), (.14, 18.5), (.3, 15.6), (.5, 13.8), (.7, 13.6), (.86, 15.0), (1, 15.0)],
                 [(0, 13.5), (.14, 13.0), (.3, 11.6), (.5, 9.6), (.7, 9.2), (.86, 11.5), (1, 14.0)], 2.4)
    post = nastro(G, GAMBA_P, [(0, 19.5), (.14, 17.0), (.3, 13.6), (.5, 11.8), (.7, 11.6), (.86, 12.8), (1, 13.0)],
                  [(0, 13.0), (.14, 11.0), (.3, 8.8), (.5, 7.5), (.7, 7.4), (.86, 9.0), (1, 11.0)], 2.2)
    d = smin(ant, post, 9.0); del ant, post
    d = smin(d, cilindro(G, 'X', (PY, PZ), 13.8, -21.8, 21.8, 3.0), 5.0)
    sil = fuso(G, 'Y', (AX, AZ), SIL_GAS, Y_DENTI, 118.0, 3.0, 2.0)
    d = smin(d, sil, 15.0)
    d = smax(d, (G.y - POT_A_MOUNT - curva(VISIERA, G.z - AZ)) / 1.12, 2.5)                      # cappuccio: sotto escono i terminali
    # sotto il perno resta r 14 (li' girano il pad e il blocco della base), sopra si apre fino al profilo del siluro
    r = np.sqrt((G.y - PY) ** 2 + (G.z - PZ) ** 2)
    phi = np.degrees(np.arctan2(np.abs(G.y - PY), PZ - G.z))
    d = smax(d, r - curva([(0, 14.0), (56, 14.0), (88, 17.2), (120, 40.0), (180, 400.0)], phi), 0.8)
    return d


def fai_leva():
    G = Griglia((-25.0, 16.4, -123.0), (40.0, 121.0, 26.0), passo(0.4))
    d = campo_leva(G)
    # pinna laterale: nasce lungo la gamba davanti e finisce nei due occhielli
    p = smin(capsula(G, (4.0, 46.0, -74.0), (21.0, 40.0, -70.0), 10.0, 8.0), capsula(G, (7.0, 41.0, -36.0), (26.0, 47.0, -59.0), 7.5, 6.5), 10.0)
    p = smin(p, cilindro(G, 'X', FE0[1:], 8.3, 12.0, FE0[0] + SLOT + 3.2, 4.0), 8.0)
    p = smin(p, cilindro(G, 'Y', (GB[0], GB[2]), 8.8, GB[1] - 9.4, GB[1] + 9.4, 4.0), 8.0)
    d = smin(d, p, 11.0); del p
    # la base passa sotto la pinna; gli ammortizzatori le passano accanto per tutta la corsa
    d = sottrai(d, prisma(G, [(21.9, PZ - 40), (21.9, PZ + 20.8), (60, PZ + 20.8), (60, PZ - 40)], 'Y', 0.0, 130.0), 3.0)
    d = sottrai(d, prisma(G, [(-21.9, PZ - 40), (-21.9, PZ + 20.8), (-60, PZ + 20.8), (-60, PZ - 40)], 'Y', 0.0, 130.0), 1.5)
    for k in range(5):
        a = -FRENO_CORSA * k / 4
        d = sottrai(d, scia(G, FE0, (FE0[0], *frena(FA[1], FA[2], a)), 9.7, 10.0, 80.0, 1.5), 1.5)
    d = sottrai(d, prisma(G, fan(FE0[1:], 8.6, 30, -112, 32), 'X', 17.8, 60.0), 2.0)
    d = sottrai(d, scia(G, GB, (GB[0], GB[1], 50.0), 9.7, 7.8, 58.0, 1.5), 1.5)            # molla del gas
    d = sottrai(d, scia(G, GB, (GB[0], GB[1], 50.0), 7.6, 10.0, 120.0, 1.0), 1.5)          # corpo
    # finestra sopra il giunto, branchie, carenatura del potenziometro con l'uscita dei fili sotto
    d = sottrai(d, np.maximum(prisma(G, quadrello(-12.6, 12.6, 69.8, PAR_A[0], 7.0), 'Z', AZ, 60.0), AZ - G.z), 3.0)
    d = sottrai(d, prisma(G, goccia((94.5, AZ - 1.6), 3.8, (78.0, AZ - 4.6), 1.2), 'X', -40.0, 40.0), 2.0)
    d = sottrai(d, prisma(G, sector((AX, AZ), 11.0, 40.0, LUG[0] - ACC_CORSA, LUG[1]), 'Y', 0.0, SEAT_A[0]), 2.5)      # corsa del dente
    d = sottrai(d, cilindro(G, 'Y', (AX, AZ), GUSCIO, POT_A_MOUNT, 130.0), 0.8)
    d = np.maximum(liscia(d), np.where(G.z > -35.0, Y_DENTI - G.y, -1e3))                    # faccia piana del naso
    o = chiudi('Leva', G, d, 'Freno', C_LEVA); del d
    fe, gb = FE0[1:], (GB[0], GB[2])
    dente = [giu(p_, r_) for p_, r_ in [(-15, 13), (-15, 26), (-5, 26.6), (5, 26.6), (15, 26), (15, 13)]]
    apply_bool(o, [cyl('X', (PY, PZ), 6.0, -FRE_BRG + AGIO_F, FRE_BRG - AGIO_F, 48), prism(soften(dente, 3.0), 'X', -12.0, 12.0)], 'UNION', 'MANIFOLD')
    apply_bool(o, [cyl('X', (PY, PZ), M8_HOLE, -30, 30, 48),
                   # siluro del gas: sedi dei 608, corsa del dente di finecorsa (facce esatte), potenziometro
                   prism(sector((AX, AZ), 9.0, 30.0, LUG[0] - ACC_CORSA, LUG[1]), 'Y', 10.0, SEAT_A[0]),
                   cyl('Y', (AX, AZ), SEAT / 2, 10.0, SEAT_A[1] + AGIO_A, 96), cyl('Y', (AX, AZ), SPALLA, SEAT_A[1] - 0.1, SEAT_B[0] + 0.1, 64),
                   cyl('Y', (AX, AZ), SEAT / 2, SEAT_B[0] - AGIO_A, PAR_A[0], 96),
                   cyl('Y', (AX, AZ), R_CHIAVE, 96.6, PAR_A[0], 96),                              # qui lavora la chiave da 10 del dadino
                   cyl('Y', (AX, AZ), (7 + TOL) / 2, PAR_A[0] - 1, PAR_A[1] + 1, 32), cyl('Y', (AX, AZ), GUSCIO, POT_A_MOUNT, 130.0, 64),
                   box(6.0, 9.7, POT_A_MOUNT - 2.2, POT_A_MOUNT + 1, AZ - 1.7, AZ + 1.7), box(-9.7, -6.0, POT_A_MOUNT - 2.2, POT_A_MOUNT + 1, AZ - 1.7, AZ + 1.7),  # dentino
                   # occhiello del freno (M3x16 da destra, filettata dentro)
                   prism(soften(fan(fe, 0.0, 30, -100, 25), 2.0), 'X', FE0[0] - SLOT, FE0[0] + SLOT),
                   prism(soften(fan(fe, 6.1, 30, -100, 25), 2.0), 'X', FE0[0] - 4.2, FE0[0] + 4.2),
                   prism(canale(fe, R_OB, -37.5), 'X', FE0[0] - SLOT, FE0[0] + SLOT),                  # l'occhiello entra da sotto-davanti
                   cyl('X', fe, 1.25, 16.8, FE0[0], 16), cyl('X', fe, (3 + TOL) / 2, FE0[0], 45, 16), cyl('X', fe, 3.3, FE0[0] + SLOT + 3.0, 45, 24),
                   # occhiello del gas (M3x20 da davanti): entra da destra, girando attorno a quello gia' avvitato sull'innesto
                   prism([(GB[1] - SLOT, GB[2]), (GB[1] + SLOT, GB[2]), (GB[1] + SLOT, GB[2] + 40), (GB[1] - SLOT, GB[2] + 40)], 'X', GB[0] - R_OB - 0.2, 45.0),
                   *[prism(p_, 'Y', GB[1] - SLOT, GB[1] + SLOT) for p_ in altalena(gb, (GC[0], GC[2]), R_OB, 12.0) + [svaso(gb, R_OB, 0.0)]],
                   cyl('Z', (GB[0], GB[1]), 4.5, GB[2] + 5.0, GB[2] + 30, 32), box(GB[0], GB[0] + 22.0, GB[1] - 4.2, GB[1] + 4.2, GB[2] + 5.0, GB[2] + 30),
                   cyl('Y', gb, (3 + TOL) / 2, 5.0, GB[1] - SLOT, 16), cyl('Y', gb, 3.3, 5.0, GB[1] - SLOT - 3.0, 24),
                   cyl('Y', gb, 1.25, GB[1] + SLOT, GB[1] + SLOT + 12.0, 16)], 'DIFFERENCE', 'MANIFOLD')
    o['stampa'] = [-1.0, 0.0, 0.0]
    return o


# ================================================================== 2. BASE
def _env(r0, r1, t):
    """Tasca del pad: settore attorno al perno fra la battuta a 0 e quella a 30 gradi, allargato di t."""
    def pt(phi, r, off):
        p = math.radians(phi)
        return (PY + r * math.sin(p) + off * math.cos(p), PZ - r * math.cos(p) + off * math.sin(p))
    a, b = 15.0, -15.0 - FRENO_CORSA
    A1, A2, Q2, Q1 = pt(a, r0, t), pt(a, r1, t), pt(b, r1, -t), pt(b, r0, -t)
    ang = lambda q: math.degrees(math.atan2(q[0] - PY, -(q[1] - PZ)))
    arc = lambda r, f0, f1, n=20: [giu(f0 + (f1 - f0) * k / n, r) for k in range(1, n)]
    return [A1, A2] + arc(r1, ang(A2), ang(Q2)) + [Q2, Q1] + arc(r0, ang(Q1), ang(A1))


SIL_FRENO = [(-80.0, 14.0), (-67.0, 15.8), (-54.0, 16.9), (-38.0, 17.6), (-20.0, 17.8), (16.0, 18.0), (24.0, 18.8), (33.0, 18.3)]
X_TESTA = 33.0                            # fine della spalla destra: oltre sporge la testa della M8x80


def spazzata(G, gioco=1.2):
    """Ingombro della leva nel piano YZ per tutta la frenata (negativo dove passa la leva)."""
    h = 0.4
    g = Griglia((0.0, 10.0, -124.0), (0.0, 120.0, 0.0), h); g.x = g.x[:1] * 0.0
    L = campo_leva(g)[0]
    out = None
    for k in range(13):
        y, z = frena(G.y, G.z, -FRENO_CORSA * k / 12)                        # dove stava il punto prima della frenata
        y, z = np.broadcast_arrays(y, z)
        v = map_coordinates(L, [((y - g.o[1]) / h).ravel(), ((z - g.o[2]) / h).ravel()], order=1, mode='nearest').reshape(y.shape)
        out = v if out is None else np.minimum(out, v)
    return (out - gioco).astype(np.float32)


def fai_base():
    G = Griglia((-84.0, -10.0, PB - 1.6), (68.0, 128.0, PZ + 22.0), passo(0.45))
    # telaio: un anello di bracci tondi fra i quattro mozzi, il nucleo sotto il siluro e un braccio verso l'ammortizzatore
    F = FORI_TAVOLO; (x0, y0), (x1, y1) = F[0], F[3]
    nucleo = _poly2(G.x, G.y, quadrello(-66.0, 36.0, 37.0, 71.0, 3.4, 96))
    def braccio(a, b, r_):
        ex, ey = b[0] - a[0], b[1] - a[1]; L2 = ex * ex + ey * ey
        t_ = np.clip(((G.x - a[0]) * ex + (G.y - a[1]) * ey) / L2, 0, 1)
        return np.sqrt((G.x - a[0] - t_ * ex) ** 2 + (G.y - a[1] - t_ * ey) ** 2) - r_
    e = nucleo
    for a, b in (((x0, y0), (x1, y0)), ((x0, y1), (x1, y1)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, y1)), ((x1, y1), (31.0, FA[1] - 2.0))):
        e = smin(e, braccio(a, b, 7.0), 4.0)
    e = smin(e, np.sqrt((G.x - 31.0) ** 2 + (G.y - FA[1] + 2.0) ** 2) - 11.0, 8.0)
    d = smax(e, G.z - (PB + H_TELAIO), 5.0)                                                    # il telaio
    for v in F:                                                                                # i mozzi delle viti
        d = smin(d, cilindro(G, 'Z', v, R_MOZZO, PB - 5.0, PB + H_MOZZO, 4.0), 7.0)
    d = smin(d, ellissoide(G, (-8.0, PY - 1.0, PB), (50.0, 22.0, 33.0)), 14.0)              # la schiena
    # culla del pad, a vulcano: 5 mm di parete attorno al pad, poi si allarga a zampa d'elefante fino al telaio
    culla = prisma(G, _env(14.5, 30.5, PAD_T), 'X', -PAD_HW - 5.0, PAD_HW + 5.0) - 5.0
    zt, yc = PZ - 10.0, 47.0
    s_ = np.clip((zt - G.z) / (zt - PB), 0.0, 1.0) ** 2                                        # 0 in cima, 1 sul piano: svasa in basso
    ax, ay = 18.0 + 10.0 * s_, 22.0 + 10.0 * s_
    vulcano = smax((np.sqrt((G.x / ax) ** 2 + ((G.y - yc) / ay) ** 2) - 1.0) * np.minimum(ax, ay), G.z - zt, 4.0)
    d = smin(d, smin(culla, vulcano, 8.0), 10.0); del culla, vulcano, s_, ax, ay
    sil = fuso(G, 'X', (PY, PZ), SIL_FRENO, -79.5, X_TESTA, 2.5, 4.0)                                 # il siluro del perno
    sil = smax(sil, (POT_F_MOUNT - G.x - curva(VISIERA, PY - G.y)) / 1.12, 2.5)                    # cappuccio: davanti escono i terminali
    d = smin(d, sil, 18.0); del sil
    d = smin(d, capsula(G, (-64.0, PY, PB + 2.0), (-60.0, PY, PZ - 8.0), 12.0, 7.0), 16.0)         # il suo piede a sinistra
    # attacco dell'ammortizzatore: una pinna piccola che sale dal sasso
    d = smin(d, prisma(G, _hull(_circ(FA[1:], 9.2, 48) + [(PY + 26.0, PB), (FA[1] + 10.0, PB)]), 'X', 22.6, 39.0, 4.0), 11.0)
    # scie: ammortizzatore lungo la corsa, leva, giunto
    for k in range(5):
        f = frena(FE0[1], FE0[2], FRENO_CORSA * k / 4)
        d = sottrai(d, scia(G, FA, (FE0[0], *f), 9.9, 21.0, 90.0, 3.0), 3.0)
        d = sottrai(d, scia(G, FA, (FE0[0], *f), 7.6, 5.6, 40.0, 1.0), 1.0)
        c = (FA[0], *attorno(FA[1:], FE0[1:], 3.0 * (k + 1)))                                       # l'occhiello entra dall'alto, girando
        d = sottrai(d, scia(G, c, FE0, 7.6, 5.6, 40.0, 1.0), 1.0)                                   # attorno a quello gia' avvitato sulla leva
    d = smax(d, -np.maximum(spazzata(G), np.abs(G.x) - FRE_BRG), 3.0)
    d = sottrai(d, np.maximum(prisma(G, quadrello(PAR_F[1], -33.0, PY - 12.6, PY + 12.6, 7.0), 'Z', PZ, 0.0), PZ - G.z), 3.0)
    d = sottrai(d, prisma(G, goccia((-55.0, PZ - 0.8), 3.4, (-44.0, PZ - 2.6), 1.2), 'Y', 0.0, 130.0), 1.6)
    d = sottrai(d, cilindro(G, 'X', (PY, PZ), GUSCIO, -100.0, POT_F_MOUNT), 0.8)
    d = sottrai(d, prisma(G, quadrello(PY + 3.0, PY + 45.0, PZ - 10.5, PZ + 10.5, 9.0), 'X', -100.0, POT_F_MOUNT - 0.4, 1.0), 2.0)   # basetta con i terminali
    d = sottrai(d, cilindro(G, 'X', (PY, PZ), 15.8, X_TESTA, 70.0), 3.0)                           # attorno alla testa passa la chiave da 13
    d = smax(liscia(d), PB - G.z, 1.4)
    o = chiudi('Base', G, d, 'Base', C_BASE); del d, e
    fa, V = FA[1:], FORI_TAVOLO
    apply_bool(o, [cyl('X', (PY, PZ), 15.5, -FRE_BRG + 0.01, FRE_BRG - 0.01, 96), prism(_env(14.5, 30.5, PAD_T), 'X', -PAD_HW - 0.15, PAD_HW + 0.15),
                   cyl('X', (PY, PZ), SEAT / 2, FRE_BRG - 0.5, FRE_BRG + 7.0, 96), cyl('X', (PY, PZ), SEAT / 2, -FRE_BRG - 7.0, -FRE_BRG + 0.5, 96),
                   cyl('X', (PY, PZ), SPALLA, -FRE_BRG - 12, FRE_BRG + 30, 64), cyl('X', (PY, PZ), R_CHIAVE, PAR_F[1], -33.0, 96),
                   cyl('X', (PY, PZ), (7 + TOL) / 2, -68.6, -60.6, 32), cyl('X', (PY, PZ), GUSCIO, -100.0, POT_F_MOUNT, 64),
                   box(POT_F_MOUNT - 1, POT_F_MOUNT + 2.2, PY - 1.7, PY + 1.7, PZ + 6.0, PZ + 9.7),                                 # dentino del potenziometro
                   box(POT_F_MOUNT - 1, POT_F_MOUNT + 2.2, PY - 1.7, PY + 1.7, PZ - 9.7, PZ - 6.0),
                   prism(soften(fan(fa, 0.0, 24, 80, 175), 2.0), 'X', FA[0] - SLOT, FA[0] + SLOT),
                   prism(soften(fan(fa, 5.9, 24, 80, 175), 2.0), 'X', FA[0] - 4.2, FA[0] + 4.2),
                   *[prism(p_, 'X', FA[0] - SLOT, FA[0] + SLOT) for p_ in altalena(fa, FE0[1:], R_OT, 14.0) + [svaso(fa, R_OT, 44.0)]],
                   cyl('X', fa, (3 + TOL) / 2, 18.0, 48.0, 16), cyl('X', fa, 3.4, 5.0, 22.8, 24), cyl('X', fa, 5.9 / math.sqrt(3), 34.0, 60.0, 6)]
               + [cyl('Z', v, (6 + TOL) / 2, PB - 3, PB + 40, 32) for v in V]                                      # viti M6 da sotto
               + [cone('Z', v, (6 + TOL) / 2 + 0.8, (6 + TOL) / 2, PB - 0.01, PB + 0.8, 32) for v in V]           # invito: niente orlo del primo strato
               + [cyl('Z', v, DADO_M6 / math.sqrt(3), PB + SOTTO_DADO, PB + 60, 6) for v in V], 'DIFFERENCE', 'MANIFOLD')  # dadi M6, dall'alto
    o['stampa'] = [0.0, 0.0, -1.0]
    return o


# ================================================================== 3. ATTACCO RAPIDO
# coda di rondine conica (mm): y di punta (verso il palmo), radice e faccia delle labbra; profilo a lapide nel piano XZ
CR_Y = (-20.5, -13.5, -10.0)
CR_Z0, CR_ZC, CR_A = -17.0, 3.6, math.tan(math.radians(4.0))     # fondo, quota dove inizia l'arco, conicita' per lato
CR_W, CR_H, CR_N = (10.2, 15.2), 9.9, 2.6                        # mezza larghezza di radice e punta, altezza ed esponente dell'arco
CR_G, CR_GD, CR_GT = 0.46, 0.375, 0.25                           # gioco in X (0.375 sui fianchi inclinati, la regola dei +0.75), dietro, in cima
PARETE = 6.6                                                     # parete della manopola dietro la punta: ci sta il dado M3 del grano
LING_X, LING_T, LING_F = (-12.4, -2.4), 2.0, 1.6                 # linguetta sulla meta' sinistra: larghezza, spessore, fessure
SCATTO_Z, SCATTO_H, SCATTO_P = -11.5, 2.1, 0.194                 # gola: faccia d'arresto, altezza del dente, pendenza (11 gradi)
BLOCCO = (6.6, -10.5)                                            # grano M3x5 (x, z) nella meta' destra, rigida: spinge il maschio contro i fianchi
DADO_G = 4.2                                                     # profondita' della tasca del suo dado M3 (anche autobloccante)
BOCCA_Z = -20.9                                                  # fondo della sede, a filo del bordo del ricciolo


def lapide(w, h, z0, n=48, tondo=0.0):
    """Profilo a lapide: lati conici, arco a superellisse in cima; tondo = raggio degli angoli in basso."""
    L = lambda z: w + (CR_ZC - z) * CR_A
    s = lambda v: math.copysign(abs(v) ** (2 / CR_N), v)
    arco = [(AX + w * s(math.cos(t)), CR_ZC + h * abs(s(math.sin(t)))) for t in np.linspace(0, math.pi, n)]
    ang = [-math.pi / 2 + math.pi / 2 * k / 6 for k in range(7)] if tondo else [0.0]
    dx = [(AX + L(z0 + tondo) - tondo + tondo * math.cos(a), z0 + tondo + tondo * math.sin(a)) for a in ang]
    return dx + arco + [(2 * AX - x, z) for x, z in reversed(dx)]


def sede_campo(g, agio):
    """La sede della coda di rondine come campo: serve solo a raccordare i bordi, le facce esatte le taglia femmina()."""
    w = curva([(-40.0, CR_W[1]), (CR_Y[0] + 0.7, CR_W[1]), (CR_Y[1], CR_W[0]), (5.0, CR_W[0])], g.y) + CR_G - agio
    h = CR_H + CR_GT - agio
    X, zz = np.abs(g.x - AX), g.z - CR_ZC
    rho = ((X / w) ** CR_N + (np.maximum(zz, 0) / h) ** CR_N) ** (1.0 / CR_N)
    alto = np.sqrt(X * X + zz * zz) * (1.0 - 1.0 / np.maximum(rho, 1e-4))
    return np.maximum(np.where(zz < 0, X - w + zz * CR_A, alto), (CR_Y[0] - CR_GD + agio) - g.y).astype(np.float32)


def pila(anelli):
    """Solido da poligoni (x, z) con lo stesso numero di vertici alle quote y: [(y, poligono)]."""
    bm = bmesh.new(); R = [[bm.verts.new(Vector((x, y, z)) * MM) for x, z in p] for y, p in anelli]
    bm.faces.new(R[0]); bm.faces.new(R[-1])
    for a_, b_ in zip(R, R[1:]):
        for i in range(len(a_)):
            j = (i + 1) % len(a_); bm.faces.new((a_[i], a_[j], b_[j], b_[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def maschio():
    L = lambda w, h: lapide(w, h, CR_Z0, tondo=4.5)
    return pila([(CR_Y[0], L(CR_W[1] - 0.7, CR_H - 0.7)), (CR_Y[0] + 0.7, L(CR_W[1], CR_H)), (CR_Y[1], L(CR_W[0], CR_H)), (CR_Y[2] + 0.4, L(CR_W[0], CR_H))])


def femmina():
    L = lambda w: lapide(w + CR_G, CR_H + CR_GT, -60.0)
    return pila([(CR_Y[0] - CR_GD, L(CR_W[1])), (CR_Y[0] + 0.7, L(CR_W[1])), (CR_Y[1], L(CR_W[0])), (2.0, L(CR_W[0]))])


def fai_innesto():
    """Dalla coda di rondine il collo si apre a tromba fino a filo del naso del siluro; il braccio dell'ammortizzatore parte a
    freccia, a 45 gradi come nella v2, perche' li' davanti passano le dita."""
    G = Griglia((-22.0, -10.0, -20.0), (38.0, 38.0, 26.0), passo(0.3))
    gc = (GC[0], GC[2])
    zc, a, b, n = (curva(p, G.y) for p in (
        [(-12, -1.75), (-9.7, -1.75), (-5, -1.2), (-1, 0.6), (4, 3.4), (8, AZ), (30, AZ)],
        [(-12, 10.4), (-9.7, 10.4), (-6, 10.5), (-1, 10.9), (6, 10.6), (30, 10.6)],
        [(-12, 15.3), (-9.7, 15.3), (-5, 14.9), (-1, 13.7), (4, 11.6), (8, 10.6), (30, 10.6)],
        [(-12, 3.2), (-6, 2.8), (4, 2.0), (30, 2.0)]))
    X, Z = np.abs(G.x - AX), np.abs(G.z - zc)
    rho = ((X / a) ** n + (Z / b) ** n) ** (1.0 / n)
    d = np.sqrt(X * X + Z * Z) * (1.0 - 1.0 / np.maximum(rho, 1e-4))
    d = np.maximum(d, np.maximum(CR_Y[2] + 0.3 - G.y, G.y - 19.0))
    d = smin(d, fuso(G, 'Y', (AX, AZ), [(4, 10.5), (9, 10.7), (12, 12.0), (15, 14.8), (17.5, 16.5), (20.5, 16.8)], 5.0, 20.5, 0.0, 1.5), 3.0)
    braccio = prisma(G, _hull(_circ((AX, AZ), 9.6, 64) + _circ((gc[0], gc[1] + 1.5), 6.8, 48)), 'Y', -1.5, Y_VITE_C, 3.5)
    braccio = smax(braccio, (G.x - G.y - 8.2) / math.sqrt(2), 3.0)
    braccio = sottrai(braccio, np.maximum(31.6 - G.x, G.y - GC[1]), 1.5)                  # niente lama sulla punta della guancia davanti
    d = smin(d, braccio, 5.0)
    r = np.sqrt((G.x - AX) ** 2 + (G.z - AZ) ** 2)
    d = sottrai(d, smax(r - 22.0, 20.5 - G.y, 2.0), 4.0)                               # li' gira il naso della leva
    for a_ in (-90, -80, -70, -60, -50):                                                # l'ammortizzatore lungo la corsa del gas, visto dall'innesto
        q_ = (GC[0] + 50 * math.cos(math.radians(a_)), GC[1], GC[2] + 50 * math.sin(math.radians(a_)))
        d = sottrai(d, scia(G, GC, q_, 7.1, 5.4, 80.0, 1.0), 1.5)
    d = sottrai(d, np.maximum(G.z - GC[2] + 5.6, 20.9 - G.y), 1.5)                     # dietro, niente avanzi sotto l'occhiello
    d = np.minimum(d, cilindro(G, 'Y', (AX, AZ), 7.9, 15.0, SEAT_A[0] - 1.5, 0.8))   # collare verso il cuscinetto
    d = np.maximum(liscia(d), CR_Y[2] + 0.3 - G.y)
    o = chiudi('Innesto', G, d, 'Acceleratore', C_INN); del d
    dente = prism(soften(sector((AX, AZ), 5.0, R_LUG, LUG[0], LUG[1], 8), 1.0), 'Y', 18.5, Y_LUG)
    apply_bool(o, [maschio(), dente, cyl('Y', (AX, AZ), 6.0, SEAT_A[0] - 4.0, SEAT_A[0], 48)], 'UNION', 'MANIFOLD')
    y0, y1 = CR_Y[0] - 1.0, CR_Y[0] + SCATTO_H + 0.3
    fessura = [(gc[0] - 20.0, gc[1] - 18.0), (gc[0] - 20.0, gc[1] - 40.0), (60.0, gc[1] - 40.0), (60.0, gc[1] + 30.0), (gc[0] + 6.0, gc[1] + 30.0)] + \
              [(gc[0] + R_OT * math.cos(a_), gc[1] + R_OT * math.sin(a_)) for a_ in np.linspace(math.radians(75), math.radians(205), 26)]
    apply_bool(o, [cyl('Y', (AX, AZ), SEDE_AF / math.sqrt(3), CR_Y[0] - 1, TESTA_Y, 6),                          # testa della M8x100
                   cyl('Y', (AX, AZ), M8_HOLE, TESTA_Y - 0.5, SEAT_A[0] + 1, 48),
                   prism([(y0, SCATTO_Z + SCATTO_P), (y1, SCATTO_Z - SCATTO_P * (y1 - CR_Y[0])), (y1, SCATTO_Z - 3.9), (y0, SCATTO_Z - 3.9)],
                         'X', LING_X[0] - 0.6, LING_X[1] + 0.6),                                               # gola dello scatto
                   prism(fessura, 'Y', GC[1] - SLOT, GC[1] + SLOT),                                              # aperta sotto e a destra: di li' entra l'occhiello
                   cyl('Y', gc, 1.25, 8.0, GC[1], 16), cyl('Y', gc, (3 + TOL) / 2, GC[1], 45, 16)], 'DIFFERENCE', 'MANIFOLD')
    o['stampa'] = [0.0, -1.0, 0.0]
    return o


# ================================================================== 3b. GIUNTI fra le M8 e i potenziometri
def tornito(asse, c, prof, seg=48):
    """Solido di rivoluzione da un profilo [(quota, raggio)]; due raggi alla stessa quota = gradino."""
    bm = bmesh.new(); R = [[bm.verts.new(p) for p in _ring(asse, c, r, q, seg)] for q, r in prof]
    bm.faces.new(R[0]); bm.faces.new(R[-1])
    for a_, b_ in zip(R, R[1:]):
        for i in range(seg):
            j = (i + 1) % seg; bm.faces.new((a_[i], a_[j], b_[j], b_[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def giunto(nome, asse, c, q, prof, dado, m8, alb, leva, grano, coll_, stampa):
    """Manicotto della v2 (stesse quote: foro della M8, dado incassato, foro dell'alberino) con tre aggiunte: sei fori da 4.2
    per tenerlo fermo con una brugola da 4 mentre si serra, sei posti per i grani M3 (ne bastano due, quelli che capitano in
    alto), punta sottile verso il potenziometro per far passare la chiave del dadino. Quote d in mm dalla faccia che tocca il
    cuscinetto, q(d) = quota nel mondo."""
    o = put(nome, tornito(asse, c, [(q(d), r) for d, r in prof]), coll_, C_INN)
    S = lambda d0, d1: sorted((q(d0), q(d1)))
    hw, centro = (13 + 0.4) / 2, (0, *c) if asse == 'X' else (c[0], 0, c[1])
    raggio = lambda d, r, g, s: rot_about(cyl('Z', (q(d), c[0]) if asse == 'X' else (c[0], q(d)), r, c[1], c[1] + 11, s), asse, centro, g)
    bocca = box(*S(*dado), c[0] - hw, c[0] + hw, c[1], c[1] + 11) if asse == 'X' else box(c[0] - hw, c[0] + hw, *S(*dado), c[1], c[1] + 11)
    apply_bool(o, [cyl(asse, c, M8_HOLE, *S(-1.0, m8), 48), cyl(asse, c, (13 + 0.4) / math.sqrt(3), *S(*dado), 6), bocca,
                   cyl(asse, c, (6 + TOL) / 2, *S(alb, prof[-1][0] + 1), 48)]
               + [raggio(leva, 2.1, 60 * k, 20) for k in range(6)] + [raggio(grano, 1.25, 60 * k, 16) for k in range(6)], 'DIFFERENCE', 'MANIFOLD')
    o['stampa'] = stampa


def fai_giunti():
    b = FRE_BRG + 7.0
    giunto('Fre_Giunto', 'X', (PY, PZ), lambda d: -b - d, [(0, 6.0), (1.0, 6.0), (5.0, 10.0), (26.6, 10.0), (26.6, 5.0), (28.6, 5.0)],
           (4.0, 12.2), 20.0, 19.5, 16.4, 24.1, 'Freno', [1.0, 0.0, 0.0])
    giunto('Acc_Giunto', 'Y', (AX, AZ), lambda d: SEAT_B[1] + d, [(0, 6.0), (0.3, 6.0), (2.3, 10.0), (27.0, 10.0), (27.0, 5.0), (29.0, 5.0)],
           (2.0, 10.2), 21.3, 21.0, 15.8, 24.2, 'Acceleratore', [0.0, -1.0, 0.0])


def potenziometro(nome, o, s, t):
    """WH148 B10K dalla scheda tecnica: piastra 17, corpo 16.3 x 9.2, boccola M7 x 6.2, alberino 6 x 15, dentino antirotazione
    largo 2.8 che sporge 1.9 a 7.8 mm dal centro, basetta da 15 con i terminali fino a 16.5 mm. o = centro della faccia
    d'appoggio, s = verso dell'alberino, t = verso dei terminali. Stessa posizione della v2, dadino (2) e rondella (0.5) compresi."""
    s, t = Vector(s), Vector(t); y = -t; M = Matrix((y.cross(s), y, s)).transposed().to_4x4(); M.translation = Vector(o) * MM
    pezzi = {'_Potenziometro': merge(cyl('Z', (0, 0), 3.0, -0.5, POT_SH, 32), cyl('Z', (0, 0), 3.5, -0.4, POT_FIL, 32), cyl('Z', (0, 0), 8.5, -1.5, 0.0, 64),
                                     cyl('Z', (0, 0), 8.15, -9.2, -1.4, 64), box(-8.4, -7.2, -1.4, 1.4, -0.5, 1.9), box(-7.5, 7.5, -12.5, 0.0, -3.7, -2.1),
                                     *[box(k - 0.5, k + 0.5, -16.5, -11.5, -3.8, -3.3) for k in (-5, 0, 5)]),
             '_DadoPot': merge(tube('Z', (0, 0), 6.0, 3.6, PAR_T, PAR_T + 0.5, 48), hexnut('Z', (0, 0), 10, 3.6, PAR_T + 0.5, PAR_T + 2.5))}
    for k, bm in pezzi.items():
        v = D.objects[nome + k]; par, dove = v.parent, v.users_collection[0].name
        bmesh.ops.transform(bm, matrix=M, verts=bm.verts); put(nome + k, bm, dove, C_ACQ, True)
        if par:
            parent_keep(D.objects[nome + k], par)


# ================================================================== 4. MANOPOLA
# superficie della mano, posizione e anello del pollice: la parte parametrica di manopola_v2.py (stessa presa)
_src = open(os.path.join(QUI, 'manopola_v2.py')).read()
exec(_src[:_src.index('# ------------------------------------------------------------------ campi 2D (raster fini)')])

T_CENTRO, T_BORDO3 = 4.8, 8.6             # lamina: spessore al centro e nel bordo arrotolato (cresce solo verso l'interno)
R_AN, R_TUBO = 18.9, 5.0                  # anelli dei pulsanti: raggio medio e raggio del toro
R_POLL = 5.6                              # corno del pollice


def fai_manopola():
    G = Griglia((-72.0, -90.0, -25.0), (92.0, 10.0, 72.0), passo(0.4))         # a destra fino a 92: ci sta l'anello del mignolo girato
    yl, XLI, HLI = CR_Y[0] - CR_GD, sum(LING_X) / 2, (LING_X[1] - LING_X[0]) / 2
    # ---- campi 2D: profilo della mano (y, z), contorno sulla lamina distesa (x, s), onda (y, z), pollice (u, v)
    pyz = [(p.x + MAN_DY, p.y) for p in _prof]
    R0 = Vector(pyz[0]); tg = (Vector(pyz[8]) - Vector(pyz[0])).normalized()
    XW = SP_XIN + 2.6                                                               # piano medio dell'onda (coordinate della mano)
    RP = Raster((-80.0, -40.0), (30.0, 40.0), 0.2); DN, SS = RP.curva(pyz, 30.0)
    s1 = np.linspace(0.0, MAN_L, 160); u1 = s1 / MAN_L
    xl = -61.0 + 20.0 * np.abs(2 * u1 - 1) ** 3.0                                    # sinistra: bordo a foglia
    xr = XW + 1.5 - 18.0 * np.clip((u1 - 0.6) / 0.4, 0, 1) ** 2.2 - 2.5 * np.clip(1 - u1 / 0.2, 0, 1) ** 2   # destra: nel piano dell'onda
    RO = Raster((-75.0, -30.0), (75.0, MAN_L + 30.0), 0.25)
    EO = RO.poligono(soften(list(zip(xl, s1)) + list(zip(xr[::-1], s1[::-1])), 9.0))
    # onda: il bordo arrotolato si stacca dal ricciolo, sale e diventa l'anello del mignolo; un tirante in basso e una vela
    # piena in mezzo chiudono la forma
    xo = lambda y: 55.6 - 0.2865 * (y + 17.1)                                          # piano dell'onda, coordinate del mondo

    def orlo(s):
        """Centro del bordo arrotolato destro (mondo, mm) all'ascissa s lungo la faccia della mano."""
        P = np.array(pyz); L = np.linspace(0.0, MAN_L, len(P))
        p, q = (np.array([np.interp(s + e, L, P[:, i]) for i in (0, 1)]) for e in (-0.5, 0.5))
        g_ = (q - p) / np.linalg.norm(q - p); m = (p + q) / 2 - np.array([-g_[1], g_[0]]) * T_BORDO3 / 2
        return tuple(M_PAL @ (Vector((np.interp(s, s1, xr) - (T_BORDO3 / 2 - 2.5), m[0], m[1])) * MM) / MM)
    COSTOLA = [orlo(44.0), orlo(38.0), (xo(-13.5), -13.5, 12.8), (xo(-19.5), -19.5, 15.6), (xo(-27.5), -27.5, 20.0), (xo(-36.5), -36.5, 26.2),
               gira_b1_3((B1[0] + 1.0, -46.5, 34.4)), gira_b1_3((B1[0] + 1.2, -55.0, 40.5))]
    TIRANTE = [orlo(4.0), gira_b1_3((B1[0] - 0.6, -45.0, 1.4)), gira_b1_3((B1[0] + 1.2, -53.5, 5.8))]
    vela = [q[1:] for q in COSTOLA[:-1]] + [(-50.0, 30.0), (-50.0, 10.0)] + [q[1:] for q in TIRANTE[::-1]] + [orlo(s)[1:] for s in (8.0, 14.0, 20.0, 26.0, 32.0)]
    RW = Raster((-70.0, -30.0), (10.0, 60.0), 0.2); EW = RW.poligono(vela)
    # corno del pollice: foro ovale della v2 con l'apertura a C
    a1 = math.radians(MAN_ROT_Z_V1)
    qx, qy = POL_XY_V1[0] - MAN_SPOST[0] - AX, POL_XY_V1[1] - MAN_SPOST[1]
    uc = AX + qx * math.cos(a1) + qy * math.sin(a1); vc = ((-qx * math.sin(a1) + qy * math.cos(a1)) - R0.x) / tg.x
    psi = math.atan2(math.sin(math.radians(POL_REL)) / tg.x, math.cos(math.radians(POL_REL)))
    el = lambda a, b, n=96: [(uc + a * math.cos(t) * math.cos(psi) - b * math.sin(t) * math.sin(psi),
                              vc + a * math.cos(t) * math.sin(psi) + b * math.sin(t) * math.cos(psi)) for t in (2 * math.pi * k / n for k in range(n))]
    RT = Raster((-85.0, -75.0), (30.0, 35.0), 0.2)
    fessura = [(uc - POL_C / 2, vc - 70.0), (uc + POL_C / 2, vc - 70.0), (uc + POL_C / 2, vc), (uc - POL_C / 2, vc)]
    EH = smin(RT.poligono(el(MAN_POLLICE[0] / 2, MAN_POLLICE[1] / 2)), RT.poligono(fessura), 3.0)        # (+ fuori dal foro)
    Mi = [[M_PAL_INV[i][j] for j in range(4)] for i in range(2)]
    d = np.empty(G.n, dtype=np.float32)
    for i in range(0, G.n[0], 24):
        g = SimpleNamespace(x=G.x[i:i + 24], y=G.y, z=G.z, h=G.h); g.ax = lambda a, g=g: {'X': g.x, 'Y': g.y, 'Z': g.z}[a]
        XL = Mi[0][0] * g.x + Mi[0][1] * g.y + Mi[0][3] / MM; YL = Mi[1][0] * g.x + Mi[1][1] * g.y + Mi[1][3] / MM
        # lamina: faccia della mano della v2 (con la sua bombatura), bordo arrotolato verso l'interno
        dn, s = RP.leggi(DN, YL, g.z), RP.leggi(SS, YL, g.z); e2 = RO.leggi(EO, XL, s)
        sc = np.clip(s, 0.0, MAN_L); x0, x1 = np.interp(sc, s1, xl), np.interp(sc, s1, xr)
        u = np.clip((XL - x0) / (x1 - x0) * 2 - 1, -1, 1)
        bomb = MAN_BOMBA * np.clip(sc / 30, 0, 1) * np.clip((MAN_L - 25 - sc) / 15, 0, 1) * (1 - u * u)
        w = np.clip(1 + e2 / 13.0, 0, 1); t = T_CENTRO + (T_BORDO3 - T_CENTRO) * w * w * (3 - 2 * w)
        m = np.sqrt(np.maximum(e2 + t / 2 - 2.5, 0) ** 2 + (dn - bomb + t / 2) ** 2) - t / 2
        # nocciolo dell'attacco, nascosto nel cavo: davanti si smussa in alto, in basso e a sinistra (il ricciolo e' girato di
        # 16 gradi); dietro la cresta non supera mai la faccia della mano
        no = prisma(g, lapide(CR_W[1] + 4.4, CR_H + CR_GT + 2.5, BOCCA_Z, tondo=4.5), 'Y', CR_Y[0] - PARETE, CR_Y[2], 5.0)
        for ny, nx, nz, p0 in ((0.85, 0.0, 0.526, (0.0, 5.0)), (0.811, 0.0, -0.586, (0.0, -12.0)), (0.848, -0.53, 0.0, (-11.0, 0.0))):
            no = smax(no, (g.y - CR_Y[2]) * ny + (g.x - p0[0]) * nx + (g.z - p0[1]) * nz, 4.0)
        m = np.maximum(smin(m, no, 9.0), dn - bomb - curva([(-40.0, 0.0), (-22.0, 0.0), (-19.0, 1.0), (-16.0, 4.5), (-12.0, 9.0), (10.0, 12.0)], g.y)
                       - curva([(-30.0, 14.0), (-5.0, 14.0), (6.0, 0.0), (80.0, 0.0)], g.z))
        # pollice
        V = (YL - R0.x) * tg.x + (g.z - R0.y) * tg.y; W = -(YL - R0.x) * tg.y + (g.z - R0.y) * tg.x
        eh = RT.leggi(EH, XL, V)
        rr = R_POLL * np.clip(1 - (np.clip((vc - 5.0) - V, 0, None) / 12.0) ** 2.6, 0, 1) ** (1 / 2.6)
        m = smin(m, np.sqrt((eh - R_POLL) ** 2 + (W + R_POLL) ** 2) - rr, 11.0)
        m = smax(m, -eh, 2.5)
        # onda e anelli
        ve = np.sqrt(np.maximum(RW.leggi(EW, g.y, g.z) + 1.0, 0) ** 2 + (g.x - np.minimum(xo(g.y), b1_piano_x(g.y))) ** 2) - 2.8
        co = np.minimum(tubo(g, COSTOLA, [(0, 3.4), (.2, 4.2), (.6, 5.1), (1, 5.4)]), tubo(g, TIRANTE, [(0, 3.6), (.5, 4.4), (1, 5.0)]))
        m = smin(m, smin(ve, co, 5.0), 7.0)
        lx, ly = gira_b1(g.x, g.y, -1)                                                    # riferimento del pulsante dritto
        an1 = np.sqrt((np.sqrt((ly - B1[1]) ** 2 + (g.z - B1[2]) ** 2) - R_AN) ** 2 + (lx - B1[0] - 1.2) ** 2) - R_TUBO; del lx, ly
        an2 = np.sqrt((np.sqrt((g.x - B2[0]) ** 2 + (g.y - B2[1]) ** 2) - R_AN) ** 2 + (g.z - B2[2] - 1.2) ** 2) - R_TUBO
        ponte = tubo(g, [gira_b1_3((B1[0] + 1.2, -60.5, 38.0)), gira_b1_3((B1[0] + 1.6, -61.2, 47.0)), (59.5, -62.0, 57.0), (53.0, -62.5, 62.3), (45.0, -62.7, 63.2)],
                     [(0, 6.0), (.35, 6.6), (.65, 6.4), (1, 5.0)])
        m = smin(m, smin(smin(an1, ponte, 13.0), an2, 13.0), 10.0)
        # sede della coda di rondine, bordi della bocca raccordati
        m = sottrai(m, sede_campo(g, 0.3), 2.2)
        # linguetta: una tasca passante dietro, poi la lamella appesa in alto, con la presa per il dito; a destra la parete resta piena
        m = sottrai(m, _estrudi(np.maximum(np.abs(g.x - XLI) - HLI - LING_F, g.z - 9.5), g.y, -36.0, CR_Y[0] + 1.0, 1.0), 1.5)
        m = sottrai(m, ellissoide(g, (XLI, -31.0, BOCCA_Z - 1.0), (HLI + 5.5, 9.0, 7.0)), 3.0)
        li = _estrudi(np.maximum(np.abs(g.x - XLI) - HLI, np.abs(g.z + 5.9) - 17.4), g.y, yl - LING_T, yl, 0.7)
        li = smin(li, capsula(g, (XLI - HLI + 2.2, yl - 3.4, -21.4), (XLI + HLI - 2.2, yl - 3.4, -21.4), 2.0), 3.0)
        d[i:i + 24] = smin(m, li, 1.2)
    # lucidatura: piu' forte lontano dall'attacco, dove non ci sono facce da tenere precise
    q = np.maximum(np.maximum(np.abs(G.x) - 18.0, np.abs(G.y + 17.0) - 9.0), np.abs(G.z + 4.0) - 19.0)
    w = np.clip((q - 1.0) / 6.0, 0.0, 1.0); d = (1.0 - w) * liscia(d) + w * liscia(d, 1.5 / G.h); del q, w
    o = chiudi('Manopola', G, d, 'Acceleratore', C_MAN); del d
    apply_bool(o, [femmina()], 'DIFFERENCE', 'MANIFOLD')
    zt = SCATTO_Z - 0.25
    apply_bool(o, [prism([(yl - 0.6, zt), (yl, zt), (yl + SCATTO_H, zt - SCATTO_P * SCATTO_H), (yl + SCATTO_H, zt - 1.2), (yl, zt - 3.2), (yl - 0.6, zt - 3.2)],
                         'X', LING_X[0] + 0.3, LING_X[1] - 0.3)], 'UNION', 'MANIFOLD')          # dente dello scatto
    apply_bool(o, [gira_b1_bm(cyl('X', B1[1:], BTN_HOLE / 2, B1[0] - 20, B1[0] + 20, 96)), cyl('Z', B2[:2], BTN_HOLE / 2, B2[2] - 12, B2[2] + 12, 96),
                   gira_b1_bm(cyl('X', B1[1:], SP_INC, B1[0] - 20, B1[0], 96)), gira_b1_bm(cyl('X', B1[1:], SP_INC, B1[0] + 3.0, B1[0] + 20, 96)),  # pannello da 3 mm
                   cyl('Z', B2[:2], SP_INC, B2[2] - 12, B2[2], 96), cyl('Z', B2[:2], SP_INC, B2[2] + 3.0, B2[2] + 12, 96),
                   cyl('Y', BLOCCO, (3 + TOL) / 2, -40.0, CR_Y[0] + 3.0, 24),                                              # grano di blocco
                   cyl('Y', BLOCCO, 5.9 / math.sqrt(3), yl - DADO_G, yl + 1.0, 6),                                         # suo dado, dalla sede
                   cone('Y', BLOCCO, 3.2, 1.8, CR_Y[0] - PARETE - 0.6, CR_Y[0] - PARETE + 0.8, 24)], 'DIFFERENCE', 'MANIFOLD')
    # poggia su tre punti, tutti entro 0,4 mm dal piatto: bordo basso della presa e due punti dell'anello del mignolo; il
    # baricentro cade dentro i tre appoggi. Dal 18/12 (pulsante girato di 37 gradi): il vecchio [0.6582, 0.5453, 0.5191]
    # toccava solo l'anello. Cambiare con cautela: con [0.66, 0.54, 0.52] un appoggio restava a 0,3 mm e partiva nel vuoto.
    o['stampa'] = [0.9108, 0.4118, -0.0303]
    return o


# ================================================================== montaggio
verifica_quote()
fre, acc = D.objects['Fre_Rotazione'], D.objects['Acc_Rotazione']
fre.rotation_euler = acc.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
for o in [o for o in D.objects if o.name.startswith('Rif_')]:
    D.objects.remove(o)
if D.collections.get('Riferimento_v1'):
    D.collections.remove(D.collections['Riferimento_v1'])
VIA = {'leva': ['Fre_Braccio', 'Acc_Supporto', 'Fre_AttaccoAmm', 'Acc_VitiSupporto', 'Fre_ViteAttacco'], 'innesto': ['Acc_Mozzo', 'Acc_VitiManopola'],
       'manopola': ['Acc_Manopola', 'Acc_SquadraBottone', 'Acc_VitiSquadra'], 'base': ['Base_Telaio']}
fatti = {}
for p in [p for p in PEZZI if p != 'giunti']:
    fatti[p] = {'leva': fai_leva, 'innesto': fai_innesto, 'manopola': fai_manopola, 'base': fai_base}[p]()
if 'leva' in fatti or 'innesto' in fatti:
    for n in ('_Corpo', '_Stelo', '_Molla'):
        remove('Acc_Amm' + n); remove('Fre_Amm' + n)
for p in fatti:
    for n in VIA[p]:
        remove(n)
if 'innesto' in fatti:
    _yl = CR_Y[0] - CR_GD - DADO_G
    put('Acc_GranoManopola', merge(cyl('Y', BLOCCO, 1.5, CR_Y[0] - 5.0, CR_Y[0], 16), hexnut('Y', BLOCCO, 5.5, 1.5, _yl, _yl + 2.4)), 'Acceleratore', C_ACQ, True)
    put('Acc_ViteAmmC', merge(cyl('Y', (GC[0], GC[2]), 1.5, Y_VITE_C - 16, Y_VITE_C, 12),                                        # M3x16
                              cyl('Y', (GC[0], GC[2]), 2.75, Y_VITE_C, Y_VITE_C + 3.0, 16)), 'Acceleratore', C_ACQ, True)
if 'giunti' in PEZZI:
    fai_giunti()
potenziometro('Fre', (POT_F_MOUNT, PY, PZ), (1, 0, 0), (0, 1, 0)); potenziometro('Acc', (AX, POT_A_MOUNT, AZ), (0, -1, 0), (0, 0, -1))
if 'innesto' in fatti:
    _v = D.objects['Acc_Vite']; _v.data.transform(Matrix.Translation(_v.matrix_world.to_3x3().inverted() @ Vector((0, -AVANTI * MM, 0))))
if 'base' in fatti:
    put('Base_ViteAmm', merge(cyl('X', FA[1:], 1.5, 22.8, 38.8, 12), cyl('X', FA[1:], 2.75, 19.8, 22.8, 16), hexnut('X', FA[1:], 5.5, 1.5, 34.0, 36.4)), 'Base', C_ACQ, True)  # M3x16
for n in ('Fre_Distanziale', 'Acc_Distanziale'):
    D.objects[n].color = C_INN
if 'manopola' in fatti:                                                         # il pulsante del mignolo segue il suo anello
    _b = D.objects['Acc_Bottone1']
    _w2l = _b.matrix_world.inverted()
    _b.data.transform(_w2l @ Matrix.Translation((B1_PERNO[0] * MM, B1_PERNO[1] * MM, 0)) @ Matrix.Rotation(math.radians(B1_GIRO), 4, 'Z')
                      @ Matrix.Translation((-B1_PERNO[0] * MM, -B1_PERNO[1] * MM, 0)) @ _b.matrix_world)
    _b['giro_z'], _b['perno'] = B1_GIRO, list(B1_PERNO)
for n, par in (('Manopola', acc), ('Innesto', acc), ('Acc_GranoManopola', acc), ('Acc_ViteAmmC', acc), ('Leva', fre), ('Fre_Giunto', fre), ('Acc_Giunto', acc)):
    if D.objects.get(n) and D.objects[n].parent is None:
        parent_keep(D.objects[n], par)
bpy.context.view_layer.update()
if 'leva' in fatti or 'innesto' in fatti:
    _l = D.objects.get('Leva') or D.objects['Fre_AttaccoAmm']; _i = D.objects.get('Innesto') or D.objects['Acc_Mozzo']
    ammortizzatore('Fre_Amm', FE0, FA, (1, 0, 0), 'Freno', _l, None)
    ammortizzatore('Acc_Amm', GB, GC, (0, 1, 0), 'Acceleratore', _l, _i)
bpy.context.view_layer.update()
for o in fatti.values():
    o.data.shade_smooth(); o.data.set_sharp_from_angle(angle=math.radians(32))
    mt = D.materials.get('v3_' + o.name) or D.materials.new('v3_' + o.name); mt.diffuse_color = o.color
    b_ = next(x for x in mt.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
    b_.inputs['Base Color'].default_value = o.color; b_.inputs['Roughness'].default_value = 0.3
    o.data.materials.clear(); o.data.materials.append(mt)
    bm = bm_of(o); print(f'  {o.name:10s} {bm.calc_volume() * 1e6:6.1f} cm3'); bm.free()
D.orphans_purge(do_recursive=True)
print(f'v3 generato in {time.time() - _t0:.0f} s')
if 'salva' in _opz:
    bpy.ops.wm.save_as_mainfile(filepath=_opz['salva'] or os.path.join(os.path.dirname(QUI), 'asnuovagen_v3.blend'), compress=True)
