"""Generate narration audio for an episode, one file per scene, plus a timing file.

Usage: python3 scripts/voice.py episodes/caesar.json <model.onnx> [--speed 1.0]

Writes public/audio/<id>/scene-N.mp3 and episodes/<id>.timing.json
(the duration in seconds of every narration line, used to sync captions and scene lengths).
Swap this script for any other voice provider: only the two outputs matter.
"""
import json, subprocess, sys, tempfile, wave
from pathlib import Path

GAP = 0.28  # pause between sentences, seconds

def main():
    ep_path, model = Path(sys.argv[1]), sys.argv[2]
    speed = float(sys.argv[sys.argv.index("--speed") + 1]) if "--speed" in sys.argv else 1.0
    ep = json.loads(ep_path.read_text())
    root = ep_path.resolve().parent.parent
    out_dir = root / "public" / "audio" / ep["id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    timing = []
    with tempfile.TemporaryDirectory() as tmp:
        for si, scene in enumerate(ep["scenes"]):
            durs, parts = [], []
            for li, line in enumerate(scene["lines"]):
                wav = Path(tmp) / f"{si}-{li}.wav"
                subprocess.run(
                    [sys.executable, "-m", "piper", "-m", model, "-c", model + ".json",
                     "--length-scale", str(1 / speed), "-f", str(wav)],
                    input=line.get("say", line["text"]).encode(), check=True, capture_output=True)
                with wave.open(str(wav)) as w:
                    durs.append(round(w.getnframes() / w.getframerate() + GAP, 3))
                parts.append(wav)
            inputs = [a for p in parts for a in ("-i", str(p))]
            chain = "".join(f"[{i}:a]apad=pad_dur={GAP}[a{i}];" for i in range(len(parts)))
            chain += "".join(f"[a{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1,loudnorm=I=-16:TP=-1.5[out]"
            subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", chain,
                            "-map", "[out]", "-ar", "44100", "-b:a", "128k", str(out_dir / f"scene-{si}.mp3")], check=True)
            timing.append(durs)
            print(f"scene {si}: {sum(durs):.1f}s")
    (ep_path.parent / f"{ep['id']}.timing.json").write_text(json.dumps(timing, indent=2) + "\n")
    print(f"total {sum(map(sum, timing)):.1f}s")

if __name__ == "__main__":
    main()
