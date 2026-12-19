# paper-video

[English](README.md) · [Tiếng Việt](README.vi.md)

An agent skill and standalone CLI toolkit for turning dense academic papers (PDF or LaTeX) into clear, comprehension-first 1080p explainer videos — with natural Vietnamese or English neural voiceovers, 5-act narrative pacing, and exact 1920×1080 ASS subtitles.

Built to work directly with **Antigravity**, **Claude Code**, **Codex**, or on its own from any terminal.

---

## Why this exists

Most automated paper-to-video pipelines fail for the same three reasons:

1. **They recite the manuscript linearly.** Walking through `Abstract → Intro → Method → Table 1 → Table 2 → Conclusion` mirrors how papers are verified in peer review, not how people build mental models while watching a video.
2. **The voiceover sounds stiff and choppy.** Default `gTTS` voices sound flat, commas inside notation like `(x, y, z)` trigger awkward mid-sentence pauses, and transient WebSocket `1006` drops break long synthesis runs.
3. **Subtitles blow up or collide with charts.** Passing raw `.srt` with `force_style` to FFmpeg causes `libass` to fall back to `PlayResY=288`, scaling subtitles by `3.75×` across the slide.

`paper-video` fixes all three by pairing a structured storytelling and prosody playbook with two battle-tested Python scripts.

---

## What is included

```text
paper-video/
├── SKILL.md                          # Agent skill entrypoint (Antigravity, Claude Code, Codex)
├── references/
│   ├── storytelling.md               # 5-Act narrative arc, 2-Number rule, before/after rewrites
│   └── voice_and_prosody.md          # Engine hierarchy, anti-pause rules, ~1.5x speed & compaction
├── scripts/
│   ├── tts_vi.py                     # Resilient Edge Neural TTS + caching + prosody normalizer
│   └── render_slides_video.py        # Parallel 1080p30 assembler with exact 1920×1080 ASS + -16 LUFS
├── examples/
│   ├── scenes.example.json           # Minimal scene script input
│   └── glossary.example.json         # Sample per-paper spoken pronunciation glossary
├── requirements.txt
└── LICENSE
```

### Key capabilities

- **Comprehension-first 5-Act structure** — Reframe any paper around a concrete puzzle, everyday intuition, an apparent solution, the decisive twist/evidence, and the mental shift. Charts hold exact decimals and confidence intervals; spoken narration focuses on at most 2–3 intuitive numbers per scene.
- **Resilient Neural TTS (`scripts/tts_vi.py`)** — Uses Microsoft Edge Neural voices (`vi-VN-NamMinhNeural`, `vi-VN-HoaiMyNeural`, or any English/multilingual Edge voice) with per-sentence SHA-1 disk caching and up to 8 jittered retries to survive WebSocket `1006` drops.
- **Spoken-ear prosody normalizer** — Automatically removes pauses inside tuples like `(x, y, z)`, converts decimal points to `"phẩy"` and `%` to `"phần trăm"`, strips em-dashes and stray parentheses, and accepts a custom `--glossary` JSON for paper-specific terms while keeping the original notation intact on subtitles.
- **Natural ~1.5× speed + silence compaction** — Combines native neural speaking rate (`--rate "+30%"`) with mild pitch-preserving `atempo=1.12` and FFmpeg `silenceremove` to cap any accidental internal pause at `0.26s`.
- **Exact 1080p ASS subtitle rendering (`scripts/render_slides_video.py`)** — Generates `.ass` files with explicit `PlayResX: 1920` and `PlayResY: 1080` anchored inside a 115 px bottom safe zone, encodes all scenes in parallel (`libx264`, `-16 LUFS` loudnorm, `+faststart`), and exports a companion `.srt`.

---

## Requirements

- **Python** 3.10+
- **FFmpeg** and **FFprobe** on `PATH` (with `libass` / `ass` filter enabled)
- **Python package:** `edge-tts` (`pip install -r requirements.txt`)

Verify FFmpeg has the `ass` filter:

```bash
ffmpeg -hide_banner -filters | grep " ass "
```

---

## Installation (Agent Skill & Multi-Machine Sync)

### Option 1 · Shared skill directory (recommended for Antigravity, Claude Code & Codex)

Clone the repository once into `~/.agents/skills/paper-video`, then symlink it into whichever coding agents you use:

```bash
mkdir -p ~/.agents/skills
git clone https://github.com/DongQuanz/paper-video.git ~/.agents/skills/paper-video
pip install -r ~/.agents/skills/paper-video/requirements.txt

# Symlink for Claude Code (optional)
mkdir -p ~/.claude/skills
ln -sfn ~/.agents/skills/paper-video ~/.claude/skills/paper-video

# Symlink for Antigravity / Gemini (optional)
mkdir -p ~/.gemini/config/skills
ln -sfn ~/.agents/skills/paper-video ~/.gemini/config/skills/paper-video
```

To pull updates on another machine later:

```bash
git -C ~/.agents/skills/paper-video pull
```

### Option 2 · Standalone CLI usage

