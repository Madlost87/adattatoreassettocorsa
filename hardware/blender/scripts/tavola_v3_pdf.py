"""Tavola A3 della leva v3: viste frontale, laterale e dall'alto in scala 1:2, piu' una prospettiva.

    python3 hardware/blender/scripts/tavola_v3_pdf.py cartella_render file.pdf

cartella_render e' quella di render_tavola_v3.py (modi viste e iso). Le immagini entrano nel PDF come JPEG.
"""
import sys, os, io, json, math
import cairo
from PIL import Image

R, OUT = sys.argv[1], sys.argv[2]
J = json.load(open(os.path.join(R, 'viste.json')))
PT = 72 / 25.4                                  # punti per mm
W, H = 420, 297                                 # A3 orizzontale, mm
SCALA = 0.5                                     # 1:2
FONT = 'Noto Sans'
INK, GRIGIO, ASSE, ACCENTO = (0.12, 0.13, 0.15), (0.45, 0.47, 0.5), (0.2, 0.45, 0.75), (0.85, 0.3, 0.08)

sf = cairo.PDFSurface(OUT, W * PT, H * PT)
sf.set_metadata(cairo.PDF_METADATA_TITLE, 'Leva v3 - viste')
sf.set_metadata(cairo.PDF_METADATA_SUBJECT, 'Freno e gas con una mano per Assetto Corsa')
c = cairo.Context(sf); c.scale(PT, PT)          # da qui in poi tutto in mm


def jpeg(path, alto_mm=None, ritaglia=False, q=88):
    """PNG con trasparenza -> superficie cairo con il JPEG allegato (il PDF tiene il JPEG, non i pixel grezzi)."""
    im = Image.open(path).convert('RGBA')
    if ritaglia: im = im.crop(im.getchannel('A').point(lambda a: 255 if a > 8 else 0).getbbox())
    fondo = Image.new('RGB', im.size, (255, 255, 255)); fondo.paste(im, mask=im.getchannel('A'))
    b = io.BytesIO(); fondo.save(b, 'JPEG', quality=q, optimize=True)
    p = io.BytesIO(); fondo.save(p, 'PNG')
    p.seek(0); s = cairo.ImageSurface.create_from_png(p); s.set_mime_data(cairo.MIME_TYPE_JPEG, b.getvalue())
    return s


def immagine(s, x, y, w_mm):
    k = w_mm / s.get_width(); c.save(); c.translate(x, y); c.scale(k, k); c.set_source_surface(s, 0, 0)
    c.get_source().set_filter(cairo.FILTER_BEST); c.paint(); c.restore(); return s.get_height() * k


def testo(x, y, t, size=3.2, bold=False, col=INK, al='l', corsivo=False):
    c.select_font_face(FONT, cairo.FONT_SLANT_ITALIC if corsivo else cairo.FONT_SLANT_NORMAL,
                       cairo.FONT_WEIGHT_BOLD if bold else cairo.FONT_WEIGHT_NORMAL)
    c.set_font_size(size); e = c.text_extents(t)
    dx = {'l': 0, 'c': -e.x_advance / 2, 'r': -e.x_advance}[al]
    c.set_source_rgb(*col); c.move_to(x + dx, y); c.show_text(t); return e.x_advance


def linea(p, q, w=0.18, col=INK, trat=None):
    c.save(); c.set_source_rgb(*col); c.set_line_width(w)
    if trat: c.set_dash(trat)
    c.move_to(*p); c.line_to(*q); c.stroke(); c.restore()


def freccia(p, d, col=INK, L=2.2, A=0.35):
    """punta piena in p, rivolta lungo d"""
    a = math.atan2(d[1], d[0]); c.set_source_rgb(*col); c.move_to(*p)
    c.line_to(p[0] - L * math.cos(a - A), p[1] - L * math.sin(a - A)); c.line_to(p[0] - L * math.cos(a + A), p[1] - L * math.sin(a + A))
    c.close_path(); c.fill()


def quota(p, q, off, etichetta):
    """quota fra p e q (mm pagina), spostata di off lungo la normale; testo al centro."""
    dx, dy = q[0] - p[0], q[1] - p[1]; L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
    a = (p[0] + nx * off, p[1] + ny * off); b = (q[0] + nx * off, q[1] + ny * off)
    s = 1 if off > 0 else -1
    for e, f in ((p, a), (q, b)): linea((e[0] + nx * s * 1.0, e[1] + ny * s * 1.0), (f[0] + nx * s * 1.5, f[1] + ny * s * 1.5), 0.13, GRIGIO)
    linea(a, b, 0.18); freccia(a, (-dx, -dy)); freccia(b, (dx, dy))
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); c.save(); c.translate(*m); c.rotate(math.atan2(dy, dx) if abs(dx) > 1e-6 else -math.pi / 2)
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(3.0)
    t = etichetta; e = c.text_extents(t); c.set_source_rgb(1, 1, 1); c.rectangle(-e.x_advance / 2 - 1, -2.6, e.x_advance + 2, 3.4); c.fill()
    c.set_source_rgb(*INK); c.move_to(-e.x_advance / 2, 0.2); c.show_text(t); c.restore()


