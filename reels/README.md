# Jejak — Reels template

Sketch-on-paper Instagram Reels (1080×1920, 30 fps), built with [Remotion](https://www.remotion.dev).
Each episode is one JSON file; the video is timed automatically from the narration audio.

## Make an episode

1. Write `episodes/<id>.json` (copy `caesar.json`). Each scene has a `type`
   (`hook`, `note`, `quote`, `timeline`, `list`, `outro`) and its narration `lines`.
   `text` is what the caption shows; optional `say` is the spelling sent to the voice.
2. Generate narration: `python scripts/voice.py episodes/<id>.json <model-dir> --schwa schwa_dict.csv`
   (setup notes are at the top of the script). It writes `public/audio/<id>/scene-N.mp3`
   and `episodes/<id>.timing.json`. Any other voice source works if it produces those two outputs.
3. Register the episode in `src/Root.tsx`.
4. Preview with `npm run studio`, render with
   `npx remotion render <CompositionId> out/<name>.mp4`.

## Where things live

- `src/theme.ts` — colours, fonts, series name, author signature, safe zones.
- `src/components/Rough.tsx` — the hand-drawn line engine (draw-on plus "boil").
- `src/components/Sketches.tsx` — the drawings (river, temple, map, die).
- `src/scenes/index.tsx` — one layout per scene type.

The narration voice is "wibowo", a male Indonesian voice from the open
[Wikidepia/indonesian-tts](https://github.com/Wikidepia/indonesian-tts) model.
