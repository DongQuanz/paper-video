<div align="center">

<a href="https://github.com/DongQuanz/paper-video">
  <img src="assets/banner.svg" alt="paper-video — Comprehension-first academic paper explainer videos" width="100%" />
</a>

<br /><br />

[![License: MIT](https://img.shields.io/badge/License-MIT-0F172A?style=flat-square&logo=opensourceinitiative&logoColor=white)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-1E3A5F?style=flat-square&logo=python&logoColor=white)](requirements.txt)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-libass%20%2B%20loudnorm-14532D?style=flat-square&logo=ffmpeg&logoColor=white)](#requirements)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%C2%B7%20Claude%20%C2%B7%20Codex-7C2D12?style=flat-square)](SKILL.md)

<p>
  <strong>English</strong> &nbsp;·&nbsp; <a href="README.vi.md">Tiếng Việt</a>
</p>

<p>
  <a href="#why-paper-video">Why paper-video</a> &nbsp;·&nbsp;
  <a href="#architecture">Architecture</a> &nbsp;·&nbsp;
  <a href="#installation">Installation</a> &nbsp;·&nbsp;
  <a href="#quickstart">Quickstart</a> &nbsp;·&nbsp;
  <a href="#cli-reference">CLI Reference</a>
</p>

</div>

---

**`paper-video`** is an agent skill and standalone CLI toolkit that turns dense academic papers (PDF or LaTeX) into clear, comprehension-first **1080p30 explainer videos** — complete with natural Vietnamese or English neural voiceovers, 5-act narrative pacing, broadcast `-16 LUFS` audio, and pixel-accurate `1920×1080` ASS subtitles.

Use it directly inside **Antigravity**, **Claude Code**, or **Codex**, or run the Python scripts standalone from any terminal.

---

## Why `paper-video`?

Most automated paper-to-video scripts treat a video like a narrated PDF. That breaks down in three predictable ways — and `paper-video` addresses each one directly:

| Pain Point | Typical Paper-to-Video Script | `paper-video` |
|---|---|---|
| **Narrative Flow** | Walks linearly through `Abstract → Method → Table 1 → Table 2 → Conclusion` | Re-architects the paper into a **5-Act narrative arc** built around intuition, tension, and a decisive reveal |
| **Voice & Prosody** | Flat `gTTS`, awkward stalls on `(x, y, z)` or em-dashes, crashes on WebSocket `1006` | **Edge Neural TTS** (`~1.5×`) with spoken-ear normalization, SHA-1 sentence cache, 8 jittered retries, and `0.26s` silence compaction |
| **Numbers on Screen** | Reads rows of decimals and 95% CIs aloud | **2-Number Rule**: charts hold full precision; narration cites at most 2–3 intuitive numbers per scene |
| **Subtitles** | Raw `.srt` + `force_style` falls back to `PlayResY=288` (scales `3.75×` across charts) | Native `.ass` with explicit `PlayResX: 1920` / `PlayResY: 1080` locked inside a **115 px bottom safe zone** |

---

## Architecture

```mermaid
flowchart LR
    A["PDF / LaTeX<br/>Source Paper"] --> B["5-Act Storyboard<br/>& 1080p Slides"]
    B --> C["scenes.json<br/>+ glossary.json"]
    C --> D["tts_vi.py<br/>Edge Neural + Cache<br/>+ Silence Compaction"]
    D --> E["scene_NN.wav<br/>+ manifest.json"]
    B --> F["slide_NN.png<br/>115px safe zone"]
    E --> G["render_slides_video.py<br/>Parallel x264 + ASS<br/>-16 LUFS Loudnorm"]
    F --> G
    G --> H["explainer.mp4<br/>+ explainer.srt"]
```

### Core design principles

- **Comprehension over replication** (`references/storytelling.md`) — A paper is written for peer-review defensibility; a video is built for human mental models. Every script follows a 5-Act beat sheet: *Hook & Mystery → Intuition → Apparent Solution → Twist / Evidence → Mental Shift & Honest Scope*.
- **Written for the ear, not the eye** (`references/voice_and_prosody.md`) — `normalize_spoken_vi` strips tuple-comma stalls (`(x, y, z)` → continuous speech), converts decimals to `"phẩy"` and `%` to `"phần trăm"`, removes em-dash pauses, and applies per-paper `--glossary` overrides while preserving exact academic notation on subtitles.
- **Native speed without artifacts** — Combines native neural rate (`--rate "+30%"`) with mild pitch-preserving `atempo=1.12` (~1.46×–1.50×) and FFmpeg `silenceremove` to cap dead-air gaps at `0.26s`.
- **Resumable & fast** — Every synthesized sentence is cached on disk by SHA-1 hash (`voice|rate|spoken_text`). Re-running after editing two sentences only synthesizes those two lines. Video assembly encodes all scenes in parallel and concatenates losslessly with `+faststart`.

---

## Requirements

- **Python** `3.10+`
- **FFmpeg** & **FFprobe** on `PATH` with `libass` enabled
- **Python dependency:** `edge-tts` (`pip install -r requirements.txt`)

Verify FFmpeg supports the `ass` subtitle filter:

```bash
ffmpeg -hide_banner -filters | grep " ass "
```

---

## Installation

### Agent Skill (Antigravity, Claude Code & Codex)

Clone once into `~/.agents/skills/paper-video` and symlink to whichever agents you use:

```bash
mkdir -p ~/.agents/skills
git clone https://github.com/DongQuanz/paper-video.git ~/.agents/skills/paper-video
pip install -r ~/.agents/skills/paper-video/requirements.txt

# Link for Claude Code (optional)
mkdir -p ~/.claude/skills
ln -sfn ~/.agents/skills/paper-video ~/.claude/skills/paper-video

# Link for Antigravity / Gemini (optional)
mkdir -p ~/.gemini/config/skills
ln -sfn ~/.agents/skills/paper-video ~/.gemini/config/skills/paper-video
```

Pull updates on any machine:

```bash
git -C ~/.agents/skills/paper-video pull
```

### Standalone CLI

```bash
git clone https://github.com/DongQuanz/paper-video.git
cd paper-video
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

---

## Quickstart

### 1. Define scenes (`scenes.json`)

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

> **Tip:** Add a per-paper [`glossary.json`](examples/glossary.example.json) to control pronunciation of model names or acronyms without altering subtitle text.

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

Produces 48 kHz stereo `scene_01.wav`, `scene_02.wav`, ... and `work/audio/manifest.json` with exact per-sentence cue timestamps.

### 3. Assemble 1080p30 MP4 with exact ASS subtitles

Place your `1920×1080` slides (`slide_01.png`, `slide_02.png`, ..., with a `115px` bottom safe zone) in `work/slides/`, then run:

```bash
python3 scripts/render_slides_video.py \
  --manifest work/audio/manifest.json \
  --slides-dir work/slides \
  --out work/explainer.mp4 \
  --workers 6
```

Outputs `work/explainer.mp4` (`libx264`, 1080p30, AAC 192 kbps, `-16 LUFS`, `+faststart`) and a companion `work/explainer.srt`.

### 4. Visual QA check

```bash
# Inspect stream metadata
ffprobe -v error \
  -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate \
  -of default=noprint_wrappers=1 work/explainer.mp4

# Render a 3×2 contact sheet to verify subtitle placement and slide framing
ffmpeg -y -v error -i work/explainer.mp4 \
  -vf "fps=1/60,scale=640:-1,tile=3x2" -frames:v 1 work/qa_sheet.png
```

---

## CLI Reference

<details>
<summary><strong><code>scripts/tts_vi.py</code> — Neural TTS & Prosody Normalizer</strong></summary>

<br />

| Flag | Default | Description |
|---|---|---|
| `--script` | *(required)* | JSON list of `{id, title, narration}` |
| `--out-dir` | *(required)* | Output directory for `cache/`, `scene_NN.wav`, and `manifest.json` |
| `--voice` | `vi-VN-NamMinhNeural` | Any Edge Neural voice (`vi-VN-HoaiMyNeural`, `en-US-AndrewMultilingualNeural`, ...) |
| `--rate` | `+30%` | Native neural speaking rate |
| `--extra-tempo` | `1.12` | Mild FFmpeg `atempo` multiplier (`1.0` to disable) |
| `--max-pause` | `0.26` | Cap any internal silence longer than `N` seconds |
| `--sent-pause` | `0.14` | Clean pause inserted between sentences (seconds) |
| `--concurrency` | `2` | Max concurrent Edge TTS streams (keep low to avoid throttling) |
| `--glossary` | `None` | Optional JSON dict mapping written symbols/terms to spoken forms |

</details>

<details>
<summary><strong><code>scripts/render_slides_video.py</code> — Parallel 1080p30 Video Assembler</strong></summary>

<br />

| Flag | Default | Description |
|---|---|---|
| `--manifest` | *(required)* | `manifest.json` generated by `tts_vi.py` |
| `--slides-dir` | *(required)* | Directory containing `slide_01.png` .. `slide_NN.png` |
| `--out` | *(required)* | Output MP4 path (companion `.srt` is written alongside it) |
| `--workers` | `6` | Parallel FFmpeg scene encoders |
| `--lead-in` | `0.35` | Lead-in silence before narration starts on each slide (seconds) |
| `--tail-out` | `0.45` | Hold duration after narration ends on each slide (seconds) |
| `--fade` | `0.25` | Fade-in / fade-out duration per slide (seconds) |
| `--fade-color` | `#FAF9F6` | Background color used for slide fades |
| `--keep-tmp` | `False` | Keep intermediate `.render_tmp/` files after assembly |

</details>

<details>
<summary><strong>Repository Structure</strong></summary>

<br />

```text
paper-video/
├── assets/
│   └── banner.svg                    # Repository hero visual
├── SKILL.md                          # Agent skill instructions & workflow
├── references/
│   ├── storytelling.md               # 5-Act narrative arc & 2-Number rule
│   └── voice_and_prosody.md          # Engine hierarchy, anti-pause rules & speed
├── scripts/
│   ├── tts_vi.py                     # Resilient Edge Neural TTS + prosody normalizer
│   └── render_slides_video.py        # Parallel 1080p30 assembler + ASS + -16 LUFS
├── examples/
│   ├── scenes.example.json           # Minimal scene script sample
│   └── glossary.example.json         # Sample phonetic pronunciation glossary
├── README.md                         # English documentation (default)
├── README.vi.md                      # Vietnamese documentation
├── requirements.txt
└── LICENSE
```

</details>

<details>
<summary><strong>Troubleshooting</strong></summary>

<br />

- **WebSocket `1006` drops from Edge TTS:** Transient rate-limiting is expected on large scripts. `tts_vi.py` retries up to 8 times with jittered backoff and caches every completed sentence on disk. If a long run still exits midway, re-run the same command to resume where it left off.
- **Subtitle font fallback:** The default ASS style specifies `IBM Plex Sans`. Install it locally or change `Style: Default,...` in `scripts/render_slides_video.py` to any font available on your system (`Noto Sans`, `Inter`, `DejaVu Sans`).
- **Pure English narration:** Pass `--voice en-US-AndrewMultilingualNeural` (or another English Edge voice). Note that `normalize_spoken_vi` replaces decimal dots with `"phẩy"` and `%` with `"phần trăm"` for Vietnamese; adjust those two lines if running pure English scripts.

</details>

---

<div align="center">
  <sub>Released under the <a href="LICENSE">MIT License</a> · Built by <a href="https://github.com/DongQuanz">@DongQuanz</a></sub>
</div>
