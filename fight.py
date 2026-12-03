import math, random, sys, os
from PIL import Image, ImageDraw, ImageFont

W, H, S, FPS, DUR = 640, 360, 3, 24, 10.0
GROUND = 285
SZ = (W * S, H * S)
FONT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 24 * S)
BIG = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 46 * S)


def sm(u):
    u = max(0, min(1, u)); return u * u * (3 - 2 * u)


def lerp(a, b, u): return (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)


KEYS = ['lean', 'af1', 'af2', 'ab1', 'ab2', 'lf1', 'lf2', 'lb1', 'lb2', 'dy']


def PS(lean=0, af=(0, 0), ab=(0, 0), lf=(0, 0), lb=(0, 0), dy=0):
    return dict(lean=lean, af1=af[0], af2=af[1], ab1=ab[0], ab2=ab[1],
                lf1=lf[0], lf2=lf[1], lb1=lb[0], lb2=lb[1], dy=dy)


def state(kf, t):
    if t <= kf[0][0]: return dict(kf[0][1]), kf[0][2]
    for i in range(len(kf) - 1):
        t0, p0, x0 = kf[i]; t1, p1, x1 = kf[i + 1]
        if t0 <= t <= t1:
            u = sm((t - t0) / (t1 - t0)) if t1 > t0 else 1
            return {k: p0[k] + (p1[k] - p0[k]) * u for k in KEYS}, x0 + (x1 - x0) * u
    return dict(kf[-1][1]), kf[-1][2]


STANCE = PS(10, (55, 125), (35, 110), (25, 10), (-22, -30))
CROUCH = PS(5, (25, 15), (-25, -15), (30, 5), (-30, -5))
POWER = PS(-5, (40, 30), (-40, -30), (32, 8), (-32, -8))
DASH = PS(62, (-70, -80), (-50, -70), (55, 15), (-70, -50), -10)
PUNCH = PS(25, (90, 90), (25, 140), (40, 15), (-35, -40))
HIT = PS(-30, (80, 40), (120, 100), (10, 45), (-25, 50))
KNOCK = PS(-40, (110, 70), (150, 120), (20, 55), (-15, 70), -6)
KNEEL = PS(-15, (30, 20), (40, 60), (75, -10), (-35, -85))
DRAIN = PS(0, (95, 100), (80, 95), (15, 5), (-15, -10))
CALM = PS(0, (15, 10), (-15, -10), (12, 3), (-12, -3))
SWAY = PS(-35, (60, 30), (100, 60), (20, 10), (-30, -10))
VICT = PS(5, (175, 170), (25, 15), (18, 5), (-18, -5))
FLY = PS(-75, (110, 100), (150, 140), (40, 20), (10, 50), -90)
FLY2 = PS(-80, (120, 110), (150, 140), (40, 20), (10, 50), -170)

GOKU = [(0, STANCE, 170), (0.9, STANCE, 170), (1.2, CROUCH, 170), (2.0, POWER, 170), (2.2, STANCE, 170),
        (2.4, DASH, 215), (2.75, DASH, 380), (2.95, PUNCH, 405), (3.2, STANCE, 400), (3.4, HIT, 382),
        (3.55, STANCE, 395), (3.72, PUNCH, 410), (4.0, PUNCH, 410), (4.35, KNOCK, 345), (4.9, KNEEL, 370),
        (6.0, KNEEL, 372), (6.4, CALM, 380), (6.9, SWAY, 358), (7.2, STANCE, 400), (7.5, SWAY, 368),
        (7.8, CALM, 395), (8.0, STANCE, 412), (8.3, PUNCH, 436), (8.7, PUNCH, 436), (9.1, STANCE, 436),
        (9.5, VICT, 436), (10, VICT, 436)]
MORO = [(0, STANCE, 470), (2.8, STANCE, 470), (3.0, HIT, 480), (3.2, PUNCH, 462), (3.5, STANCE, 470),
        (3.72, PUNCH, 462), (4.0, PUNCH, 462), (4.35, KNOCK, 505), (4.8, STANCE, 490), (5.2, DRAIN, 480),
        (6.0, DRAIN, 480), (6.4, STANCE, 460), (6.9, PUNCH, 425), (7.15, STANCE, 440), (7.4, PUNCH, 420),
        (7.8, STANCE, 450), (8.2, STANCE, 470), (8.45, HIT, 480), (8.7, FLY, 525), (9.0, FLY2, 575)]

