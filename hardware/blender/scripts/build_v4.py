"""Progetto v4: la leva v3 con i fili nascosti dentro i pezzi.

    blender -b hardware/blender/asnuovagen_v2.blend --python hardware/blender/scripts/build_v4.py -- salva

Esegue build_v3.py (stessa meccanica, stessi pezzi, stesse opzioni h= e pezzi=) e aggiunge il percorso dei fili. Salva
asnuovagen_v4.blend accanto agli altri: v2 e v3 non vengono toccate.

Tutti i tunnel sono chiusi e tondi: i fili si infilano con un filo guida. Nessun pezzo in piu' da stampare.

  Manopola  dal pulsante sul dorso il tunnel scende nel ponte fino all'anello del mignolo (li' entra il suo pulsante),
            poi lungo la costola e il ricciolo esce sotto il nocciolo, a destra della coda di rondine. 3 fili: i due
            segnali e la massa, che va da un pulsante all'altro dentro il ponte.
  Innesto   sotto il collo una pinna con la tasca del connettore Dupont a 3 poli (femmina dalla manopola, maschio sui
            fili lunghi): la manopola si stacca come prima, si sfila il connettore e si alza. Dalla tasca il tunnel esce
            dalla faccia dietro, 17 mm sotto l'asse del gas.
  Leva      asse del gas: i fili escono dall'innesto paralleli all'asse e arrivano a un punto fermo nella leva, 31 mm piu'
            indietro. Nella corsa del gas il tratto libero si piega appena, a S, in una camera piu' larga di lui: non
            striscia da nessuna parte. Poi lungo la pancia della trave fino al vano sotto il potenziometro del gas (li'
            entrano i suoi 3 fili) e giu' per la gamba dietro; escono dal fianco sinistro, accanto al perno del freno.
  Base      asse del freno, stessa idea: camera nella spalla sinistra, parallela al perno, lunga 33 mm. Poi il vano dei
            terminali del potenziometro del freno, chiuso dietro da una carena e aperto in testa: da li' escono i 9 fili,
            verso sinistra (il computer sta a sinistra della leva).
"""
import os, sys, json
QUI_V4 = os.path.dirname(os.path.abspath(__file__))
_SRC_V3 = open(os.path.join(QUI_V4, 'build_v3.py')).read()
_MONTAGGIO = _SRC_V3.index('# ================================================================== montaggio')
_SALVA = _SRC_V3.index("if 'salva' in _opz:")
exec(compile(_SRC_V3[:_MONTAGGIO], os.path.join(QUI_V4, 'build_v3.py'), 'exec'))

# ================================================================== 5. FILI
# Fili: jumper Dupont 26 AWG (diametro 1.4 mm) o filo in silicone 26-28 AWG. I tunnel sono larghi il fascio piu' il gioco
# per tirarli con il filo guida; attorno resta sempre CV_PARETE di plastica (due passate dell'ugello da 1).
CV_FILO = 1.4
CV_PARETE, CV_PARETE_B = 2.2, 2.5
CV_R2, CV_R3, CV_R6 = 1.8, 2.1, 2.9                      # raggio dei tunnel per 2, 3 e 6 fili
CV_FASCIO3, CV_FASCIO6 = 1.5, 2.15                       # raggio del fascio nei tratti liberi dei giunti
CV_GIOCO = 1.3                                           # nei tratti liberi: aria attorno al fascio, in ogni posizione
CV_SVASO = 0.8                                           # bocche dei tunnel: svasate di tanto sul raggio, per infilare

