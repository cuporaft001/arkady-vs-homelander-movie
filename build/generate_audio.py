#!/usr/bin/env python3
"""Generate dialogue clips from script/*.md with the Fish Audio REST API.

Recognized line format:
    ARKADY [calm]: Dialogue text
    HOMELANDER [angry]: Dialogue text
    SOLDIER_BOY [angry]: Dialogue text

Required environment for production:
    FISH_API_KEY          Fish Audio API key (GitHub Actions secret)
    REQUIRE_TTS=1         Fail instead of silently substituting silence

Optional environment:
    FISH_MODEL            Defaults to s3-pro-free
    ARKADY_VOICE_ID       Fish Audio voice/model ID for Arkady
    HOMELANDER_VOICE_ID   Fish Audio voice/model ID for Homelander
    SOLDIER_BOY_VOICE_ID  Fish Audio voice/model ID for Soldier Boy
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
VOICES = {
    "ARKADY": os.getenv("ARKADY_VOICE_ID"),
    "HOMELANDER": os.getenv("HOMELANDER_VOICE_ID"),
    "SOLDIER_BOY": os.getenv("SOLDIER_BOY_VOICE_ID"),
}
GAP = 0.4
MAX_ATTEMPTS = 4
LINE_RE = re.compile(r"^(ARKADY|HOMELANDER|SOLDIER_BOY)\s*\[(\w+)\]\s*:\s*(.+)$")
SESSION = requests.Session()


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def duration(path):
    raw = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=nw=1:nk=1", str(path),
        ]
    )
    return float(raw.strip())


def parse_lines():
    lines = []
    for script_file in sorted(SCRIPT_DIR.glob("*.md")):
        for raw in script_file.read_text(encoding="utf-8").splitlines():
            match = LINE_RE.match(raw.strip())
            if match:
                lines.append({
                    "scene": script_file.stem,
                    "speaker": match.group(1),
                    "emotion": match.group(2),
                    "text": match.group(3).strip(),
                })
    return lines


def silent(path, seconds):
    run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
        "-t", f"{seconds:.2f}", str(path),
    ])


def tts(line, dest_mp3):
    payload = {"text": f"[{line['emotion']}] {line['text']}", "format": "mp3"}
    voice_id = VOICES.get(line["speaker"])
    if voice_id:
        payload["reference_id"] = voice_id

    headers = {
        "Authorization": f"Bearer {KEY}",
        "Content-Type": "application/json",
        "model": MODEL,
    }

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = SESSION.post(
                API_URL, headers=headers, json=payload, timeout=(20, 180)
            )
        except requests.RequestException as exc:
            if attempt == MAX_ATTEMPTS:
                print(f"  ! Fish Audio network error: {exc}", file=sys.stderr)
                return False
            delay = min(2 ** attempt, 20)
            print(f"  ! Network error; retry {attempt}/{MAX_ATTEMPTS - 1} in {delay}s")
            time.sleep(delay)
            continue

        if response.status_code == 200:
            content_type = response.headers.get("Content-Type", "").lower()
            if not response.content or "json" in content_type:
                print("  ! Fish Audio returned an empty or non-audio response.", file=sys.stderr)
                return False
            dest_mp3.write_bytes(response.content)
            return True

        retryable = response.status_code in {408, 425, 429, 500, 502, 503, 504}
        if retryable and attempt < MAX_ATTEMPTS:
            retry_after = response.headers.get("Retry-After")
            try:
                delay = min(max(int(retry_after), 1), 30) if retry_after else min(2 ** attempt, 20)
            except ValueError:
                delay = min(2 ** attempt, 20)
            print(
                f"  ! Fish Audio HTTP {response.status_code}; "
                f"retry {attempt}/{MAX_ATTEMPTS - 1} in {delay}s",
                file=sys.stderr,
            )
            time.sleep(delay)
            continue

        preview = response.text[:300].replace("\n", " ")
        print(
            f"  ! Fish Audio HTTP {response.status_code}: {preview}",
            file=sys.stderr,
        )
        return False

    return False


def main():
    lines = parse_lines()
    if not lines:
        sys.exit("Не найдено ни одной реплики в script/*.md")

    if REQUIRE_TTS and not KEY:
        sys.exit("FISH_API_KEY не задан. Добавьте его в GitHub Secrets.")

    if not KEY:
        print("FISH_API_KEY не задан: будет создан тихий черновой аниматик.")
    for speaker, voice_id in VOICES.items():
        if not voice_id:
            print(
                f"Внимание: {speaker}_VOICE_ID не задан; Fish Audio может "
                "использовать голос по умолчанию."
            )

    AUDIO.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    gap_wav = AUDIO / "gap.wav"
    silent(gap_wav, GAP)

    manifest = []
    concat = []
    for index, line in enumerate(lines, 1):
        base = f"{index:04d}_{line['speaker']}"
        wav = AUDIO / f"{base}.wav"
        voiced = False

        if KEY:
            mp3 = AUDIO / f"{base}.mp3"
            print(
                f"[{index}/{len(lines)}] "
                f"{line['speaker']} [{line['emotion']}]"
            )
            voiced = tts(line, mp3)
            if voiced:
                run([
                    "ffmpeg", "-y", "-i", str(mp3), "-ar", "44100",
                    "-ac", "1", str(wav),
                ])
            elif REQUIRE_TTS:
                sys.exit(
                    f"Fish Audio не смог озвучить реплику {index} "
                    f"({line['speaker']}). Сборка остановлена."
                )

        if not voiced:
            silent(wav, max(1.5, len(line["text"]) / 14))

        line.update({
            "index": index,
            "file": wav.name,
            "duration": round(duration(wav), 3),
            "voiced": voiced,
        })
        manifest.append(line)
        concat.extend([wav.name, gap_wav.name])

    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    concat_file = AUDIO / "concat.txt"
    concat_file.write_text(
        "".join(f"file '{name}'\n" for name in concat), encoding="utf-8"
    )

    dialogue_wav = OUT / "dialogue.wav"
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(concat_file), "-c", "copy", str(dialogue_wav),
    ])
    run([
        "ffmpeg", "-y", "-i", str(dialogue_wav),
        "-codec:a", "libmp3lame", "-q:a", "3", str(OUT / "dialogue.mp3"),
    ])

    voiced_count = sum(1 for item in manifest if item["voiced"])
    print(
        f"Готово: {len(manifest)} реплик, "
        f"озвучено через Fish Audio: {voiced_count}; "
        f"out/dialogue.mp3"
    )


if __name__ == "__main__":
    main()