CAPS = [(0.2, 1.0, "GOKU vs MORO"), (1.0, 2.3, "Goku powers up!"), (2.3, 2.95, "Goku charges!"),
        (2.95, 4.4, "CLASH!"), (4.7, 6.2, "Moro drains Goku's power..."), (6.3, 8.1, "ULTRA INSTINCT!"),
        (8.2, 9.1, "FINAL STRIKE!")]


def L(d, a, b, w, c):
    a = (a[0] * S, a[1] * S); b = (b[0] * S, b[1] * S); w *= S
    d.line([a, b], fill=c, width=int(w)); r = w / 2
    for p in (a, b): d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=c)


def C(d, p, r, c):
    x, y, r = p[0] * S, p[1] * S, r * S
    d.ellipse([x - r, y - r, x + r, y + r], fill=c)


def PG(d, pts, c): d.polygon([(x * S, y * S) for x, y in pts], fill=c)


def vec(a, f):
    r = math.radians(a); return (f * math.sin(r), math.cos(r))


def skeleton(p, x, f):
    UA, FA, TH, SH, TL, NK = 24, 22, 28, 28, 46, 20
    ft = lambda a, b: TH * math.cos(math.radians(a)) + SH * math.cos(math.radians(b))
    maxf = max(ft(p['lf1'], p['lf2']), ft(p['lb1'], p['lb2']))
    hip = (x, GROUND - maxf + p['dy'])
    ep = lambda o, a, l: (o[0] + vec(a, f)[0] * l, o[1] + vec(a, f)[1] * l)
    lr = math.radians(p['lean'])
    sh = (hip[0] + f * math.sin(lr) * TL, hip[1] - math.cos(lr) * TL)
    head = (sh[0] + f * math.sin(lr) * NK, sh[1] - math.cos(lr) * NK)
    k = dict(hip=hip, sh=sh, head=head, lean=p['lean'])
    k['kF'] = ep(hip, p['lf1'], TH); k['fF'] = ep(k['kF'], p['lf2'], SH)
    k['kB'] = ep(hip, p['lb1'], TH); k['fB'] = ep(k['kB'], p['lb2'], SH)
    k['eF'] = ep(sh, p['af1'], UA); k['hF'] = ep(k['eF'], p['af2'], FA)
    k['eB'] = ep(sh, p['ab1'], UA); k['hB'] = ep(k['eB'], p['ab2'], FA)
    return k


def spikes(d, h, f, lean, col, n, ln, jit=0, seed=0):
    rnd = random.Random(seed)
    for i in range(n):
        a = -105 + 210 * i / (n - 1) + lean * 0.4
        L_ = ln * (1.15 if i % 2 else 0.8) + rnd.random() * jit
        def pt(ang, r):
            rr = math.radians(ang); return (h[0] + f * math.sin(rr) * r, h[1] - math.cos(rr) * r)
        PG(d, [pt(a - 11, 11), pt(a, 11 + L_), pt(a + 11, 11)], col)
    C(d, h, 12.5, col)