# --- manopola (si muove con il gas): tracciati sul campo della v3 dove c'e' piu' materiale, lontano dagli incassi
#     delle ghiere (raggio 18 attorno ai pulsanti). Il tronco va dalla bocca sotto la manopola, su per la costola, fino in
#     cima all'anello del mignolo e li' curva (R 5) per uscire sul retro del pulsante: e' la bocca da cui si lavora. Il ramo
#     del pulsante sul dorso entra nel tronco 3 mm prima di quella bocca (J1) quasi parallelo, una Y e non una T: un filo
#     guida spinto dalla bocca del dorso piega di circa 35 gradi e ne esce da solo; uno spinto dal basso tira dritto,
#     perche' il ramo del dorso gli resta 145 gradi alle spalle.
CV_MAN_TRONCO = [(77.13, -53.48, 45.3), (75.35, -54.44, 45.3), (72.33, -54.59, 45.21), (68.27, -52.02, 44.02),        # bocca sul retro del mignolo
                 (62.5, -43.9, 37.1), (60.8, -39.0, 29.8), (59.7, -32.0, 22.8), (57.6, -24.8, 17.9), (55.2, -17.3, 13.5),
                 (52.5, -8.3, 10.3), (49.9, -3.2, 3.6), (45.9, -2.9, -4.4), (39.4, -5.8, -11.3), (31.9, -9.3, -14.7),
                 (26.0, -11.8, -15.8), (21.8, -12.6, -17.6), (19.0, -12.9, -20.0), (17.6, -13.0, -22.6)]          # bocca sotto, inclinata
CV_J1 = (73.76, -54.73, 45.29)                           # sul tronco, 3.5 mm prima della bocca del mignolo
CV_MAN_B2 = [CV_J1, (69.5, -56.48, 47.6), (66.6, -59.3, 50.1), (61.0, -60.0, 55.8), (55.5, -60.6, 61.6), (52.2, -62.4, 65.6), (51.5, -62.6, 69.0)]
CV_R_MIGNOLO = 2.4                                       # ultimi 6 mm del tronco: ci passano anche la massa per il dorso e l'ansa

# --- innesto (si muove con il gas): tasca del connettore e tunnel fino alla faccia dietro
CV_RG, CV_TG = 17.0, -90.0                               # uscita dall'innesto: raggio dall'asse del gas e angolo (da +X verso +Z)
CV_TG_F = -110.0                                         # punto fermo nella leva: a meta' della corsa del gas (0..40)
CV_E_G = (AX + CV_RG * math.cos(math.radians(CV_TG)), 20.5, AZ + CV_RG * math.sin(math.radians(CV_TG)))
CV_F_G = (AX + CV_RG * math.cos(math.radians(CV_TG_F)), 52.0, AZ + CV_RG * math.sin(math.radians(CV_TG_F)))
# Tasca del connettore Dupont a 3 poli nella pinna sotto l'innesto, aperta sotto: femmina (14 mm, fili della manopola) davanti,
# maschio (2.5 mm + piedini saldati e guaina, 5 mm) dietro. Davanti sta sotto il fondo del maschio della coda di rondine
# (z -17): i fili della femmina escono in avanti nella sede aperta della manopola e hanno 10 mm per piegare in giu'. Sale di
# 12 gradi verso dietro, cosi' i fili lunghi arrivano dolci all'uscita sull'asse del gas.
CV_TASCA_A = (0.0, -10.5, -18.65)                       # centro della faccia davanti
CV_TASCA_ALFA = 12.0
CV_TASCA_DIM = (7.9, 21.5, 3.04)                        # larghezza (7.6 + 0.15 per lato: tiene per attrito), lunghezza, altezza
CV_TASCA_U = (0.0, math.cos(math.radians(CV_TASCA_ALFA)), math.sin(math.radians(CV_TASCA_ALFA)))
_ta, _tu = np.array(CV_TASCA_A), np.array(CV_TASCA_U)
CV_INN = [tuple(_ta + _tu * 19.5), tuple(_ta + _tu * 21.5), tuple(_ta + _tu * 23.5), (0.0, 16.0, -13.0), (0.0, 18.5, -12.75), CV_E_G,
          (0.0, 22.0, CV_E_G[2])]
CV_PINNA = ((-7.0, 0.8, -1.82), (7.0, 23.5, 12.0))      # nel riferimento della tasca: largo, lungo, alto

