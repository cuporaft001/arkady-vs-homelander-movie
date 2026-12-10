#!/usr/bin/env python3
"""Собирает вертикальный (1080x1920) аниматик из out/manifest.json + out/dialogue.wav.
Каждая реплика = титр-карта с именем, эмоцией и текстом, длительность = длина озвучки.
"""
import json
import pathlib
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
FRAMES = OUT / "frames"
W, H = 1080, 1920
GAP = 0.4
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

STYLE = {
    "ARKADY": {"name": "АРКАДИЙ ПАРОВОЗОВ", "bg": (32, 26, 22), "accent": (255, 196, 64)},
    "HOMELANDER": {"name": "ХОУМЛЕНДЕР", "bg": (8, 14, 32), "accent": (215, 40, 40)},
}


def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = f"{cur} {w}".strip()
        if draw.textlength(test, font=fnt) <= max_w:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def make_frame(item, path):
    st = STYLE[item["speaker"]]
    img = Image.new("RGB", (W, H), st["bg"])
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 24], fill=st["accent"])
    d.rectangle([0, H - 24, W, H], fill=st["accent"])
    d.text((70, 300), st["name"], font=font(FONT_BOLD, 72), fill=st["accent"])
    d.text((70, 400), f"[{item['emotion']}]", font=font(FONT_REG, 48), fill=(170, 170, 170))
    body = font(FONT_BOLD, 64)
    y = 620
    for ln in wrap(d, item["text"], body, W - 140):
        d.text((70, y), ln, font=body, fill=(245, 245, 245))
        y += 90
    d.text((70, H - 140), item["scene"], font=font(FONT_REG, 36), fill=(120, 120, 120))
    img.save(path)


def main():
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    FRAMES.mkdir(parents=True, exist_ok=True)
    lst = []
    last = None
    for item in manifest:
        p = FRAMES / f"{item['index']:04d}.png"
        make_frame(item, p)
        lst.append(f"file '{p.name}'\nduration {item['duration'] + GAP:.3f}\n")
        last = p.name
    lst.append(f"file '{last}'\n")
    (FRAMES / "frames.txt").write_text("".join(lst), encoding="utf-8")
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(FRAMES / "frames.txt"),
         "-i", str(OUT / "dialogue.wav"), "-vf", "fps=30,format=yuv420p",
         "-c:v", "libx264", "-c:a", "aac", "-shortest", str(OUT / "animatic.mp4")],
        check=True,
    )
    print("Готово: out/animatic.mp4")


if __name__ == "__main__":
    main()
