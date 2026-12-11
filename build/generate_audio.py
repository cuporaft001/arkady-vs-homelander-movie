#!/usr/bin/env python3
"""Generate Russian dialogue from the screenplay using Fish Audio.

Recognized lines:
  ARKADY [calm]: ...
  HOMELANDER [angry]: ...
  WITNESS [nervous]: ...

When REQUIRE_TTS=1, missing credentials, voice IDs or failed TTS requests stop
the build. No silent placeholders are accepted in a production render.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import time

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / "script"
OUT = ROOT / "out"
AUDIO = OUT / "audio"
API_URL = "https://api.fish.audio/v1/tts"
MODEL = os.getenv("FISH_MODEL", "s3-pro-free")
KEY = os.getenv("FISH_API_KEY") or os.getenv("FISH_AUDIO_API_KEY")
REQUIRE_TTS = os.getenv("REQUIRE_TTS", "0").strip().lower() in {"1", "true", "yes"}
GAP_SECONDS = 0.45
MAX_ATTEMPTS = 4
VOICES = {
    "ARKADY": os.getenv("ARKADY_VOICE_ID", "34fee2fb5fd9464ba3c22c1c8b5f702d"),
    "HOMELANDER": os.getenv("HOMELANDER_VOICE_ID", "10f399ed80e64739bb0e713416a66d6e"),
    "WITNESS": os.getenv("WITNESS_VOICE_ID", "0a690dbeb3984a9f88cd39353880775f"),
}
LINE_RE = re.compile(r"^(ARKADY|HOMELANDER|WITNESS)\s*\[(\w+)\]\s*:\s*(.+)$")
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
    for script_file in sorted(SCRIPT_DIR.glob("*.md")):
        for line_number, raw in enumerate(script_file.read_text(encoding="utf-8").splitlines(), 1):
            match = LINE_RE.match(raw.strip())
            if not match:
                continue
            result.append({
                "scene": script_file.stem,
                "source_line": line_number,
                "speaker": match.group(1),
                "emotion": match.group(2),
                "text": match.group(3).strip(),
            })
    return result


def synthesize(line, target):
    payload = {
        "text": f"[{line['emotion']}] {line['text']}",
        "format": "mp3",
        "reference_id": VOICES[line["speaker"]],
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


def main():
    lines = parse_lines()
    if not lines:
        raise SystemExit("No tagged dialogue lines found in script/*.md")

    used_speakers = sorted({line["speaker"] for line in lines})
    if REQUIRE_TTS and not KEY:
        raise SystemExit("FISH_API_KEY is missing. Add a valid key under GitHub Actions secrets.")
    if REQUIRE_TTS:
        missing = [speaker for speaker in used_speakers if not VOICES.get(speaker)]
        if missing:
            raise SystemExit("Missing voice IDs for: " + ", ".join(missing))

    if not KEY:
        raise SystemExit("FISH_API_KEY is not set; refusing to create fake silent voice tracks.")

    AUDIO.mkdir(parents=True, exist_ok=True)
    (OUT / "stems").mkdir(parents=True, exist_ok=True)
    manifest = []
    concat_entries = []
    cursor = 0.0

    for index, line in enumerate(lines, 1):
        stem = f"{index:04d}_{line['speaker']}"
        mp3_path = AUDIO / f"{stem}.mp3"
        wav_path = AUDIO / f"{stem}.wav"
        print(f"[{index}/{len(lines)}] {line['speaker']} [{line['emotion']}] {line['text'][:72]}")
        synthesize(line, mp3_path)
        run([
            "ffmpeg", "-y", "-i", str(mp3_path), "-ar", "44100", "-ac", "1",
            "-c:a", "pcm_s16le", str(wav_path)
        ])
        seconds = probe_duration(wav_path)
        line.update({
            "index": index,
            "mp3": mp3_path.name,
            "wav": wav_path.name,
            "duration": round(seconds, 3),
            "start_seconds": round(cursor, 3),
            "end_seconds": round(cursor + seconds, 3),
            "voiced": True,
        })
        manifest.append(line)
        concat_entries.append(wav_path.name)
        cursor += seconds + GAP_SECONDS

    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    concat_file = AUDIO / "concat.txt"
    concat_file.write_text(
        "".join(f"file '{name}'\n" for name in concat_entries), encoding="utf-8"
    )
    dialogue_wav = OUT / "dialogue.wav"
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file),
        "-c:a", "pcm_s16le", str(dialogue_wav)
    ])
    run([
        "ffmpeg", "-y", "-i", str(dialogue_wav), "-codec:a", "libmp3lame",
        "-q:a", "3", str(OUT / "dialogue.mp3")
    ])

    print(f"Generated {len(manifest)} spoken lines for {len(used_speakers)} characters.")
    print("Music: intentionally absent. Dialogue timing is in out/manifest.json.")


if __name__ == "__main__":
    main()