# --- leva (ferma per il gas, gira con il freno)
CV_TRAVE = [CV_F_G, (-5.4, 56.0, -11.9), (-3.5, 63.0, -12.3), (-1.2, 72.0, -12.6), (0.0, 82.0, -12.9), (0.0, 91.0, -13.8), (0.0, 97.5, -15.5)]
CV_VANO = ((-6.0, 96.5, -22.0), (6.0, 118.0, -12.5))     # sotto il potenziometro del gas: li' arrivano i suoi 3 fili
CV_RB, CV_FB = 21.5, 122.0                               # uscita dalla leva: raggio dal perno del freno, angolo da "giu'" verso +Y
CV_FB_F = 107.0                                          # punto fermo nella base: a meta' della frenata (0..30)
_eb = giu(CV_FB, CV_RB); _fb = giu(CV_FB_F, CV_RB)
CV_X_LEVA, CV_X_BASE = -21.8, -23.0                      # fianco sinistro della leva e faccia della spalla della base
CV_E_B = (CV_X_LEVA, _eb[0], _eb[1])
CV_F_B = (-55.0, _fb[0], _fb[1])
CV_GAMBA = [(0.0, 101.0, -21.5), (0.0, 99.6, -30.0), (-1.5, 96.0, -42.0), (-3.5, 89.8, -55.0), (-5.8, 82.0, -66.5), (-8.3, 77.0, -75.5),
            (-11.6, 73.9, -83.5), (-15.2, 72.3, -89.8), (-18.6, 71.85, -93.6), CV_E_B]

# --- base (ferma)
CV_BASE = [CV_F_B, (-58.5, 74.0, -99.8), (-62.0, 73.7, -99.6), (-65.5, 73.4, -99.4), (-69.0, 73.2, -99.3)]   # sopra i terminali
CV_VANO_T = (PY + 3.0, PY + 21.0)                        # vano dei terminali del freno: fino a 4.5 mm oltre le punte, poi la carena
CV_CARENA_Y = 80.0                                       # dietro della carena (il dado M6 a y 82 resta fuori)


def cv_densa(pts, passo=0.6):
    """Curva morbida per i punti, campionata ogni 'passo' mm (n x 3)."""
    P = np.array(pts, float); L = np.linalg.norm(np.diff(P, axis=0), axis=1).sum()
    return linea(P, max(int(L / passo), 8))


def cv_hermite(a, ta, b, tb, n=60):
    """Tratto libero di un fascio: cubica da a (direzione ta) a b (direzione tb), tangenti lunghe quanto il tratto."""
    a, b, ta, tb = (np.array(v, float) for v in (a, b, ta, tb)); L = np.linalg.norm(b - a)
    ta, tb = ta / np.linalg.norm(ta) * L, tb / np.linalg.norm(tb) * L
    t = np.linspace(0, 1, n)[:, None]; h1, h2, h3, h4 = 2 * t ** 3 - 3 * t ** 2 + 1, t ** 3 - 2 * t ** 2 + t, -2 * t ** 3 + 3 * t ** 2, t ** 3 - t ** 2
    return h1 * a + h2 * ta + h3 * b + h4 * tb


def cv_gas(P, gradi, vettore=False):
    """Punti (o direzioni) girati attorno all'asse del gas come la manopola (lato sinistro in su con gradi > 0)."""
    P = np.array(P, float).reshape(-1, 3); a = math.radians(gradi); c = (0.0 if vettore else AX, 0.0 if vettore else AZ)
    x, z = P[:, 0] - c[0], P[:, 2] - c[1]
    return np.stack([c[0] + x * math.cos(a) + z * math.sin(a), P[:, 1], c[1] - x * math.sin(a) + z * math.cos(a)], 1)


def cv_freno(P, gradi, vettore=False):
    """Punti (o direzioni) girati attorno al perno del freno come la leva (frenata di tot gradi)."""
    P = np.array(P, float).reshape(-1, 3); a = math.radians(gradi); c = (0.0, 0.0) if vettore else (PY, PZ)
    y, z = P[:, 1] - c[0], P[:, 2] - c[1]
    return np.stack([P[:, 0], c[0] + y * math.cos(a) + z * math.sin(a), c[1] - y * math.sin(a) + z * math.cos(a)], 1)


