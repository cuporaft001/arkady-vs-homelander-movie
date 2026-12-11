#!/usr/bin/env python3
"""Create sequential review subtitles from the dialogue manifest."""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
manifest = json.loads((ROOT / "out" / "manifest.json").read_text(encoding="utf-8"))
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
for number, item in enumerate(manifest, 1):
    start = item["start_seconds"]
    end = item["end_seconds"]
    speaker = names[item["speaker"]]
    blocks.append(
        f"{number}\n{stamp(start)} --> {stamp(end)}\n"
        f"{speaker}: {item['text']}\n"
    )

(ROOT / "out" / "subtitles.srt").write_text("\n".join(blocks), encoding="utf-8")
print(f"Created subtitles for {len(blocks)} dialogue lines.")
