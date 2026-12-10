#!/usr/bin/env python3
"""Render a cinematic vertical dialogue animatic with original score and SFX."""
from __future__ import annotations

import json
import pathlib
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
FRAMES = OUT / "frames"
W, H = 1080, 1920
GAP = 0.4
FPS = 24
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

STYLE = {
    "ARKADY": {
        "name": "АРКАДИЙ ПАРОВОЗОВ",
        "top": (31, 24, 23), "bottom": (74, 39, 27),
        "accent": (255, 190, 62), "glow": (255, 123, 38),
        "motif": "ПРАВИЛО ЕСТЬ ПРАВИЛО",
    },
    "HOMELANDER": {
        "name": "ХОУМЛЕНДЕР",
        "top": (5, 12, 29), "bottom": (22, 28, 54),
        "accent": (220, 48, 52), "glow": (70, 105, 190),
        "motif": "СТРАХ НЕ РАВЕН УВАЖЕНИЮ",
    },
    "SOLDIER_BOY": {
        "name": "СОЛДАТИК",
        "top": (20, 31, 25), "bottom": (58, 48, 33),
        "accent": (191, 166, 105), "glow": (158, 177, 105),
        "motif": "СТАРЫЕ СЧЁТЫ НЕ ЗАБЫВАЮТ",
    },
}


def font(path: str, size: int):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def wrap(draw, text, fnt, max_w):
    words, lines, current = text.split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if draw.textlength(candidate, font=fnt) <= max_w:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_railway(draw, accent, y0=1280):
    center = W // 2
    for offset, width in ((0, 5), (170, 3), (-170, 3)):
        draw.line(
            (center + offset, y0, center + offset * 3, H),
            fill=(*accent, 95), width=width
        )
    for i in range(10):
        y = y0 + int((i / 9) ** 1.6 * (H - y0 - 20))
        span = int(80 + (y - y0) * 0.72)
        draw.line(
            (center - span, y, center + span, y),
            fill=(*accent, 48), width=4 + i // 3
        )


