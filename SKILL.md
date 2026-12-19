---
name: paper-video
description: "Turn an academic paper (PDF/LaTeX) into an engaging, comprehension-first Vietnamese or English explainer video (~5–12 min, 1080p, natural neural voiceover at 1.3–1.5x, publication-grade slides/charts, and crisp ASS subtitles). Use whenever the user asks to make a presentation video, explainer video, or talk video about a research paper, or to improve paper-to-video narration and storytelling."
---

# paper-video

Turn a dense research paper into a **story a human actually understands and enjoys watching** — never a robotic slide-by-slide recitation of the LaTeX manuscript.

## Core Philosophy (Hard Rules)

1. **Comprehension over Replication (Mục tiêu là NGƯỜI NGHE HIỂU, không phải tái tạo y chang bài báo).**
   - A paper is optimized for peer-review verification; a video is optimized for **human mental models**.
   - Never walk linearly through `Abstract → Section 1 → Section 2 → Table 1 → Table 2 → Limitations → Conclusion`.
   - Re-architect the paper into a **5-Act Narrative Arc** (`references/storytelling.md`): start with a concrete puzzle, build intuition with everyday analogies, create tension (an apparent breakthrough), deliver the twist/reveal, and close with the mental shift.
   - **Read the original English paper as ground truth**, even when producing a Vietnamese video — machine-translated drafts often blur technical nuance.

2. **The 2-Number Rule (Biểu đồ giữ độ chính xác, lời nói giữ trực giác).**
   - Put exact tables, confidence intervals, and 2-decimal numbers on the **visual chart**.
   - In the **spoken narration**, cite at most **2–3 focal numbers per scene**, rounded or framed intuitively (*"chưa tới 5%"*, *"nhanh gấp 4 lần"*, *"gần 90%"*). Never read rows of confidence intervals or seeds aloud.

3. **Natural Neural Voiceover & Zero Awkward Pauses (`references/voice_and_prosody.md`).**
   - **Never default to `gTTS`.** Use **Microsoft Edge Neural TTS** (`vi-VN-NamMinhNeural` or `vi-VN-HoaiMyNeural` for Vietnamese; `en-US-AndrewMultilingualNeural` / `en-US-JennyNeural` for English) via `scripts/tts_vi.py` (which uses per-sentence disk caching + jittered retry to survive transient WebSocket `1006` drops), or a configured cloud neural TTS (Gemini TTS / ElevenLabs / Vbee). Fall back to `gTTS` only if every neural engine is unreachable.
   - **Write for the ear, never for the eye:**
     - Never put commas inside tuples or short symbol lists (`(x, y, z)` causes long robotic pauses between letters!). Write how a human actually speaks it continuously (`"bộ ba ích y rét"` or `"bộ ba đầu vào, ngữ cảnh và nhãn"`).
     - Never space out acronyms (`"L L M"`, `"A P I"`). Use smooth spoken forms or a per-paper phonetic map (`--glossary`).
     - Avoid em-dashes (`—`), semicolons (`;`), and stacked parentheticals in narration; break into short, rhythmic spoken sentences.
   - **Native fast speed + silence compaction:** Synthesize at `--rate="+25%"` to `"+35%"` (preserving neural prosody) + mild `atempo` if needed to reach ~1.45–1.55×, and run `silenceremove` to cap any accidental internal pause longer than `0.26s`.

4. **Publication-Grade Visuals & Exact 1080p ASS Subtitles.**
   - Use real figures from the source paper + clean high-DPI Matplotlib charts generated from the paper's exact data.
   - **Always burn subtitles via `.ass` with explicit `PlayResX: 1920` and `PlayResY: 1080`** (`scripts/render_slides_video.py`). Never pass raw `.srt` with `force_style` to FFmpeg — libass defaults to `PlayResY=288` and blows subtitles up by `3.75×` across the slide!
   - Reserve a `115px` bottom safe zone on every 1920×1080 slide so subtitles never touch a chart axis or footer card.
   - **Always inspect before delivering:** view rendered charts/slides AND a `3×2` contact sheet of the final MP4.

## Workflow (in this order)

1. **Read the original source paper** (`main.tex` / PDF + key tables/figures) and extract:
   - The **one central question / mystery**
   - The **one concrete running example** that carries across scenes
   - The **emotional turn / twist** (what everyone assumes vs. what the evidence actually shows)
   - The **3–5 essential visuals** (discard secondary ablations from the main story)
2. **Design the 5-Act Storyboard** (`references/storytelling.md`):
   - Target word budget for ~10 min at ~1.5× Vietnamese neural speech: **~1,900–2,150 words** across **9–12 scenes** (~160–200 words/scene, ~45–55s/scene).
   - Run every narration paragraph through the **Spoken-Ear Check**: read it aloud mentally — if any phrase sounds like a translated textbook or has punctuation that forces an unnatural pause, rewrite it.
3. **Generate Charts & 1080p Slides**:
   - Build clean editorial HTML/CSS slides (1920×1080, `115px` bottom safe zone) with real paper figures and 240–300 DPI Matplotlib charts.
   - Render slides via headless Chromium / Playwright as `slide_01.png` .. `slide_NN.png` and visually inspect them for any legend/label overlaps.
4. **Synthesize Natural Neural Voiceover**:
   ```bash
   python3 scripts/tts_vi.py \
     --script scenes.json \
     --out-dir work/audio \
     --voice vi-VN-NamMinhNeural \
     --rate "+30%" \
     --extra-tempo 1.12
   ```
   - Supports per-sentence caching (resumable), jittered retry on transient `1006` drops, Vietnamese phonetic/prosody normalization, custom `--glossary`, and automatic silence compaction (`--max-pause 0.26`).
5. **Render & Verify Final MP4**:
   ```bash
   python3 scripts/render_slides_video.py \
     --manifest work/audio/manifest.json \
     --slides-dir work/slides \
     --out output_video.mp4
   ```
   - Encodes all scenes in parallel with exact 1920×1080 `.ass` subtitles, `-16 LUFS` loudness normalization, and lossless concat (`+faststart`), and exports a companion `.srt`.
   - Verify stream metadata and generate a quick `3×2` QA contact sheet:
     ```bash
     ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate -of default=noprint_wrappers=1 output_video.mp4
     ffmpeg -y -v error -i output_video.mp4 -vf "fps=1/60,scale=640:-1,tile=3x2" -frames:v 1 qa_contact_sheet.png
     ```

## Files

| Path | Purpose |
|---|---|
| `references/storytelling.md` | 5-Act comprehension-first narrative design, before/after paper-dump vs. story rewrites, conversational pacing |
| `references/voice_and_prosody.md` | Natural Vietnamese TTS engine hierarchy, anti-pause punctuation rules, phonetic glossary, silence compaction |
| `scripts/tts_vi.py` | Resilient Vietnamese Neural TTS (Edge Neural + caching + retry + phonetic normalizer + silence compaction) |
| `scripts/render_slides_video.py` | Parallel 1080p30 slide-to-video assembler with exact 1920×1080 ASS subtitles and `-16 LUFS` audio |
| `examples/scenes.example.json` | Minimal sample script input for `tts_vi.py` |
| `examples/glossary.example.json` | Sample per-paper spoken pronunciation glossary |
