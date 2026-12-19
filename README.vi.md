# paper-video

[English](README.md) · [Tiếng Việt](README.vi.md)

Agent skill và bộ công cụ CLI độc lập giúp biến bài báo khoa học (PDF hoặc LaTeX) thành video giải thích 1080p dễ hiểu — có giọng đọc neural tiếng Việt hoặc tiếng Anh tự nhiên, cấu trúc kể chuyện 5 hồi và phụ đề ASS chuẩn tọa độ 1920×1080.

Dùng trực tiếp với **Antigravity**, **Claude Code**, **Codex**, hoặc chạy độc lập từ terminal trên bất kỳ máy nào.

---

## Giải quyết vấn đề gì?

Phần lớn pipeline tự động chuyển bài báo thành video thường vướng ba lỗi quen thuộc:

1. **Đọc chép tuần tự theo mục bài báo.** Đi thẳng từ `Abstract → Intro → Method → Table 1 → Table 2 → Conclusion` phù hợp để phản biện kiểm tra, nhưng khiến người xem video bị ngợp thuật ngữ và nhanh mất mạch.
2. **Giọng đọc cứng và ngắt quãng vô lý.** `gTTS` mặc định có ngữ điệu phẳng, dấu phẩy trong ký hiệu như `(x, y, z)` tạo khoảng lặng dài giả tạo giữa các chữ cái, còn lỗi đứt WebSocket `1006` hay làm gãy giữa chừng khi tổng hợp nhiều câu.
3. **Phụ đề bị phóng to hoặc đè lên biểu đồ.** Truyền trực tiếp `.srt` kèm `force_style` vào FFmpeg khiến `libass` mặc định dùng `PlayResY=288`, làm chữ bị phóng to gấp `3.75×` che mất nội dung slide.

`paper-video` xử lý trọn gói cả ba điểm trên bằng bộ nguyên tắc biên tập/ngữ điệu rõ ràng kết hợp hai script Python đã kiểm thử thực tế.

---

## Cấu trúc thư mục

```text
paper-video/
├── SKILL.md                          # File đầu vào của skill (Antigravity, Claude Code, Codex)
├── references/
│   ├── storytelling.md               # Cấu trúc 5 hồi, quy tắc 2 con số, ví dụ trước/sau
│   └── voice_and_prosody.md          # Thứ tự ưu tiên TTS, luật xử lý dấu câu, tốc độ ~1.5x
├── scripts/
│   ├── tts_vi.py                     # Edge Neural TTS có cache theo câu, retry & chuẩn hóa ngữ điệu
│   └── render_slides_video.py        # Ghép video 1080p30 song song, phụ đề ASS 1920×1080 & -16 LUFS
├── examples/
│   ├── scenes.example.json           # File kịch bản mẫu
│   └── glossary.example.json         # File từ điển phát âm mẫu theo từng bài báo
├── requirements.txt
└── LICENSE
```

### Điểm nổi bật

