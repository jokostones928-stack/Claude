"""Doctoral Quest - Chapter 1 trailer. Renders a vertical 1080x1920 pixel-RPG movie with chiptune audio."""
import math, os, random, subprocess, sys, wave
HERE = os.path.dirname(os.path.abspath(__file__))
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = sys.argv[1] if len(sys.argv) > 1 else 'doctoral-quest-chapter1.mp4'
PREVIEW = float(sys.argv[2]) if len(sys.argv) > 2 else None
FPS, DUR = 30, 40.0
VW, VH = 1080, 1920
GW, GH, SC = 256, 176, 4                     # low-res game screen, scaled x4
GX, GY = (VW - GW*SC)//2, 300                # game screen position
FONT = os.path.join(HERE, 'fonts', 'PressStart2P.ttf')
from PIL import ImageFilter
def _px(n):
    f = ImageFont.truetype(os.path.join(HERE, 'fonts', 'Pixelify.ttf'), n); f.set_variation_by_name('SemiBold'); return f
def CZ(n):
    f = ImageFont.truetype(os.path.join(HERE, 'fonts', 'Cinzel.ttf'), n); f.set_variation_by_name('Black'); return f
F = {n: _px(int(n*1.45)) for n in (16, 24, 32, 40, 56, 72)}
NAVY, PANEL, INK, MUTE, YEL, RED, GRN, BLUE = (15,21,48), (24,32,74), (244,241,228), (169,176,214), (255,214,10), (255,90,78), (110,224,106), (95,184,255)

PAL = {'k':(22,22,28),'s':(227,169,121),'g':(10,10,10),'n':(36,53,107),'N':(24,36,76),'w':(246,246,240),'p':(29,29,36),'b':(13,13,16)}
HERO = ['...kkkk...','..kkkkkk..','..kssssk..','..gg.ggg..','..ssssss..','...ssss...','..nnnnnn..','.nnnwwnnn.','.snnwwnns.','..nnwwnn..','..NNNNNN..','..pp..pp..','..pp..pp..','..bb..bb..']
HERO2 = HERO[:11] + ['..pp.pp...','.pp...pp..','.bb...bb..']
LV = [('Seminar Proposal','The Proposal Committee',40,148),('Seminar Hasil','The Results Panel',170,126),('Promosi Doktor','The Promotion Committee',206,62)]
CP = (106, 110)
PATH = [(40,148), CP, (170,126), (206,62)]

rs = random.Random(7)
TREES = []
while len(TREES) < 34:
    x, y = rs.randint(0, 246), rs.randint(0, 166)
    if all(math.hypot(px-x, py-y) > 20 for px, py in PATH) and not (x < 70 and y < 30): TREES.append((x, y))
DOTS = [(rs.randint(0, 255), rs.randint(0, 175)) for _ in range(260)]
PHOTO = Image.open(os.path.join(HERE, 'stage1.jpg')).convert('RGB')

def spr(d, m, x, y, sc=1):
    for j, r in enumerate(m):
        for i, c in enumerate(r):
            if c != '.': d.rectangle([x+i*sc, y+j*sc, x+i*sc+sc-1, y+j*sc+sc-1], fill=PAL[c])