def cv_campata_gas(gradi):
    """Il fascio fra l'innesto (che gira) e il punto fermo nella leva, nel riferimento della leva."""
    t0 = np.array(CV_INN[-2]) - np.array(CV_INN[-3])
    return cv_hermite(cv_gas(CV_E_G, gradi)[0], cv_gas(t0, gradi, True)[0], CV_F_G, (0, 1, 0))


_GAMBA_D = None


def cv_campata_freno(gradi):
    """Il fascio fra la leva (che gira) e il punto fermo nella base, nel riferimento della base."""
    global _GAMBA_D
    if _GAMBA_D is None:
        _GAMBA_D = cv_densa(CV_GAMBA)
    t0 = _GAMBA_D[-1] - _GAMBA_D[-4]
    return cv_hermite(cv_freno(CV_E_B, gradi)[0], cv_freno(t0, gradi, True)[0], CV_F_B, (-1, 0, 0))


def cv_raggi(P, r, svaso=(0.0, 0.0), lungo=2.5):
    """Raggio lungo la curva: r costante, piu' una svasatura alle due bocche."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    return r + svaso[0] * np.clip(1 - s / lungo, 0, 1) ** 2 + svaso[1] * np.clip(1 - (s[-1] - s) / lungo, 0, 1) ** 2


def cv_tubo(G, P, r, margine=6.0, su=None):
    """Campo di un tubo lungo la polilinea densa P (raggio costante o uno per punto), calcolato solo vicino al tubo.
    Con su (la direzione 'in alto' nella stampa del pezzo) la sezione e' a goccia: la volta finisce a punta a 45 gradi e si
    stampa senza supporti, che dentro un tunnel chiuso non si toglierebbero piu'."""
    P = np.asarray(P, float); rr = np.broadcast_to(np.asarray(r, float), (len(P),))
    lo, hi = P.min(0) - rr.max() * 1.5 - margine, P.max(0) + rr.max() * 1.5 + margine
    i0 = [max(0, int(np.floor((lo[k] - G.o[k]) / G.h))) for k in range(3)]
    i1 = [min(G.n[k], int(np.ceil((hi[k] - G.o[k]) / G.h)) + 1) for k in range(3)]
    out = np.full(G.n, 99.0, np.float32)
    if any(a_ >= b_ for a_, b_ in zip(i0, i1)):
        return out
    c3 = (G.x[i0[0]:i1[0]], G.y[:, i0[1]:i1[1]], G.z[:, :, i0[2]:i1[2]])
    dist, t = vicino(c3, P)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s /= s[-1]
    rt = np.interp(t, s, rr); d = dist - rt
    if su is not None:
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        v = [c3[k] - np.interp(t, s, P[:, k]) for k in range(3)]                      # dal punto piu' vicino dell'asse
        tg = [np.interp(t, s, T[:, k]) for k in range(3)]
        sp = sum(su[k] * tg[k] for k in range(3)); uu = [su[k] - sp * tg[k] for k in range(3)]
        sn = np.sqrt(sum(q * q for q in uu)) + 1e-9                                     # 0 se il tunnel sale dritto
        h = sum(v[k] * uu[k] for k in range(3)) / sn; w = np.sqrt(np.maximum(dist * dist - h * h, 0.0))
        k_ = np.clip((sn - 0.15) / 0.2, 0.0, 1.0)                                       # tunnel quasi verticale: tondo
        # la goccia = cerchio + 'aquilone' sopra: due lati a 45 gradi tangenti al cerchio che si chiudono a punta a rt*1.41
        volta = (h + w) / math.sqrt(2.0) - rt + (1.0 - k_) * 0.5 * rt
        d = np.minimum(d, np.maximum((w - h) / math.sqrt(2.0), volta))
    out[i0[0]:i1[0], i0[1]:i1[1], i0[2]:i1[2]] = d
    return out


