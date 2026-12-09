# Doctoral Quest

The dissertation journey as a pixel RPG in a late-90s JRPG style. All the art, the logo and the sound effects are original.

## Contents

| File | What it is |
|---|---|
| `index.html` | The playable game, in a single file. Open it in a browser. |
| `movie.py` | Renders the movie `doctoral-quest-chapter1.mp4` (1080x1920, 40 s, sound effects only, no music). |
| `stage1.jpg` | The photo from the proposal seminar, shown in the game and the movie. |
| `fonts/` | Barlow, Cinzel, Pixelify Sans and Press Start 2P (SIL Open Font License). |

## Running it

**Game:** double-click `index.html`. Progress is saved in your browser's localStorage.

**Movie:** requires Python 3.10+ and ffmpeg.

```bash
pip install -r requirements.txt
python movie.py                      # produces doctoral-quest-chapter1.mp4
python movie.py out.mp4 16.0         # preview a single frame at second 16 (movie_16.0.png)
```

---

## Prompt for Claude Code (copy and paste)

Open this folder in Claude Code Desktop, then paste:

```text
This folder contains "Doctoral Quest", a pixel RPG about my doctoral studies at FEB UI.
- index.html = the playable game (canvas 256x176, pixelated; blue-gradient JRPG windows;
  Cinzel + Barlow fonts, restrained classic menu look with no glows; progress in localStorage key "dq4").
- movie.py = renders a vertical 1080x1920 movie with PIL + numpy + ffmpeg,
  with sound effects only (no music), synthesized in numpy.

Game structure (keep it simple, don't add stages):
1. Seminar Proposal (CLEARED) - boss: The Proposal Committee (5 examiners)
2. Seminar Hasil - checkpoint SHP 1, then SHP 2 - boss: The Results Panel
3. Promosi Doktor (final; includes ujian tertutup) - boss: The Promotion Committee
Side quest: Publikasi (runs in parallel, not a gate).
Party: Promotor and Co-promotor. Insight Orbs: Theory (green), Method (blue),
Data (yellow), Focus (red, "Deep Focus": my own ATK x2 buff). The promotor and
co-promotor only stand in the party; they never attack or buff. Every hit comes from me.
Battle: TIME bar + BREAKTHROUGH gauge.

Rules: all art, the logo and the sound effects must be original (do not copy assets
from Final Fantasy or any other game). Keep index.html as a single file.

Task: [WRITE WHAT YOU WANT HERE, for example:]
- Make Chapter 2: "Checkpoint reached! SHP 1" using the photo shp1.jpg,
  saved as doctoral-quest-chapter2.mp4 (copy movie.py to movie_ch2.py).
- In the game, mark task "Pass SHP 1" as done and set the starting XP to 2000.
```

### Example tasks for later

- **Chapter 2 (after SHP 1):** "Copy movie.py to movie_ch2.py. Battle against The Results Panel (phase 1), then 'CHECKPOINT REACHED: SHP 1' with the photo shp1.jpg, Lv 4→6, gain the Data Orb. Ending: 'Next: SHP 2'."
- **Change the battle questions:** "In movie.py, change the questions in BEV to: '...' and '...'."
- **Indonesian version:** "Make a version of movie.py with all on-screen text in Indonesian."
