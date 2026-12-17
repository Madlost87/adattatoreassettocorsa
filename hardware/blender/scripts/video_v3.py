"""Monta il video della leva v3: didascalie, barre di freno e gas, poi MP4 leggero (H.264).

    python3 hardware/blender/scripts/video_v3.py cartella_render file.mp4

cartella_render e' quella di render_tavola_v3.py (modo video): video/0000.png ... e video.json.
"""
import sys, os, json, math, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont

R, OUT = sys.argv[1], sys.argv[2]
M = json.load(open(os.path.join(R, 'video.json'))); FPS = M['fps']; FR = M['fotogrammi']
F = lambda s, b=False: ImageFont.truetype('/usr/share/fonts/noto/NotoSans-%s.ttf' % ('Bold' if b else 'Regular'), s)
F_TIT, F_CAP, F_PIC = F(30, True), F(34, True), F(19, True)
BIANCO, SCURO = (255, 255, 255), (22, 24, 28)
ROSSO, VERDE, GIALLO, VIOLA = (226, 60, 40), (60, 190, 90), (242, 160, 20), (130, 60, 200)


def liscia(t): return (1 - math.cos(2 * math.pi * min(max(t, 0), 1))) / 2


def pulsanti(f):
    """come nel render: scena 'Due pulsanti' da 6.2 a 7.6 s"""
    if 'b1' in f: return f['b1'], f['b2']
    s = f['i'] / FPS
    if not 6.2 <= s < 7.6: return 0, 0
    t = (s - 6.2) / 1.4; return liscia(min(t * 2, 1)), liscia(max(t * 2 - 1, 0))


# quando cambia la didascalia: dissolvenza di 0.3 s all'inizio di ogni scena
inizio = {}
for f in FR: inizio.setdefault(f['testo'], f['i'])


def pillola(d, xy, testo, font, fg, bg, pad=(18, 9), alpha=1.0):
    x, y = xy; b = d.textbbox((0, 0), testo, font=font); w, h = b[2] - b[0], b[3] - b[1]
    d.rounded_rectangle((x, y, x + w + 2 * pad[0], y + h + 2 * pad[1] + 6), radius=(h + 2 * pad[1]) // 2, fill=(*bg, int(200 * alpha)))
    d.text((x + pad[0], y + pad[1] - b[1] + 3), testo, font=font, fill=(*fg, int(255 * alpha)))


def barra(d, x, y, nome, val, mx, col):
    W, H = 260, 16
    d.text((x, y), nome, font=F_PIC, fill=(*SCURO, 235))
    d.text((x + W, y), f'{val:4.0f}°', font=F_PIC, fill=(*SCURO, 235), anchor='ra')
    y += 28; d.rounded_rectangle((x, y, x + W, y + H), radius=H // 2, fill=(255, 255, 255, 150), outline=(*SCURO, 90), width=1)
    k = val / mx
    if k > 0.01: d.rounded_rectangle((x, y, x + max(H, W * k), y + H), radius=H // 2, fill=(*col, 255))


tmp = tempfile.mkdtemp(prefix='video_v3_', dir=R)
for f in FR:
    im = Image.open(os.path.join(R, 'video', f"{f['i']:04d}.png")).convert('RGBA')
    ov = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.text((40, 30), 'Leva v3', font=F_TIT, fill=(*SCURO, 230))
    d.text((40, 70), 'freno e gas con una mano', font=F_PIC, fill=(*SCURO, 170))
    a = min(1.0, (f['i'] - inizio[f['testo']]) / (0.3 * FPS) + 0.05)
    if f['testo'] != 'Leva v3': pillola(d, (34, 112), f['testo'], F_CAP, BIANCO, SCURO, alpha=a)
    # pannello a destra: barre e pulsanti
    x, y = 960, 470
    barra(d, x, y, 'FRENO', f['freno'], 30, ROSSO); barra(d, x, y + 62, 'GAS', f['gas'], 40, VERDE)
    b1, b2 = pulsanti(f); y += 132
    for j, (k, col) in enumerate(((b1, GIALLO), (b2, VIOLA))):
        cx = x + 14 + j * 150; d.ellipse((cx - 13, y, cx + 13, y + 26), fill=(*col, int(70 + 185 * k)), outline=(*SCURO, 110), width=2)
        d.text((cx + 22, y + 1), f'pulsante {j + 1}', font=F_PIC, fill=(*SCURO, 200))
    Image.alpha_composite(im, ov).convert('RGB').save(os.path.join(tmp, f"{f['i']:04d}.png"))

cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(FPS), '-i', os.path.join(tmp, '%04d.png'),
       '-vf', 'tpad=stop_mode=clone:stop_duration=0.8', '-c:v', 'libx264', '-preset', 'slow', '-crf', '23',
       '-pix_fmt', 'yuv420p', '-movflags', '+faststart', OUT]
subprocess.run(cmd, check=True)
for n in os.listdir(tmp): os.remove(os.path.join(tmp, n))
os.rmdir(tmp)
print('scritto', OUT, os.path.getsize(OUT) // 1024, 'kB')