def _scatola(coord, lo, hi, r):
    c = [(a_ + b_) / 2 for a_, b_ in zip(lo, hi)]; m = [(b_ - a_) / 2 - r for a_, b_ in zip(lo, hi)]
    q = [np.abs(v - cc) - mm for v, cc, mm in zip(coord, c, m)]
    fuori = np.sqrt(sum(np.maximum(v, 0) ** 2 for v in q)); dentro = np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0)
    return (fuori + dentro - r).astype(np.float32)


def cv_scatola(G, lo, hi, r=1.0):
    """Scatola con gli spigoli arrotondati di r."""
    return _scatola((G.x, G.y, G.z), lo, hi, r)


def cv_tasca_locale(G):
    """Coordinate nel riferimento della tasca: x, lungo la tasca (u), perpendicolare verso l'alto (w)."""
    a = math.radians(CV_TASCA_ALFA); y, z = G.y - CV_TASCA_A[1], G.z - CV_TASCA_A[2]
    return G.x - CV_TASCA_A[0], y * math.cos(a) + z * math.sin(a), -y * math.sin(a) + z * math.cos(a)


def cv_unisci(d, g, k, limite=None):
    """Aggiunge la guaina g al pezzo d con un raccordo k; il materiale nuovo resta solo dove limite <= 0 (il raccordo non sborda)."""
    u = smin(d, g, k)
    return (u if limite is None else np.minimum(d, np.maximum(u, limite))).astype(np.float32)


def cv_lungo(P):
    return np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])


def cv_prolunga(P, mm, passo=0.5):
    """La curva continua dritta oltre l'ultimo punto: cosi' il tunnel buca la superficie."""
    t = P[-1] - P[-2]; t = t / np.linalg.norm(t)
    return np.vstack([P, P[-1] + t * np.arange(passo, mm + 1e-6, passo)[:, None]])


def cv_accorcia(P, mm):
    s = cv_lungo(P)
    return P[s <= s[-1] - mm]


def cv_raggi_bocca(P, r, s_bocca, svaso=CV_SVASO, lungo=2.5, s_inizio=None):
    """Raggio r, svasato negli ultimi 'lungo' mm prima della bocca (a s_bocca) e oltre; se s_inizio, anche all'altro capo."""
    s = cv_lungo(P); r = r + svaso * np.clip(1 - (s_bocca - s) / lungo, 0, 1) ** 2
    return r if s_inizio is None else r + svaso * np.clip(1 - (s - s_inizio) / lungo, 0, 1) ** 2


def cv_inviluppo(G, campata, gradi, r, su=None):
    """Lo spazio che il fascio occupa su tutta la corsa: unione dei suoi tubi nelle varie posizioni."""
    return np.minimum.reduce([cv_tubo(G, campata(g), r, su=su) for g in gradi])


# verso l'alto nella stampa di ogni pezzo (il contrario di o['stampa']): le volte dei tunnel puntano li'
CV_SU = {'Leva': (1.0, 0.0, 0.0), 'Base': (0.0, 0.0, 1.0), 'Innesto': (0.0, 1.0, 0.0), 'Manopola': (-0.9108, -0.4118, 0.0303)}
CV_SU = {k: tuple(np.array(v) / np.linalg.norm(v)) for k, v in CV_SU.items()}
CV_GOCCIA = 0.6                                          # guaina piu' spessa di tanto: la punta della goccia mangia parete


GRADI_GAS, GRADI_FRENO = np.linspace(0.0, ACC_CORSA, 9), np.linspace(0.0, FRENO_CORSA, 9)