def gate(d, x, y, i, state, t):
    fin = i == 2; w, h = (22, 26) if fin else (16, 18)
    d.rectangle([x-w//2-1, y-h-1, x+w//2, y], fill=(0,0,0))
    d.rectangle([x-w//2, y-h, x+w//2-1, y-1], fill={'done':(201,195,176),'cur':(154,150,168),'lock':(93,90,108)}[state])
    for k in range(0, w, 4): d.rectangle([x-w//2+k, y-h-3, x-w//2+k+1, y-h-1], fill=(0,0,0))
    d.rectangle([x-3, y-8, x+2, y-1], fill=(42,29,18))
    if fin:
        d.rectangle([x-8, y-h-8, x+7, y-h-6], fill=(17,17,17)); d.rectangle([x-3, y-h-11, x+2, y-h-9], fill=(17,17,17))
    fx, fy = x+w//2-2, y-h-12; d.line([fx, fy, fx, fy+11], fill=(221,221,221))
    wv = int(t*4) % 2
    d.rectangle([fx+1, fy+wv, fx+6, fy+wv+3], fill={'done':GRN,'cur':YEL,'lock':RED}[state])
    if state == 'lock':
        d.rectangle([x-2, y-6, x+1, y-3], fill=YEL); d.rectangle([x-1, y-5, x, y-4], fill=(0,0,0))

def game_map(t, cleared, hero, lit):
    im = Image.new('RGB', (GW, GH), (62,143,62)); d = ImageDraw.Draw(im)
    for x, y in DOTS: d.rectangle([x, y, x+1, y], fill=(79,166,74))
    d.rectangle([4,4,64,26], fill=(0,0,0)); d.rectangle([5,5,63,25], fill=(231,223,79)); d.rectangle([5,20,63,25], fill=(185,177,47))
    d.rectangle([30,15,37,25], fill=(122,110,42))
    for i in range(5): d.rectangle([8+i*11, 8, 13+i*11, 12], fill=(159,211,255))
    d.ellipse([212,143,252,165], fill=(43,111,181)); d.rectangle([222,150,231,151], fill=(79,155,224))
    d.line(PATH, fill=(107,75,42), width=11, joint='curve'); d.line(PATH, fill=(217,183,121), width=7, joint='curve')
    if lit >= 1: d.line(PATH[:3], fill=(242,217,166), width=7, joint='curve')
    cx, cy = CP; d.rectangle([cx-1, cy-16, cx+1, cy], fill=(0,0,0)); d.line([cx, cy-15, cx, cy], fill=(238,238,238))
    d.rectangle([cx+1, cy-15+int(t*4)%2, cx+7, cy-11+int(t*4)%2], fill=(244,241,228)); d.rectangle([cx-3, cy, cx+3, cy+1], fill=(107,75,42))
    for x, y in TREES:
        d.rectangle([x+3,y+7,x+4,y+10], fill=(90,59,30)); d.rectangle([x,y+2,x+7,y+7], fill=(31,95,42))
        d.rectangle([x+1,y,x+6,y+4], fill=(47,125,54)); d.rectangle([x+2,y+1,x+3,y+2], fill=(70,160,76))
    for i, l in enumerate(LV):
        st = 'done' if i < cleared else 'cur' if i == cleared else 'lock'
        gate(d, l[2], l[3], i, st, t)
    if hero:
        hx, hy, moving = hero
        fr = HERO2 if moving and int(t*8) % 2 else HERO
        bob = 0 if moving else int(t*2) % 2
        d.rectangle([hx-5, hy+3, hx+4, hy+4], fill=(40,90,40))
        spr(d, fr, int(hx-5), int(hy-12-bob))
    return im

def battle(t, flash, shake, nod):
    im = Image.new('RGB', (GW, GH), (227,220,79)); d = ImageDraw.Draw(im)
    d.rectangle([0,0,255,13], fill=(245,245,240))
    for i in range(4): d.rectangle([20+i*62, 4, 59+i*62, 8], fill=(255,255,255))
    d.rectangle([96,26,165,71], fill=(0,0,0)); d.rectangle([98,28,163,69], fill=(250,250,246))
    d.line([(106,58),(122,40),(140,56)], fill=(192,57,43)); d.line([(122,40),(150,36)], fill=(192,57,43))
    d.rectangle([0,118,255,175], fill=(74,74,88)); d.rectangle([0,118,255,119], fill=YEL)
    cols = [(43,43,51),(143,179,138),(232,224,138),(111,143,95),(217,208,184)]
    for i, c in enumerate(cols):
        x = 140 + i*22 + (shake if flash else 0); yy = 86 + (int(t*2.5+i) % 2) - (2 if nod and int(t*6+i) % 2 else 0)
        d.rectangle([x, yy+10, x+11, yy+25], fill=c); d.rectangle([x+2, yy, x+9, yy+8], fill=(227,169,121))
        hc = [(184,192,216),(168,196,154),(22,22,28)][i % 3]
        if i in (0, 1, 3): d.rectangle([x+1, yy-1, x+10, yy+4], fill=hc); d.rectangle([x, yy+3, x+1, yy+11], fill=hc); d.rectangle([x+10, yy+3, x+11, yy+11], fill=hc)
        else: d.rectangle([x+2, yy-1, x+9, yy+1], fill=hc)
        d.rectangle([x+3, yy+4, x+4, yy+4], fill=(10,10,10)); d.rectangle([x+7, yy+4, x+8, yy+4], fill=(10,10,10))
    d.rectangle([118,108,255,121], fill=(107,75,42)); d.rectangle([118,108,255,110], fill=(138,98,55))
    if flash:
        ov = Image.new('RGB', (GW, GH), RED); im = Image.blend(im, ov, 0.0); d = ImageDraw.Draw(im)
        d.rectangle([118,70,255,121], outline=(255,255,255), width=2)
    for k, (ax, ac) in enumerate([(16, (199,154,58)), (64, (31,47,85))]):
        yy = 92 + int(t*2.2 + k) % 2
        d.rectangle([ax, yy+12, ax+13, yy+33], fill=ac); d.rectangle([ax+3, yy, ax+11, yy+9], fill=(227,169,121))
        d.rectangle([ax+3, yy-1, ax+11, yy+1], fill=(22,22,28)); d.rectangle([ax+4, yy+4, ax+5, yy+4], fill=(10,10,10)); d.rectangle([ax+9, yy+4, ax+10, yy+4], fill=(10,10,10))
        d.rectangle([ax+3, yy+34, ax+5, yy+39], fill=(34,34,34)); d.rectangle([ax+9, yy+34, ax+11, yy+39], fill=(34,34,34))
    spr(d, HERO, 34 + (shake if not flash and shake else 0), 90 + int(t*2) % 2, 3)
    if SUMMON[0] < t < SUMMON[1]:
        k = (t - SUMMON[0]) / (SUMMON[1] - SUMMON[0])
        ov = Image.new('RGBA', (GW, GH), (0,0,0,0)); od = ImageDraw.Draw(ov)
        for a in range(9):
            ang = math.pi*(0.15 + 0.7*a/8) + t*.6; ln = 200
            od.polygon([(128, -10), (128 + math.cos(ang)*ln - 6, -10 + math.sin(ang)*ln), (128 + math.cos(ang)*ln + 6, -10 + math.sin(ang)*ln)], fill=(255,214,90, int(110*math.sin(math.pi*k))))
        im = Image.alpha_composite(im.convert('RGBA'), ov).convert('RGB'); d = ImageDraw.Draw(im)
        py = int(lerp(-60, 8, ease(k/0.4)))
        ax = 108
        d.ellipse([ax-14, py+50, ax+40, py+58], fill=(255,230,140))
        d.rectangle([ax, py+18, ax+26, py+52], fill=(199,154,58)); d.rectangle([ax+5, py, ax+21, py+16], fill=(227,169,121))
        d.rectangle([ax+5, py-2, ax+21, py+2], fill=(22,22,28)); d.rectangle([ax+8, py+7, ax+10, py+8], fill=(10,10,10)); d.rectangle([ax+16, py+7, ax+18, py+8], fill=(10,10,10))
        d.rectangle([ax-6, py+20, ax, py+36], fill=(199,154,58)); d.rectangle([ax+26, py+10, ax+32, py+24], fill=(199,154,58))
        d.rectangle([ax+28, py+2, ax+31, py+10], fill=(255,255,255))
        if k > .6:
            for j in range(6):
                bx = int(lerp(ax+30, 150+j*20, (k-.6)/.4)); by = int(lerp(py+10, 95, (k-.6)/.4))
                d.rectangle([bx-3, by-3, bx+3, by+3], fill=(255,240,160))
    if LIMIT[0] < t < LIMIT[1]:
        k = (t - LIMIT[0]) / (LIMIT[1] - LIMIT[0])
        for j in range(5):
            y0 = 96 + j*6; x1 = int(lerp(60, 260, min(1, k*1.6)))
            d.line([(60, y0), (x1, y0 - 10 + j*4)], fill=[(255,255,255),(255,214,10),(95,184,255)][j % 3], width=2)
        if k > .55:
            r = int((k-.55)*160); d.ellipse([195-r, 98-r, 195+r, 98+r], outline=(255,255,255), width=3)
    return im

def typed(text, t0, t, cps=34):
    n = int(max(0, t - t0) * cps); return text[:n]

def wrap(d, text, font, width):
    words, lines, cur = text.split(' '), [], ''
    for w in words:
        test = (cur + ' ' + w).strip()
        if d.textlength(test, font=font) > width and cur: lines.append(cur); cur = w
        else: cur = test
    if cur: lines.append(cur)
    return lines

_BOX = {}
def box(d, xy, fill=None, out=None):
    x0, y0, x1, y1 = [int(v) for v in xy]; w, h = x1-x0, y1-y0
    if (w, h) not in _BOX:
        g = grad_fill((w, h), [(52,86,200), (28,52,150), (10,20,78)]).convert('RGBA')
        m = Image.new('L', (w, h)); ImageDraw.Draw(m).rounded_rectangle([0, 0, w-1, h-1], 22, fill=255); g.putalpha(m)
        ImageDraw.Draw(g).rounded_rectangle([3, 3, w-4, h-4], 20, outline=(236,240,255), width=5)
        ImageDraw.Draw(g).rounded_rectangle([9, 9, w-10, h-10], 15, outline=(110,140,230), width=1)
        _BOX[(w, h)] = g
    img = d._image
    sh = Image.new('L', (w, h)); ImageDraw.Draw(sh).rounded_rectangle([0, 0, w-1, h-1], 22, fill=150)
    img.paste((0,0,0), (x0+8, y0+10), sh)
    img.paste(_BOX[(w, h)], (x0, y0), _BOX[(w, h)])

def textbox(d, lines, t):
    box(d, (40, 1040, VW-40, 1360))
    y = 1068
    for ln in lines:
        for row in wrap(d, ln, F[32], VW-160):
            d.text((80, y), row, font=F[32], fill=INK); y += 60
    if lines and int(t*2.5) % 2: d.polygon([(VW-90, 1320), (VW-70, 1320), (VW-80, 1334)], fill=YEL)

def bar(d, x, y, w, h, frac, col, label, val):
    d.text((x, y-40), label, font=F[24], fill=INK)
    d.text((x+w, y-40), val, font=F[24], fill=INK, anchor='ra')
    d.rounded_rectangle([x-4, y-4, x+w+4, y+h+4], 8, fill=(4,8,28), outline=(200,210,240), width=2)
    fw = int(w*max(0, min(1, frac)))
    if fw > 2:
        d.rounded_rectangle([x, y, x+fw, y+h], 6, fill=col)
        d.rectangle([x+4, y+3, x+fw-4, y+h//3], fill=tuple(min(255, c+70) for c in col))

def header(d, sub):
    img = d._image; tw = H_DOC.width + H_QUEST.width - 30
    paste_c(img, H_DOC, VW//2 - tw/2 + H_DOC.width/2, 120); paste_c(img, H_QUEST, VW//2 + tw/2 - H_QUEST.width/2, 120)
    d.text((VW//2, 212), sub, font=F[24], fill=MUTE, anchor='mm')

def frame_screen(img, gimg, shake=0):
    big = gimg.resize((GW*SC, GH*SC), Image.NEAREST)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([GX-18+shake, GY-18, GX+GW*SC+17+shake, GY+GH*SC+17], 16, fill=(10,20,78), outline=(236,240,255), width=5)
    d.rectangle([GX-6+shake, GY-6, GX+GW*SC+5+shake, GY+GH*SC+5], fill=(0,0,0))
    img.paste(big, (GX+shake, GY))

def lerp(a, b, k): return a + (b-a)*max(0, min(1, k))
def ease(k): k = max(0, min(1, k)); return k*k*(3-2*k)

SILVER = [(255,255,255), (205,214,232), (128,140,176)]
GOLD = [(255,244,180), (243,193,64), (168,104,18)]
def grad_fill(size, stops):
    w, h = size; y = np.linspace(0, 1, h)[:, None]
    a, b, c = [np.array(x, float) for x in stops]
    col = np.where(y[..., None] < .5, a + (b-a)*(y[..., None]*2), b + (c-b)*(y[..., None]*2-1))
    return Image.fromarray(np.repeat(col, w, axis=1).astype(np.uint8), 'RGB')

def grad_text(text, font, stops, glow=(70,140,255), pad=40):
    bb = font.getbbox(text); w, h = bb[2]-bb[0]+pad*2, bb[3]-bb[1]+pad*2
    m = Image.new('L', (w, h)); ImageDraw.Draw(m).text((pad-bb[0], pad-bb[1]), text, font=font, fill=255)
    ms = Image.new('L', (w, h)); ImageDraw.Draw(ms).text((pad-bb[0], pad-bb[1]), text, font=font, fill=255, stroke_width=4, stroke_fill=255)
    out = Image.new('RGBA', (w, h), (0,0,0,0))
    if glow:
        g = Image.new('RGBA', (w, h), glow + (0,)); g.putalpha(ms.filter(ImageFilter.GaussianBlur(14)).point(lambda v: min(255, v*2)))
        out = Image.alpha_composite(out, g)
    k = Image.new('RGBA', (w, h), (6,10,30,255)); k.putalpha(ms); out = Image.alpha_composite(out, k)
    f = grad_fill((w, h), stops).convert('RGBA'); f.putalpha(m); out = Image.alpha_composite(out, f)
    return out

def make_emblem(R=120):
    S = R*2 + 80; c = S//2; im = Image.new('RGBA', (S, S), (0,0,0,0))
    gl = Image.new('L', (S, S)); ImageDraw.Draw(gl).ellipse([c-R-10, c-R-10, c+R+10, c+R+10], fill=200)
    g = Image.new('RGBA', (S, S), (70,140,255,0)); g.putalpha(gl.filter(ImageFilter.GaussianBlur(18))); im = Image.alpha_composite(im, g)
    d = ImageDraw.Draw(im)
    d.ellipse([c-R, c-R, c+R, c+R], fill=(8,14,44), outline=(243,193,64), width=9)
    d.ellipse([c-R+18, c-R+18, c+R-18, c+R-18], outline=(120,140,190), width=2)
    # quill: goes behind the cap, tip pokes out bottom-left
    tip, end = np.array([c-R*.72, c+R*.78]), np.array([c+R*.78, c-R*.82])
    u = end - tip; L = np.hypot(*u); u /= L; n = np.array([-u[1], u[0]])
    left, right = [], []
    for k in np.linspace(.28, 1, 30):
        wd = 26*max(0, math.sin(math.pi*(k-.28)/.72))**.8
        p = tip + u*L*k; left.append(tuple(p + n*wd)); right.append(tuple(p - n*wd*.55))
    d.polygon(left + right[::-1], fill=(236,240,250), outline=(150,165,205))
    for k in np.linspace(.35, .95, 9):
        p = tip + u*L*k; d.line([tuple(p), tuple(p + n*20*math.sin(math.pi*(k-.28)/.72) - u*14)], fill=(170,185,220), width=2)
    d.line([tuple(tip), tuple(end)], fill=(200,150,50), width=4)
    d.polygon([tuple(tip), tuple(tip + u*22 + n*6), tuple(tip + u*22 - n*6)], fill=(20,20,30))
    # mortarboard
    cy = c - 6
    d.polygon([(c-38, cy+6), (c+38, cy+6), (c+34, cy+42), (c-34, cy+42)], fill=(22,26,44), outline=(150,165,205))
    d.ellipse([c-34, cy+30, c+34, cy+52], fill=(22,26,44), outline=(150,165,205))
    d.polygon([(c-82, cy-4), (c, cy-40), (c+82, cy-4), (c, cy+30)], fill=(30,36,60), outline=(205,214,232))
    d.line([(c-82, cy-4), (c, cy+30), (c+82, cy-4)], fill=(205,214,232), width=3)
    d.ellipse([c-6, cy-10, c+6, cy+2], fill=(243,193,64))
    d.line([(c, cy-4), (c+60, cy+4), (c+60, cy+44)], fill=(243,193,64), width=4)
    d.polygon([(c+54, cy+42), (c+66, cy+42), (c+70, cy+64), (c+50, cy+64)], fill=(243,193,64))
    return im

EMBLEM = make_emblem()
W_DOC, W_QUEST = grad_text('DOCTORAL', CZ(128), SILVER), grad_text('Q U E S T', CZ(84), GOLD, glow=(255,170,40))
H_DOC, H_QUEST = grad_text('DOCTORAL', CZ(60), SILVER, pad=24), grad_text('QUEST', CZ(60), GOLD, glow=(255,170,40), pad=24)

def paste_c(img, layer, cx, cy, alpha=1.0):
    if alpha <= 0: return
    if alpha < 1:
        a = layer.getchannel('A').point(lambda v: int(v*alpha)); layer = layer.copy(); layer.putalpha(a)
    img.paste(layer, (int(cx - layer.width/2), int(cy - layer.height/2)), layer)

def orb(img, cx, cy, r, col, t=0):
    S = r*4; lay = Image.new('RGBA', (S, S), (0,0,0,0)); c = S//2
    gl = Image.new('L', (S, S)); ImageDraw.Draw(gl).ellipse([c-r-6, c-r-6, c+r+6, c+r+6], fill=int(170 + 60*math.sin(t*5)))
    g = Image.new('RGBA', (S, S), col + (0,)); g.putalpha(gl.filter(ImageFilter.GaussianBlur(r*.5))); lay = Image.alpha_composite(lay, g)
    yy, xx = np.mgrid[0:S, 0:S]; dd = np.hypot(xx-(c-r*.3), yy-(c-r*.35)) / (r*1.5)
    base = np.array(col, float); dark = base*.35; lite = np.array([255,255,255], float)
    k = np.clip(dd, 0, 1)[..., None]
    rgb = np.where(k < .25, lite + (base-lite)*(k/.25), base + (dark-base)*((k-.25)/.75))
    sp = Image.fromarray(rgb.astype(np.uint8), 'RGB').convert('RGBA')
    m = Image.new('L', (S, S)); ImageDraw.Draw(m).ellipse([c-r, c-r, c+r, c+r], fill=255); sp.putalpha(m)
    lay = Image.alpha_composite(lay, sp)
    ImageDraw.Draw(lay).ellipse([c-r, c-r, c+r, c+r], outline=(255,255,255,140), width=2)
    img.paste(lay, (cx-c, cy-c), lay)

# ---------------- battle script ----------------
BEV = [(9.0, 'say', 'The Proposal Committee appears! Five examiners take their seats.'),
       (10.4, 'say', '"Why this theory and not another?"'), (11.2, 'hitme', 12),
       (11.8, 'say', 'Theory Orb glows... You cite the theory!'), (12.6, 'hitboss', 22),
       (13.2, 'say', '"How will you measure AI adoption?"'), (14.0, 'hitme', 14),
       (14.5, 'say', 'Breakthrough gauge is MAX!'),
       (15.3, 'say', 'Summon Orb! SUMMON: PROMOTOR!'), (16.6, 'hitboss', 41),
       (17.4, 'say', 'Limit move: DEFEND THE CONTRIBUTION!'), (18.2, 'hitboss', 37),
       (19.0, 'say', 'The committee approves the proposal!')]
SUMMON, LIMIT = (15.4, 17.0), (17.4, 18.5)
HITS = [e for e in BEV if e[1] in ('hitme', 'hitboss')]

def battle_state(t):
    me, boss, say, s0 = 80, 100, '', 9.0
    for tt, kind, v in BEV:
        if t < tt: break
        if kind == 'say': say, s0 = v, tt
        elif kind == 'hitme': me -= v
        else: boss -= v
    hit = next(((tt, k) for tt, k, v in HITS if 0 <= t-tt < 0.35), None)
    acts = [9.0] + [tt for tt, k, v in HITS if k == 'hitboss' and tt <= t]
    atb = min(1, (t - acts[-1]) / 1.4)
    brk = .1
    if t > 11.2: brk = lerp(.1, .5, (t-11.2)/0.5)
    if t > 14.0: brk = lerp(.5, 1, (t-14.0)/0.5)
    if t > LIMIT[0]: brk = lerp(1, 0, (t-LIMIT[0])/0.8)
    return me, max(0, boss), say, s0, hit, atb, brk

BG = grad_fill((VW, VH), [(14,22,64), (6,10,34), (2,4,16)])
STARS = [(rs.randint(0, VW), rs.randint(0, VH), rs.random()) for _ in range(140)]
def render(t):
    img = BG.copy(); d = ImageDraw.Draw(img)
    for x, y, p in STARS:
        v = int(90 + 80*math.sin(t*2 + p*20)); d.rectangle([x, y, x+2, y+2], fill=(v, v, min(255, v+60)))
    if t < 3.5:                                   # ---- title
        paste_c(img, EMBLEM, VW//2, 520 - 30*(1-ease(t/1.0)), ease(t/0.9))
        paste_c(img, W_DOC, VW//2, 790, ease((t-0.4)/0.8))
        paste_c(img, W_QUEST, VW//2, 905, ease((t-0.7)/0.8))
        if t > 0.9:
            k = ease((t-0.9)/0.6); w = int(170*k)
            for sx in (-1, 1):
                d.line([(VW//2 + sx*215, 905), (VW//2 + sx*(215+w), 905)], fill=(243,193,64), width=3)
        if 0.6 < t < 1.6:                         # light sweep across the wordmark
            x = int(lerp(-200, VW+200, (t-0.6)/1.0)); sw = Image.new('RGBA', (VW, VH), (0,0,0,0))
            ImageDraw.Draw(sw).polygon([(x, 700), (x+60, 700), (x-20, 960), (x-80, 960)], fill=(255,255,255,90))
            img.paste(sw, (0, 0), sw); d = ImageDraw.Draw(img)
        if t > 1.2: d.text((VW//2, 1030), 'Chapter 1: The Proposal', font=CZ(46), fill=INK, anchor='mm')
        spr(d, HERO, VW//2-50, 1120, 10)
        if t > 1.8 and int(t*2.5) % 2: d.text((VW//2, 1400), '- PRESS START -', font=F[32], fill=(255,226,120), anchor='mm')
        return img
    if t < 9.0:                                   # ---- walk to gate 1
        header(d, 'Chapter 1: The Proposal')
        k = ease((t-3.6)/1.9)
        hx, hy = lerp(2, 40, k), lerp(174, 148, k)
        g = game_map(t, 0, (hx, hy, 0 < k < 1), 0)
        frame_screen(img, g)
        lines = []
        if t > 5.4: lines.append(typed('STAGE 1: SEMINAR PROPOSAL', 5.4, t))
        if t > 6.4: lines.append(typed('Guardian: The Proposal Committee. Five examiners await.', 6.4, t))
        textbox(d, lines, t)
        card(d, 1, 0, 'Doctoral Candidate')
        if t > 8.4:
            f = (t-8.4)/0.6; ov = Image.new('RGB', (VW, VH), (255,255,255))
            if int(t*14) % 2: img = Image.blend(img, ov, 0.7)
        return img
    if t < 21.0:                                  # ---- battle
        header(d, 'Boss battle')
        me, boss, say, s0, hit, atb, brk = battle_state(t)
        shake = 0; flash = False
        if hit:
            shake = int(math.sin((t-hit[0])*80)*10)
            flash = hit[1] == 'hitboss'
        g = battle(t, flash, shake//SC if shake else 0, t > 19.0)
        frame_screen(img, g, shake if hit and hit[1] == 'hitme' else 0)
        if hit and hit[1] == 'hitme':
            ov = Image.new('RGB', (VW, VH), RED); img = Image.blend(img, ov, 0.18); d = ImageDraw.Draw(img)
        if hit:
            dmg = next(v for tt, k, v in BEV if tt == hit[0])
            pos = (GX+770, GY+300) if hit[1] == 'hitboss' else (GX+200, GY+280)
            d.text((pos[0], pos[1] - int((t-hit[0])*120)), f'-{dmg}', font=F[56], fill=(255,255,255), anchor='mm', stroke_width=6, stroke_fill=(0,0,0))
        if SUMMON[0] < t < SUMMON[1]:
            a = math.sin(math.pi*(t-SUMMON[0])/(SUMMON[1]-SUMMON[0]))
            lab = grad_text('SUMMON: PROMOTOR', CZ(64), GOLD, glow=(255,170,40), pad=30)
            paste_c(img, lab, VW//2, GY + 630, min(1, a*1.6)); d = ImageDraw.Draw(img)
        if LIMIT[0] < t < LIMIT[1]:
            a = min(1, (t-LIMIT[0])/0.2, (LIMIT[1]-t)/0.2)
            ban = Image.new('RGBA', (VW, 150), (255,214,10, int(200*a))); img.paste(ban, (0, GY + 290), ban)
            lab = grad_text('DEFEND THE CONTRIBUTION!', CZ(58), SILVER, glow=(70,140,255), pad=24)
            paste_c(img, lab, VW//2 + int(lerp(300, 0, ease((t-LIMIT[0])/0.3))), GY + 365, a); d = ImageDraw.Draw(img)
        if 16.3 < t < 16.6: img = Image.blend(img, Image.new('RGB', (VW, VH), (255,248,220)), 0.55); d = ImageDraw.Draw(img)
        textbox(d, [typed(say, s0, t)], t)
        box(d, (40, 1420, VW-40, 1860))
        bar(d, 90, 1500, VW-180, 34, boss/100, RED, 'The Proposal Committee', f'{boss}')
        bar(d, 90, 1610, VW-180, 34, me/80, GRN, 'You  Lv 1', f'{me}/80')
        hw = (VW-180)//2 - 30
        bar(d, 90, 1740, hw, 26, atb, (95,184,255), 'TIME', 'READY' if atb >= 1 else '')
        bcol = (255,214,10) if brk >= 1 and int(t*10) % 2 else (255,140,40)
        bar(d, 90 + hw + 60, 1740, hw, 26, brk, bcol, 'BREAKTHROUGH', 'MAX' if brk >= .999 else '')
        if hit and hit[0] in (16.6, 18.2):
            d.text((VW//2, GY + 600), 'CRITICAL!', font=F[56], fill=(255,226,120), anchor='mm', stroke_width=6, stroke_fill=(0,0,0))
        if t > 20.4 and int(t*14) % 2: img = Image.blend(img, Image.new('RGB', (VW, VH), (255,255,255)), 0.75)
        return img
    if t < 29.0:                                  # ---- stage clear with the photo
        k = ease((t-21.0)/0.8)
        paste_c(img, grad_text('STAGE 1 CLEAR!', CZ(92), GOLD, glow=(255,170,40), pad=30), VW//2, 170, ease((t-21.0)/0.5)); d = ImageDraw.Draw(img)
        pw = int(lerp(200, 1000, k)); ph = int(pw*PHOTO.height/PHOTO.width)
        ph_img = PHOTO.resize((pw, ph), Image.LANCZOS)
        px, py = (VW-pw)//2, 300 + (560-ph)//2
        d.rounded_rectangle([px-18, py-18, px+pw+17, py+ph+17], 16, fill=(10,20,78), outline=(236,240,255), width=5)
        img.paste(ph_img, (px, py))
        lines = []
        if t > 22.0: lines.append(typed('Proposal approved by the committee!', 22.0, t))
        if t > 23.6: lines.append(typed('1 of 3 stages cleared. Next: Seminar Hasil.', 23.6, t))
        textbox(d, lines, t)
        xp = int(lerp(0, 1200, (t-22.0)/2.0))
        lv = 4 if t > 24.2 else 1 + int(math.sqrt(xp/100))
        box(d, (40, 1420, VW-40, 1880))
        d.text((90, 1450), f'Lv {lv}', font=F[56], fill=INK)
        if t > 24.2 and int(t*4) % 2: d.text((VW-90, 1470), 'LEVEL UP!', font=F[32], fill=GRN, anchor='ra')
        bar(d, 90, 1590, VW-180, 28, (xp % 900)/900 if lv < 4 else 0.33, GRN, 'Experience', f'+{xp} XP')
        if t > 25.0: d.text((VW//2, 1660), 'Insight Orbs gained', font=F[24], fill=(255,226,120), anchor='mm')
        for i, (nm, col) in enumerate([('Theory', (80,220,110)), ('Method', (80,160,255)), ('Summon: Promotor', (255,80,70))]):
            if t > 25.4 + i*0.5:
                cx = 220 + i*320; k = ease((t-25.4-i*0.5)/0.3)
                orb(img, cx, 1745, int(36*k)+2, col, t); d = ImageDraw.Draw(img)
                d.text((cx, 1825), nm, font=F[16], fill=INK, anchor='mm')
        return img
    if t < 36.0:                                  # ---- new stage unlocked + roster
        header(d, 'World map')
        lit = 1 if t > 29.8 else 0
        k = ease((t-30.6)/2.4)
        if k < 0.5: hx, hy = lerp(40, CP[0], k*2), lerp(148, CP[1], k*2)
        else: hx, hy = lerp(CP[0], 170, k*2-1), lerp(CP[1], 126, k*2-1)
        g = game_map(t, 1 if t > 29.6 else 0, (hx, hy, 0 < k < 1), lit)
        if 29.6 < t < 30.4:
            gd = ImageDraw.Draw(g)
            for a in range(8):
                r = (t-29.6)*40; ang = a*math.pi/4
                gd.rectangle([40+math.cos(ang)*r, 130+math.sin(ang)*r, 41+math.cos(ang)*r, 131+math.sin(ang)*r], fill=YEL)
        frame_screen(img, g)
        lines = [typed('Stage 1 flag raised. Unlocked: SEMINAR HASIL, with a checkpoint at SHP 1.', 29.8, t)]
        textbox(d, lines, t)
        box(d, (40, 1420, VW-40, 1870))
        d.text((90, 1460), 'Progress', font=F[32], fill=(255,226,120))
        d.text((VW-90, 1470), '1 / 3', font=F[32], fill=GRN, anchor='ra')
        bar(d, 90, 1540, VW-180, 26, min(1, max(0, (t-31.0)/0.8))/3, GRN, '', '')
        rows = [('1. Seminar Proposal', 'CLEARED', GRN), ('2. Seminar Hasil', 'SHP 1 + SHP 2', YEL), ('3. Promosi Doktor', 'Final', RED), ('Side quest: Publikasi', 'In parallel', BLUE)]
        for i, (n, b, c) in enumerate(rows):
            if t > 32.4 + i*0.5:
                d.text((90, 1600 + i*60), n, font=F[24], fill=INK)
                d.text((VW-90, 1604 + i*60), b, font=F[16], fill=c, anchor='ra')
        return img
    # ---- to be continued
    a = ease((t-36.0)/0.8)
    paste_c(img, EMBLEM.resize((200, 200), Image.LANCZOS), VW//2, 470, a)
    paste_c(img, grad_text('To be continued...', CZ(80), SILVER, pad=30), VW//2, 760, a); d = ImageDraw.Draw(img)
    if t > 36.8: d.text((VW//2, 920), 'Next episode', font=F[32], fill=INK, anchor='mm')
    if t > 37.3: paste_c(img, grad_text('Stage 2: Seminar Hasil', CZ(58), GOLD, glow=(255,170,40), pad=24), VW//2, 1010); d = ImageDraw.Draw(img)
    spr(d, HERO, VW//2-40, 1160, 8)
    return img

def card(d, lv, xp, cls):
    box(d, (40, 1430, VW-40, 1780))
    d.rounded_rectangle([90, 1476, 189, 1623], 10, fill=(8,14,50), outline=(200,210,240), width=2); spr(d, HERO, 100, 1482, 9)
    d.text((230, 1490), f'Lv {lv}', font=F[56], fill=INK)
    d.text((230, 1570), cls, font=F[24], fill=MUTE)
    d.text((VW-90, 1500), 'Orbs', font=F[16], fill=MUTE, anchor='ra')
    for i, col in enumerate([(255,80,70), (80,160,255), (80,220,110)]): orb(d._image, VW-110-i*60, 1570, 20, col)
    bar(d, 90, 1716, VW-180, 26, 0.05, GRN, '', '')

# ---------------- chiptune audio ----------------
SR = 44100
def tone(f, dur, kind='sq', vol=.18, duty=.5):
    n = int(SR*dur); t = np.arange(n)/SR
    if f <= 0: return np.zeros(n)
    ph = (t*f) % 1
    w = np.where(ph < duty, 1.0, -1.0) if kind == 'sq' else (4*np.abs(ph-.5)-1)
    env = np.minimum(1, np.minimum(t/0.005, (dur-t)/0.03 + 0.0)); env = np.clip(env, 0, 1)
    return w*env*vol
def nf(n): return 0 if n is None else 440*2**((n-69)/12)
def seq(notes, bpm, kind='sq', vol=.15, duty=.5):
    beat = 60/bpm; return np.concatenate([tone(nf(n), beat*l, kind, vol, duty) for n, l in notes])
def put(buf, x, at):
    i = int(at*SR); j = min(len(buf), i+len(x)); buf[i:j] += x[:j-i]
audio = np.zeros(int(SR*(DUR+1)))
# title + map theme (calm, C major)
mel = [(72,.5),(76,.5),(79,.5),(84,1),(83,.5),(79,.5),(76,1),(74,.5),(77,.5),(81,.5),(79,1.5)]
bass = [(48,1),(55,1),(52,1),(55,1),(50,1),(57,1),(55,2)]
m1, b1 = seq(mel, 132, vol=.10, duty=.25), seq(bass, 132, 'tri', .22)
for k in range(2): put(audio, m1, 0.2 + k*len(m1)/SR); put(audio, b1, 0.2 + k*len(b1)/SR)
# battle theme (A minor, driving)
bm = [(69,.25),(72,.25),(76,.25),(72,.25),(69,.25),(72,.25),(77,.25),(76,.25),(74,.25),(71,.25),(67,.25),(71,.25),(74,.25),(76,.25),(77,.25),(76,.25)]
bb = [(45,.5),(45,.5),(45,.5),(45,.5),(41,.5),(41,.5),(43,.5),(43,.5)]
m2, b2 = seq(bm, 168, vol=.09, duty=.5), seq(bb, 168, 'tri', .25)
t = 9.0
while t < 20.6: put(audio, m2, t); put(audio, b2, t); t += len(m2)/SR
# victory fanfare + calm outro
fan = [(72,.25),(72,.25),(72,.25),(72,.75),(68,.75),(70,.75),(72,.5),(70,.25),(72,1.5)]
put(audio, seq(fan, 150, vol=.14, duty=.25), 21.0); put(audio, seq([(48,1.5),(44,1.5),(46,1.5),(48,2)], 150, 'tri', .25), 21.0)
lvl = [(72,.15),(76,.15),(79,.15),(84,.15),(88,.15),(91,.6)]
put(audio, seq(lvl, 120, vol=.12, duty=.25), 24.2)
for k in range(2): put(audio, m1, 26.5 + k*len(m1)/SR); put(audio, b1, 26.5 + k*len(b1)/SR)
put(audio, seq([(79,.5),(76,.5),(72,.5),(67,1),(72,2)], 100, vol=.12, duty=.25), 36.2)
# sfx: hits, start, flashes
noise = lambda dur, vol: np.random.default_rng(1).uniform(-1, 1, int(SR*dur))*np.linspace(1, 0, int(SR*dur))*vol
for tt, k, v in HITS: put(audio, noise(.25, .35), tt); put(audio, seq([(60 if k == 'hitme' else 84, .1), (55 if k == 'hitme' else 79, .1)], 120, vol=.15), tt)
put(audio, seq([(84,.1),(88,.1),(91,.2)], 120, vol=.12), 1.9)
for tt in (8.4, 20.4): put(audio, seq([(96,.05),(91,.05)]*4, 120, vol=.08), tt)
put(audio, seq([(60,.08),(64,.08),(67,.08),(72,.08),(76,.08),(79,.08),(84,.08),(88,.08),(91,.5)], 120, vol=.11, duty=.25), SUMMON[0])
put(audio, seq([(91,.05),(96,.05)]*8, 120, vol=.05, duty=.25), SUMMON[0]+1.0)
put(audio, seq([(57,.1),(64,.1),(69,.1),(76,.4)], 120, 'tri', .3), LIMIT[0])
put(audio, seq([(81,.1),(84,.1),(88,.1),(93,.4)], 120, vol=.11, duty=.25), LIMIT[0])
# text blips while typing
for start, text in [(5.4, 'STAGE 1: SEMINAR PROPOSAL'), (6.4, 'Guardian: The Proposal Committee. Five examiners await.'),
                    (22.0, 'Proposal approved by the committee!'), (23.6, '1 of 3 stages cleared. Next: Seminar Hasil.'),
                    (29.8, 'Stage 1 flag raised. Unlocked: SEMINAR HASIL, with a checkpoint at SHP 1.')] + [(tt, v) for tt, k, v in BEV if k == 'say']:
    for i in range(0, len(text), 3): put(audio, tone(1320, .025, vol=.05, duty=.25), start + i/34)
audio = np.clip(audio, -1, 1)
with wave.open(OUT + '.wav', 'wb') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((audio*32000).astype(np.int16).tobytes())

if PREVIEW is not None:
    render(PREVIEW).save(f'movie_{PREVIEW}.png'); sys.exit(0)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{VW}x{VH}', '-r', str(FPS), '-i', '-',
                        '-i', OUT + '.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p',
                        '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
for i in range(int(DUR*FPS)):
    enc.stdin.write(render(i/FPS).tobytes())
enc.stdin.close(); enc.wait()
print('done', OUT)