```bash
git clone https://github.com/DongQuanz/paper-video.git
cd paper-video
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

---

## Quickstart

### 1. Prepare your scene script (`scenes.json`)

Each entry has an integer `id`, a `title`, and the spoken `narration`:

```json
[
  {
    "id": 1,
    "title": "Hook & Central Question",
    "narration": "Một mô hình đạt tới 92.4% trên bộ kiểm tra chuẩn, nhưng lại sụp đổ ngay khi ta đổi nhẹ vài chi tiết trong câu hỏi."
  },
  {
    "id": 2,
    "title": "Intuition & Core Model",
    "narration": "Thay vì nhồi toàn bộ tài liệu vào một vector duy nhất, mô hình mới tách riêng từng bộ ba (x, y, z) và chỉ tập trung vào ngữ cảnh liên quan."
  }
]
```

Optional: add a `glossary.json` for domain-specific pronunciations (see [`examples/glossary.example.json`](examples/glossary.example.json)).

### 2. Synthesize natural neural voiceovers

```bash
python3 scripts/tts_vi.py \
  --script examples/scenes.example.json \
  --glossary examples/glossary.example.json \
  --out-dir work/audio \
  --voice vi-VN-NamMinhNeural \
  --rate "+30%" \
  --extra-tempo 1.12
```

This creates per-scene 48 kHz stereo WAVs (`scene_01.wav`, `scene_02.wav`, ...) and `work/audio/manifest.json` with exact per-sentence timestamps. Re-running the command reuses cached sentences from `work/audio/cache/` and only synthesizes changed lines.

### 3. Assemble the 1080p video with slides and ASS subtitles

Place your 1920×1080 slide images (`slide_01.png`, `slide_02.png`, ...) in `work/slides/` — leaving a 115 px bottom safe zone for subtitles — then run:

```bash
python3 scripts/render_slides_video.py \
  --manifest work/audio/manifest.json \
  --slides-dir work/slides \
  --out work/explainer.mp4 \
  --workers 6
```

This writes `work/explainer.mp4` (1080p30 H.264, AAC 192 kbps, `-16 LUFS`, `+faststart`) alongside `work/explainer.srt`.

### 4. Inspect output before sharing

```bash
# Check codecs, resolution, and duration
ffprobe -v error \
  -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate \
  -of default=noprint_wrappers=1 work/explainer.mp4

# Generate a 3x2 QA contact sheet
ffmpeg -y -v error -i work/explainer.mp4 \
  -vf "fps=1/60,scale=640:-1,tile=3x2" -frames:v 1 work/qa_sheet.png
```

---

## CLI Reference

### `scripts/tts_vi.py`

| Flag | Default | Description |
|---|---|---|
| `--script` | *(required)* | Path to JSON list of `{id, title, narration}` |
| `--out-dir` | *(required)* | Output directory for `cache/`, `scene_NN.wav`, and `manifest.json` |
| `--voice` | `vi-VN-NamMinhNeural` | Any Microsoft Edge Neural voice (e.g. `vi-VN-HoaiMyNeural`, `en-US-AndrewMultilingualNeural`) |
| `--rate` | `+30%` | Native neural speaking rate |
| `--extra-tempo` | `1.12` | Mild FFmpeg `atempo` polish multiplier (`1.0` to disable) |
| `--max-pause` | `0.26` | Maximum allowed internal silence gap in seconds |
| `--sent-pause` | `0.14` | Clean pause inserted between sentences in seconds |
| `--concurrency` | `2` | Concurrent Edge TTS connections (keep low to avoid throttling) |
| `--glossary` | `None` | Optional JSON dict mapping written symbols/terms to spoken forms |

### `scripts/render_slides_video.py`

| Flag | Default | Description |
|---|---|---|
| `--manifest` | *(required)* | Path to `manifest.json` produced by `tts_vi.py` |
| `--slides-dir` | *(required)* | Directory containing `slide_01.png` .. `slide_NN.png` |
| `--out` | *(required)* | Output MP4 path (companion `.srt` is written next to it) |
| `--workers` | `6` | Parallel FFmpeg scene encoders |
| `--lead-in` | `0.35` | Lead-in silence before speech starts on each slide (seconds) |
| `--tail-out` | `0.45` | Hold time after speech ends on each slide (seconds) |
| `--fade` | `0.25` | Fade-in / fade-out duration per slide (seconds) |
| `--fade-color` | `#FAF9F6` | Background color used for slide fades |
| `--keep-tmp` | `False` | Keep intermediate `.render_tmp/` files after assembly |

---

## Troubleshooting

- **Edge TTS returns WebSocket `1006` errors:** Normal under occasional rate limiting. `tts_vi.py` retries up to 8 times with jittered backoff and caches every completed sentence on disk. If a long run still fails midway, simply re-run the same command — completed sentences are skipped automatically.
- **Subtitles render with fallback font:** The default ASS style uses `IBM Plex Sans`. Install it locally or edit the `Style: Default,...` line in `scripts/render_slides_video.py` to match an installed font (`Noto Sans`, `Inter`, `DejaVu Sans`, etc.).
- **English papers in English narration:** Pass `--voice en-US-AndrewMultilingualNeural` (or another English Edge voice) and provide an empty or English-specific `--glossary`. Note that `normalize_spoken_vi` replaces decimal dots with `"phẩy"` and `%` with `"phần trăm"` for Vietnamese; adjust those two lines if running pure English scripts.

---

## License

[MIT](LICENSE)