- **Cấu trúc kể chuyện 5 hồi vì người nghe hiểu** — Tổ chức lại bài báo theo mạch: câu hỏi mở đầu gây tò mò → trực giác bằng ẩn dụ đời thường → giải pháp tưởng như hoàn hảo → cú ngoặt từ thực nghiệm quyết định → góc nhìn mới và giới hạn trung thực. Biểu đồ giữ nguyên số thập phân và khoảng tin cậy; lời nói chỉ nhấn tối đa 2–3 con số đắt giá mỗi cảnh.
- **Giọng đọc neural ổn định (`scripts/tts_vi.py`)** — Dùng Microsoft Edge Neural (`vi-VN-NamMinhNeural`, `vi-VN-HoaiMyNeural` hoặc giọng đa ngôn ngữ), có cache từng câu ra đĩa theo mã SHA-1 và tự thử lại tối đa 8 lần với độ trễ ngẫu nhiên để vượt qua lỗi `1006`.
- **Tiền xử lý ngữ điệu cho tai nghe** — Tự động bỏ khoảng ngắt cứng trong bộ ký hiệu như `(x, y, z)`, đổi số thập phân sang `"phẩy"`, `%` sang `"phần trăm"`, xử lý dấu gạch ngang dài `—` và ngoặc đơn, đồng thời nhận `--glossary` tùy chỉnh theo bài báo mà vẫn giữ nguyên ký hiệu gốc trên phụ đề.
- **Tốc độ ~1.5× tự nhiên & nén khoảng lặng chết** — Kết hợp tốc độ gốc của mô hình neural (`--rate "+30%"`) với `atempo=1.12` giữ cao độ và bộ lọc `silenceremove` cắt gọn mọi khoảng lặng giữa câu dài quá `0.26s`.
- **Phụ đề ASS chuẩn 1920×1080 (`scripts/render_slides_video.py`)** — Xuất `.ass` khai báo rõ `PlayResX: 1920` và `PlayResY: 1080` nằm gọn trong vùng an toàn 115 px dưới đáy slide, render song song nhiều luồng (`libx264`, chuẩn âm lượng `-16 LUFS`, `+faststart`) và tự xuất kèm file `.srt`.

---

## Yêu cầu môi trường

- **Python** 3.10 trở lên
- **FFmpeg** và **FFprobe** có sẵn trên `PATH` (có bật filter `ass` / `libass`)
- **Thư viện Python:** `edge-tts` (`pip install -r requirements.txt`)

Kiểm tra nhanh FFmpeg đã hỗ trợ filter `ass` chưa:

```bash
ffmpeg -hide_banner -filters | grep " ass "
```

---

## Cài đặt & đồng bộ giữa nhiều máy

### Cách 1 · Cài làm Agent Skill dùng chung (khuyên dùng cho Antigravity, Claude Code & Codex)

Clone repo vào `~/.agents/skills/paper-video` rồi tạo symlink tới các agent bạn đang dùng:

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

Khi chuyển sang máy khác hoặc muốn lấy bản cập nhật mới:

```bash
git -C ~/.agents/skills/paper-video pull
```

### Cách 2 · Dùng độc lập qua dòng lệnh

```bash
git clone https://github.com/DongQuanz/paper-video.git
cd paper-video
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

---

## Chạy nhanh (Quickstart)

### 1. Chuẩn bị kịch bản từng cảnh (`scenes.json`)

Mỗi cảnh gồm `id` (số nguyên), `title` và lời thuyết minh `narration`:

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

Tuỳ chọn: tạo thêm `glossary.json` để chuẩn hóa cách đọc các thuật ngữ riêng của bài báo (xem mẫu tại [`examples/glossary.example.json`](examples/glossary.example.json)).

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

Lệnh này xuất các file WAV 48 kHz stereo cho từng cảnh (`scene_01.wav`, `scene_02.wav`, ...) cùng `work/audio/manifest.json` chứa mốc thời gian chính xác từng câu. Khi sửa vài câu rồi chạy lại, script tự dùng lại cache trong `work/audio/cache/` và chỉ gọi TTS cho các câu thay đổi.

### 3. Ghép slide và phụ đề thành video 1080p

Đặt ảnh slide 1920×1080 (`slide_01.png`, `slide_02.png`, ...) vào thư mục `work/slides/` — chừa sẵn vùng trống 115 px ở cạnh dưới cho phụ đề — rồi chạy:

```bash
python3 scripts/render_slides_video.py \
  --manifest work/audio/manifest.json \
  --slides-dir work/slides \
  --out work/explainer.mp4 \
  --workers 6
```

Kết quả là `work/explainer.mp4` (1080p30 H.264, AAC 192 kbps, `-16 LUFS`, `+faststart`) kèm file phụ đề `work/explainer.srt`.

### 4. Kiểm tra lại trước khi xuất bản

```bash
# Kiểm tra codec, độ phân giải và thời lượng
ffprobe -v error \
  -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate \
  -of default=noprint_wrappers=1 work/explainer.mp4

