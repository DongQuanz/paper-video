# Natural Vietnamese Voiceover & Prosody Engineering

AI voiceovers sound robotic for **three distinct reasons** — and fixing all three is required:
1. **Weak TTS engine** (`gTTS` has flat, monotonous prosody compared to neural TTS).
2. **Written-text punctuation & symbols** (commas inside tuples like `(x, y, z)`, spaced acronyms like `L L M`, em-dashes, and dense decimals force unnatural long pauses).
3. **Uncapped silence gaps** (even strong neural TTS occasionally inserts 0.6–0.9s dead-air pauses after abbreviations or commas).

---

## 1. Engine Hierarchy (Best to Fallback)

| Priority | Engine | Quality | Notes |
|---:|---|---|---|
| **1 (Default)** | **Microsoft Edge Neural** (`vi-VN-NamMinhNeural` / `vi-VN-HoaiMyNeural`) | Very natural Vietnamese neural prosody, handles embedded English terms well | Free, no API key. Transient WebSocket `1006` drops happen on ~20–30% of calls → **`scripts/tts_vi.py` solves this** with per-sentence disk caching + up to 8 jittered retries + `concurrency=2`. |
| **2 (If API key present)** | **Gemini 2.5 Flash TTS / ElevenLabs / Vbee** | Studio-grade expressiveness | Use when the user provides credentials. |
| **3 (Offline only)** | **Piper Neural** (`vi_VN-vais1000-medium`) | Natural Vietnamese, fast local ONNX | Requires transliterating English terms into Vietnamese phonetics. |
| **4 (Emergency only)** | **gTTS** | Flat/robotic | Never use as default; only if all neural engines are unreachable. |

---

## 2. Spoken-Text Rules (Eliminate Robotic Pauses)

Before sending any script to TTS, check these rules (also automated in `scripts/tts_vi.py`):

1. **NEVER put commas inside tuples or short symbol lists.**
   - Bad: `"bộ ba x, y, z"` → TTS pauses 400ms after `x` and 400ms after `y`.
   - Good: `"bộ ba ích y rét"` (continuous, zero pause) or `"bộ ba đầu vào, ngữ cảnh và nhãn"`.
2. **NEVER space out acronyms letter-by-letter.**
   - Bad: `"L L M"`, `"A P I"`, `"F 1"` → staccato, choppy.
   - Good: Keep compact for Edge Neural (`"API"`, `"GPU"`, `"Transformer"`) or map tricky domain terms in a per-paper `--glossary` JSON without commas (e.g., `"ResNet-50": "Rét-nét 50"`, `"LoRA": "Lo-ra"`).
3. **Avoid em-dashes (`—`), semicolons (`;`), colons mid-sentence, and parentheticals `(như thế này)`.**
   - TTS treats `—` and `;` as long dramatic stops. Rewrite into two crisp sentences or use a single light comma.
4. **Speak numbers the way humans say them.**
   - Bad: `"từ 78.42 lên 89.15, tăng +10.73 điểm"` (TTS reads `"cộng mười chấm bảy ba"` stiffly).
   - Good: `"từ khoảng 78 lên gần 89 điểm, tức tăng hơn 10 điểm"` (let the chart display `78.42 → 89.15 (+10.73)`).
   - When an exact decimal IS needed, replace `.` with `" phẩy "` (`"92 phẩy 4 phần trăm"` instead of `"92.4%"`).

---

## 3. Speed Without Artifacts (~1.5× Target)

- **Best method for Edge Neural:** combine **native neural rate** (`--rate="+28%"` to `"+35%"`) with a tiny pitch-preserving FFmpeg polish (`atempo=1.10` to `1.15`).
  - Why? Native `--rate="+30%"` adjusts the neural model's actual speaking rhythm and vowel compression, while a tiny `1.12×` `atempo` avoids any metallic stretching artifact and lands right at **~1.46×–1.50×**.
- **Automatic Dead-Air Compaction:**
  - Apply `silenceremove=start_periods=1:start_silence=0.04:start_threshold=-42dB:stop_periods=-1:stop_duration=0.26:stop_threshold=-42dB` to every sentence chunk.
  - This trims dead air at the start AND caps any awkward mid-sentence pause longer than `0.26s` down to a natural human breath — eliminating the "frozen gap" feeling.
