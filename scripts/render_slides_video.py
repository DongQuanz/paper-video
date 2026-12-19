#!/usr/bin/env python3
"""Parallel 1080p30 slide-to-video assembler with exact 1920x1080 ASS subtitles
strictly inside the bottom safe zone, -16 LUFS loudnorm, and lossless concat."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import shutil
import subprocess
import textwrap
from pathlib import Path

ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,IBM Plex Sans,30,&H00FFFFFF,&H000000FF,&H00141A24,&HB8141A24,0,0,0,0,100,100,0,0,3,10,0,2,110,110,24,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def fmt_ass_time(sec: float) -> str:
    cs = int(round(max(0.0, sec) * 100))
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def fmt_srt_time(sec: float) -> str:
    ms = int(round(max(0.0, sec) * 1000))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def split_chunks(start: float, end: float, text: str, max_chars: int = 128) -> list[tuple[float, float, str]]:
    words = text.split()
    chunks, cur, cur_len = [], [], 0
    for w in words:
        if cur and cur_len + 1 + len(w) > max_chars:
            chunks.append(" ".join(cur))
            cur, cur_len = [w], len(w)
        else:
            cur.append(w)
            cur_len += (1 if cur_len else 0) + len(w)
    if cur:
        chunks.append(" ".join(cur))

    total_chars = max(1, sum(len(c) for c in chunks))
    dur = max(0.2, end - start)
    out, t = [], start
    for c in chunks:
        cdur = dur * (len(c) / total_chars)
        lines = textwrap.wrap(c, width=82, break_long_words=False)
        if len(lines) > 2:
            mid = len(c) // 2
            sp = c.find(" ", mid)
            if sp == -1:
                sp = c.rfind(" ", 0, mid)
            lines = [c[:sp].strip(), c[sp:].strip()] if sp != -1 else [c]
        out.append((t, t + cdur, "\n".join(lines)))
        t += cdur
    return out


def render_one(task: tuple) -> tuple[int, float, Path, list[tuple[float, float, str]]]:
    sc, total, slides_dir, tmp_dir, lead_in, tail_out, fade, fade_color = task
    sid = int(sc["id"])
    in_wav = Path(sc["wav"])
    speech_dur = float(sc["duration"])
    clip_dur = lead_in + speech_dur + tail_out

    pad_wav = tmp_dir / f"audio_{sid:02d}.wav"
    delay_ms = int(round(lead_in * 1000))
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(in_wav),
            "-af", f"adelay={delay_ms}|{delay_ms},apad=whole_dur={clip_dur:.3f},loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ar", "48000", "-ac", "2",
            str(pad_wav),
        ],
        check=True,
    )

    local_cues, ass_events = [], []
    for cue in sc["cues"]:
        c_st = lead_in + float(cue["start"])
        c_en = lead_in + float(cue["end"])
        for st, en, txt in split_chunks(c_st, c_en, cue["text"]):
            local_cues.append((st, en, txt))
            ass_events.append(
                f"Dialogue: 0,{fmt_ass_time(st)},{fmt_ass_time(en)},Default,,0,0,0,,{txt.replace(chr(10), r'\N')}"
            )

    ass_path = tmp_dir / f"sub_{sid:02d}.ass"
    ass_path.write_text(ASS_HEADER + "\n".join(ass_events) + "\n", encoding="utf-8")

    slide_png = slides_dir / f"slide_{sid:02d}.png"
    out_seg = tmp_dir / f"seg_{sid:02d}.mp4"
    ass_esc = str(ass_path.resolve()).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    fade_out_st = max(0.0, clip_dur - fade)
    vf = (
        f"format=yuv420p,setsar=1,"
        f"ass='{ass_esc}',"
        f"fade=t=in:st=0:d={fade:.2f}:color={fade_color},"
        f"fade=t=out:st={fade_out_st:.3f}:d={fade:.2f}:color={fade_color}"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-loop", "1", "-framerate", "30", "-t", f"{clip_dur:.3f}", "-i", str(slide_png),
            "-i", str(pad_wav),
            "-vf", vf,
            "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            str(out_seg),
        ],
        check=True,
    )
    print(f"  scene {sid:02d}/{total:02d} done ({clip_dur:.1f}s)", flush=True)
    return sid, clip_dur, out_seg, local_cues


def main() -> None:
    p = argparse.ArgumentParser(description="Assemble 1080p30 paper explainer MP4 with ASS subtitles.")
    p.add_argument("--manifest", required=True, help="manifest.json from tts_vi.py")
    p.add_argument("--slides-dir", required=True, help="Directory containing slide_01.png .. slide_NN.png")
    p.add_argument("--out", required=True, help="Output MP4 path")
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--lead-in", type=float, default=0.35)
    p.add_argument("--tail-out", type=float, default=0.45)
    p.add_argument("--fade", type=float, default=0.25)
    p.add_argument("--fade-color", default="#FAF9F6")
    p.add_argument("--keep-tmp", action="store_true", help="Keep intermediate .render_tmp directory")
    args = p.parse_args()

    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    scenes = manifest["scenes"]
    slides_dir = Path(args.slides_dir).resolve()
    out_mp4 = Path(args.out).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    out_srt = out_mp4.with_suffix(".srt")
    tmp_dir = out_mp4.parent / ".render_tmp"
    tmp_dir.mkdir(exist_ok=True)

    tasks = [
        (sc, len(scenes), slides_dir, tmp_dir, args.lead_in, args.tail_out, args.fade, args.fade_color)
        for sc in scenes
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        results = list(ex.map(render_one, tasks))
    results.sort(key=lambda x: x[0])

    srt_lines, idx, offset = [], 1, 0.0
    for _sid, dur, _seg, cues in results:
        for st, en, txt in cues:
            srt_lines.append(f"{idx}\n{fmt_srt_time(offset + st)} --> {fmt_srt_time(offset + en)}\n{txt}\n")
            idx += 1
        offset += dur
    out_srt.write_text("\n".join(srt_lines), encoding="utf-8")

    concat_file = tmp_dir / "concat.txt"
    concat_file.write_text("\n".join(f"file '{seg.resolve()}'" for _, _, seg, _ in results) + "\n", encoding="utf-8")
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_file),
            "-c", "copy", "-movflags", "+faststart", str(out_mp4),
        ],
        check=True,
    )
    if not args.keep_tmp:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"DONE: {out_mp4} ({offset:.1f}s / {offset/60:.2f} min)", flush=True)


if __name__ == "__main__":
    main()
