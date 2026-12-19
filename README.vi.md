<div align="center">

<a href="https://github.com/DongQuanz/paper-video">
  <img src="assets/banner.svg" alt="paper-video — Video giải thích bài báo khoa học dễ hiểu chuẩn 1080p" width="100%" />
</a>

<br /><br />

[![License: MIT](https://img.shields.io/badge/License-MIT-0F172A?style=flat-square&logo=opensourceinitiative&logoColor=white)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-1E3A5F?style=flat-square&logo=python&logoColor=white)](requirements.txt)
[![FFmpeg](https://img.shields.io/badge/FFmpeg-libass%20%2B%20loudnorm-14532D?style=flat-square&logo=ffmpeg&logoColor=white)](#yêu-cầu-môi-trường)
[![Agent Skill](https://img.shields.io/badge/Agent%20Skill-Antigravity%20%C2%B7%20Claude%20%C2%B7%20Codex-7C2D12?style=flat-square)](SKILL.md)

<p>
  <a href="README.md">English</a> &nbsp;·&nbsp; <strong>Tiếng Việt</strong>
</p>

<p>
  <a href="#vì-sao-cần-paper-video">Vì sao cần</a> &nbsp;·&nbsp;
  <a href="#kiến-trúc-pipeline">Kiến trúc</a> &nbsp;·&nbsp;
  <a href="#cài-đặt--đồng-bộ">Cài đặt</a> &nbsp;·&nbsp;
  <a href="#chạy-nhanh">Chạy nhanh</a> &nbsp;·&nbsp;
  <a href="#tham-số-cli">Tham số CLI</a>
</p>

</div>

---

**`paper-video`** là một Agent Skill kèm bộ công cụ CLI độc lập giúp chuyển bài báo khoa học (PDF hoặc LaTeX) thành **video giải thích 1080p30 dễ hiểu** — có giọng đọc neural tiếng Việt hoặc tiếng Anh tự nhiên, mạch kể chuyện 5 hồi, chuẩn âm lượng `-16 LUFS` và phụ đề ASS chính xác theo tọa độ `1920×1080`.

Dùng trực tiếp với **Antigravity**, **Claude Code**, **Codex**, hoặc chạy độc lập từ terminal trên bất kỳ máy nào.

---

## Vì sao cần `paper-video`?

Phần lớn pipeline chuyển bài báo thành video thường coi video như một bản đọc lại file PDF. Cách làm đó hay gặp 4 vấn đề cố hữu — và `paper-video` xử lý trực tiếp từng điểm một:

| Vấn đề | Pipeline thông thường | `paper-video` |
|---|---|---|
| **Mạch kể chuyện** | Đọc tuần tự `Abstract → Method → Table 1 → Table 2 → Conclusion` | Tái cấu trúc thành **mạch kể 5 hồi** xoay quanh câu hỏi gợi tò mò, trực giác, cao trào và cú ngoặt |
| **Giọng đọc & Ngữ điệu** | `gTTS` đều đều, ngắt cứng ở `(x, y, z)` hoặc `—`, dễ gãy vì lỗi WebSocket `1006` | **Edge Neural TTS** (`~1.5×`), chuẩn hóa ngữ điệu cho tai nghe, cache SHA-1 theo câu, retry 8 lần và nén khoảng lặng `0.26s` |
| **Số liệu** | Đọc thuộc lòng hàng dài số thập phân và khoảng tin cậy 95% | **Quy tắc 2 con số**: biểu đồ giữ độ chính xác tuyệt đối; lời nói chỉ nhấn tối đa 2–3 con số đắt giá mỗi cảnh |
| **Phụ đề** | Đốt `.srt` kèm `force_style` bị `libass` quy về `PlayResY=288` (phóng to `3.75×`) | Xuất `.ass` khai báo rõ `PlayResX: 1920` / `PlayResY: 1080`, khóa gọn trong **vùng an toàn 115 px** dưới đáy slide |

---

## Kiến trúc pipeline

```mermaid
flowchart LR
    A["Bài báo gốc<br/>PDF / LaTeX"] --> B["Kịch bản 5 hồi<br/>& Slide 1080p"]
    B --> C["scenes.json<br/>+ glossary.json"]
    C --> D["tts_vi.py<br/>Edge Neural + Cache<br/>+ Nén khoảng lặng"]
    D --> E["scene_NN.wav<br/>+ manifest.json"]
    B --> F["slide_NN.png<br/>vùng đệm 115px"]
    E --> G["render_slides_video.py<br/>Song song x264 + ASS<br/>-16 LUFS Loudnorm"]
    F --> G
    G --> H["explainer.mp4<br/>+ explainer.srt"]
```

### Nguyên tắc cốt lõi

- **Ưu tiên người nghe hiểu** (`references/storytelling.md`) — Bài báo viết để phản biện kiểm chứng; video làm để người xem hình thành mô hình tư duy. Mọi kịch bản đi theo 5 hồi: *Nghịch lý mở đầu → Trực giác → Giải pháp tưởng như hoàn hảo → Cú ngoặt thực nghiệm → Góc nhìn mới & giới hạn trung thực*.
- **Viết cho tai nghe, không viết cho mắt đọc** (`references/voice_and_prosody.md`) — `normalize_spoken_vi` khử khoảng ngắt cứng trong `(x, y, z)`, đổi số thập phân sang `"phẩy"`, `%` sang `"phần trăm"`, xử lý dấu gạch ngang dài `—` và nhận `--glossary` riêng theo từng bài báo mà vẫn giữ nguyên ký hiệu học thuật trên phụ đề.
- **Tốc độ ~1.5× tự nhiên, không méo giọng** — Kết hợp tốc độ gốc của mô hình neural (`--rate "+30%"`) với `atempo=1.12` giữ cao độ và `silenceremove` cắt gọn mọi khoảng lặng chết dài quá `0.26s`.
- **Chạy lại nhanh, không mất công** — Từng câu sau khi tổng hợp được lưu cache theo mã SHA-1 (`voice|rate|spoken_text`). Sửa 2 câu rồi chạy lại sẽ chỉ gọi TTS đúng 2 câu đó. Bước ghép video chạy song song nhiều luồng và nối không giảm chất lượng (`+faststart`).

---

## Yêu cầu môi trường

- **Python** `3.10+`
- **FFmpeg** và **FFprobe** có trên `PATH` (có bật `libass`)
- **Thư viện Python:** `edge-tts` (`pip install -r requirements.txt`)

Kiểm tra nhanh FFmpeg đã hỗ trợ filter `ass` chưa:

```bash
ffmpeg -hide_banner -filters | grep " ass "
```

---

## Cài đặt & đồng bộ

### Dùng làm Agent Skill (Antigravity, Claude Code & Codex)

Clone một lần vào `~/.agents/skills/paper-video` rồi tạo symlink tới các agent bạn dùng:

```bash
mkdir -p ~/.agents/skills
git clone https://github.com/DongQuanz/paper-video.git ~/.agents/skills/paper-video
pip install -r ~/.agents/skills/paper-video/requirements.txt

# Liên kết cho Claude Code (tuỳ chọn)
mkdir -p ~/.claude/skills
ln -sfn ~/.agents/skills/paper-video ~/.claude/skills/paper-video

# Liên kết cho Antigravity / Gemini (tuỳ chọn)
mkdir -p ~/.gemini/config/skills
ln -sfn ~/.agents/skills/paper-video ~/.gemini/config/skills/paper-video
```

Đồng bộ cập nhật trên máy khác:

```bash
git -C ~/.agents/skills/paper-video pull
```

### Dùng độc lập qua dòng lệnh

```bash
git clone https://github.com/DongQuanz/paper-video.git
cd paper-video
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

---

## Chạy nhanh

### 1. Tạo kịch bản từng cảnh (`scenes.json`)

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

> **Mẹo:** Tạo thêm [`glossary.json`](examples/glossary.example.json) theo từng bài báo để chỉnh cách đọc tên mô hình hoặc từ viết tắt mà vẫn giữ nguyên chữ gốc trên phụ đề.

### 2. Tổng hợp giọng đọc neural

```bash
python3 scripts/tts_vi.py \
  --script examples/scenes.example.json \
  --glossary examples/glossary.example.json \
  --out-dir work/audio \
  --voice vi-VN-NamMinhNeural \
  --rate "+30%" \
  --extra-tempo 1.12
```

Xuất các file `scene_01.wav`, `scene_02.wav`, ... (48 kHz stereo) và `work/audio/manifest.json` chứa mốc thời gian chính xác từng câu.

### 3. Ghép slide & phụ đề ASS thành video 1080p30

Đặt ảnh slide `1920×1080` (`slide_01.png`, `slide_02.png`, ..., chừa vùng trống `115px` dưới đáy) vào `work/slides/`, sau đó chạy:

```bash
python3 scripts/render_slides_video.py \
  --manifest work/audio/manifest.json \
  --slides-dir work/slides \
  --out work/explainer.mp4 \
  --workers 6
```

Kết quả là `work/explainer.mp4` (`libx264`, 1080p30, AAC 192 kbps, `-16 LUFS`, `+faststart`) kèm file phụ đề `work/explainer.srt`.

### 4. Kiểm tra hình ảnh & thông số đầu ra

```bash
# Kiểm tra codec, độ phân giải và thời lượng
ffprobe -v error \
  -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate \
  -of default=noprint_wrappers=1 work/explainer.mp4

# Xuất ảnh lưới 3×2 để kiểm tra nhanh bố cục slide và vị trí phụ đề
ffmpeg -y -v error -i work/explainer.mp4 \
  -vf "fps=1/60,scale=640:-1,tile=3x2" -frames:v 1 work/qa_sheet.png
```

---

## Tham số CLI

<details>
<summary><strong><code>scripts/tts_vi.py</code> — Tổng hợp giọng đọc Neural & chuẩn hóa ngữ điệu</strong></summary>

<br />

| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `--script` | *(bắt buộc)* | File JSON danh sách `{id, title, narration}` |
| `--out-dir` | *(bắt buộc)* | Thư mục lưu `cache/`, `scene_NN.wav` và `manifest.json` |
| `--voice` | `vi-VN-NamMinhNeural` | Giọng Edge Neural (`vi-VN-HoaiMyNeural`, `en-US-AndrewMultilingualNeural`, ...) |
| `--rate` | `+30%` | Tốc độ đọc gốc của mô hình neural |
| `--extra-tempo` | `1.12` | Hệ số tăng tốc nhẹ bằng FFmpeg `atempo` (`1.0` để tắt) |
| `--max-pause` | `0.26` | Giới hạn khoảng lặng tối đa giữa câu (giây) |
| `--sent-pause` | `0.14` | Khoảng nghỉ tự nhiên chèn giữa hai câu (giây) |
| `--concurrency` | `2` | Số luồng gọi Edge TTS đồng thời (giữ nhỏ để tránh bị giới hạn) |
| `--glossary` | `None` | File JSON ánh xạ ký hiệu/thuật ngữ sang cách phát âm mượt |

</details>

<details>
<summary><strong><code>scripts/render_slides_video.py</code> — Ghép video 1080p30 song song</strong></summary>

<br />

| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `--manifest` | *(bắt buộc)* | File `manifest.json` tạo bởi `tts_vi.py` |
| `--slides-dir` | *(bắt buộc)* | Thư mục chứa `slide_01.png` .. `slide_NN.png` |
| `--out` | *(bắt buộc)* | Đường dẫn file MP4 đầu ra (tự xuất `.srt` cùng tên) |
| `--workers` | `6` | Số luồng FFmpeg render slide song song |
| `--lead-in` | `0.35` | Khoảng đệm đầu mỗi slide trước khi đọc (giây) |
| `--tail-out` | `0.45` | Khoảng giữ cuối mỗi slide sau khi đọc xong (giây) |
| `--fade` | `0.25` | Thời gian chuyển cảnh mờ vào/ra (giây) |
| `--fade-color` | `#FAF9F6` | Màu nền chuyển cảnh |
| `--keep-tmp` | `False` | Giữ lại thư mục tạm `.render_tmp/` sau khi ghép xong |

</details>

<details>
<summary><strong>Cấu trúc thư mục</strong></summary>

<br />

```text
paper-video/
├── assets/
│   └── banner.svg                    # Banner đầu trang cho GitHub README
├── SKILL.md                          # File đầu vào của Agent Skill
├── references/
│   ├── storytelling.md               # Cấu trúc 5 hồi & quy tắc 2 con số
│   └── voice_and_prosody.md          # Thứ tự TTS, luật xử lý dấu câu & tốc độ ~1.5x
├── scripts/
│   ├── tts_vi.py                     # Edge Neural TTS có cache, retry & chuẩn hóa ngữ điệu
│   └── render_slides_video.py        # Ghép video 1080p30 song song + ASS + -16 LUFS
├── examples/
│   ├── scenes.example.json           # File kịch bản mẫu
│   └── glossary.example.json         # File từ điển phát âm mẫu
├── README.md                         # Tài liệu tiếng Anh (mặc định)
├── README.vi.md                      # Tài liệu tiếng Việt
├── requirements.txt
└── LICENSE
```

</details>

<details>
<summary><strong>Xử lý sự cố thường gặp</strong></summary>

<br />

- **Lỗi WebSocket `1006` từ Edge TTS:** Đây là giới hạn kết nối tạm thời từ phía máy chủ. `tts_vi.py` tự thử lại tối đa 8 lần với độ trễ ngẫu nhiên và lưu cache từng câu. Nếu chạy dài vẫn dừng giữa chừng, chỉ cần chạy lại đúng lệnh cũ để tiếp tục từ các câu còn thiếu.
- **Phụ đề bị đổi font:** Style ASS mặc định dùng `IBM Plex Sans`. Cài thêm font này hoặc sửa dòng `Style: Default,...` trong `scripts/render_slides_video.py` sang font có sẵn trên máy (`Noto Sans`, `Inter`, `DejaVu Sans`).
- **Làm video hoàn toàn bằng tiếng Anh:** Truyền `--voice en-US-AndrewMultilingualNeural` (hoặc giọng tiếng Anh khác). Lưu ý hàm `normalize_spoken_vi` hiện đổi dấu chấm thập phân sang `"phẩy"` và `%` sang `"phần trăm"` cho tiếng Việt; điều chỉnh hai dòng này nếu chạy kịch bản thuần tiếng Anh.

</details>

---

<div align="center">
  <sub>Phát hành theo giấy phép <a href="LICENSE">MIT</a> · Tạo bởi <a href="https://github.com/DongQuanz">@DongQuanz</a></sub>
</div>