class Vista:
    def __init__(s, nome, x, y):
        v = J['viste'][nome]; s.v = v; s.x, s.y = x, y
        s.img = jpeg(os.path.join(R, nome + '.png')); s.w = v['px'][0] / J['ppm'] * SCALA; s.h = v['px'][1] / J['ppm'] * SCALA

    def disegna(s): immagine(s.img, s.x, s.y, s.w)

    def p(s, P):
        """punto del modello (mm) -> pagina (mm)"""
        u = sum(a * b for a, b in zip(P, s.v['u'])); w = sum(a * b for a, b in zip(P, s.v['v']))
        return s.x + (u - s.v['u0']) * SCALA, s.y + (s.v['v1'] - w) * SCALA


MN, MX = J['ingombro_mm']; AF, AG = J['asse_freno'], J['asse_gas']
LX, LY, LZ = (MX[i] - MN[i] for i in range(3))

# ---------------------------------------------------------------- impaginazione
X0, Y0 = 34, 33
fr = Vista('fronte', X0, Y0)
la = Vista('lato', X0 + fr.w + 14, Y0)
so = Vista('sopra', X0, Y0 + fr.h + 8)
for v in (fr, la, so): v.disegna()

# cornice e intestazione
c.set_source_rgb(*INK); c.set_line_width(0.5); c.rectangle(8, 8, W - 16, H - 16); c.stroke()
testo(14, 20, 'Leva v3', 7.5, True)
testo(14 + 31, 20, 'freno e gas con una mano, per Assetto Corsa', 4.6, col=GRIGIO)
linea((14, 25), (W - 14, 25), 0.25, GRIGIO)

# nomi delle viste
for v, t, sub in ((fr, 'VISTA FRONTALE', 'dal lato di chi guida'), (la, 'VISTA LATERALE', 'da sinistra'), (so, "VISTA DALL'ALTO", '')):
    xt, yt = {'fronte': (v.x + v.w / 2, v.y + v.h + 3.2), 'lato': (v.x + v.w / 2, v.y + v.h + 14), 'sopra': (v.x + v.w + 3, v.y + v.h - 3)}[
        {fr: 'fronte', la: 'lato', so: 'sopra'}[v]]
    al = 'l' if v is so else 'c'
    testo(xt, yt, t + ('  ·  ' + sub if sub else ''), 2.8, True, GRIGIO, al)

# ---------------------------------------------------------------- assi (tratto e punto)
TP = [6, 1.2, 0.8, 1.2]
def croce(P, r=5):
    linea((P[0] - r, P[1]), (P[0] + r, P[1]), 0.2, ASSE, TP); linea((P[0], P[1] - r), (P[0], P[1] + r), 0.2, ASSE, TP)

# fronte: asse gas = punto, asse freno = linea orizzontale
g = fr.p(AG); croce(g, 7)
a = fr.p((MN[0] - 4, AF[1], AF[2])); b = fr.p((MX[0] + 4, AF[1], AF[2])); linea(a, b, 0.2, ASSE, TP)
testo(a[0] - 1, a[1] - 1.2, 'asse freno', 2.6, col=ASSE, al='r')
# lato: asse freno = punto, asse gas = linea
f = la.p(AF); croce(f, 7)
a = la.p((0, MX[1] + 4, AG[2])); b = la.p((0, MN[1] - 4, AG[2])); linea(a, b, 0.2, ASSE, TP)
testo(b[0] + 1.2, b[1] + 1, 'asse gas', 2.6, col=ASSE)
# sopra: asse gas lungo Y (verticale sul foglio), asse freno lungo X
a = so.p((AG[0], MX[1] + 4, 0)); b = so.p((AG[0], MN[1] - 4, 0)); linea(a, b, 0.2, ASSE, TP)
a = so.p((MN[0] - 4, AF[1], 0)); b = so.p((MX[0] + 4, AF[1], 0)); linea(a, b, 0.2, ASSE, TP)


