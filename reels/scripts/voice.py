"""Generate narration audio for an episode, one file per scene, plus a timing file.

Usage: python scripts/voice.py episodes/caesar.json <model-dir> [--speaker wibowo] [--schwa schwa_dict.csv]

Voice: the open Indonesian VITS model from github.com/Wikidepia/indonesian-tts (v1.2).
<model-dir> holds checkpoint_1260000-inference.pth, config.json and speakers.pth.
Needs: pip install coqui-tts[codec] torch torchaudio six, and ffmpeg.

Writes public/audio/<id>/scene-N.mp3 and episodes/<id>.timing.json
(the duration in seconds of every narration line, used to sync subtitles and scene lengths).
Any other voice source works if it produces those two outputs.

Pronunciation: the model reads phonemes, so text is converted with simple Indonesian rules.
A plain "e" is read as the weak e (as in "sebelum"); write "é" in a line's `say`
field for the strong e (as in "Maséhi").
"""
import csv, json, re, subprocess, sys, tempfile, wave
from pathlib import Path

GAP = 0.3  # pause after each narration line, seconds
ALLOWED = set("abdefhijklmnoprstuwxzŋɔəɛɡɪɲʃʊʒʔ !,.?")
GLOTTAL = re.compile(r"([aiueəo])k(?=[bcdfghjklmnpqrstvwxyz])")


def arg(name, default=None):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def load_schwa(path):
    if not path:
        return {}
    with open(path, newline="") as f:
        return {row[0]: row[1] for row in csv.reader(f) if len(row) > 1}


def word_to_phonemes(word, schwa):
    if word in schwa:
        word = schwa[word].replace("ê", "ə").replace("e", "é")
    word = word.replace("e", "ə").replace("é", "e").replace("è", "ɛ")
    if word.endswith("k"):
        word = word[:-1] + "ʔ"
    word = GLOTTAL.sub(r"\1ʔ", word)
    word = word.replace("x", "ks").replace("c", "tʃ").replace("j", "dʒ")
    word = word.replace("ng", "ŋ").replace("ny", "ɲ").replace("sy", "ʃ")
    word = word.replace("kh", "x").replace("v", "f").replace("y", "j").replace("q", "k")
    return word.replace("g", "ɡ")


def to_phonemes(text, schwa):
    text = text.lower().replace(":", ",").replace(";", ",").replace("-", " ")
    text = re.sub(r"[a-zéèê]+", lambda m: word_to_phonemes(m.group(), schwa), text)
    return re.sub(r"\s+", " ", "".join(c for c in text if c in ALLOWED)).strip()


def main():
    from TTS.utils.synthesizer import Synthesizer

    ep_path, model_dir = Path(sys.argv[1]), Path(sys.argv[2]).resolve()
    speaker = arg("--speaker", "wibowo")
    schwa = load_schwa(arg("--schwa"))
    ep = json.loads(ep_path.read_text())
    out_dir = ep_path.resolve().parent.parent / "public" / "audio" / ep["id"]
    out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        # The model's config points at speakers.pth by a relative path; make it absolute.
        cfg = json.loads((model_dir / "config.json").read_text())
        fixed = json.dumps(cfg).replace('"speakers_file": "speakers.pth"', f'"speakers_file": "{model_dir / "speakers.pth"}"')
        cfg_path = Path(tmp) / "config.json"
        cfg_path.write_text(fixed)
        syn = Synthesizer(
            tts_checkpoint=str(model_dir / "checkpoint_1260000-inference.pth"),
            tts_config_path=str(cfg_path),
            tts_speakers_file=str(model_dir / "speakers.pth"),
        )
        timing = []
        for si, scene in enumerate(ep["scenes"]):
            durs, parts = [], []
            for li, line in enumerate(scene["lines"]):
                wav = Path(tmp) / f"{si}-{li}.wav"
                phonemes = to_phonemes(line.get("say", line["text"]), schwa)
                print(f"  {phonemes}")
                syn.save_wav(syn.tts(phonemes, speaker_name=speaker), str(wav))
                trimmed = Path(tmp) / f"{si}-{li}-t.wav"
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-af",
                                "silenceremove=start_periods=1:start_threshold=-60dB,areverse,"
                                "silenceremove=start_periods=1:start_threshold=-45dB,areverse",
                                str(trimmed)], check=True)
                with wave.open(str(trimmed)) as w:
                    durs.append(round(w.getnframes() / w.getframerate() + GAP, 3))
                parts.append(trimmed)
            inputs = [a for p in parts for a in ("-i", str(p))]
            chain = "".join(f"[{i}:a]apad=pad_dur={GAP}[a{i}];" for i in range(len(parts)))
            chain += "".join(f"[a{i}]" for i in range(len(parts)))
            chain += f"concat=n={len(parts)}:v=0:a=1,loudnorm=I=-16:TP=-1.5[out]"
            subprocess.run(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex", chain, "-map", "[out]",
                            "-ar", "44100", "-b:a", "160k", str(out_dir / f"scene-{si}.mp3")], check=True)
            timing.append(durs)
            print(f"scene {si}: {sum(durs):.1f}s")
    (ep_path.parent / f"{ep['id']}.timing.json").write_text(json.dumps(timing, indent=2) + "\n")
    print(f"total {sum(map(sum, timing)):.1f}s")


if __name__ == "__main__":
    main()