# Tạo ảnh lưới 3x2 để kiểm tra nhanh bố cục slide và phụ đề
ffmpeg -y -v error -i work/explainer.mp4 \
  -vf "fps=1/60,scale=640:-1,tile=3x2" -frames:v 1 work/qa_sheet.png
```

---

## Tham số dòng lệnh

### `scripts/tts_vi.py`

| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `--script` | *(bắt buộc)* | File JSON danh sách `{id, title, narration}` |
| `--out-dir` | *(bắt buộc)* | Thư mục lưu `cache/`, `scene_NN.wav` và `manifest.json` |
| `--voice` | `vi-VN-NamMinhNeural` | Giọng Microsoft Edge Neural (`vi-VN-HoaiMyNeural`, `en-US-AndrewMultilingualNeural`, ...) |
| `--rate` | `+30%` | Tốc độ đọc gốc của mô hình neural |
| `--extra-tempo` | `1.12` | Hệ số tăng tốc nhẹ bằng FFmpeg `atempo` (đặt `1.0` để tắt) |
| `--max-pause` | `0.26` | Giới hạn độ dài khoảng lặng giữa câu (giây) |
| `--sent-pause` | `0.14` | Khoảng nghỉ tự nhiên chèn giữa hai câu (giây) |
| `--concurrency` | `2` | Số luồng gọi Edge TTS đồng thời (nên giữ nhỏ để tránh bị chặn) |
| `--glossary` | `None` | File JSON ánh xạ ký hiệu/thuật ngữ sang cách đọc mượt |

### `scripts/render_slides_video.py`

| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `--manifest` | *(bắt buộc)* | File `manifest.json` tạo bởi `tts_vi.py` |
| `--slides-dir` | *(bắt buộc)* | Thư mục chứa `slide_01.png` .. `slide_NN.png` |
| `--out` | *(bắt buộc)* | Đường dẫn file MP4 đầu ra (tự tạo `.srt` cùng tên) |
| `--workers` | `6` | Số luồng FFmpeg render slide song song |
| `--lead-in` | `0.35` | Khoảng đệm đầu mỗi slide trước khi đọc (giây) |
| `--tail-out` | `0.45` | Khoảng giữ cuối mỗi slide sau khi đọc xong (giây) |
| `--fade` | `0.25` | Thời gian chuyển cảnh mờ vào/ra (giây) |
| `--fade-color` | `#FAF9F6` | Màu nền chuyển cảnh |
| `--keep-tmp` | `False` | Giữ lại thư mục tạm `.render_tmp/` sau khi ghép xong |

---

## Xử lý sự cố thường gặp

- **Edge TTS báo lỗi WebSocket `1006`:** Đây là lỗi ngắt kết nối tạm thời phía dịch vụ. `tts_vi.py` tự thử lại tối đa 8 lần với độ trễ ngẫu nhiên và lưu cache từng câu. Nếu chạy dài vẫn dừng giữa chừng, chỉ cần chạy lại đúng lệnh cũ để tiếp tục từ câu còn thiếu.
- **Phụ đề bị đổi sang font khác:** Kiểu ASS mặc định dùng `IBM Plex Sans`. Cài thêm font này hoặc đổi tên font ở dòng `Style: Default,...` trong `scripts/render_slides_video.py` sang font có sẵn trên máy (`Noto Sans`, `Inter`, `DejaVu Sans`, ...).
- **Làm video hoàn toàn bằng tiếng Anh:** Truyền `--voice en-US-AndrewMultilingualNeural` (hoặc giọng tiếng Anh khác). Lưu ý hàm `normalize_spoken_vi` hiện đổi dấu chấm thập phân sang `"phẩy"` và `%` sang `"phần trăm"` cho tiếng Việt; bạn có thể điều chỉnh hai dòng này nếu dùng thuần tiếng Anh.

---

## Giấy phép

[MIT](LICENSE)
