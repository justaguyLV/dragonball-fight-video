import math, random, sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from fight import (W, H, S, FPS, DUR, GROUND, SZ, L, C, PG, vec, lerp, sm, skeleton, state, PS,
                   STANCE, CROUCH, POWER, DASH, PUNCH, HIT, KNOCK, KNEEL, DRAIN, CALM, SWAY, VICT, FLY, FLY2,
                   BG as BG0)

OW, OH = 1280, 720
from PIL import ImageFont
FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 46)
BIG = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 96)

KCH = PS(18, (-30, 55), (-40, 60), (35, 15), (-35, -30))
KAME = PS(12, (88, 90), (80, 85), (38, 18), (-38, -30))

GOKU = [(0, STANCE, 170), (0.9, STANCE, 170), (1.2, CROUCH, 170), (2.0, POWER, 170), (2.2, STANCE, 170),
        (2.4, DASH, 215), (2.75, DASH, 380), (2.95, PUNCH, 405), (3.2, STANCE, 400), (3.4, HIT, 382),
        (3.55, STANCE, 395), (3.72, PUNCH, 410), (4.0, PUNCH, 410), (4.35, KNOCK, 345), (4.9, KNEEL, 370),
        (6.0, KNEEL, 372), (6.4, CALM, 380), (6.9, SWAY, 358), (7.2, STANCE, 400), (7.5, SWAY, 368),
        (7.8, CALM, 395), (8.0, KCH, 380), (8.2, KAME, 385), (8.9, KAME, 385), (9.3, STANCE, 385),
        (9.6, VICT, 385), (10, VICT, 385)]
MORO = [(0, STANCE, 470), (2.8, STANCE, 470), (3.0, HIT, 480), (3.2, PUNCH, 462), (3.5, STANCE, 470),
        (3.72, PUNCH, 462), (4.0, PUNCH, 462), (4.35, KNOCK, 505), (4.8, STANCE, 490), (5.2, DRAIN, 480),
        (6.0, DRAIN, 480), (6.4, STANCE, 460), (6.9, PUNCH, 425), (7.15, STANCE, 440), (7.4, PUNCH, 420),
        (7.8, STANCE, 450), (8.0, STANCE, 470), (8.3, HIT, 482), (8.6, FLY, 535), (9.0, FLY2, 590)]
CAMK = [(0, 320, 185, 1.0), (0.8, 250, 195, 1.18), (2.2, 290, 195, 1.1), (2.9, 430, 205, 1.35),
        (3.7, 436, 210, 1.75), (4.4, 420, 205, 1.2), (4.8, 430, 205, 1.3), (5.5, 425, 208, 1.55),
        (6.2, 400, 205, 1.5), (6.7, 390, 195, 1.25), (7.6, 400, 200, 1.2), (8.1, 420, 205, 1.5),
        (8.5, 470, 195, 1.4), (9.1, 540, 150, 1.2), (9.6, 420, 200, 1.1), (10, 380, 190, 1.0)]
CAPS = [(0.2, 1.0, "GOKU vs MORO"), (1.0, 2.3, "Goku powers up!"), (2.3, 2.95, "Goku charges!"),
        (2.95, 4.4, "CLASH!"), (4.7, 6.2, "Moro drains Goku's power..."), (6.3, 8.0, "ULTRA INSTINCT!"),
        (8.0, 9.1, "KAMEHAMEHA!")]


def dk(c, f=.66): return tuple(int(v * f) for v in c[:3]) + (255,)


def LS(d, a, b, w, col, dark=None):
    L(d, a, b, w, dark or dk(col)); o = w * .14
    L(d, (a[0] - o, a[1] - o), (b[0] - o, b[1] - o), w * .72, col)


def CS(d, p, r, col):
    C(d, p, r, dk(col)); C(d, (p[0] - r * .1, p[1] - r * .1), r * .85, col)


