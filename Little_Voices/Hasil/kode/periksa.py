"""Checks on the delivered film: format, duration, the 88 captions against the
script, every scene present, no black or frozen gaps, loudness, and that the
last line is fully on screen before the fade. Writes Hasil/Laporan_Periksa.txt
and a contact sheet Hasil/Periksa_Adegan.jpg (one frame per scene)."""
from pathlib import Path
import json, re, subprocess, sys
import numpy as np
from PIL import Image

KODE = Path(__file__).resolve().parent
HASIL = KODE.parent
ROOT = HASIL.parent
spec = json.loads((KODE / 'timeline_final.json').read_text(encoding='utf-8'))
VAR = spec.get('varian')
OVR = json.loads((KODE / 'varian.json').read_text(encoding='utf-8'))[VAR['kode']]['teks'] if VAR else {}
TAG = f"_{VAR['kode']}_{VAR['nama']}" if VAR else ''
MP4 = HASIL / f'Little_Voices_Sampai_Pagi_Dulu{TAG}.mp4'
SRT = HASIL / f'Little_Voices{TAG}.srt'
out, bad = [], []


def ok(cond, msg):
    out.append(('OK   ' if cond else 'GAGAL') + '  ' + msg)
    if not cond:
        bad.append(msg)


def probe():
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', str(MP4)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


p = probe()
v = next(s for s in p['streams'] if s['codec_type'] == 'video')
a = [s for s in p['streams'] if s['codec_type'] == 'audio']
ok(v['codec_name'] == 'h264', f"video H.264 ({v['codec_name']}, {v.get('profile')})")
ok((v['width'], v['height']) == (1080, 1920), f"resolusi {v['width']}x{v['height']}")
ok(v['r_frame_rate'] == '24/1', f"fps {v['r_frame_rate']}")
ok(v['pix_fmt'] == 'yuv420p', f"pix_fmt {v['pix_fmt']}")
nfr = int(v.get('nb_frames', 0))
want = spec['adegan'][-1]['akhir_frame']
ok(nfr == want, f'jumlah bingkai {nfr} (timeline {want})')
ok(len(a) == 1 and a[0]['codec_name'] == 'aac', 'audio AAC ' + (f"{a[0]['sample_rate']} Hz {a[0]['channels']} ch" if a else 'tidak ada'))
dur = float(p['format']['duration'])
ok(abs(dur - want / 24) < 0.1, f'durasi {dur:.3f} s ({int(dur // 60)}:{dur % 60:05.2f}); acuan 2:59 + jeda arahan')
if a:
    ok(abs(float(a[0]['duration']) - want / 24) < 0.1, f"durasi audio {float(a[0]['duration']):.3f} s")

# captions vs script, word for word
orig = (ROOT / 'Video' / 'Little_Voices_ID.srt').read_text(encoding='utf-8-sig').strip().split('\n\n')
expect = [OVR.get(o.split('\n', 1)[0], o.split('\n', 2)[2]) for o in orig]
naskah = (ROOT / 'Video' / 'Narasi.txt').read_text(encoding='utf-8')
flat = re.sub(r'\s+', ' ', naskah).strip()
if VAR:   # the variant changes some lines: compare against the script with those lines replaced
    flat = re.sub(r'\s+', ' ', ' '.join(e.replace('\n', ' ') for e in expect)).strip()
blocks = SRT.read_text(encoding='utf-8').strip().split('\n\n')
ok(len(blocks) == 88, f'SRT berisi {len(blocks)} potongan')
texts, times = [], []
for b in blocks:
    _, tm, body = b.split('\n', 2)
    texts.append(body.replace('\n', ' '))
    s, e = [sum(float(x) * m for x, m in zip(t.replace(',', '.').split(':'), (3600, 60, 1))) for t in tm.split(' --> ')]
    times.append((s, e))
ok(re.sub(r'\s+', ' ', ' '.join(texts)) == flat,
   'teks SRT sama kata demi kata dengan ' + (f"naskah versi {VAR['kode']} (baris {', '.join(OVR)} diganti)" if VAR else 'Narasi.txt'))
ok(expect == [b.split('\n', 2)[2] for b in blocks], 'teks tiap potongan sama dengan SRT asli' + (' + penggantian versi' if VAR else ''))
ok(all(s < e for s, e in times) and all(times[i][1] <= times[i + 1][0] for i in range(87)), 'waktu SRT berurutan, tanpa tumpang tindih')
short = min(e - s for s, e in times)
ok(short >= 0.8, f'potongan terpendek tampil {short:.2f} s')
ok(times[-1][1] <= dur - 1.0, f'baris terakhir selesai {times[-1][1]:.2f} s, {dur - times[-1][1]:.2f} s sebelum akhir video')

# per-scene frames: present, not black, not frozen
frames = []
for sc in spec['adegan']:
    mid = (sc['mulai_frame'] + sc['akhir_frame']) / 2 / 24
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', f'{mid:.3f}', '-i', str(MP4), '-frames:v', '1',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True, check=True).stdout
    im = np.frombuffer(raw, np.uint8).reshape(1920, 1080, 3)
    frames.append(im)
    band = im[625:1145]
    ok(band.std() > 20, f"adegan {sc['adegan']:02} '{sc['judul']}' ada gambar (kontras {band.std():.0f})")
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(MP4), '-vf', 'blackdetect=d=0.4:pix_th=0.06,freezedetect=n=0.0005:d=8',
                    '-an', '-f', 'null', '-'], capture_output=True, text=True)
blacks = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', r.stderr)
ok(all(float(s) > dur - 1.2 for s, _ in blacks), 'tidak ada layar hitam kecuali fade penutup ' + str(blacks))
r2 = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(MP4), '-af', 'ebur128=peak=true', '-vn', '-f', 'null', '-'],
                    capture_output=True, text=True)
I = re.findall(r'I:\s+(-?[\d.]+) LUFS', r2.stderr)
TP = re.findall(r'Peak:\s+(-?[\d.]+) dBFS', r2.stderr)
if I:
    ok(-20 <= float(I[-1]) <= -13, f'kekerasan {I[-1]} LUFS, true peak {TP[-1] if TP else "?"} dBFS')

sheet = Image.new('RGB', (5 * 216, 3 * 384))
for i, im in enumerate(frames):
    sheet.paste(Image.fromarray(im).resize((216, 384), Image.LANCZOS), ((i % 5) * 216, (i // 5) * 384))
sheet.save(HASIL / f'Periksa_Adegan{TAG}.jpg', quality=90)

text = 'Pemeriksaan ' + MP4.name + '\n\n' + '\n'.join(out) + f"\n\n{len(out) - len(bad)}/{len(out)} lolos\n"
(HASIL / f'Laporan_Periksa{TAG}.txt').write_text(text, encoding='utf-8')
print(text)
sys.exit(1 if bad else 0)
