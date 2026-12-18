"""One command for the whole film, from the project folder:

    python3 Hasil/kode/build.py              # sound design + score only
    python3 Hasil/kode/build.py narasi.wav   # with a narration recording

Steps: retime timeline -> synthesise mix -> render picture + mux -> check.
Needs Python 3.9+, numpy, Pillow and FFmpeg with libass + libx264.
"""
from pathlib import Path
import subprocess, sys

KODE = Path(__file__).resolve().parent
ROOT = KODE.parents[1]
py = sys.executable


def run(*args):
    print('>>', ' '.join(str(a) for a in args), flush=True)
    subprocess.run([py, *map(str, args)], cwd=ROOT, check=True)


nar = sys.argv[1:2]
run(KODE / 'timeline.py')
run(KODE / 'audio.py', *nar)
run(KODE / 'visual.py', KODE / 'build' / 'mix.wav')
run(KODE / 'periksa.py')