# ---------------------------------------------------------------- frecce di movimento
def arco(cen, r, a0, a1, etichetta, pos_t):
    """arco da a0 ad a1 (gradi, antiorario con y in alto), freccia in a1"""
    c.save(); c.set_source_rgb(*ACCENTO); c.set_line_width(0.45)
    n = 40; P = [(cen[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cen[1] - r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    c.move_to(*P[0]); [c.line_to(*q) for q in P[1:-2]]; c.stroke(); c.restore()
    freccia(P[-1], (P[-1][0] - P[-3][0], P[-1][1] - P[-3][1]), ACCENTO, 2.6, 0.38)
    c.select_font_face(FONT, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(3.0); e = c.text_extents(etichetta)
    c.set_source_rgba(1, 1, 1, 0.9); c.rectangle(pos_t[0] - e.x_advance / 2 - 1.2, pos_t[1] - 3.0, e.x_advance + 2.4, 4.2); c.fill()
    testo(pos_t[0], pos_t[1], etichetta, 3.0, True, ACCENTO, 'c')


# gas: il lato sinistro della manopola sale (visto da chi guida), 40 gradi
arco(g, 36, 180, 140, 'gas 0–40°', (g[0] - 37, g[1] - 26))
# freno: la cima della leva va in avanti (+Y), che nella vista da sinistra e' verso destra... del modello: sul foglio a sinistra
arco(f, 60, 90, 122, 'freno 0–30°', (f[0] - 12, f[1] - 64))

# ---------------------------------------------------------------- quote d'ingombro
quota(fr.p((MN[0], 0, MX[2])), fr.p((MX[0], 0, MX[2])), -6, f'{LX:.0f}')  # larghezza, sopra la frontale
quota(fr.p((MN[0], 0, MN[2])), fr.p((MN[0], 0, MX[2])), -8, f'{LZ:.0f}')                    # altezza, a sinistra
quota(la.p((0, MX[1], MN[2])), la.p((0, MN[1], MN[2])), 7, f'{LY:.0f}')                    # profondita', sotto la laterale
B = J['Base']
quota(so.p((MN[0], B[0][1], 0)), so.p((MN[0], B[1][1], 0)), -8, f'base {B[1][1] - B[0][1]:.0f}')  # base, profondita'

# ---------------------------------------------------------------- colonna destra
CX = la.x + la.w + 12; CW = W - 14 - CX
iso = jpeg(os.path.join(R, 'iso.png'), ritaglia=True)
def nel_riquadro(s, x, y, w, h):
    """immagine piu' grande possibile nel riquadro, centrata"""
    k = min(w / s.get_width(), h / s.get_height()); ww, hh = s.get_width() * k, s.get_height() * k
    immagine(s, x + (w - ww) / 2, y + (h - hh) / 2, ww); return x + (w - ww) / 2, y + (h - hh) / 2, ww, hh


ret = jpeg(os.path.join(R, 'retro.png'), ritaglia=True)
FONDO = H - 40                                                       # sopra il cartiglio
x1, y1, w1, h1 = nel_riquadro(iso, CX, 30, CW, 128)
x2, y2, w2, h2 = nel_riquadro(ret, CX + 20, 30 + 128 + 6, CW - 20, FONDO - (30 + 128 + 6))
testo(x2 - 3, y2 + h2 - 4, 'da dietro:', 2.6, col=GRIGIO, al='r', corsivo=True)
testo(x2 - 3, y2 + h2, 'i due ammortizzatori', 2.6, col=GRIGIO, al='r', corsivo=True)
CX0 = CX; CX = la.x + 6; y = Y0 + fr.h + 28
testo(CX, y, 'Come funziona', 4.0, True); y += 6.5
RIGHE = [('Freno', 'spingi la leva in avanti: 0–30°'),
         ('Gas', 'ruota la manopola: 0–40°'),
         ('Pulsanti', '2 arcade da 30 mm sulla manopola'),
         ('Ritorno', '2 ammortizzatori RC con molla'),
         ('Sensori', '2 potenziometri 10 kΩ, ESP32 su USB'),
         ('Al PC', 'app Windows + joystick virtuale vJoy'),
         ('Manopola', 'attacco rapido a coda di rondine'),
         ('Fissaggio', '4 viti da legno, interasse 106 × 88'),
         ('Stampa', '3 corpi + 6 pezzi piccoli, PLA, ~560 g')]
for k, t in RIGHE:
    testo(CX, y, k, 3.0, True, GRIGIO); testo(CX + 19, y, t, 3.0); y += 5.4

# colori della figura
y += 3; testo(CX, y, 'Colori', 3.0, True, GRIGIO); xx = CX + 19
for col, n in (((0.03, 0.36, 0.45), 'base'), ((0.86, 0.88, 0.9), 'leva'), ((0.96, 0.5, 0.3), 'manopola'), ((0.6, 0.6, 0.62), 'viti e cuscinetti')):
    c.set_source_rgb(*col); c.rectangle(xx, y - 2.6, 3.2, 3.2); c.fill_preserve(); c.set_source_rgb(*GRIGIO); c.set_line_width(0.1); c.stroke()
    xx += 4.4 + testo(xx + 4.4, y, n, 2.8) + 3.5

# cartiglio
CX = CX0
linea((CX, H - 33), (W - 14, H - 33), 0.25, GRIGIO)
for i, (k, t) in enumerate((('Quote', 'mm, ingombro a riposo'), ('Scala', '1:2 se stampato su A3'), ('Proiezione', 'metodo europeo'),
                            ('Modello', 'asnuovagen_v3.blend'), ('Data', '17/12/2026'))):
    testo(CX, H - 27 + i * 3.9, k, 2.6, True, GRIGIO); testo(CX + 19, H - 27 + i * 3.9, t, 2.6)

c.show_page(); sf.finish()
print('scritto', OUT, os.path.getsize(OUT) // 1024, 'kB')