def outline(lay, px=4):
    a = lay.getchannel('A'); bb = a.getbbox()
    if not bb: return lay
    pad = px + 6
    box = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(SZ[0], bb[2] + pad), min(SZ[1], bb[3] + pad))
    sub = a.crop(box).filter(ImageFilter.MaxFilter(2 * px + 1))
    ol = Image.new('RGBA', sub.size, (20, 12, 30, 255)); ol.putalpha(sub)
    ol = Image.alpha_composite(ol, lay.crop(box))
    out = Image.new('RGBA', SZ, (0, 0, 0, 0)); out.paste(ol, box[:2]); return out


def hairpoly(d, h, f, lean, polys, col, scale=1.0, jit=0, seed=0):
    th = math.radians(lean * .7); rnd = random.Random(seed)
    def tr(pt):
        x, y = pt[0] * scale, pt[1] * scale
        x += rnd.uniform(-jit, jit); y += rnd.uniform(-jit, jit)
        return (h[0] + f * (x * math.cos(th) + y * math.sin(th)), h[1] - (-x * math.sin(th) + y * math.cos(th)))
    P = [[tr(p) for p in poly] for poly in polys]
    for poly in P: PG(d, poly, dk(col, .72))
    for poly in P: PG(d, [(x - 1.0, y - 1.0) for x, y in poly], col)


GOKU_HAIR = [[(-8, 9), (-16, 36), (0, 12)], [(-3, 11), (3, 44), (9, 10)], [(4, 10), (22, 34), (14, 4)],
             [(-12, 4), (-34, 16), (-10, -3)], [(-12, -2), (-30, -10), (-11, -9)],
             [(2, 10), (11, -3), (10, 10)], [(9, 10), (21, -2), (15, 9)]]


def goku2(t, p, x, f, frame):
    lay = Image.new('RGBA', SZ, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); k = skeleton(p, x, f)
    OR = (247, 128, 22, 255); BL = (34, 74, 196, 255); SK = (255, 214, 172, 255)
    if t < 1.2: hair, eye = (24, 24, 34, 255), (60, 40, 20, 255)
    elif t < 6.3: hair, eye = (50, 170, 255, 255), (30, 130, 190, 255)
    else: hair, eye = (232, 236, 248, 255), (170, 220, 240, 255)
    LS(d, k['sh'], k['eB'], 11, BL); LS(d, k['eB'], k['hB'], 9, SK)
    LS(d, lerp(k['eB'], k['hB'], .5), lerp(k['eB'], k['hB'], .85), 10, BL); CS(d, k['hB'], 6, SK)
    LS(d, k['hip'], k['kB'], 17, OR); LS(d, k['kB'], k['fB'], 15, OR); LS(d, lerp(k['kB'], k['fB'], .6), k['fB'], 16, BL)
    LS(d, k['hip'], k['sh'], 29, OR); LS(d, lerp(k['hip'], k['sh'], .78), k['sh'], 27, BL)
    LS(d, k['hip'], lerp(k['hip'], k['sh'], .2), 30, BL)
    LS(d, k['hip'], k['kF'], 17, OR); LS(d, k['kF'], k['fF'], 15, OR); LS(d, lerp(k['kF'], k['fF'], .6), k['fF'], 16, BL)
    h = k['head']; L(d, k['sh'], h, 9, dk(SK)); CS(d, h, 13, SK)
    pw = 1 if 1.2 < t < 2.4 else 0
    hairpoly(d, h, f, p['lean'], GOKU_HAIR, hair, 1.15 if t > 6.3 else 1.0, 1.6 if pw else 0, frame)
    for ex in (4, 10.5):
        e = (h[0] + f * ex, h[1] + 1.5); C(d, e, 3.3, (255, 255, 255, 255)); C(d, (e[0] + f * .9, e[1]), 2.3, eye)
        C(d, (e[0] + f * .9, e[1]), 1.1, (15, 15, 20, 255)); C(d, (e[0] + f * 1.4, e[1] - .9), .7, (255, 255, 255, 255))
    L(d, (h[0] + f * 1, h[1] - 3.2), (h[0] + f * 7, h[1] - .6), 2, (20, 15, 20, 255))
    L(d, (h[0] + f * 8, h[1] - 1.5), (h[0] + f * 13.5, h[1] - 4.5), 2, (20, 15, 20, 255))
    if 1.2 < t < 2.3 or 4.3 < t < 6.0: C(d, (h[0] + f * 8.5, h[1] + 8), 2.6, (110, 30, 30, 255))
    else: L(d, (h[0] + f * 6, h[1] + 8), (h[0] + f * 11, h[1] + 7.5), 1.5, (120, 50, 40, 255))
    LS(d, k['sh'], k['eF'], 11, BL); LS(d, k['eF'], k['hF'], 9, SK)
    LS(d, lerp(k['eF'], k['hF'], .5), lerp(k['eF'], k['hF'], .85), 10, BL); CS(d, k['hF'], 6.5, SK)
    return outline(lay), k