def cv_leva(G, d):
    tr, ga = cv_densa(CV_TRAVE), cv_densa(CV_GAMBA)
    # guaine: la plastica attorno alla camera del gas, alla trave e alla gamba (in basso diventa il lobo sul fianco)
    su, pa = CV_SU['Leva'], CV_PARETE + CV_GOCCIA
    g = np.minimum.reduce([cv_inviluppo(G, cv_campata_gas, GRADI_GAS, CV_FASCIO3 + CV_GIOCO + pa), cv_tubo(G, tr, CV_R3 + pa),
                           cv_tubo(G, ga, CV_R6 + pa)])
    # oltre il fianco sinistro c'e' la spalla della base; davanti, la faccia piana del naso resta dov'e'
    d = cv_unisci(d, g, 3.0, np.maximum(CV_X_LEVA - G.x, np.where(G.z > -35.0, Y_DENTI - G.y, -1e3)))
    ga_ = np.vstack([ga, ga[-1] + (ga[-1] - ga[-2]) / np.linalg.norm(ga[-1] - ga[-2]) * 3.0])          # esce di 3 mm dal fianco
    v = np.minimum.reduce([cv_inviluppo(G, cv_campata_gas, GRADI_GAS, CV_FASCIO3 + CV_GIOCO, su), cv_tubo(G, tr, CV_R3, su=su),
                           cv_scatola(G, *CV_VANO, 2.0), cv_tubo(G, ga_, cv_raggi(ga_, CV_R6, (0, CV_SVASO)), su=su)])
    return sottrai(d, v, 1.0)


def cv_innesto(G, d):
    inn = cv_densa(CV_INN); loc = cv_tasca_locale(G)
    g = np.minimum(_scatola(loc, *CV_PINNA, 1.5), cv_tubo(G, inn, CV_R3 + CV_PARETE + CV_GOCCIA))
    d = cv_unisci(d, g, 3.0, np.maximum(G.y - 20.5, CR_Y[2] + 0.3 - G.y))                   # fra la manopola e la faccia dietro
    w, L, h = CV_TASCA_DIM
    tasca = _scatola(loc, (-w / 2, 0.0, -h / 2 - 12.0), (w / 2, L, h / 2), 0.3)                  # aperta sotto e davanti
    return sottrai(d, np.minimum(tasca, cv_tubo(G, inn, CV_R3, su=CV_SU['Innesto'])), 0.3)


def cv_manopola(G, d):
    # il tronco ha una bocca a ogni capo, il ramo del dorso solo in fondo. La guaina si ferma 2.5 mm prima delle bocche e il
    # tunnel prosegue dritto 4.5 mm oltre: cosi' buca la superficie invece di chiudersi sotto un velo di plastica
    tr, b2 = cv_densa(CV_MAN_TRONCO), cv_densa(CV_MAN_B2)
    pa, su = CV_PARETE + CV_GOCCIA, CV_SU['Manopola']
    d = smin(d, np.minimum(cv_tubo(G, cv_accorcia(cv_accorcia(tr, 2.5)[::-1], 2.5)[::-1], CV_R_MIGNOLO + pa),
                           cv_tubo(G, cv_accorcia(b2, 2.5), CV_R2 + pa)), 2.5)
    Q = cv_prolunga(cv_prolunga(tr, 4.5)[::-1], 4.5)[::-1]; L = cv_lungo(tr)[-1]; s = cv_lungo(Q)
    r_tr = cv_raggi_bocca(Q, CV_R3, 4.5 + L, s_inizio=4.5) + (CV_R_MIGNOLO - CV_R3) * np.clip((14.5 - s) / 4.0, 0, 1)
    Q2 = cv_prolunga(b2, 4.5)
    # unione morbida dei due vuoti: lo spigolo tra il tronco e il ramo del dorso in J1 resta arrotondato
    return sottrai(d, smin(cv_tubo(G, Q, r_tr, su=su), cv_tubo(G, Q2, cv_raggi_bocca(Q2, CV_R2, cv_lungo(b2)[-1]), su=su), 1.0), 0.8)


def cv_lobo_spazzato(G):
    """Il lobo della leva (guaina della gamba sul fianco sinistro) per tutta la frenata, nel riferimento della base."""
    ga = cv_densa(CV_GAMBA); ga = ga[ga[:, 2] < -60.0]
    s = np.minimum.reduce([cv_tubo(G, cv_freno(ga, g), CV_R6 + CV_PARETE) for g in np.linspace(0.0, FRENO_CORSA, 13)])
    return np.maximum(s, CV_X_LEVA - G.x)


