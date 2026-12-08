"""Forme organiche come campi di distanza (SDF) su griglia numpy -> mesh chiusa con openvdb (marching cubes).

Unioni morbide (smin) fra i volumi: i pezzi si raccordano come "cresciuti". Le parti tecniche (sedi, facce piane,
fori) si fanno dopo con le booleane sulla mesh. Tutto in mm, Z in alto; la mesh esce in metri (MM).
"""
import numpy as np
import openvdb as vdb
from scipy.interpolate import PchipInterpolator


class Griglia:
    def __init__(self, lo, hi, h=0.35):
        self.h = h
        self.o = np.array([np.floor(v / h) * h for v in lo])
        n = [int(np.ceil((b - a) / h)) + 1 for a, b in zip(self.o, hi)]
        self.n = n
        self.x = (self.o[0] + h * np.arange(n[0], dtype=np.float32)).reshape(-1, 1, 1)
        self.y = (self.o[1] + h * np.arange(n[1], dtype=np.float32)).reshape(1, -1, 1)
        self.z = (self.o[2] + h * np.arange(n[2], dtype=np.float32)).reshape(1, 1, -1)

    def ax(self, a):
        return {'X': self.x, 'Y': self.y, 'Z': self.z}[a]


def curva(pts, t):
    """Profilo morbido (monotono a tratti) per i punti [(t, valore)] valutato in t."""
    pts = sorted(pts)
    f = PchipInterpolator([p[0] for p in pts], [p[1] for p in pts], extrapolate=False)
    v = f(np.clip(t, pts[0][0], pts[-1][0]))
    return v.astype(np.float32)


def smin(a, b, k):
    """Unione morbida: raccordo di circa k mm negli angoli concavi."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b + (a - b) * h - k * h * (1.0 - h)


def smax(a, b, k):
    """Intersezione morbida (spigoli convessi arrotondati di circa k mm)."""
    return -smin(-a, -b, k)


def sottrai(a, b, k):
    return smax(a, -b, k)


def _poly2(U, V, poly):
    """SDF esatta di un poligono 2D (anche concavo) sui punti U, V (broadcast)."""
    P = np.asarray(poly, dtype=np.float64)
    d2 = None
    s = np.ones(np.broadcast(U, V).shape, dtype=bool)
    n = len(P)
    for i in range(n):
        (ax_, ay), (bx, by) = P[i], P[(i + 1) % n]
        ex, ey = bx - ax_, by - ay
        wx, wy = U - ax_, V - ay
        t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0.0, 1.0)
        dx, dy = wx - ex * t, wy - ey * t
        dd = dx * dx + dy * dy
        d2 = dd if d2 is None else np.minimum(d2, dd)
        c1 = V >= ay; c2 = V < by; c3 = ex * wy > ey * wx
        flip = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3)
        s = s ^ flip
    d = np.sqrt(d2)
    return np.where(s, d, -d).astype(np.float32)


def _assi(axis):
    return {'X': ('Y', 'Z'), 'Y': ('X', 'Z'), 'Z': ('X', 'Y')}[axis]


def _estrudi(d2, A, a0, a1, r=0.0):
    """Combina la sezione 2D d2 con l'intervallo [a0, a1] lungo A (spigoli arrotondati r)."""
    da = np.abs(A - (a0 + a1) / 2) - (a1 - a0) / 2
    qa, qb = d2 + r, da + r
    return (np.sqrt(np.maximum(qa, 0) ** 2 + np.maximum(qb, 0) ** 2) + np.minimum(np.maximum(qa, qb), 0) - r).astype(np.float32)


def prisma(G, poly, axis, a0, a1, r=0.0):
    u, v = _assi(axis)
    return _estrudi(_poly2(G.ax(u), G.ax(v), poly), G.ax(axis), a0, a1, r)


def cilindro(G, axis, c, rad, a0, a1, r=0.0):
    u, v = _assi(axis)
    d2 = np.sqrt((G.ax(u) - c[0]) ** 2 + (G.ax(v) - c[1]) ** 2) - rad
    return _estrudi(d2, G.ax(axis), a0, a1, r)


def rivoluzione(G, axis, c, prof, a0, a1, r0=0.0, r1=0.0):
    """Solido di rivoluzione attorno all'asse (per c), raggio = curva(prof) lungo l'asse, facce piane a a0 e a1
    (bordo arrotondato r0 / r1; 0 = spigolo vivo, per la faccia sul piatto di stampa)."""
    u, v = _assi(axis)
    A = G.ax(axis)
    R = curva(prof, A)
    d = np.sqrt((G.ax(u) - c[0]) ** 2 + (G.ax(v) - c[1]) ** 2) - R
    d = smax(d, a0 - A, r0)
    return smax(d, A - a1, r1)


