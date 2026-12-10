#!/usr/bin/env python3
"""Парсит реплики из script/*.md, озвучивает через Fish Audio, склеивает через FFmpeg.

Формат реплики:  ARKADY [calm]: текст
Без FISH_API_KEY (или при ошибке API) подставляется тишина нужной длины,
чтобы аниматик всё равно собирался.

Переменные окружения:
  FISH_API_KEY        секрет (GitHub Secrets)
  FISH_MODEL          по умолчанию s3-pro-free
  ARKADY_VOICE_ID     reference_id голоса Fish Audio (необязательно)
  HOMELANDER_VOICE_ID reference_id голоса Fish Audio (необязательно)
"""
import json
import os
import pathlib
import re
import subprocess
import sys

import requests

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / "script"
OUT = ROOT / "out"
AUDIO = OUT / "audio"
API_URL = "https://api.fish.audio/v1/tts"
MODEL = os.getenv("FISH_MODEL", "s3-pro-free")
KEY = os.getenv("FISH_API_KEY")
VOICES = {
    "ARKADY": os.getenv("ARKADY_VOICE_ID"),
    "HOMELANDER": os.getenv("HOMELANDER_VOICE_ID"),
}
GAP = 0.4  # секунд тишины между репликами
LINE_RE = re.compile(r"^(ARKADY|HOMELANDER)\s*\[(\w+)\]\s*:\s*(.+)$")


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def duration(path):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(path)]
    )
    return float(out.strip())


def parse_lines():
    lines = []
    for f in sorted(SCRIPT_DIR.glob("*.md")):
        for raw in f.read_text(encoding="utf-8").splitlines():
            m = LINE_RE.match(raw.strip())
            if m:
                lines.append({"scene": f.stem, "speaker": m[1], "emotion": m[2], "text": m[3].strip()})
    return lines


def silent(path, seconds):
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
         "-t", f"{seconds:.2f}", str(path)])


def tts(line, dest_mp3):
    payload = {"text": f"[{line['emotion']}] {line['text']}", "format": "mp3"}
    voice = VOICES.get(line["speaker"])
    if voice:
        payload["reference_id"] = voice
    headers = {"Authorization": f"Bearer {KEY}", "Content-Type": "application/json", "model": MODEL}
    r = requests.post(API_URL, headers=headers, json=payload, timeout=180)
    if r.status_code != 200:
        print(f"  ! Fish API {r.status_code}: {r.text[:200]}", file=sys.stderr)
        return False
    dest_mp3.write_bytes(r.content)
    return True


def main():
    lines = parse_lines()
    if not lines:
        sys.exit("Не найдено ни одной реплики в script/*.md")
    AUDIO.mkdir(parents=True, exist_ok=True)
    if not KEY:
        print("FISH_API_KEY не задан: используется тишина вместо озвучки.")

    gap_wav = AUDIO / "gap.wav"
    silent(gap_wav, GAP)
    manifest, concat = [], []
    for i, line in enumerate(lines, 1):
        base = f"{i:04d}_{line['speaker']}"
        wav = AUDIO / f"{base}.wav"
        ok = False
        if KEY:
            mp3 = AUDIO / f"{base}.mp3"
            print(f"[{i}/{len(lines)}] {line['speaker']} [{line['emotion']}]")
            if tts(line, mp3):
                run(["ffmpeg", "-y", "-i", str(mp3), "-ar", "44100", "-ac", "1", str(wav)])
                ok = True
        if not ok:
            silent(wav, max(1.5, len(line["text"]) / 14))
        line.update({"index": i, "file": wav.name, "duration": round(duration(wav), 3), "voiced": ok})
        manifest.append(line)
        concat += [wav.name, gap_wav.name]

    (OUT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    lst = AUDIO / "concat.txt"
    lst.write_text("".join(f"file '{n}'\n" for n in concat), encoding="utf-8")
    dialogue_wav = OUT / "dialogue.wav"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(dialogue_wav)])
    run(["ffmpeg", "-y", "-i", str(dialogue_wav), "-codec:a", "libmp3lame", "-q:a", "3", str(OUT / "dialogue.mp3")])
    print(f"Готово: {len(manifest)} реплик, out/dialogue.mp3")


if __name__ == "__main__":
    main()
