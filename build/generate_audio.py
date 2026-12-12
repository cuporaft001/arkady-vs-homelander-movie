#!/usr/bin/env python3
"""Generate and time-align Russian character dialogue for the Unity film.

The screenplay's nearest timecode heading is used as the intended cue window.
Previously rendered Fish Audio takes can be reused; otherwise Fish Audio is
called. The result is four 30-minute MP3 files: three isolated character
stems and one dialogue-only mix. No music is created.
"""
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / "script"
SCREENPLAY = ROOT / "SCREENPLAY_30MIN_FINAL.md"
OUT = ROOT / "out"
AUDIO = OUT / "audio"
STEMS = OUT / "stems"
API_URL = "https://api.fish.audio/v1/tts"
MODEL = os.getenv("FISH_MODEL", "s3-pro-free")
KEY = os.getenv("FISH_API_KEY") or os.getenv("FISH_AUDIO_API_KEY")
REQUIRE_TTS = os.getenv("REQUIRE_TTS", "0").strip().lower() in {"1", "true", "yes"}
REUSE_EXISTING = os.getenv("REUSE_EXISTING_AUDIO", "0").strip().lower() in {"1", "true", "yes"}
PREVIOUS_AUDIO = pathlib.Path(os.getenv("PREVIOUS_AUDIO_DIR", str(ROOT / "out" / "pre_generated" / "audio")))
RUNTIME = 1800.0
CUE_TIMING_REVISION = 2
GAP_SECONDS = 0.30
MAX_ATTEMPTS = 4
VOICES = {
    "ARKADY": os.getenv("ARKADY_VOICE_ID", "887a410da8fa40b1902115a56779bbcc"),
    "HOMELANDER": os.getenv("HOMELANDER_VOICE_ID", "10f399ed80e64739bb0e713416a66d6e"),
    "WITNESS": os.getenv("WITNESS_VOICE_ID", "0a690dbeb3984a9f88cd39353880775f"),
}
LINE_RE = re.compile(r"^(ARKADY|HOMELANDER|WITNESS)\s*\[([^\]]+)\]\s*:\s*(.+)$")
TIME_RE = re.compile(r"(\d{2}):(\d{2})\s*[–-]\s*(\d{2}):(\d{2})")
SCENE_WINDOWS = {"SCREENPLAY_30MIN_FINAL": (0.0, RUNTIME)}
SESSION = requests.Session()


def run(command):
    subprocess.run(command, check=True)


def probe_duration(path):
    value = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", str(path)
    ], text=True).strip()
    return float(value)


def parse_lines():
    result = []
    if not SCREENPLAY.exists():
        raise SystemExit("Authoritative SCREENPLAY_30MIN_FINAL.md is missing; refusing to synthesize legacy draft dialogue.")
    source_files = [SCREENPLAY]
    for script_file in source_files:
        current_start, current_end = SCENE_WINDOWS.get(script_file.stem, (0.0, RUNTIME))
        for line_number, raw in enumerate(script_file.read_text(encoding="utf-8").splitlines(), 1):
            time_match = TIME_RE.search(raw)
            if time_match:
                current_start = float(int(time_match.group(1)) * 60 + int(time_match.group(2)))
                current_end = float(int(time_match.group(3)) * 60 + int(time_match.group(4)))

            match = LINE_RE.match(raw.strip())
            if not match:
                continue

            result.append({
                "scene": script_file.stem,
                "source_line": line_number,
                "speaker": match.group(1),
                "emotion": match.group(2),
                "text": match.group(3).strip(),
                "cue_window_start": current_start,
                "cue_window_end": current_end,
                "cue_window": f"{script_file.stem}:{int(current_start)}-{int(current_end)}",
            })
    return result