def cv_base(G, d):
    ba = cv_densa(CV_BASE)
    # carena: guaina della camera del freno e del tunnel, e un guscio dietro i terminali del potenziometro
    su, pa = CV_SU['Base'], CV_PARETE_B + CV_GOCCIA
    g = np.minimum.reduce([cv_inviluppo(G, cv_campata_freno, GRADI_FRENO, CV_FASCIO6 + CV_GIOCO + pa), cv_tubo(G, ba, CV_R6 + pa),
                           cv_scatola(G, (-81.0, PY - 2.0, PZ - 13.1), (-63.0, CV_CARENA_Y, PZ + 13.1), 5.0)])
    d = cv_unisci(d, g, 6.0, G.x - (CV_X_BASE - 0.2))                                         # la spalla della base resta a x -23
    # cio' che la carena non deve chiudere: la finestra sopra il giunto del freno, il passaggio del lobo della leva
    d = sottrai(d, np.maximum(prisma(G, quadrello(PAR_F[1], -33.0, PY - 12.6, PY + 12.6, 7.0), 'Z', PZ, 0.0), PZ - G.z), 3.0)
    d = sottrai(d, np.maximum(cv_lobo_spazzato(G) - 1.2, CV_X_BASE - G.x), 1.5)
    # vano dei terminali (il potenziometro entra da sinistra con i terminali dietro), camera del freno, tunnel
    d = sottrai(d, prisma(G, quadrello(CV_VANO_T[0], CV_VANO_T[1], PZ - 10.5, PZ + 10.5, 9.0), 'X', -100.0, POT_F_MOUNT - 0.4, 1.0), 2.0)
    cam = np.maximum(cv_inviluppo(G, cv_campata_freno, GRADI_FRENO, CV_FASCIO6 + CV_GIOCO, su), G.x - (CV_X_LEVA - 0.4))
    return sottrai(d, np.minimum(cam, cv_tubo(G, ba, CV_R6, su=su)), 1.0)


_chiudi_v3 = chiudi
CV_GANCI = {'Leva': cv_leva, 'Innesto': cv_innesto, 'Manopola': cv_manopola, 'Base': cv_base}


def chiudi(nome, G, d, collezione, colore):
    if nome in CV_GANCI:
        t_ = time.time(); d = CV_GANCI[nome](G, d); print(f'  {nome}: tunnel dei fili in {time.time() - t_:.0f} s')
    return _chiudi_v3(nome, G, d, collezione, colore)


