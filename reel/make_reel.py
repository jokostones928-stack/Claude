import sys, math, random, subprocess, wave, glob, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

IN = sys.argv[1]
OUT = sys.argv[2]
W, H, FPS = 1080, 1920, 30
files = sorted(glob.glob(os.path.join(IN, "*.jpg")))
BANDS = [(367, 923), (285, 894), (350, 922), (339, 857), (298, 877), (341, 901), (346, 922),
         (344, 922), (340, 883), (318, 856), (355, 904), (319, 861), (268, 921), (342, 907), (349, 902)]
DUR = [5.6] + [4.6] * 13 + [6.0]
TR = 0.35  # pixel transition length
FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 34)
FONT_BIG = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 44)
GREEN = (24, 72, 40)
GOLD = (232, 176, 40)
ILL_H = 760

def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3

slides = []
for f, (t, b) in zip(files, BANDS):
    im = Image.open(f).convert("RGB")
    cream = im.getpixel((540, 60))
    header = im.crop((0, 0, 1080, t))
    ill = im.crop((40, t + 3, 1040, b - 3))
    text = im.crop((0, b, 1080, 1350))
    # upscale illustration to cover 1080 x ILL_H with headroom for zoom/pan
    s = max(1080 * 1.12 / ill.width, ILL_H * 1.12 / ill.height)
    ill_big = ill.resize((int(ill.width * s), int(ill.height * s)), Image.LANCZOS)
    # bright pixels for sparkle spawn: pick light/yellow spots
    slides.append(dict(cream=cream, header=header, ill=ill_big, text=text))