def prosody_for(emotion):
    """Small performance layer on top of Fish Audio's free-form S3 emotion tags."""
    tag = emotion.lower()
    if any(word in tag for word in ("whisper", "under breath", "very quiet", "quietly")):
        return {"speed": 0.90, "volume": -4.0}
    if any(word in tag for word in ("shouting", "shout", "furious", "screaming", "voice rising")):
        return {"speed": 1.08, "volume": 2.0}
    if any(word in tag for word in ("urgent", "frightened", "anxious", "breathless", "panicked")):
        return {"speed": 1.04, "volume": 0.5}
    if any(word in tag for word in ("gentle", "warm", "reassuring", "soft", "friendly")):
        return {"speed": 0.96, "volume": -0.5}
    if any(word in tag for word in ("measured rhythm", "rhythmic", "rhythmic closing", "instructive")):
        return {"speed": 0.92, "volume": 0.0}
    return {"speed": 1.0, "volume": 0.0}


def synthesize(line, target):
    payload = {
        "text": f"[{line['emotion']}] {line['text']}",
        "format": "mp3",
        "reference_id": VOICES[line["speaker"]],
        "temperature": 0.78,
        "prosody": prosody_for(line["emotion"]),
        "language": "ru",
    }
    headers = {
        "Authorization": f"Bearer {KEY}",
        "Content-Type": "application/json",
        "model": MODEL,
    }
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = SESSION.post(API_URL, headers=headers, json=payload, timeout=(20, 180))
        except requests.RequestException as exc:
            if attempt == MAX_ATTEMPTS:
                raise RuntimeError(f"Network error on {line['speaker']} line: {exc}") from exc
            time.sleep(min(2 ** attempt, 20))
            continue

        if response.status_code == 200:
            content_type = response.headers.get("Content-Type", "").lower()
            if not response.content or "json" in content_type:
                raise RuntimeError("Fish Audio returned an empty or non-audio response.")
            target.write_bytes(response.content)
            return

        retryable = response.status_code in {408, 425, 429, 500, 502, 503, 504}
        if retryable and attempt < MAX_ATTEMPTS:
            retry_after = response.headers.get("Retry-After")
            try:
                delay = min(max(int(retry_after), 1), 30) if retry_after else min(2 ** attempt, 20)
            except ValueError:
                delay = min(2 ** attempt, 20)
            time.sleep(delay)
            continue
        detail = response.text[:300].replace("\\n", " ")
        raise RuntimeError(f"Fish Audio HTTP {response.status_code}: {detail}")
    raise RuntimeError("Fish Audio retries exhausted.")


def build_aligned_track(speaker, items, destination):
    if not items:
        raise RuntimeError(f"No dialogue clips found for {speaker}.")

    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for item in items:
        command.extend(["-i", str(AUDIO / item["mp3"])])

    filters = []
    labels = []
    for index, item in enumerate(items):
        delay_ms = max(0, round(item["start_seconds"] * 1000))
        label = f"a{index}"
        filters.append(
            f"[{index}:a]adelay=delays={delay_ms}|{delay_ms},"
            f"apad=whole_dur={RUNTIME},atrim=duration={RUNTIME}[{label}]"
        )
        labels.append(f"[{label}]")

    filters.append(
        "".join(labels) +
        f"amix=inputs={len(items)}:duration=longest:dropout_transition=0:normalize=0,"
        f"atrim=duration={RUNTIME}[outa]"
    )
    command.extend([
        "-filter_complex", ";".join(filters),
        "-map", "[outa]", "-t", str(RUNTIME),
        "-ar", "44100", "-ac", "1",
        "-c:a", "libmp3lame", "-b:a", "96k",
        str(destination)
    ])
    run(command)


def build_dialogue_mix(track_paths, destination):
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for path in track_paths:
        command.extend(["-i", str(path)])
    command.extend([
        "-filter_complex",
        "[0:a][1:a][2:a]amix=inputs=3:duration=longest:dropout_transition=0:normalize=0,"
        "atrim=duration=1800[outa]",
        "-map", "[outa]", "-t", "1800", "-ar", "44100", "-ac", "1",
        "-c:a", "libmp3lame", "-b:a", "128k", str(destination)
    ])
    run(command)


