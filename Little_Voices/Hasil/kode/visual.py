"""Picture for Little Voices: moving illustrations, grading, rain, grain and
carousel typography. Frames are composed with numpy/Pillow and piped to
FFmpeg, which burns the text with libass and muxes the mix.

Usage (from the project folder): python3 Hasil/kode/visual.py [mix.wav] [out.mp4]
"""
from pathlib import Path
import json, math, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

KODE = Path(__file__).resolve().parent
HASIL = KODE.parent
ROOT = HASIL.parent
BUILD = KODE / 'build'
spec = json.loads((KODE / 'timeline_final.json').read_text(encoding='utf-8'))
FPS = spec['fps']
W, H = 1080, 1920
NFR = spec['adegan'][-1]['akhir_frame']
rng = np.random.default_rng(15)

# ------------------------------------------------------------------ layout
TIME_Y = 390          # story clock row
TITLE_Y = 505         # scene title (vertical centre)
BAND_Y, BAND_H = 625, 520   # illustration band
CAP_Y = 1250          # top of the caption block
MARGIN = 80

# ------------------------------------------------------------------ palette (sampled from the carousel)
NIGHT = dict(bg=(0x0F, 0x1F, 0x2F), text=(0xF3, 0xEE, 0xE6), accent=(0xF4, 0xBE, 0x6F), muted=(0x8A, 0x96, 0xA3))
DEEP = dict(NIGHT, bg=(0x0A, 0x18, 0x25))
DAY = dict(bg=(0xF8, 0xF0, 0xE5), text=(0x1E, 0x2A, 0x33), accent=(0x96, 0x39, 0x1A), muted=(0x8E, 0x86, 0x7C))
DUSK = dict(DAY, bg=(0xFB, 0xE9, 0xD3))
DAWN = dict(DAY, bg=(0xF8, 0xF0, 0xDD))
PAL = {1: NIGHT, 2: DAY, 3: NIGHT, 4: NIGHT, 5: DAY, 6: DEEP, 7: DEEP, 8: DEEP, 9: DUSK, 10: DUSK,
       11: NIGHT, 12: NIGHT, 13: NIGHT, 14: DAWN, 15: DAWN}

# ------------------------------------------------------------------ camera: (zoom0, zoom1, cx0, cy0, cx1, cy1, ease)
CAM = {
    1: (1.00, 1.12, .46, .50, .43, .56, 'io'),   # slow push toward the lit kiosk
    2: (1.32, 1.36, .47, .34, .49, .66, 'io'),   # the smile, then the tie
    3: (1.02, 1.32, .55, .46, .55, .42, 'io'),   # into the eyes
    4: (1.04, 1.20, .52, .50, .50, .40, 'out'),  # the pile; slows on "namaku"
    5: (1.08, 1.24, .48, .52, .44, .58, 'io'),   # receipt and pencil
    6: (1.00, 1.16, .55, .50, .62, .55, 'out'),  # the bucket, held
    7: (1.16, 1.00, .62, .58, .50, .50, 'io'),   # pull out: alone on the floor
    8: (1.00, 1.14, .45, .50, .42, .44, 'io'),   # toward his face
    9: (1.24, 1.04, .22, .60, .45, .50, 'out'),  # from the ball to the pitch
    10: (1.08, 1.20, .50, .48, .50, .42, 'io'),  # Putri
    11: (1.00, 1.10, .50, .52, .50, .46, 'io'),  # running together
    12: (1.04, 1.20, .52, .52, .52, .46, 'io'),  # the thumb over the screen
    13: (1.00, 1.14, .50, .42, .50, .36, 'io'),  # Dimas, wet, grinning
    14: (1.00, 1.36, .50, .58, .52, .66, 'out'), # close to the warm page
    15: (1.10, 1.00, .50, .55, .50, .52, 'io'),  # let the morning open up
}
RAIN = {1: 0.9, 13: 0.45, 15: 0.25}

ACC_CUES = {12, 13, 34, 35, 39, 44, 45, 69, 70, 83, 88}   # inner voice / message lines
ACC_CUES |= set(spec.get('varian', {}).get('aksen', []))
if spec.get('varian'):
    RAIN[13] = 0.2   # the new scene 13 already paints heavy rain
ONE_CUES = {'Kita.', '“Kamu kapan?”', 'Plung.'}