def cv_curva(nome, tratti, r, genitore, coll_='Cavi', colore=(0.85, 0.08, 0.06, 1)):
    """Fili da vedere nei render: curve, non mesh (i controlli guardano solo le mesh)."""
    cu = D.curves.new(nome, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = r * MM; cu.bevel_resolution = 3; cu.use_fill_caps = True
    for P in tratti:
        sp = cu.splines.new('POLY'); sp.points.add(len(P) - 1)
        for q, p in zip(sp.points, P):
            q.co = (*(np.array(p) * MM), 1.0)
    vecchio = D.objects.get(nome)
    if vecchio:
        D.objects.remove(vecchio)
    o = D.objects.new(nome, cu); coll(coll_).objects.link(o); o.color = colore
    mt = D.materials.get('v4_filo') or D.materials.new('v4_filo'); mt.diffuse_color = colore
    b_ = next(x for x in mt.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b_.inputs['Base Color'].default_value = colore
    cu.materials.append(mt)
    if genitore:
        o.parent = genitore; o.matrix_parent_inverse = genitore.matrix_world.inverted()
    return o


# ================================================================== montaggio (quello della v3), poi i fili
exec(compile(_SRC_V3[_MONTAGGIO:_SALVA], os.path.join(QUI_V4, 'build_v3.py'), 'exec'))
fre.rotation_euler = acc.rotation_euler = (0, 0, 0); bpy.context.view_layer.update()
r3, r6 = CV_FASCIO3 * 0.8, CV_FASCIO6 * 0.8
cv_curva('Cavo_Manopola', [cv_densa(CV_MAN_TRONCO), cv_densa(CV_MAN_B2)], r3, acc)
cv_curva('Cavo_Connettore', [[tuple(_ta + _tu * 0.2), tuple(_ta + _tu * 16.5)]], 1.27, acc, colore=(0.1, 0.1, 0.1, 1))
_bocca = np.array(CV_MAN_TRONCO[-1]); _dir = _bocca - np.array(CV_MAN_TRONCO[-2]); _dir /= np.linalg.norm(_dir)
cv_curva('Cavo_Innesto', [cv_densa(CV_INN[:-1]), cv_densa([tuple(_bocca), tuple(_bocca + _dir * 3.0), (13.5, -13.3, -28.0), (7.0, -14.0, -28.0),
                                                           (2.0, -14.2, -25.0), (0.3, -13.6, -21.5), tuple(_ta - _tu * 2.0), tuple(_ta)])], r3, acc)
cv_curva('Cavo_Leva', [cv_campata_gas(0.0), cv_densa(CV_TRAVE), cv_densa(CV_GAMBA)], r3, fre)
cv_curva('Cavo_PotGas', [cv_densa([(k, 109.4, -12.0), (k * 0.6, 108.0, -16.0), (k * 0.3, 104.0, -18.5)]) for k in (-5.0, 0.0, 5.0)], CV_FILO / 2, fre)
cv_curva('Cavo_Base', [cv_campata_freno(0.0), cv_densa(CV_BASE + [(-75.0, 66.0, -100.0), (-90.0, 64.0, -104.0), (-110.0, 62.0, -120.0)])], r6, None)
cv_curva('Cavo_PotFreno', [cv_densa([(-70.2, 70.0, PZ + k), (-72.0, 70.5, PZ + k * 0.6), (-80.0, 67.0, -102.0)]) for k in (-5.0, 0.0, 5.0)], CV_FILO / 2, None)
# tutto cio' che serve per rifare i controlli dei fili (check_v4.py)
_dati = {k: v for k, v in globals().items() if k.startswith('CV_') and isinstance(v, (int, float, tuple, list))}
_l = lambda P: np.round(np.asarray(P), 3).tolist()
_dati['tunnel'] = {   # nome: pezzo, raggio, punti a riposo (mondo, mm)
    'manopola_tronco': ['Manopola', CV_R3, _l(cv_densa(CV_MAN_TRONCO))], 'manopola_b2': ['Manopola', CV_R2, _l(cv_densa(CV_MAN_B2))],
    'innesto': ['Innesto', CV_R3, _l(cv_densa(CV_INN[:-1]))],
    'leva_trave': ['Leva', CV_R3, _l(cv_densa(CV_TRAVE))], 'leva_gamba': ['Leva', CV_R6, _l(cv_densa(CV_GAMBA))],
    'base': ['Base', CV_R6, _l(cv_densa(CV_BASE))]}
_dati['su'] = CV_SU
_dati['campate'] = {  # tratti liberi: fascio, [(gradi, punti)]; gas nel riferimento della leva a freno 0, freno nel mondo
    'gas': [CV_FASCIO3, [(float(g), _l(cv_campata_gas(g))) for g in GRADI_GAS]],
    'freno': [CV_FASCIO6, [(float(g), _l(cv_campata_freno(g))) for g in GRADI_FRENO]]}
_t = D.texts.get('cavi_v4.json') or D.texts.new('cavi_v4.json'); _t.clear(); _t.write(json.dumps(_dati, indent=1))
print(f'v4 generato in {time.time() - _t0:.0f} s')
if 'salva' in _opz:
    bpy.ops.wm.save_as_mainfile(filepath=_opz['salva'] or os.path.join(os.path.dirname(QUI_V4), 'asnuovagen_v4.blend'), compress=True)