def loft_z(G, sez, z0, z1):
    """Sezioni orizzontali a superellisse: sez = dict di profili [(z, val)] per 'yf', 'yb' (bordi davanti/dietro),
    'a' (meta' larghezza in X), 'n' (esponente: 2 ellisse, 4-6 quasi rettangolo)."""
    Z = G.z
    yf, yb, a, n = (curva(sez[k], Z) for k in ('yf', 'yb', 'a', 'n'))
    yc, b = (yf + yb) / 2, (yb - yf) / 2
    X, Y = np.abs(G.x), np.abs(G.y - yc)
    rho = ((X / a) ** n + (Y / b) ** n) ** (1.0 / n)
    d = np.sqrt(X * X + Y * Y) * (1.0 - 1.0 / np.maximum(rho, 1e-4))      # distanza lungo il raggio dal centro
    return np.maximum(d, np.maximum(z0 - Z, Z - z1)).astype(np.float32)


class Raster:
    """Campo 2D su una griglia fine (u, v), letto in 3D per interpolazione lineare: per contorni e profili complessi
    (poligoni con molti vertici) che sulla griglia 3D costerebbero troppo."""
    def __init__(self, lo, hi, h=0.15):
        self.h = h
        self.lo = (float(lo[0]), float(lo[1]))
        n = [int(np.ceil((b - a) / h)) + 1 for a, b in zip(lo, hi)]
        self.u = (self.lo[0] + h * np.arange(n[0])).reshape(-1, 1)
        self.v = (self.lo[1] + h * np.arange(n[1])).reshape(1, -1)

    def leggi(self, F, U, V):
        """F (raster) nei punti (U, V) broadcast; fuori dal raster prende il bordo."""
        from scipy.ndimage import map_coordinates
        U, V = np.broadcast_arrays(U, V)
        out = np.empty(U.shape, dtype=np.float32)
        for i in range(U.shape[0]):
            c = np.stack([(U[i] - self.lo[0]) / self.h, (V[i] - self.lo[1]) / self.h])
            out[i] = map_coordinates(F, c.reshape(2, -1), order=1, mode='nearest').reshape(U.shape[1:])
        return out

    def poligono(self, poly):
        return _poly2(self.u, self.v, poly)

    def curva(self, pts, est=20.0):
        """Polilinea aperta pts [(u, v)], prolungata di est sulle tangenti agli estremi. Restituisce (dn, s):
        distanza con segno (+ a sinistra del verso di percorrenza) e ascissa curvilinea del punto piu' vicino
        (s < 0 e s > L sui prolungamenti)."""
        P = np.asarray(pts, dtype=np.float64)
        t0 = (P[1] - P[0]) / np.linalg.norm(P[1] - P[0]); t1 = (P[-1] - P[-2]) / np.linalg.norm(P[-1] - P[-2])
        P = np.vstack([P[0] - t0 * est, P, P[-1] + t1 * est])
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
        s0 = np.concatenate([[-est], -est + np.cumsum(seg)[:-1]])
        best = np.full(np.broadcast(self.u, self.v).shape, np.inf); dn = np.zeros_like(best); S = np.zeros_like(best)
        for i in range(len(P) - 1):
            a, e = P[i], P[i + 1] - P[i]
            wx, wy = self.u - a[0], self.v - a[1]
            t = np.clip((wx * e[0] + wy * e[1]) / (e @ e), 0.0, 1.0)
            dx, dy = wx - e[0] * t, wy - e[1] * t
            dd = dx * dx + dy * dy
            m = dd < best
            best = np.where(m, dd, best)
            sg = np.sign(e[0] * wy - e[1] * wx)
            dn = np.where(m, np.sqrt(dd) * np.where(sg == 0, 1, sg), dn)
            S = np.where(m, s0[i] + t * seg[i], S)
        return dn.astype(np.float32), S.astype(np.float32)


def a_mesh(G, d, nome, adattivita=0.0):
    """Isosuperficie d = 0 -> bmesh (metri)."""
    import bmesh
    from mathutils import Vector
    d = np.ascontiguousarray(d, dtype=np.float32)
    g = vdb.FloatGrid(float(4 * G.h))
    g.copyFromArray(d, ijk=(0, 0, 0), tolerance=0.0)
    p, t, q = g.convertToPolygons(isovalue=0.0, adaptivity=adattivita)
    p = (G.o + p * G.h) * 0.001
    bm = bmesh.new()
    vs = [bm.verts.new(Vector(c)) for c in p]
    for f in list(t) + list(q):
        try:
            bm.faces.new([vs[i] for i in f])
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm
