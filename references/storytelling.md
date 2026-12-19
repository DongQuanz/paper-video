# Comprehension-First Storytelling for Paper Videos

When turning a research paper into a 10-minute video, **your job is NOT to summarize every section of the paper**. Your job is to **build a clear, lasting mental model in the viewer's head**.

A paper is written for *defensibility* (every control, every seed, every caveat in order).
A video is built for *understanding* (curiosity → intuition → surprise → insight).

---

## The 5-Act Narrative Arc

Instead of `Intro → Background → Method → Exp 1 → Exp 2 → Limitations → Conclusion`, restructure the paper into 5 dramatic beats:

| Act | Share of Video | Goal | What to INCLUDE | What to CUT or MOVE TO VISUALS |
|---|---:|---|---|---|
| **1. Hook & Mystery** | ~10% (1 min) | Make the viewer care in 20 seconds | One vivid concrete example or paradox (e.g., *a model hits 95% on the benchmark, yet fails on a 5-word perturbation*) | Broad textbook definitions ("In recent years, deep learning has attracted...") |
| **2. Intuition & Mental Model** | ~20% (2 min) | Give the viewer a picture of *how the system works* | Everyday analogy (e.g., summarizing an entire book onto one index card before knowing what exam questions will be asked), 1 clean diagram | Full architecture equations, hyperparameter grids, dataset row counts |
| **3. The Apparent Solution** | ~20% (2 min) | Build excitement so the twist hits hard | The clean idea + the headline jump (*"tăng vọt hơn 15 điểm trên bài kiểm tra chính!"*) | Secondary ablations, minor seeds, training schedules |
| **4. The Twist / Detective Reveal** | ~35% (3.5 min) | Expose what is *actually* happening under the hood | 2–3 decisive experiments that overturn the obvious story (*remove the heavy encoder → score barely moves! Shuffle the shortcut cue → accuracy collapses!*) | Exhaustive tables, secondary controls (show them as compact badges on screen, don't read them aloud) |
| **5. The Mental Shift & Honest Scope** | ~15% (1.5 min) | Change how the viewer thinks about the field | 2–3 crisp takeaways + 1 honest paragraph on scope/limits woven naturally into the closing | A dry 3-column "Limitations" checklist read verbatim |

---

## Before vs. After: Paper-Dump vs. Comprehension-First Story

### Bad (Paper-Dump — sounds like a translated LaTeX file)
> *"Trong bài toán phân loại ảnh đa nhãn trên tập dữ liệu quy mô lớn, mô hình dự đoán bộ ba x, y, z dựa trên mạng tích chập sâu kết hợp cơ chế chú ý không gian. Chúng tôi đánh giá trên ba tập dữ liệu chuẩn với chỉ số chính là macro F1 nhân 100 và khoảng tin cậy 95 phần trăm qua 5 seed ngẫu nhiên."*

Why it fails:
- Drops 5 technical terms before the viewer has any intuition.
- `"bộ ba x, y, z"` with commas makes TTS stall unnaturally.
- Nobody cares about `macro F1 nhân 100` until they know *what problem* the model is solving.

### Good (Storytelling — built for understanding)
> *"Hãy tưởng tượng bạn cần tìm nhanh một bức ảnh có vừa có chó, vừa có biển trong kho hàng triệu tấm hình. Thay vì quét lại từng pixel một cách mù quáng, mô hình học cách nhìn lướt qua cả bức ảnh trước rồi tự khoanh vùng đúng những chi tiết quan trọng nhất."*

Why it works:
- Instant visual mental model ("tìm nhanh một bức ảnh trong kho hàng triệu tấm hình").
- Flows naturally in spoken Vietnamese with zero robotic pauses.
- Exact technical terms (`Multi-Label Classification`, `Macro-F1`, `5 seeds`) appear cleanly on screen as visual labels without clogging the narrator's voice.

---

## The 2-Number Rule

- **Charts carry the precision** (exact decimals, 95% CIs, all datasets, all baselines).
- **The narrator carries the meaning** (at most 2–3 focal numbers per scene, spoken naturally):
  - Instead of: *"hiệu số lần lượt là cộng 0.12 trên tập A, trừ 0.24 trên tập B và trừ 0.09 trên tập C, với cả ba khoảng tin cậy 95% đều chứa điểm 0."*
  - Say: *"Khi tháo hẳn bộ mã hóa nặng nề đó ra, điểm số trên cả ba tập dữ liệu gần như đứng yên — lệch chưa tới nửa điểm!"*

---

## Pacing & Rhythm Rules

- **Vary sentence length.** Mix short punchy turns (*"Nghe có vẻ như bài toán đã được giải quyết. Nhưng khoan đã."*) with clear explanatory sentences.
- **Signal every turn aloud.** Use natural conversational signposts: *"Vậy vấn đề nằm ở đâu?"*, *"Đến đây mới có cú ngoặt thú vị."*, *"Nếu tò mò tại sao, hãy thử một phép kiểm rất đơn giản..."*.
- **Target ~1,900–2,150 Vietnamese words** for a crisp **10-minute video at ~1.5× speed** (9–12 scenes, ~160–200 words per scene). Tighter scripts always beat longer ones.