def sparkle(draw, x, y, r, c):
    r = int(r)
    if r < 1:
        return
    draw.rectangle([x - r, y - r // 3, x + r, y + r // 3], fill=c)
    draw.rectangle([x - r // 3, y - r, x + r // 3, y + r], fill=c)

def pixelate(img, block):
    if block <= 1:
        return img
    small = img.resize((max(1, W // block), max(1, H // block)), Image.BILINEAR)
    return small.resize((W, H), Image.NEAREST)

def render(i, t, D):
    sl = slides[i]
    rnd = random.Random(i * 1000 + int(t * FPS))
    frame = Image.new("RGB", (W, H), sl["cream"])
    d = ImageDraw.Draw(frame)
    hh, th = sl["header"].height, sl["text"].height
    total = hh + ILL_H + th + 90
    y0 = max(110, (H - total) // 2 - 40)
    # header: drop in
    p = ease(t / 0.6)
    hy = int(y0 - 60 * (1 - p))
    hdr = sl["header"]
    if p < 1:
        hdr = Image.blend(Image.new("RGB", hdr.size, sl["cream"]), hdr, p)
    frame.paste(hdr, (0, hy))
    # illustration: slow ken-burns zoom + pan, slight idle bob
    ill = sl["ill"]
    k = t / D
    zoom = 1.0 + 0.07 * k
    cw, ch = int(1080 / zoom), int(ILL_H / zoom)
    dirx = -1 if i % 2 else 1
    cx = ill.width / 2 + dirx * (ill.width - cw) * 0.35 * (k - 0.5)
    cy = ill.height / 2 - (ill.height - ch) * 0.3 * (k - 0.5)
    box = (int(cx - cw / 2), int(cy - ch / 2), int(cx - cw / 2) + cw, int(cy - ch / 2) + ch)
    view = ill.crop(box).resize((1080, ILL_H), Image.BILINEAR)
    iy = y0 + hh
    frame.paste(view, (0, iy))
    # frame border around illustration
    d.rectangle([0, iy - 6, W, iy - 1], fill=GREEN)
    d.rectangle([0, iy + ILL_H, W, iy + ILL_H + 5], fill=GREEN)
    # sparkles over illustration
    for s in range(14):
        sr = random.Random(i * 77 + s)
        sx = sr.randint(40, W - 40)
        sy = iy + sr.randint(30, ILL_H - 30)
        ph = (t * sr.uniform(0.6, 1.4) + sr.random()) % 1.6
        if ph < 1.0:
            r = 14 * math.sin(math.pi * ph)
            c = (255, 245, 170) if s % 3 else (255, 255, 255)
            sparkle(d, sx, int(sy - 40 * ph), r, c)
    # text block: typewriter-style line reveal
    ty = iy + ILL_H + 8
    txt = sl["text"]
    rp = (t - 0.7) / 1.6
    if rp > 0:
        band = 38
        nb = math.ceil(th / band)
        mask = Image.new("L", txt.size, 0)
        md = ImageDraw.Draw(mask)
        for bidx in range(nb):
            f = max(0.0, min(1.0, rp * nb - bidx))
            if f > 0:
                md.rectangle([0, bidx * band, int(1080 * f), (bidx + 1) * band], fill=255)
        frame.paste(txt, (0, ty), mask)
        # cursor block
        if rp < 1:
            bidx = int(rp * nb)
            f = rp * nb - bidx
            if int(t * 8) % 2 == 0:
                d.rectangle([int(1080 * f) - 4, ty + bidx * band + 6, int(1080 * f) + 14, ty + bidx * band + band - 6], fill=GREEN)
    # XP bar
    by = ty + th + 20
    lvl = i + 1
    prog = (i + ease((t - 0.5) / 2.0)) / 15
    d.text((60, by), f"LV {lvl:02d}", font=FONT, fill=GREEN)
    bx0, bx1 = 220, 860
    d.rectangle([bx0, by + 4, bx1, by + 38], outline=GREEN, width=4)
    fillw = int((bx1 - bx0 - 12) * prog)
    if fillw > 0:
        d.rectangle([bx0 + 6, by + 10, bx0 + 6 + fillw, by + 32], fill=GOLD)
        # segment ticks
        for sx in range(bx0 + 6, bx0 + 6 + fillw, 20):
            d.rectangle([sx, by + 10, sx + 2, by + 32], fill=(255, 214, 90))
    d.text((880, by), "XP", font=FONT, fill=GREEN)
    # level-up popup when bar fills a level
    if 2.6 < t < 3.6 and i < 14:
        a = (t - 2.6)
        py = int(iy + ILL_H - 90 - 60 * a)
        msg = "+XP  LEVEL UP!" if i else "QUEST STARTED!"
        tw = d.textlength(msg, font=FONT_BIG)
        d.rectangle([W / 2 - tw / 2 - 18, py - 10, W / 2 + tw / 2 + 18, py + 58], fill=GREEN)
        d.text((W / 2 - tw / 2, py), msg, font=FONT_BIG, fill=(255, 230, 120))
    if i == 0 and t < 1.6 and int(t * 4) % 2 == 0:
        msg = "> PRESS START"
        tw = d.textlength(msg, font=FONT_BIG)
        d.text((W / 2 - tw / 2, iy + ILL_H - 80), msg, font=FONT_BIG, fill=(255, 255, 255), stroke_width=4, stroke_fill=GREEN)
    if i == 14 and t > 3.6:
        msg = "CONTINUE?  > YES"
        tw = d.textlength(msg, font=FONT_BIG)
        if int(t * 3) % 2 == 0:
            d.text((W / 2 - tw / 2, iy + 40), msg, font=FONT_BIG, fill=(255, 255, 255), stroke_width=4, stroke_fill=GREEN)
    # outer pixel border
    for k2, c in enumerate([GREEN, sl["cream"], GREEN]):
        d.rectangle([k2 * 8, k2 * 8, W - 1 - k2 * 8, H - 1 - k2 * 8], outline=c, width=8 if k2 != 2 else 4)
    # pixel transitions
    if t < TR:
        frame = pixelate(frame, int(2 + 60 * (1 - t / TR)))
    elif t > D - TR:
        frame = pixelate(frame, int(2 + 60 * ((t - (D - TR)) / TR)))
    return frame

# ---------- chiptune soundtrack ----------
SR = 44100
total = sum(DUR)
N = int(total * SR) + SR
audio = np.zeros(N)

def note_hz(n):
    return 440 * 2 ** ((n - 69) / 12)

def sq(freq, dur, vol, duty=0.5):
    tt = np.arange(int(dur * SR)) / SR
    w = np.where((tt * freq) % 1 < duty, 1.0, -1.0)
    env = np.minimum(1, tt / 0.005) * np.exp(-tt * 3)
    return w * env * vol

def tri(freq, dur, vol):
    tt = np.arange(int(dur * SR)) / SR
    w = 2 * np.abs(2 * ((tt * freq) % 1) - 1) - 1
    env = np.minimum(1, tt / 0.005) * np.minimum(1, (dur - tt) / 0.02)
    return w * env * vol

def add(sig, at):
    s = int(at * SR)
    e = min(N, s + len(sig))
    audio[s:e] += sig[: e - s]

bpm = 132
beat = 60 / bpm
prog = [(60, [0, 4, 7]), (55, [0, 4, 7]), (57, [0, 3, 7]), (53, [0, 4, 7])]  # C G Am F
melody = [72, 76, 79, 76, 74, 71, 74, 79, 72, 76, 81, 79, 77, 76, 74, 72]
bar = 0
tpos = 0.0
while tpos < total - 0.5:
    root, ch = prog[bar % 4]
    # bass
    for b in range(4):
        add(tri(note_hz(root - 12), beat * 0.9, 0.22), tpos + b * beat)
    # arpeggio 16ths
    for s16 in range(16):
        n = root + 12 + ch[s16 % 3] + (12 if s16 % 8 >= 6 else 0)
        add(sq(note_hz(n), beat / 4 * 0.9, 0.045, 0.25), tpos + s16 * beat / 4)
    # lead (every other phrase)
    if (bar // 4) % 2 == 1 or bar >= 8:
        for q in range(4):
            m = melody[(bar % 4) * 4 + q]
            add(sq(note_hz(m), beat * 0.85, 0.06, 0.5), tpos + q * beat)
    # hats
    for e8 in range(8):
        nlen = int(0.03 * SR)
        hat = np.random.uniform(-1, 1, nlen) * np.exp(-np.arange(nlen) / SR * 120) * 0.05
        add(hat, tpos + e8 * beat / 2)
    bar += 1
    tpos += 4 * beat

# SFX: whoosh-blip at each transition, coin at level up
st = 0.0
for i, Dd in enumerate(DUR):
    for k3, n in enumerate([84, 88, 91]):
        add(sq(note_hz(n), 0.06, 0.08, 0.125), st + k3 * 0.05)
    if i < 14:
        add(sq(note_hz(83), 0.08, 0.09, 0.5), st + 2.6)
        add(sq(note_hz(88), 0.25, 0.09, 0.5), st + 2.68)
    st += Dd
# final fanfare
for k4, n in enumerate([72, 76, 79, 84]):
    add(sq(note_hz(n), 0.3 if k4 < 3 else 1.2, 0.09), total - 2.2 + k4 * 0.15)

fade = int(1.5 * SR)
end = int(total * SR)
audio = audio[:end]
audio[-fade:] *= np.linspace(1, 0, fade)
audio = audio / max(1e-6, np.abs(audio).max()) * 0.85
wav_path = OUT + ".wav"
with wave.open(wav_path, "w") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((audio * 32767).astype(np.int16).tobytes())

# ---------- encode ----------
cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
       "-r", str(FPS), "-i", "-", "-i", wav_path, "-c:v", "libx264", "-preset", "medium", "-crf", "19",
       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
for i, Dd in enumerate(DUR):
    for fi in range(int(Dd * FPS)):
        proc.stdin.write(render(i, fi / FPS, Dd).tobytes())
    print("slide", i + 1, flush=True)
proc.stdin.close()
proc.wait()
print("done", OUT)