def main():
    lines = parse_lines()
    if not lines:
        raise SystemExit("No tagged dialogue lines found in SCREENPLAY_30MIN_FINAL.md or script/*.md")

    used_speakers = sorted({line["speaker"] for line in lines})
    if REQUIRE_TTS and not KEY and not REUSE_EXISTING:
        raise SystemExit("FISH_API_KEY is missing and no cached dialogue reuse was requested.")

    AUDIO.mkdir(parents=True, exist_ok=True)
    STEMS.mkdir(parents=True, exist_ok=True)

    for index, line in enumerate(lines, 1):
        stem = f"{index:04d}_{line['speaker']}"
        target = AUDIO / f"{stem}.mp3"
        cached = PREVIOUS_AUDIO / f"{stem}.mp3"

        if REUSE_EXISTING:
            if not cached.exists() or cached.stat().st_size < 1000:
                raise RuntimeError(f"Expected previous Fish Audio take is missing: {cached}")
            shutil.copy2(cached, target)
            source = "reused"
        else:
            if not KEY:
                raise SystemExit("FISH_API_KEY is not set; refusing to create silent tracks.")
            print(f"[{index}/{len(lines)}] Fish Audio {line['speaker']} [{line['emotion']}]")
            synthesize(line, target)
            source = "generated"

        seconds = probe_duration(target)
        if seconds <= 0.1:
            raise RuntimeError(f"Invalid/empty voice take: {target}")
        line["index"] = index
        line["mp3"] = target.name
        line["duration"] = round(seconds, 3)
        line["audio_source"] = source

    # Schedule all dialogue in screenplay order, respecting the nearest timecode
    # heading. A line may bridge a cut; the next line never overlaps it.
    cursor = 0.0
    overflow = []
    for line in lines:
        start = max(float(line["cue_window_start"]), cursor)
        end = start + float(line["duration"])
        line["start_seconds"] = round(start, 3)
        line["end_seconds"] = round(end, 3)
        line["window_overflow_seconds"] = round(max(0.0, end - float(line["cue_window_end"])), 3)
        if line["window_overflow_seconds"] > 0.25:
            overflow.append({
                "index": line["index"],
                "window": line["cue_window"],
                "overflow_seconds": line["window_overflow_seconds"],
            })
        cursor = end + GAP_SECONDS

    if cursor > RUNTIME:
        raise RuntimeError(
            f"Dialogue schedule exceeds the 30-minute film by {cursor - RUNTIME:.2f} seconds."
        )

    manifest_path = OUT / "manifest.json"
    manifest_path.write_text(json.dumps({
        "runtime_seconds": RUNTIME,
        "cue_timing_revision": CUE_TIMING_REVISION,
        "screenplay": SCREENPLAY.name if SCREENPLAY.exists() else "script/*.md",
        "fish_model": MODEL,
        "voice_emotion_mode": "S3 free-form bracket tags + per-line prosody",
        "language": "ru-RU",
        "music_enabled": False,
        "speakers": VOICES,
        "lines": lines,
        "timing_warnings": overflow,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    track_paths = []
    for speaker in ["ARKADY", "HOMELANDER", "WITNESS"]:
        items = [line for line in lines if line["speaker"] == speaker]
        destination = STEMS / f"{speaker.lower()}_voice_30min.mp3"
        build_aligned_track(speaker, items, destination)
        track_paths.append(destination)

    build_dialogue_mix(track_paths, OUT / "dialogue_mix_30min.mp3")

    print(f"Prepared {len(lines)} Russian line clips.")
    print("Speaker counts: " + ", ".join(
        f"{speaker}={sum(1 for line in lines if line['speaker'] == speaker)}"
        for speaker in ["ARKADY", "HOMELANDER", "WITNESS"]
    ))
    print(f"Timeline length: {RUNTIME:.0f} seconds. Timing warnings: {len(overflow)}.")
    print("Music: disabled. Unity-ready 30-minute character stems generated.")


if __name__ == "__main__":
    main()