def make_background(speaker, index):
    st = STYLE[speaker]
    y_axis = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
    x_axis = (
        np.abs(np.arange(W, dtype=np.float32) - W / 2) / (W / 2)
    )[None, :, None]
    top = np.asarray(st["top"], dtype=np.float32)[None, None, :]
    bottom = np.asarray(st["bottom"], dtype=np.float32)[None, None, :]
    base = top * (1.0 - y_axis) + bottom * y_axis
    gradient = np.clip(base - 20.0 * x_axis * x_axis, 0, 255).astype(np.uint8)
    img = Image.fromarray(gradient, mode="RGB")

    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gx = int(W * (0.72 if speaker == "HOMELANDER" else 0.28))
    gy = int(H * 0.33)
    radius = 510
    gd.ellipse(
        (gx-radius, gy-radius, gx+radius, gy+radius),
        fill=(*st["glow"], 70)
    )
    glow = glow.filter(ImageFilter.GaussianBlur(130))
    img = Image.alpha_composite(img.convert("RGBA"), glow)
    d = ImageDraw.Draw(img, "RGBA")

    if speaker == "ARKADY":
        d.polygon(
            [(W//2, 110), (W//2-76, 238), (W//2+76, 238)],
            outline=(*st["accent"], 185), width=7
        )
        d.line(
            (W//2-34, 205, W//2+34, 205),
            fill=(*st["accent"], 185), width=6
        )
        d.line(
            (W//2, 174, W//2, 218),
            fill=(*st["accent"], 185), width=6
        )
    elif speaker == "HOMELANDER":
        d.line(
            (-40, 510, W+60, 260),
            fill=(*st["accent"], 80), width=12
        )
        d.line(
            (-40, 532, W+60, 282),
            fill=(255, 80, 80, 38), width=36
        )
    else:
        d.polygon(
            [(W//2, 102), (W//2-82, 178), (W//2-65, 260),
             (W//2+65, 260), (W//2+82, 178)],
            outline=(*st["accent"], 190), width=8
        )
        d.polygon(
            [(W//2, 151), (W//2+15, 174), (W//2+42, 180),
             (W//2+22, 201), (W//2+28, 230), (W//2, 215),
             (W//2-28, 230), (W//2-22, 201),
             (W//2-42, 180), (W//2-15, 174)],
            outline=(*st["accent"], 220), width=7
        )
        d.ellipse(
            (W//2-105, 370, W//2+105, 580),
            outline=(*st["glow"], 65), width=7
        )

    draw_railway(d, st["accent"])
    for n in range(70):
        x = (n * 193 + index * 71) % W
        y = (n * 317 + index * 137) % H
        r = 2 if n % 5 else 3
        d.ellipse(
            (x-r, y-r, x+r, y+r),
            fill=(255, 255, 255, 20 + (n % 4) * 8)
        )
    d.rectangle((0, 0, W, 18), fill=(*st["accent"], 230))
    d.rectangle((0, H-18, W, H), fill=(*st["accent"], 230))
    d.rectangle((34, 300, 43, 1500), fill=(*st["accent"], 130))
    return img


def make_frame(item, path):
    speaker = item.get("speaker", "ARKADY")
    st = STYLE.get(speaker, STYLE["ARKADY"])
    img = make_background(speaker, int(item.get("index", 0)))
    d = ImageDraw.Draw(img, "RGBA")

    d.text(
        (82, 300), "АРКАДИЙ ПАРОВОЗОВ  /  ХОУМЛЕНДЕР  /  СОЛДАТИК",
        font=font(FONT_REG, 22), fill=(215, 220, 230, 190)
    )
    d.text(
        (82, 390), st["name"], font=font(FONT_BOLD, 62),
        fill=(*st["accent"], 255)
    )
    d.text(
        (84, 478),
        f"{item.get('emotion', 'calm').upper()}  ·  {item.get('scene', '').replace('_', ' ').upper()}",
        font=font(FONT_REG, 27), fill=(205, 210, 220, 210)
    )

    panel_top, panel_bottom = 650, 1290
    d.rounded_rectangle(
        (62, panel_top, W-62, panel_bottom), radius=28,
        fill=(4, 7, 15, 158), outline=(*st["accent"], 105), width=2
    )
    d.text(
        (102, panel_top+46), "РЕПЛИКА",
        font=font(FONT_BOLD, 24), fill=(*st["accent"], 235)
    )
    body_size = 57
    body = font(FONT_BOLD, body_size)
    lines = wrap(d, item["text"], body, W - 205)
    line_height = 78
    available = panel_bottom - panel_top - 170
    if len(lines) * line_height > available:
        body_size = max(
            36, int(body_size * available / (len(lines) * line_height))
        )
        body = font(FONT_BOLD, body_size)
        lines = wrap(d, item["text"], body, W - 205)
        line_height = int(body_size * 1.34)
    total_h = len(lines) * line_height
    y = panel_top + 145 + max(0, (available - total_h) // 2)
    for line in lines:
        d.text(
            (102, y), line, font=body, fill=(250, 250, 248, 255),
            stroke_width=1, stroke_fill=(0, 0, 0, 100)
        )
        y += line_height

    d.text(
        (82, 1460), st["motif"], font=font(FONT_BOLD, 30),
        fill=(*st["accent"], 225)
    )
    d.text(
        (82, 1530), f"ДИАЛОГ  {int(item.get('index', 0)):02d}",
        font=font(FONT_REG, 24), fill=(185, 190, 205, 205)
    )
    d.text(
        (82, 1660), "THE SIGNAL  ·  STORY ANIMATIC",
        font=font(FONT_REG, 23), fill=(155, 160, 175, 180)
    )
    img.convert("RGB").save(path, quality=95)


def main():
    manifest_path = OUT / "manifest.json"
    dialogue_path = OUT / "dialogue.wav"
    if not manifest_path.exists() or not dialogue_path.exists():
        raise SystemExit(
            "Нужны out/manifest.json и out/dialogue.wav. "
            "Сначала запустите generate_audio.py."
        )

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if not manifest:
        raise SystemExit("Манифест пуст: нет реплик для аниматика.")

    FRAMES.mkdir(parents=True, exist_ok=True)
    frame_list = []
    last = None
    for item in manifest:
        frame_path = FRAMES / f"{int(item['index']):04d}.png"
        make_frame(item, frame_path)
        frame_list.append(
            f"file '{frame_path.name}'\nduration {float(item['duration']) + GAP:.3f}\n"
        )
        last = frame_path.name
    frame_list.append(f"file '{last}'\n")
    concat_path = FRAMES / "frames.txt"
    concat_path.write_text("".join(frame_list), encoding="utf-8")

    score = OUT / "music" / "original_score.wav"
    sfx = OUT / "sfx" / "sound_design.wav"
    filters = ["[0:a]aformat=channel_layouts=stereo,volume=1.0[dialogue]"]
    labels = ["[dialogue]"]
    if score.exists():
        filters.append("[1:a]aformat=channel_layouts=stereo,volume=0.22[music]")
        labels.append("[music]")
    if sfx.exists():
        sfx_index = 1 + int(score.exists())
        filters.append(
            f"[{sfx_index}:a]aformat=channel_layouts=stereo,volume=0.38[sfx]"
        )
        labels.append("[sfx]")
    if len(labels) == 1:
        filters.append("[dialogue]anull[mix]")
    else:
        filters.append(
            "".join(labels)
            + f"amix=inputs={len(labels)}:duration=first:dropout_transition=2,"
            "alimiter=limit=0.95[mix]"
        )

    mix_path = OUT / "final_mix.wav"
    cmd_mix = ["ffmpeg", "-y", "-i", str(dialogue_path)]
    if score.exists():
        cmd_mix += ["-i", str(score)]
    if sfx.exists():
        cmd_mix += ["-i", str(sfx)]
    cmd_mix += [
        "-filter_complex", ";".join(filters), "-map", "[mix]",
        "-c:a", "pcm_s16le", str(mix_path)
    ]
    subprocess.run(cmd_mix, check=True)

    frames_cmd = [
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_path),
        "-i", str(mix_path),
        "-vf",
        f"fps={FPS},zoompan=z='min(zoom+0.00035,1.045)':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
        f"d=1:s={W}x{H}:fps={FPS},format=yuv420p",
        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264",
        "-preset", "medium", "-crf", "20", "-c:a", "aac",
        "-b:a", "192k", "-shortest", str(OUT / "animatic.mp4")
    ]
    subprocess.run(frames_cmd, check=True)
    subprocess.run([
        "ffmpeg", "-y", "-i", str(mix_path), "-codec:a",
        "libmp3lame", "-q:a", "3", str(OUT / "final_mix.mp3")
    ], check=True)
    print(
        f"Готово: {OUT / 'animatic.mp4'} "
        "с оригинальной музыкой и звуковым дизайном."
    )


if __name__ == "__main__":
    main()