def mp4_name():
    v = spec.get('varian')
    return f"Little_Voices_Sampai_Pagi_Dulu_{v['kode']}_{v['nama']}.mp4" if v else 'Little_Voices_Sampai_Pagi_Dulu.mp4'


def ease(u, kind):
    u = min(max(u, 0.0), 1.0)
    if kind == 'out':
        return 1 - (1 - u) ** 2.2
    return 0.5 - 0.5 * math.cos(math.pi * u)


# ------------------------------------------------------------------ sources
def load_sources():
    src = {}
    for sc in spec['adegan']:
        im = Image.open(ROOT / sc['ilustrasi']).convert('RGB')
        if im.width < 1500:  # 2x Lanczos master so the slow push stays clean
            im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
        src[sc['adegan']] = im
        if 'kamera' in sc:
            CAM[sc['adegan']] = tuple(sc['kamera'])
    return src


def rain_layers():
    """Two scrolling layers of slanted streaks (alpha 0..1), band-sized, tileable vertically."""
    layers = []
    for count, (l0, l1), width, a, speed in ((900, (18, 42), 1, 0.35, 38), (260, (40, 90), 2, 0.55, 64)):
        hh = BAND_H * 2
        im = Image.new('L', (W + 80, hh), 0)
        d = ImageDraw.Draw(im)
        for _ in range(count):
            x, y = rng.uniform(0, W + 80), rng.uniform(-60, hh)
            L = rng.uniform(l0, l1)
            v = int(255 * a * rng.uniform(0.35, 1))
            for dy in (0, hh, -hh):
                d.line([(x, y + dy), (x - 0.16 * L, y + L + dy)], fill=v, width=width)
        im = im.filter(ImageFilter.GaussianBlur(0.6))
        layers.append((np.asarray(im, np.float32)[:, 40:40 + W] / 255.0, speed))
    return layers