def moro2(t, p, x, f, frame):
    lay = Image.new('RGBA', SZ, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); k = skeleton(p, x, f)
    SK = (150, 174, 162, 255); RB = (64, 42, 102, 255); TR = (130, 96, 182, 255)
    WH = (244, 244, 250, 255); BT = (36, 26, 58, 255); CP = (40, 22, 60, 255)
    drain = 4.9 < t < 6.2
    eye = (255, 70, 70, 255) if drain else (255, 225, 60, 255)
    h = k['head']; w = math.sin(t * 9) * 4
    PG(d, [(k['sh'][0], k['sh'][1] - 4), (k['sh'][0] - f * (38 + w), k['sh'][1] + 14), (k['hip'][0] - f * (50 + w), k['hip'][1] + 44),
           (k['hip'][0] - f * 4, k['hip'][1] + 8)], CP)
    PG(d, [(h[0] - f * 8, h[1] - 12), (h[0] - f * (32 + w * .4), h[1] + 6), (h[0] - f * (30 + w * .4), h[1] + 40), (h[0] - f * 8, h[1] + 14)], dk(WH, .8))
    LS(d, k['sh'], k['eB'], 12, RB); LS(d, k['eB'], k['hB'], 10, RB); CS(d, k['hB'], 6, SK)
    LS(d, k['hip'], k['kB'], 18, RB); LS(d, k['kB'], k['fB'], 16, RB); LS(d, lerp(k['kB'], k['fB'], .65), k['fB'], 17, BT)
    LS(d, k['hip'], k['sh'], 32, RB); LS(d, lerp(k['hip'], k['sh'], .88), k['sh'], 31, TR)
    LS(d, k['hip'], lerp(k['hip'], k['sh'], .18), 32, TR)
    LS(d, k['hip'], k['kF'], 18, RB); LS(d, k['kF'], k['fF'], 16, RB); LS(d, lerp(k['kF'], k['fF'], .65), k['fF'], 17, BT)
    CS(d, k['sh'], 10.5, TR); L(d, k['sh'], h, 9, dk(SK)); CS(d, h, 13, SK)
    PG(d, [(h[0] - f * 9, h[1] - 3), (h[0] - f * 27, h[1] - 16), (h[0] - f * 10, h[1] + 4)], SK)
    PG(d, [(h[0] - f * 14, h[1] - 4), (h[0] + f * 12, h[1] - 6), (h[0] + f * 6, h[1] - 19), (h[0] - f * 4, h[1] - 22), (h[0] - f * 15, h[1] - 15)], WH)
    PG(d, [(h[0] + f * 6, h[1] + 8), (h[0] + f * 9, h[1] + 28), (h[0] + f * 0, h[1] + 11)], WH)
    for ex in (4, 10.5):
        e = (h[0] + f * ex, h[1]); C(d, e, 3.1, eye); C(d, (e[0] + f * .6, e[1]), 1.2, (30, 10, 10, 255))
    L(d, (h[0] + f * 1, h[1] - 4.5), (h[0] + f * 7, h[1] - 1.2), 2, (30, 20, 40, 255))
    L(d, (h[0] + f * 8, h[1] - 2), (h[0] + f * 13.5, h[1] - 6), 2, (30, 20, 40, 255))
    L(d, (h[0] + f * 5, h[1] + 7.5), (h[0] + f * 11, h[1] + 8.5), 1.5, (60, 20, 50, 255))
    LS(d, k['sh'], k['eF'], 12, RB); LS(d, k['eF'], k['hF'], 10, RB); CS(d, k['hF'], 6.5, SK)
    return outline(lay), k


