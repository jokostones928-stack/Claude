"""Retime the supplied timeline: add the pauses the direction asks for.

Every cue keeps its original on-screen length. Silence is inserted after
selected cues, and a short hold is added after the last line so the ending
is never cut. Output: timeline_final.json (beside this file) and the SRT.
"""
from pathlib import Path
import json

KODE = Path(__file__).resolve().parent
HASIL = KODE.parent
ROOT = HASIL.parent

# milliseconds of silence inserted AFTER cue N
GAPS = {
    3: 1000,   # pause after the first "Kamu kapan?"
    26: 500,   # room after "Tiga puluh ribu lembar."
    45: 500,   # let the pause be felt before he nods
    64: 750,   # pause before "Kita."
}
TAIL_MS = 1500  # hold after "Aku menempuhnya dalam dua tahun."


def build():
    spec = json.loads((ROOT / 'Video' / 'Timeline.json').read_text(encoding='utf-8'))
    fps = spec['fps']
    # line breaks are taken from the supplied SRT (the words are identical)
    srt = (ROOT / 'Video' / 'Little_Voices_ID.srt').read_text(encoding='utf-8-sig').strip().split('\n\n')
    lines = {int(b.split('\n', 2)[0]): b.split('\n', 2)[2] for b in srt}
    shift = 0
    cues = []
    for sc in spec['adegan']:
        sc['mulai_ms'] = sc['cue'][0]['mulai_ms'] + shift
        for c in sc['cue']:
            c['mulai_ms'] += shift
            c['akhir_ms'] += shift
            shift += GAPS.get(c['nomor'], 0)
            c['adegan'] = sc['adegan']
            assert lines[c['nomor']].replace('\n', ' ') == c['teks'], c['nomor']
            c['baris'] = lines[c['nomor']]
            cues.append(c)
    scenes = spec['adegan']
    for a, b in zip(scenes, scenes[1:]):
        a['akhir_ms'] = b['mulai_ms']
    scenes[-1]['akhir_ms'] = scenes[-1]['cue'][-1]['akhir_ms'] + TAIL_MS
    for sc in scenes:
        sc['mulai_frame'] = round(sc['mulai_ms'] * fps / 1000)
        sc['akhir_frame'] = round(sc['akhir_ms'] * fps / 1000)
    spec['durasi_detik'] = scenes[-1]['akhir_frame'] / fps
    spec['jeda_tambahan_ms'] = {str(k): v for k, v in GAPS.items()}
    spec['tahan_akhir_ms'] = TAIL_MS
    return spec, cues


def srt_time(ms):
    h, ms = divmod(int(round(ms)), 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f'{h:02}:{m:02}:{s:02},{ms:03}'


def write(spec, cues):
    (KODE / 'timeline_final.json').write_text(
        json.dumps(spec, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    blocks = [f"{c['nomor']}\n{srt_time(c['mulai_ms'])} --> {srt_time(c['akhir_ms'])}\n{c['baris']}"
              for c in cues]
    (HASIL / 'Little_Voices.srt').write_text('\n\n'.join(blocks) + '\n', encoding='utf-8')


if __name__ == '__main__':
    s, c = build()
    write(s, c)
    print(f"{len(c)} cue, {s['durasi_detik']:.3f} s")
