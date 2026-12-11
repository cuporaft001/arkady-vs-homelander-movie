#!/usr/bin/env python3
"""Generate Russian subtitles using the same cue times as Unity dialogue stems."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
data = json.loads((ROOT / "out" / "manifest.json").read_text(encoding="utf-8"))
lines = data["lines"]
names = {
    "ARKADY": "АРКАДИЙ ПАРОВОЗОВ",
    "HOMELANDER": "ХОУМЛЕНДЕР",
    "WITNESS": "ДЕНИС ОРЛОВ",
}


def stamp(seconds):
    millis = round(seconds * 1000)
    hours, millis = divmod(millis, 3_600_000)
    minutes, millis = divmod(millis, 60_000)
    secs, millis = divmod(millis, 1000)
    return f"{hours:02}:{minutes:02}:{secs:02},{millis:03}"


blocks = []
for number, item in enumerate(lines, 1):
    blocks.append(
        f"{number}\n{stamp(item['start_seconds'])} --> {stamp(item['end_seconds'])}\n"
        f"{names[item['speaker']]}: {item['text']}\n"
    )

(ROOT / "out" / "subtitles.srt").write_text("\n".join(blocks), encoding="utf-8")
print(f"Created aligned Russian subtitles for {len(blocks)} lines.")
