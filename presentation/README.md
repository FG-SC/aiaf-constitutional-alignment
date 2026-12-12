# StopBench — 3-minute presentation

This folder is the animated presentation for the AIAF Brazil 2026 submission. It is a single self-contained
HTML/SVG page, 1920×1080, with a 3:00 timeline in the visual language of
[Matinee](https://usematinee.com/) (warm paper, ink, red/blue/green accents, beat-based scenes).

## Files

| File | Role |
|---|---|
| `index.html` | The animation. Open it in Chrome/Edge; click to play. |
| `narration_script.md` | English script with timecodes; record this as `narration.mp3`. |
| `narration.mp3` | **Add later.** The animation syncs to it automatically. |
| `frames/` | Optional stills for slides/thumbnails. |

## Add the MP3

1. Record the script in `narration_script.md` in your own voice, in English, about 3:00.
2. Save it as **`presentation/narration.mp3`** (next to `index.html`).
3. Open `index.html`; the audio plays when you press Play and the visual timeline follows
   `audio.currentTime`.

If the file is missing, the animation still runs silently. The page is local-first; no server is required
for the HTML. If your browser blocks local audio, run `python -m http.server 8000` in this folder and open
`http://localhost:8000`.

## Present / record

- `index.html` — normal mode; click once to play, space to pause.
- `index.html?record=1` — hides the HUD and start overlay, for screen recording.
- `index.html?t=85` — freeze a frame (useful for thumbnails/slides).

For an MP4, record the browser at 1920×1080 (OBS/QuickTime) or use the render script after the MP3 exists:

```powershell
# after narration.mp3 is present
ffmpeg -i silent.mp4 -i narration.mp3 -c:v copy -c:a aac -shortest stopbench_3min.mp4
```

The audio slot is deliberately separate from the animation so the MP3 can be inserted without re-editing
the scenes.

## Submission context

- AIAF Brazil 2026 requires a **3-minute video narrated in English in your own voice** and a **2-page
  write-up** by Saturday morning. This folder is the video; the write-up is `../paper/main.pdf` (2 pages).
- The animation tells the final project story: the name-keyed stop failure, the 1/6 frequency, the design
  audit (prose/budget bypass, fitness gap), and the corrected semantic null.

## Silent video

`stopbench_3min_silent.mp4` is the rendered 3:00 animation (1920x1080, 25 fps, no audio). When
`narration.mp3` is present, run `insert_audio.ps1` to produce the final narrated MP4:

```powershell
powershell -File insert_audio.ps1
```