def aura_into(lay, cx, cy, col, size, jit, seed):
    d = ImageDraw.Draw(lay); rnd = random.Random(seed)
    for sc, al, lt in ((1.0, 80, 0), (0.8, 100, 60), (0.55, 130, 130)):
        pts = []
        for i in range(22):
            a = 2 * math.pi * i / 22; r = 1 + (rnd.random() - .5) * jit + (0.22 if i % 2 else 0)
            rx = 30 * size * sc * r; ry = 62 * size * sc * r * (1.3 if math.sin(a) < 0 else .9)
            pts.append(((cx + math.cos(a) * rx) * S, (cy + math.sin(a) * ry) * S))
        d.polygon(pts, fill=tuple(min(255, v + lt) for v in col) + (al,))


def glow(layer, r=6):
    sm_ = layer.resize((SZ[0] // 4, SZ[1] // 4), Image.BILINEAR).filter(ImageFilter.GaussianBlur(r))
    return sm_.resize(SZ, Image.BILINEAR)


def comp(a, b): return Image.alpha_composite(a, b)


def make_bg2():
    im = BG0.copy(); d = ImageDraw.Draw(im); rnd = random.Random(11)
    for _ in range(70):
        x, y = rnd.uniform(0, 640), rnd.uniform(0, 150); r = rnd.uniform(.4, 1.2)
        C(d, (x, y), r, (255, 235, 220, int(rnd.uniform(90, 230))))
    for cx, cy, sc in ((90, 70, 1.0), (400, 50, 1.4), (560, 95, .8)):
        for dx, dy, r in ((0, 0, 26), (24, 4, 20), (-24, 5, 18), (10, -10, 18)):
            C(d, (cx + dx * sc, cy + dy * sc), r * sc, (120, 50, 90, 90))
    for x, y, w in ((60, 120, 26), (250, 90, 18), (560, 140, 22), (480, 70, 14)):
        PG(d, [(x - w, y), (x + w, y), (x + w * .5, y + w * .9), (x - w * .4, y + w * 1.3)], (60, 28, 62, 255))
    return im


BG = make_bg2()
yy, xx = np.mgrid[0:OH, 0:OW]
dist = np.sqrt(((xx - OW / 2) / (OW / 2)) ** 2 + ((yy - OH / 2) / (OH / 2)) ** 2)
VIG = Image.fromarray((np.clip((dist - .65) / .75, 0, 1) ** 1.5 * 150).astype(np.uint8))
VIGL = Image.new('RGBA', (OW, OH), (0, 0, 0, 255)); VIGL.putalpha(VIG)


def cam(t):
    if t <= CAMK[0][0]: return CAMK[0][1:]
    for i in range(len(CAMK) - 1):
        a, b = CAMK[i], CAMK[i + 1]
        if a[0] <= t <= b[0]:
            u = sm((t - a[0]) / (b[0] - a[0])); return tuple(a[j] + (b[j] - a[j]) * u for j in (1, 2, 3))
    return CAMK[-1][1:]


def overlay(img, col, a):
    if a <= 0: return img
    return comp(img, Image.new('RGBA', SZ, col[:3] + (int(min(255, a)),)))


def text(img, s, y, font, col=(255, 255, 255, 255)):
    d = ImageDraw.Draw(img); bb = d.textbbox((0, 0), s, font=font); x = (OW - (bb[2] - bb[0])) / 2
    for dx in (-3, 0, 3):
        for dy in (-3, 0, 3): d.text((x + dx, y + dy), s, font=font, fill=(0, 0, 0, 255))
    d.text((x, y), s, font=font, fill=col)


def render(frame):
    t = frame / FPS
    img = BG.copy()
    gp, gx = state(GOKU, t); mp, mx = state(MORO, t); alive = t < 9.0
    d = ImageDraw.Draw(img)
    if 1.0 < t < 2.3:
        rnd = random.Random(7)
        for i in range(18):
            ox = rnd.uniform(-60, 60); sp = rnd.uniform(40, 120); a = t - 1.0; y = GROUND - sp * a; x = 170 + ox
            if y < GROUND:
                s_ = rnd.uniform(2, 5.5); PG(d, [(x, y - s_), (x + s_, y), (x, y + s_), (x - s_, y)], (160, 115, 95, 255))
    al = Image.new('RGBA', SZ, (0, 0, 0, 0))
    if 1.0 <= t < 6.2:
        size = (0.4 + 0.9 * min(1, (t - 1.0) / 1.2)) if t < 2.2 else 1.0
        if 4.6 < t < 6.2: size = 0.55
        aura_into(al, gx, GROUND - 60, (40, 140, 255), size, .35, frame)
    elif 6.2 <= t < 9.6: aura_into(al, gx, GROUND - 60, (200, 215, 240), .95, .15, frame)
    if alive: aura_into(al, mx, GROUND - 60, (130, 45, 200), 1.35 if 4.6 < t < 6.2 else .65, .3, frame + 99)
    img = comp(img, glow(al)); img = comp(img, al)
    if 6.5 < t < 8.0:
        for lag, a_ in ((0.14, 55), (0.07, 110)):
            gp2, gx2 = state(GOKU, t - lag); lay, _ = goku2(t, gp2, gx2, 1, frame)
            lay.putalpha(lay.getchannel('A').point(lambda a, a_=a_: int(a * a_ / 255))); img = comp(img, lay)
    mk = None
    if alive: lay, mk = moro2(t, mp, mx, -1, frame); img = comp(img, lay)
    lay, gk = goku2(t, gp, gx, 1, frame); img = comp(img, lay)

    fx = Image.new('RGBA', SZ, (0, 0, 0, 0)); d = ImageDraw.Draw(fx)
    if 2.3 < t < 2.95:
        rnd = random.Random(frame)
        for _ in range(16):
            y = rnd.uniform(140, 290); x = rnd.uniform(120, 440); l = rnd.uniform(60, 160)
            d.line([(x * S, y * S), ((x - l) * S, y * S)], fill=(255, 255, 255, 180), width=2 * S)
    if 5.1 < t < 6.1 and mk:
        for ph in range(4):
            pts = []
            for i in range(21):
                s_ = i / 20; a = lerp(mk['hF'], (gk['sh'][0], gk['sh'][1] + 6), s_)
                off = math.sin(s_ * 9 + t * 18 + ph * 1.7) * 11 * math.sin(math.pi * s_)
                pts.append((a[0] * S, (a[1] + off + (ph - 1.5) * 3) * S))
            d.line(pts, fill=(160, 60, 230, 230), width=4 * S); d.line(pts, fill=(235, 190, 255, 240), width=2 * S)
        C(d, mk['hF'], 9 + 2 * math.sin(t * 25), (200, 100, 255, 220))
    # Kamehameha: charge orb then beam
    if 7.8 <= t < 8.2:
        a = sm((t - 7.8) / .4); c = lerp(gk['hF'], gk['hB'], .5); c = (c[0] - 6, c[1])
        r = 4 + 14 * a
        C(d, c, r * 1.6, (80, 160, 255, 120)); C(d, c, r, (190, 235, 255, 255)); C(d, c, r * .5, (255, 255, 255, 255))
    if 8.2 <= t < 9.0:
        age = t - 8.2; x0 = gk['hF'][0] + 4; y0 = gk['hF'][1]; head = min(x0 + age * 1700, 760)
        th = 34 * sm(age / .12) * (1 - sm((age - .55) / .25)) + 1
        for wmul, col in ((1.0, (60, 140, 255, 150)), (.68, (130, 210, 255, 220)), (.36, (255, 255, 255, 255))):
            hh = th * wmul
            d.polygon([(x0 * S, (y0 - hh * .35) * S), (head * S, (y0 - hh) * S), ((head + 16) * S, y0 * S), (head * S, (y0 + hh) * S),
                       (x0 * S, (y0 + hh * .35) * S)], fill=col)
        C(d, (x0, y0), th * .85, (200, 240, 255, 230))
    for t0, mr, big, cx, cy in ((2.95, 120, 1, 436, 195), (3.35, 120, 1, 436, 195), (3.72, 240, 2, 436, 195), (8.3, 260, 2, 478, 195)):
        age = t - t0
        if 0 <= age < 0.5:
            r = (age / 0.5) ** .6 * mr * S; X, Y = cx * S, cy * S; a = int(255 * (1 - age / .5))
            d.ellipse([X - r, Y - r, X + r, Y + r], outline=(255, 255, 255, a), width=int((5 + 3 * big) * (1 - age / .5) * S) + 1)
            if age < 0.18:
                for i in range(10):
                    an = i * math.pi / 5 + t0; R1 = 14 * S; R2 = (30 + 40 * big) * S
                    d.polygon([(X + math.cos(an - .12) * R1, Y + math.sin(an - .12) * R1), (X + math.cos(an) * R2, Y + math.sin(an) * R2),
                               (X + math.cos(an + .12) * R1, Y + math.sin(an + .12) * R1)], fill=(255, 240, 150, 235))
    for t0, px_ in ((3.72, 392), (3.72, 482), (4.35, 345), (4.35, 505), (8.3, 470)):
        age = t - t0
        if 0 <= age < .7:
            rnd = random.Random(int(t0 * 10 + px_))
            for i in range(6):
                ox = rnd.uniform(-18, 18) * (1 + age * 3); r = (6 + 22 * age * (1 + rnd.random())) * S
                X, Y = (px_ + ox) * S, (GROUND - 6 - age * 18 * rnd.random()) * S; a = int(150 * (1 - age / .7))
                d.ellipse([X - r, Y - r * .7, X + r, Y + r * .7], fill=(205, 175, 150, a))
    if 9.0 <= t < 9.8:
        age = t - 9.0; cx, cy = 595 * S, 105 * S
        for rf, col in ((1.0, (255, 70, 10)), (.72, (255, 165, 30)), (.45, (255, 245, 170))):
            r = (age / .8) ** .55 * 190 * rf * S; a = int(255 * (1 - age / .8))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (a,))
    gl = glow(fx, 7); img = comp(img, gl); img = comp(img, gl); img = comp(img, fx)
    if 4.8 < t < 6.2: img = overlay(img, (90, 20, 120), 55)
    if 6.3 < t < 8.3: img = overlay(img, (10, 20, 70), 60)
    if 6.2 <= t < 6.5: img = overlay(img, (255, 255, 255), 255 * (1 - (t - 6.2) / .3))
    if 8.3 <= t < 8.6: img = overlay(img, (255, 255, 255), 200 * (1 - (t - 8.3) / .3))
    if 9.0 <= t < 9.25: img = overlay(img, (255, 255, 230), 230 * (1 - (t - 9.0) / .25))
    cx, cy, z = cam(t); sh = 0
    if 1.2 < t < 2.2: sh = 1.5
    if 3.72 < t < 4.1 or 8.3 < t < 8.9 or 9.0 < t < 9.4: sh = 5
    if sh:
        rnd = random.Random(frame); cx += rnd.uniform(-sh, sh); cy += rnd.uniform(-sh, sh)
    cw, ch = W / z, H / z; cx = min(max(cx, cw / 2), W - cw / 2); cy = min(max(cy, ch / 2), H - ch / 2)
    box = (int((cx - cw / 2) * S), int((cy - ch / 2) * S), int((cx + cw / 2) * S), int((cy + ch / 2) * S))
    out = img.convert('RGB').crop(box).resize((OW, OH), Image.LANCZOS)
    if 3.72 <= t < 3.8 or 8.3 <= t < 8.37: out = ImageOps.invert(out)
    out = out.convert('RGBA'); out = comp(out, VIGL)
    for a, b, s in CAPS:
        if a <= t < b: text(out, s, 600, FONT)
    if t >= 9.4: text(out, "VICTORY!", 200, BIG, (255, 220, 60, 255))
    return out.convert('RGB')


if __name__ == '__main__':
    if sys.argv[1] == 'test':
        for tt in [float(a) for a in sys.argv[2:]]: render(int(tt * FPS)).save(f't2_{tt}.png')
    else:
        a, b = int(sys.argv[1]), int(sys.argv[2]); os.makedirs('frames2', exist_ok=True)
        for i in range(a, b): render(i).save(f'frames2/f_{i:04d}.png')
