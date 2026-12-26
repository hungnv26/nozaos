#!/usr/bin/env python3
"""Draws the wallpaper of the NozaOS Minimal look: hills in the mist, light
and dark, 3840 by 2160.

    python3 tools/draw-minimal-wallpaper.py

It takes about half a minute and needs ffmpeg, which packs the result as
JPEG. The pictures are not drawn again by tools/lint.sh, as the generators
called make-*.py are, because two versions of ffmpeg pack them differently.

Every hill is a sum of sine waves with a fixed starting number, so the picture
is the same each time. Nothing in it comes from a photo or from anybody
else's wallpaper.
"""
import math
import os
import random
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor

OUT = "system_files/usr/share/wallpapers/NozaOS-minimal"
WIDTH, HEIGHT = 3840, 2160
UNIT = WIDTH / 2400     # the numbers below are for a picture 2400 wide

# Hills, back to front: starting number, height of the middle line, how far it
# goes up and down, how rough it is, and per picture its colour at the top and
# at the foot.
HILLS = [
    (11, 700, 46, 0.5, ("#b9c6d3", "#dfe3e6"), ("#3d4a66", "#59617a")),
    (23, 790, 58, 0.6, ("#9fb2c4", "#d3dbe1"), ("#323f5a", "#47526c")),
    (37, 890, 66, 0.6, ("#829ab1", "#bccad5"), ("#27334b", "#38445d")),
    (41, 1000, 64, 0.7, ("#64809b", "#9db1c2"), ("#1d273b", "#2a354c")),
    (59, 1120, 62, 0.7, ("#486682", "#7590a8"), ("#141c2c", "#1f293c")),
    (67, 1235, 50, 0.8, ("#30506c", "#4a6985"), ("#0c121d", "#141c2a")),
]
SKIES = {
    "images": ([(0, "#bccddd"), (0.3, "#d9e1e8"), (0.5, "#f1e8e0"), (0.6, "#f5e6da"), (1, "#f5e6da")], "#fbe9d8"),
    "images_dark": ([(0, "#0d1422"), (0.3, "#1b2740"), (0.5, "#465070"), (0.6, "#6f6478"), (1, "#6f6478")], "#a88a8c"),
}


def colour(text):
    return tuple(int(text[i:i + 2], 16) for i in (1, 3, 5))


def mix(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def outline(seed, base, swing, rough):
    """The height of a hill at every column of the picture."""
    r = random.Random(seed)
    waves = [(r.uniform(0.6, 1.4) * k, r.uniform(0, 6.28), 1 / k ** 1.15) for k in (1, 2, 3, 5, 8, 13, 21, 34)]
    return [(base - swing * sum(a * math.sin(f * u + p) * (1 if i < 4 else rough) for i, (f, p, a) in enumerate(waves))) * UNIT
            for u in (x / WIDTH * 2 * math.pi * 0.55 for x in range(WIDTH))]


def band(job):
    """Some rows of the picture, as bytes."""
    which, first, last = job
    stops, glow = SKIES[which]
    stops = [(at, colour(c)) for at, c in stops]
    glow = colour(glow)
    hills = [(outline(seed, base, swing, rough), (base - swing * 1.6) * UNIT, (base + 260) * UNIT, *map(colour, pairs[which == "images_dark"]))
             for seed, base, swing, rough, *pairs in HILLS]
    # A little noise, or the soft fades would show as stripes.
    noise = random.Random(first)
    grain = [noise.uniform(-1.1, 1.1) for _ in range(9973)]
    rows, n = bytearray(), 0
    for y in range(first, last):
        t = y / HEIGHT
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if a <= t <= b:
                sky = mix(ca, cb, (t - a) / (b - a))
                break
        tones = [mix(top_c, foot_c, min(1, max(0, (y - top) / (foot - top)))) for _, top, foot, top_c, foot_c in hills]
        lines = [hill[0] for hill in hills]
        dy = (y / HEIGHT - 0.5) / 0.55
        for x in range(WIDTH):
            # The front hill that reaches this high, and how much of the
            # point it covers: its edge is soft over one point.
            shade, cover = None, 0
            behind = None
            for i in range(len(lines) - 1, -1, -1):
                over = y + 1 - lines[i][x]
                if over >= 1:
                    behind = tones[i]
                    break
                if over > 0 and shade is None:
                    shade, cover = tones[i], over
            if behind is None:
                far = math.hypot((x / WIDTH - 0.68) / 0.55, dy)
                behind = mix(sky, glow, 0.75 * (1 - far)) if far < 1 else sky
            if shade is not None:
                behind = mix(behind, shade, cover)
            n = (n + 1) % 9973
            g = grain[n]
            for v in behind:
                rows.append(min(255, max(0, int(v + g + 0.5))))
    return bytes(rows)


def main():
    if not os.path.isdir("system_files"):
        sys.exit("run this from the top of the repo: python3 tools/draw-minimal-wallpaper.py")
    step = 90
    with ProcessPoolExecutor(max(1, (os.cpu_count() or 2) - 2)) as pool:
        for which in SKIES:
            folder = os.path.join(OUT, "contents", which)
            os.makedirs(folder, exist_ok=True)
            data = b"".join(pool.map(band, [(which, y, min(HEIGHT, y + step)) for y in range(0, HEIGHT, step)]))
            target = os.path.join(folder, f"{WIDTH}x{HEIGHT}.jpg")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}",
                            "-i", "-", "-frames:v", "1", "-pix_fmt", "yuvj444p", "-qmin", "1", "-q:v", "1", target], input=data, check=True)
            print(target, os.path.getsize(target) // 1024, "KB")
    with open(os.path.join(OUT, "metadata.json"), "w", encoding="utf-8") as f:
        f.write('{\n    "KPlugin": {\n        "Id": "NozaOS-minimal",\n        "Name": "NozaOS Minimal"\n    }\n}\n')


if __name__ == "__main__":
    main()