def paper_texture():
    """A fixed paper grain: breaks up banding on the flat colour fields but
    costs almost nothing to encode because it does not change between frames."""
    fine = rng.normal(0, 2.0, (H, W, 1)).astype(np.float32)
    coarse = np.asarray(Image.fromarray(rng.normal(128, 40, (H // 6, W // 6)).clip(0, 255).astype(np.uint8))
                        .resize((W, H), Image.BICUBIC), np.float32)[..., None]
    return fine + (coarse - 128) * 0.03


def vignette():
    y, x = np.mgrid[0:BAND_H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - BAND_H / 2) / (BAND_H / 2)) ** 2 * 0.6)
    return (1 - 0.16 * np.clip(r - 0.45, 0, 1) ** 1.4)[..., None]


# ------------------------------------------------------------------ per-frame
def camera_crop(img, sc, u):
    z0, z1, x0, y0, x1, y1, kind = CAM[sc]
    e = ease(u, kind)
    z = z0 + (z1 - z0) * e
    cx, cy = x0 + (x1 - x0) * e, y0 + (y1 - y0) * e
    sw, sh = img.size
    ch = sh / z
    cw = ch * W / BAND_H
    if cw > sw:            # band is wider than the source can give at this zoom
        cw = sw; ch = cw * BAND_H / W
    left = min(max(cx * sw - cw / 2, 0), sw - cw)
    top = min(max(cy * sh - ch / 2, 0), sh - ch)
    return img.resize((W, BAND_H), Image.BICUBIC, box=(left, top, left + cw, top + ch))


def grade(band, sc, t, t_rel, dur, marks):
    """band: float32 HxWx3 in 0..255."""
    if sc in (6, 7, 8):                          # deep night
        band *= 0.93
    if sc in (3, 4, 6, 7, 8, 12):                # the copier lamp breathes a little
        band *= 1 + 0.012 * math.sin(t * 2 * math.pi * 0.37) + 0.006 * math.sin(t * 2 * math.pi * 1.9)
    if sc == 8:                                  # warm light gathers before the memory
        w = max(0.0, (t_rel - (dur - 1.2)) / 1.2) ** 2 * 0.22
        band += w * (np.array([255, 200, 140], np.float32) - band)
    if sc == 9:                                  # afternoon light carries us in
        w = 0.6 * math.exp(-t_rel / 0.45)
        band += w * (np.array([255, 218, 165], np.float32) - band)
    if sc == 11:                                 # the memory cools into night, then leaves the word alone
        u = min(max((t - marks['c60']) / max(marks['kita'] - marks['c60'] - 0.75, 0.1), 0), 1)
        lum = band.mean(axis=2, keepdims=True)
        night = (lum * 0.55 + band * 0.45) * np.array([0.62, 0.74, 1.0], np.float32) * 0.78
        band = band * (1 - u) + night * u
    if sc == 14:                                 # sunrise warms the page
        u = t_rel / dur
        band *= np.array([1 + 0.10 * u, 1 + 0.05 * u, 1 - 0.02 * u], np.float32)
        band += (0.06 * u) * (np.array([255, 226, 180], np.float32) - band)
    if sc == 15:
        band *= 1 + 0.05 * (t_rel / dur)
    return band


def add_rain(band, layers, frame, amount):
    if amount <= 0:
        return band
    a = np.zeros((BAND_H, W), np.float32)
    for lay, speed in layers:
        off = int(frame * speed) % (BAND_H * 2)
        rolled = np.roll(lay, off, axis=0)[:BAND_H]
        a += rolled
    a = np.clip(a * amount, 0, 0.85)[..., None]
    return band + a * (np.array([214, 228, 240], np.float32) - band) * 0.55


# ------------------------------------------------------------------ typography (ASS)
def bgr(c, alpha=0):
    return f'&H{alpha:02X}{c[2]:02X}{c[1]:02X}{c[0]:02X}'


def ass_time(t):
    cs = int(round(t * 100))
    m, c = divmod(cs, 6000)
    s, c = divmod(c, 100)
    return f'0:{m:02}:{s:02}.{c:02}'


def ass_escape(s):
    return s.replace('{', '(').replace('}', ')').replace('\n', r'\N')


def build_ass(path):
    L = ['[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {W}', f'PlayResY: {H}', 'WrapStyle: 0',
         'ScaledBorderAndShadow: yes', 'YCbCr Matrix: TV.709', '', '[V4+ Styles]',
         'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, '
         'Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, '
         'MarginL, MarginR, MarginV, Encoding']
    for key, p in (('N', NIGHT), ('D', DAY)):
        def st(name, font, size, col, italic=0, spacing=0, align=7):
            L.append(f'Style: {name}{key},{font},{size},{bgr(col)},&H00FFFFFF,&H00000000,&H00000000,0,{italic},0,0,'
                     f'100,100,{spacing},0,1,0,0,{align},{MARGIN},{MARGIN},0,1')
        st('Time', 'DM Mono', 33, p['accent'], spacing=2.5, align=4)
        st('Count', 'DM Mono', 33, p['muted'], spacing=2.5, align=6)
        st('Title', 'Fraunces', 94, p['text'], align=4)
        st('Cover', 'Fraunces', 150, p['text'], align=4)
        st('Main', 'Lora', 62, p['text'])
        st('Inner', 'Lora', 62, p['accent'], italic=-1)
        st('One', 'Fraunces', 124, p['accent'], italic=-1)
    L += ['', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']

    def ev(a, b, style, text, tags=''):
        L.append(f'Dialogue: 0,{ass_time(a)},{ass_time(b)},{style},,0,0,0,,{{{tags}}}{text}')

    last = len(spec['adegan'])
    for sc in spec['adegan']:
        n = sc['adegan']
        k = 'N' if PAL[n] in (NIGHT, DEEP) else 'D'
        a, b = sc['mulai_frame'] / FPS, sc['akhir_frame'] / FPS
        hdr_end = b
        if n == 11:  # the word stands alone
            hdr_end = next(c for c in sc['cue'] if c['teks'] == 'Kita.')['mulai_ms'] / 1000 - 0.35
        if n == last:
            hdr_end = b - 1.0
        fo = 300 if n in (11, last) else 0
        clock = sc['waktu_cerita'].upper().replace(' · ', '   /   ')
        ev(a, hdr_end, 'Time' + k, ass_escape(clock), rf'\pos({MARGIN},{TIME_Y})\fad(0,{fo})')
        ev(a, hdr_end, 'Count' + k, f'{n:02} / {last:02}', rf'\pos({W - MARGIN},{TIME_Y})\fad(0,{fo})')
        words = sc['judul'].split()
        title = ' '.join(words[:-1] + [r'{\i1}' + words[-1] + r'{\i0}']) if len(words) > 1 else r'{\i1}' + words[0]
        ev(a, hdr_end, ('Cover' if n == 1 else 'Title') + k, title,
           rf'\pos({MARGIN},{TITLE_Y if n != 1 else TITLE_Y - 10})\fad(0,{fo})')
        for c in sc['cue']:
            ca, cb = c['mulai_ms'] / 1000, c['akhir_ms'] / 1000
            txt = c['teks']
            if txt in ONE_CUES:
                if txt == 'Kita.':
                    ev(ca, cb, 'One' + k, ass_escape(txt), rf'\an5\pos({W // 2},{BAND_Y + BAND_H // 2})\fs150\fad(260,0)')
                else:
                    ev(ca, cb, 'One' + k, ass_escape(txt), rf'\pos({MARGIN},{CAP_Y - 10})\fad(120,80)')
            else:
                style = ('Inner' if c['nomor'] in ACC_CUES else 'Main') + k
                ev(ca, cb, style, ass_escape(c['baris']), rf'\pos({MARGIN},{CAP_Y})\q2\fad(110,80)')
    path.write_text('\n'.join(L) + '\n', encoding='utf-8')


# ------------------------------------------------------------------ render
def render(audio, out):
    BUILD.mkdir(exist_ok=True)
    ass = BUILD / 'text.ass'
    build_ass(ass)
    src = load_sources()
    layers = rain_layers()
    texture = paper_texture()
    vig = vignette()
    sc11 = next(s for s in spec['adegan'] if s['adegan'] == 11)
    marks = {'c60': sc11['cue'][0]['mulai_ms'] / 1000,
             'kita': next(c for c in sc11['cue'] if c['teks'] == 'Kita.')['mulai_ms'] / 1000}
    fonts = ROOT / 'Font'
    vf = f"ass={ass.name}:fontsdir={fonts}"
    cmd = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y',
           '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-']
    if audio:
        cmd += ['-i', str(audio)]
    cmd += ['-vf', vf, '-map', '0:v:0']
    if audio:
        cmd += ['-map', '1:a:0', '-c:a', 'aac', '-b:a', '256k', '-ar', '48000', '-af', 'apad']
    cmd += ['-frames:v', str(NFR), '-c:v', 'libx264', '-preset', 'slow', '-crf', '19', '-maxrate', '4M', '-bufsize', '8M',
            '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
            '-movflags', '+faststart', '-t', f'{NFR / FPS:.4f}', str(out)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=BUILD)
    last = spec['adegan'][-1]
    for sc in spec['adegan']:
        n = sc['adegan']
        f0, f1 = sc['mulai_frame'], sc['akhir_frame']
        dur = (f1 - f0) / FPS
        bg = np.array(PAL[n]['bg'], np.float32)
        base = np.empty((H, W, 3), np.float32)
        base[:] = bg
        for f in range(f0, f1):
            t = f / FPS
            t_rel = (f - f0) / FPS
            band = np.asarray(camera_crop(src[n], n, (f - f0) / max(f1 - f0 - 1, 1)), np.float32).copy()
            band = grade(band, n, t, t_rel, dur, marks)
            band = add_rain(band, layers, f, RAIN.get(n, 0) * (1 - 0.8 * (t_rel / dur) if n == 15 else 1))
            band *= vig
            frame = base.copy()
            alpha = 1.0
            if n == 11:      # image leaves in the pause before "Kita."
                alpha = 1 - min(max((t - (marks['kita'] - 0.75)) / 0.6, 0), 1)
            frame[BAND_Y:BAND_Y + BAND_H] = band * alpha + bg * (1 - alpha)
            frame += texture
            if n == last['adegan']:   # fade to black once the last line has been read
                k = 1 - min(max((t - (f1 / FPS - 1.0)) / 1.0, 0), 1)
                frame *= k
            proc.stdin.write(np.clip(frame, 0, 255).astype(np.uint8).tobytes())
        print(f'adegan {n:02} selesai', flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        sys.exit('FFmpeg gagal')
    print(out)


if __name__ == '__main__':
    audio = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 and sys.argv[1] != '-' else None
    out = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else HASIL / mp4_name()
    render(audio, out)
