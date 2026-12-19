#!/usr/bin/env python3
"""Resilient, natural Vietnamese Neural TTS synthesizer for paper-video.

Features:
- Primary engine: Microsoft Edge Neural (vi-VN-NamMinhNeural / vi-VN-HoaiMyNeural)
  with per-sentence disk caching + up to 8 jittered retries to defeat transient 1006 drops.
- Automatic spoken-Vietnamese prosody normalizer (eliminates tuple-comma pauses,
  converts decimals to "phẩy", removes em-dash/semicolon stalls, supports custom --glossary JSON).
- Native neural speed (--rate "+30%") + optional mild FFmpeg atempo + silence compaction
  (caps any internal dead-air gap > 0.26s) for crisp, natural ~1.5x delivery.
- Outputs per-scene 48kHz stereo WAVs + manifest.json with exact per-sentence timestamps.
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import random
import re
import subprocess
from pathlib import Path

import edge_tts

DEFAULT_VOICE = "vi-VN-NamMinhNeural"

# Generic smooth spoken defaults (pass paper-specific terms via --glossary JSON)
DEFAULT_GLOSSARY = {
    "(x, y, z)": "ích y rét",
    "(x,y,z)": "ích y rét",
    "x, y, z": "ích y rét",
    "(h, r, t)": "hát rờ tê",
    "(h,r,t)": "hát rờ tê",
    "h, r, t": "hát rờ tê",
}


def split_sentences(text: str) -> list[str]:
    parts = re.split(
        r"(?<=[.!?])\s+(?=[A-ZĐÀÁẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬÈÉẺẼẸÊẾỀỂỄỆÌÍỈĨỊÒÓỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÙÚỦŨỤƯỨỪỬỮỰỲÝỶỸỴ0-9\"“])",
        text.strip(),
    )
    return [p.strip() for p in parts if p.strip()]


def normalize_spoken_vi(text: str, glossary: dict[str, str]) -> str:
    t = text.strip()
    # Apply longest glossary keys first
    for src in sorted(glossary.keys(), key=len, reverse=True):
        t = t.replace(src, glossary[src])
    # Replace em-dashes / semicolons that cause robotic halts
    t = re.sub(r"\s*[—–]\s*", ", ", t)
    t = t.replace(";", ".").replace("…", "...")
    # Convert decimal dots (e.g. 92.4 -> 92 phẩy 4) and percentages
    t = re.sub(r"(\d+)\.(\d+)", r"\1 phẩy \2", t)
    t = t.replace("%", " phần trăm")
    # Remove stray parentheses so TTS doesn't pause harshly
    t = t.replace("(", ", ").replace(")", ", ")
    t = re.sub(r"\s*,\s*,+", ", ", t)
    return " ".join(t.split())


def probe_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def postprocess_wav(in_mp3: Path, out_wav: Path, extra_tempo: float, max_pause: float) -> float:
    filters = []
    if abs(extra_tempo - 1.0) > 0.005:
        filters.append(f"atempo={extra_tempo:.4f}")
    # Trim leading silence and compact any internal dead-air gap longer than max_pause
    filters.append(
        f"silenceremove=start_periods=1:start_silence=0.04:start_threshold=-42dB"
        f":stop_periods=-1:stop_duration={max_pause:.2f}:stop_threshold=-42dB"
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(in_mp3),
            "-af", ",".join(filters),
            "-ar", "48000", "-ac", "2",
            str(out_wav),
        ],
        check=True,
    )
    return probe_duration(out_wav)


def make_silence_wav(dur: float, out_wav: Path) -> None:
    subprocess.run(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
            "-t", f"{dur:.3f}",
            str(out_wav),
        ],
        check=True,
    )


async def synth_sentence_edge(
    text: str,
    voice: str,
    rate: str,
    cache_mp3: Path,
    sem: asyncio.Semaphore,
    max_retries: int = 8,
) -> None:
    if cache_mp3.exists() and cache_mp3.stat().st_size > 1024:
        return
    async with sem:
        for attempt in range(max_retries):
            try:
                comm = edge_tts.Communicate(text=text, voice=voice, rate=rate)
                tmp = cache_mp3.with_suffix(".tmp.mp3")
                with open(tmp, "wb") as f:
                    async for chunk in comm.stream():
                        if chunk["type"] == "audio":
                            f.write(chunk["data"])
                if tmp.stat().st_size > 1024:
                    tmp.replace(cache_mp3)
                    return
                raise RuntimeError("Empty audio received")
            except Exception as e:
                if attempt == max_retries - 1:
                    raise RuntimeError(f"Edge TTS failed after {max_retries} attempts: {e}") from e
                backoff = min(6.0, 0.8 * (1.5 ** attempt)) + random.uniform(0.2, 0.9)
                await asyncio.sleep(backoff)


async def run(args: argparse.Namespace) -> None:
    scenes = json.loads(Path(args.script).read_text(encoding="utf-8"))
    out_dir = Path(args.out_dir).resolve()
    cache_dir = out_dir / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)

    glossary = dict(DEFAULT_GLOSSARY)
    if args.glossary:
        glossary.update(json.loads(Path(args.glossary).read_text(encoding="utf-8")))

    sil_wav = out_dir / "sil_sent.wav"
    make_silence_wav(args.sent_pause, sil_wav)

    sem = asyncio.Semaphore(args.concurrency)
    results = []

    for sc in scenes:
        sid = int(sc["id"])
        sents = split_sentences(sc["narration"])
        sdir = out_dir / f"s{sid:02d}"
        sdir.mkdir(exist_ok=True)

        # Synthesize sentences with bounded concurrency and persistent disk cache
        tasks = []
        sent_meta = []
        for j, sent in enumerate(sents):
            spoken = normalize_spoken_vi(sent, glossary)
            key = hashlib.sha1(f"{args.voice}|{args.rate}|{spoken}".encode("utf-8")).hexdigest()[:12]
            c_mp3 = cache_dir / f"{key}.mp3"
            sent_meta.append((j, sent, spoken, c_mp3))
            tasks.append(synth_sentence_edge(spoken, args.voice, args.rate, c_mp3, sem))

        await asyncio.gather(*tasks)

        concat_list = []
        cues = []
        cursor = 0.0
        for j, orig_sent, _spoken, c_mp3 in sent_meta:
            swav = sdir / f"sent_{j:02d}.wav"
            dur = postprocess_wav(c_mp3, swav, args.extra_tempo, args.max_pause)
            cues.append({"start": cursor, "end": cursor + dur, "text": orig_sent})
            concat_list.append(swav)
            cursor += dur
            if j < len(sent_meta) - 1:
                concat_list.append(sil_wav)
                cursor += args.sent_pause

        list_file = sdir / "concat.txt"
        list_file.write_text("\n".join(f"file '{p.resolve()}'" for p in concat_list) + "\n", encoding="utf-8")
        scene_wav = out_dir / f"scene_{sid:02d}.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", str(scene_wav)],
            check=True,
        )
        total_dur = probe_duration(scene_wav)
        words = len(sc["narration"].split())
        print(f"  Scene {sid:02d}: {len(sents):2d} sents, {words:3d} words -> {total_dur:5.2f}s", flush=True)
        results.append({
            "id": sid,
            "title": sc.get("title", f"Scene {sid}"),
            "words": words,
            "duration": total_dur,
            "wav": str(scene_wav),
            "cues": cues,
        })

    total_sec = sum(r["duration"] for r in results)
    total_words = sum(r["words"] for r in results)
    print(f"\nTotal: {total_words} words, {total_sec:.1f}s ({total_sec/60:.2f} min)", flush=True)
    manifest = {
        "engine": "edge-tts",
        "voice": args.voice,
        "rate": args.rate,
        "extra_tempo": args.extra_tempo,
        "total_words": total_words,
        "total_speech_sec": total_sec,
        "scenes": results,
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    p = argparse.ArgumentParser(description="Natural Vietnamese Neural TTS for paper-video.")
    p.add_argument("--script", required=True, help="JSON list of {id, title, narration}")
    p.add_argument("--out-dir", required=True, help="Output directory for audio & manifest.json")
    p.add_argument("--voice", default=DEFAULT_VOICE, help="Edge neural voice (default: vi-VN-NamMinhNeural)")
    p.add_argument("--rate", default="+30%", help="Native neural rate (default: +30%)")
    p.add_argument("--extra-tempo", type=float, default=1.12, help="Mild FFmpeg atempo multiplier (default: 1.12)")
    p.add_argument("--max-pause", type=float, default=0.26, help="Cap internal pauses longer than N sec (default: 0.26)")
    p.add_argument("--sent-pause", type=float, default=0.14, help="Natural pause between sentences in sec (default: 0.14)")
    p.add_argument("--concurrency", type=int, default=2, help="Max concurrent Edge TTS calls (default: 2)")
    p.add_argument("--glossary", help="Optional JSON dict of spoken overrides")
    args = p.parse_args()
    asyncio.run(run(args))


if __name__ == "__main__":
    main()