def goku(t, p, x, f, frame):
    lay = Image.new('RGBA', SZ, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    k = skeleton(p, x, f)
    OR = (245, 125, 20, 255); BL = (30, 70, 190, 255); SK = (255, 213, 170, 255)
    if t < 1.2: hair, eye, spk = (22, 22, 32, 255), (10, 10, 10, 255), 0
    elif t < 6.3: hair, eye, spk = (45, 165, 255, 255), (150, 235, 255, 255), 6 if 1.2 < t < 2.4 else 0
    else: hair, eye, spk = (228, 232, 244, 255), (200, 240, 255, 255), 0
    # back arm
    L(d, k['sh'], k['eB'], 11, BL); L(d, k['eB'], k['hB'], 9, SK)
    L(d, lerp(k['eB'], k['hB'], .5), lerp(k['eB'], k['hB'], .85), 10, BL); C(d, k['hB'], 6, SK)
    # back leg
    L(d, k['hip'], k['kB'], 16, OR); L(d, k['kB'], k['fB'], 14, OR)
    L(d, lerp(k['kB'], k['fB'], .6), k['fB'], 15, BL)
    # torso
    L(d, k['hip'], k['sh'], 28, OR); L(d, lerp(k['hip'], k['sh'], .8), k['sh'], 26, BL)
    L(d, k['hip'], lerp(k['hip'], k['sh'], .2), 28, BL)
    # front leg
    L(d, k['hip'], k['kF'], 16, OR); L(d, k['kF'], k['fF'], 14, OR)
    L(d, lerp(k['kF'], k['fF'], .6), k['fF'], 15, BL)
    # head
    h = k['head']; C(d, h, 13, SK)
    spikes(d, h, f, p['lean'], hair, 7, 20 + (4 if t > 6.3 else 0), spk, frame)
    # face (covers lower hair edge)
    fc = (h[0] + f * 3, h[1] + 3)
    for ex in (4, 10):
        e = (h[0] + f * ex, h[1] + 1); C(d, e, 2.6, (255, 255, 255, 255)); C(d, (e[0] + f * .8, e[1]), 1.7, eye if t < 1.2 or t > 6.3 else (30, 90, 160, 255))
    L(d, (h[0] + f * 2, h[1] - 3), (h[0] + f * 7, h[1] - 1), 1.6, (20, 20, 20, 255))
    L(d, (h[0] + f * 8, h[1] - 3), (h[0] + f * 12, h[1] - 5), 1.6, (20, 20, 20, 255))
    L(d, (h[0] + f * 5, h[1] + 8), (h[0] + f * 10, h[1] + 8), 1.4, (120, 50, 40, 255))
    # front arm
    L(d, k['sh'], k['eF'], 11, BL); L(d, k['eF'], k['hF'], 9, SK)
    L(d, lerp(k['eF'], k['hF'], .5), lerp(k['eF'], k['hF'], .85), 10, BL); C(d, k['hF'], 6.5, SK)
    return lay, k


def moro(t, p, x, f, frame):
    lay = Image.new('RGBA', SZ, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    k = skeleton(p, x, f)
    SK = (150, 172, 160, 255); RB = (62, 40, 98, 255); TR = (125, 92, 175, 255)
    WH = (242, 242, 248, 255); BT = (35, 25, 55, 255)
    eye = (255, 230, 60, 255) if not (4.9 < t < 6.2) else (255, 60, 60, 255)
    h = k['head']
    # hair behind
    PG(d, [(h[0] - f * 8, h[1] - 12), (h[0] - f * 30, h[1] + 6), (h[0] - f * 28, h[1] + 36), (h[0] - f * 8, h[1] + 14)], WH)
    L(d, k['sh'], k['eB'], 12, RB); L(d, k['eB'], k['hB'], 10, RB); C(d, k['hB'], 6, SK)
    L(d, k['hip'], k['kB'], 17, RB); L(d, k['kB'], k['fB'], 15, RB); L(d, lerp(k['kB'], k['fB'], .65), k['fB'], 16, BT)
    L(d, k['hip'], k['sh'], 31, RB); L(d, lerp(k['hip'], k['sh'], .9), k['sh'], 30, TR)
    L(d, k['hip'], lerp(k['hip'], k['sh'], .18), 31, TR)
    L(d, k['hip'], k['kF'], 17, RB); L(d, k['kF'], k['fF'], 15, RB); L(d, lerp(k['kF'], k['fF'], .65), k['fF'], 16, BT)
    C(d, k['sh'], 10, TR)
    C(d, h, 13, SK)
    # ears + hair cap + beard
    PG(d, [(h[0] - f * 9, h[1] - 3), (h[0] - f * 24, h[1] - 14), (h[0] - f * 10, h[1] + 3)], SK)
    PG(d, [(h[0] - f * 13, h[1] - 4), (h[0] + f * 12, h[1] - 6), (h[0] + f * 5, h[1] - 18), (h[0] - f * 4, h[1] - 20), (h[0] - f * 14, h[1] - 14)], WH)
    PG(d, [(h[0] + f * 6, h[1] + 8), (h[0] + f * 8, h[1] + 25), (h[0] + f * 1, h[1] + 11)], WH)
    for ex in (4, 10):
        e = (h[0] + f * ex, h[1] + 0); C(d, e, 2.6, eye); C(d, (e[0] + f * .6, e[1]), 1.1, (30, 10, 10, 255))
    L(d, (h[0] + f * 2, h[1] - 4), (h[0] + f * 7, h[1] - 1), 1.7, (30, 20, 40, 255))
    L(d, (h[0] + f * 8, h[1] - 3), (h[0] + f * 12, h[1] - 6), 1.7, (30, 20, 40, 255))
    L(d, k['sh'], k['eF'], 12, RB); L(d, k['eF'], k['hF'], 10, RB); C(d, k['hF'], 6.5, SK)
    return lay, k


def aura(base, cx, cy, col, size, jit, seed):
    lay = Image.new('RGBA', SZ, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); rnd = random.Random(seed)
    for sc, al, lt in ((1.0, 70, 0), (0.8, 90, 60), (0.55, 115, 130)):
        pts = []
        for i in range(22):
            a = 2 * math.pi * i / 22; r = 1 + (rnd.random() - .5) * jit + (0.22 if i % 2 else 0)
            rx = 30 * size * sc * r; ry = 62 * size * sc * r * (1.3 if math.sin(a) < 0 else .9)
            pts.append(((cx + math.cos(a) * rx) * S, (cy + math.sin(a) * ry) * S))
        d.polygon(pts, fill=tuple(min(255, v + lt) for v in col) + (al,))
    return Image.alpha_composite(base, lay)


def make_bg():
    im = Image.new('RGBA', SZ); d = ImageDraw.Draw(im)
    for y in range(H * S):
        u = y / (GROUND * S); u = min(u, 1)
        c = (int(35 + 190 * u), int(12 + 85 * u), int(55 + 20 * u - 30 * u * u), 255)
        d.line([(0, y), (W * S, y)], fill=c)
    C(d, (330, 205), 55, (255, 205, 130, 255))
    PG(d, [(0, 250), (60, 205), (110, 245), (170, 190), (240, 250), (330, 225), (420, 180), (500, 240), (570, 200), (640, 245), (640, 300), (0, 300)], (48, 20, 58, 255))
    PG(d, [(0, GROUND), (640, GROUND), (640, 360), (0, 360)], (84, 46, 44, 255))
    PG(d, [(0, GROUND), (640, GROUND), (640, GROUND + 5), (0, GROUND + 5)], (140, 85, 70, 255))
    rnd = random.Random(3)
    for _ in range(40):
        x = rnd.random() * 640; y = GROUND + 10 + rnd.random() * 60; w = 10 + rnd.random() * 30
        L(d, (x, y), (x + w, y + rnd.random() * 4), 2, (60, 32, 34, 255))
    return im


BG = make_bg()


def overlay(img, col, a):
    if a <= 0: return img
    return Image.alpha_composite(img, Image.new('RGBA', SZ, col[:3] + (int(min(255, a)),)))


def text(img, s, y, font, col=(255, 255, 255, 255)):
    d = ImageDraw.Draw(img); bb = d.textbbox((0, 0), s, font=font); w = bb[2] - bb[0]
    x = (W * S - w) / 2
    for dx in (-3, 3, 0, 0): 
        for dy in (-3, 3, 0, 0): d.text((x + dx * S / 2, y + dy * S / 2), s, font=font, fill=(0, 0, 0, 255))
    d.text((x, y), s, font=font, fill=col)


def render(frame):
    t = frame / FPS
    img = BG.copy()
    gp, gx = state(GOKU, t); mp, mx = state(MORO, t)
    moro_alive = t < 9.0
    # debris during power up
    if 1.0 < t < 2.3:
        d = ImageDraw.Draw(img); rnd = random.Random(7)
        for i in range(16):
            ox = rnd.uniform(-55, 55); sp = rnd.uniform(40, 110); a = t - 1.0
            y = GROUND - sp * a + 20 * a * a * 0; x = 170 + ox
            if y < GROUND:
                s_ = rnd.uniform(2, 5)
                PG(d, [(x, y - s_), (x + s_, y), (x, y + s_), (x - s_, y)], (150, 110, 90, 255))
    # auras
    jit = 0.35
    if 1.0 <= t < 6.2:
        size = 0.4 + 0.9 * min(1, (t - 1.0) / 1.2) if t < 2.2 else 1.0
        if 4.6 < t < 6.2: size = 0.55
        img = aura(img, gx, GROUND - 60, (40, 140, 255), size, jit, frame)
    elif 6.2 <= t < 9.6:
        img = aura(img, gx, GROUND - 60, (200, 215, 235), 0.95, 0.15, frame)
    if moro_alive:
        ms = 1.35 if 4.6 < t < 6.2 else 0.65
        img = aura(img, mx, GROUND - 60, (120, 40, 190), ms, 0.3, frame + 99)
    # ghosts for Goku during ultra instinct dodging
    if 6.5 < t < 8.0:
        for lag, al in ((0.14, 55), (0.07, 110)):
            gp2, gx2 = state(GOKU, t - lag); lay, _ = goku(t, gp2, gx2, 1, frame)
            lay.putalpha(lay.getchannel('A').point(lambda a, al=al: int(a * al / 255)))
            img = Image.alpha_composite(img, lay)
    mk = None
    if moro_alive:
        lay, mk = moro(t, mp, mx, -1, frame); img = Image.alpha_composite(img, lay)
    lay, gk = goku(t, gp, gx, 1, frame); img = Image.alpha_composite(img, lay)

    fx = Image.new('RGBA', SZ, (0, 0, 0, 0)); d = ImageDraw.Draw(fx)
    # speed lines
    if 2.3 < t < 2.95:
        rnd = random.Random(frame)
        for _ in range(14):
            y = rnd.uniform(140, 290); x = rnd.uniform(120, 440); l = rnd.uniform(60, 150)
            d.line([(x * S, y * S), ((x - l) * S, y * S)], fill=(255, 255, 255, 170), width=2 * S)
    # tendrils
    if 5.1 < t < 6.1 and mk:
        for ph in range(4):
            pts = []
            for i in range(21):
                s_ = i / 20; a = lerp(mk['hF'], (gk['sh'][0], gk['sh'][1] + 6), s_)
                off = math.sin(s_ * 9 + t * 18 + ph * 1.7) * 11 * math.sin(math.pi * s_)
                pts.append(((a[0]) * S, (a[1] + off + (ph - 1.5) * 3) * S))
            d.line(pts, fill=(160, 60, 230, 220), width=4 * S); d.line(pts, fill=(230, 180, 255, 230), width=2 * S)
        C(d, mk['hF'], 9 + 2 * math.sin(t * 25), (190, 90, 255, 200))
    # shockwave rings + burst
    for t0, mr, big in ((2.95, 120, 1), (3.35, 120, 1), (3.72, 240, 2)):
        age = t - t0
        if 0 <= age < 0.5:
            r = (age / 0.5) ** .6 * mr * S; cx, cy = 436 * S, 195 * S; a = int(255 * (1 - age / 0.5))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, a), width=int((5 + 3 * big) * (1 - age / .5) * S) + 1)
            if age < 0.18:
                for i in range(10):
                    an = i * math.pi / 5 + t0; R1 = 14 * S; R2 = (30 + 40 * big) * S
                    d.polygon([(cx + math.cos(an - .12) * R1, cy + math.sin(an - .12) * R1), (cx + math.cos(an) * R2, cy + math.sin(an) * R2),
                               (cx + math.cos(an + .12) * R1, cy + math.sin(an + .12) * R1)], fill=(255, 240, 150, 230))
    # final blow shock
    if 8.4 <= t < 8.9:
        age = t - 8.4; r = (age / .5) ** .6 * 200 * S; cx, cy = 450 * S, 190 * S
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(255, 255, 255, int(255 * (1 - age / .5))), width=8 * S)
    # explosion
    if 9.0 <= t < 9.8:
        age = t - 9.0; cx, cy = 575 * S, 105 * S
        for rf, col in ((1.0, (255, 70, 10)), (.72, (255, 165, 30)), (.45, (255, 245, 170))):
            r = (age / .8) ** .55 * 190 * rf * S; a = int(255 * (1 - age / .8))
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (a,))
    img = Image.alpha_composite(img, fx)
    # tints / flashes
    if 4.8 < t < 6.2: img = overlay(img, (90, 20, 120), 55)
    if 6.3 < t < 8.3: img = overlay(img, (10, 20, 70), 60)
    if 6.2 <= t < 6.5: img = overlay(img, (255, 255, 255), 255 * (1 - (t - 6.2) / .3))
    if 8.4 <= t < 8.7: img = overlay(img, (255, 255, 255), 255 * (1 - (t - 8.4) / .3))
    if 9.0 <= t < 9.25: img = overlay(img, (255, 255, 230), 230 * (1 - (t - 9.0) / .25))
    if 3.72 <= t < 3.85: img = overlay(img, (255, 255, 255), 140)
    # captions
    for a, b, s in CAPS:
        if a <= t < b: text(img, s, 300 * S, FONT)
    if t >= 9.3: text(img, "VICTORY!", 120 * S, BIG, (255, 220, 60, 255))
    # shake
    sh = 0
    if 1.2 < t < 2.2: sh = 2
    if 3.72 < t < 4.1 or 8.4 < t < 8.9 or 9.0 < t < 9.4: sh = 6
    if sh:
        rnd = random.Random(frame); dx, dy = rnd.uniform(-sh, sh) * S, rnd.uniform(-sh, sh) * S
        img = img.transform(SZ, Image.AFFINE, (1, 0, -dx, 0, 1, -dy))
    return img.convert('RGB').resize((W * 2, H * 2), Image.LANCZOS)


if __name__ == '__main__':
    os.makedirs('frames', exist_ok=True)
    mode = sys.argv[1]
    if mode == 'test':
        for tt in [float(a) for a in sys.argv[2:]]:
            render(int(tt * FPS)).save(f'test_{tt}.png')
    else:
        n = int(DUR * FPS)
        for i in range(n):
            render(i).save(f'frames/f_{i:04d}.png')
