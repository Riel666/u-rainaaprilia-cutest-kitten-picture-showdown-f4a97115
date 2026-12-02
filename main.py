#!/usr/bin/env python3
"""A ginger kitten face, drawn procedurally and written to /output/entry.png.

Pure standard library: a pixel buffer rendered at 2x and downsampled for
smooth edges, then encoded as PNG with zlib. No network, no files read,
deterministic: the same bytes on every run.
"""

import os
import struct
import zlib

W, H = 768, 768
S = 2  # supersample factor
W2, H2 = W * S, H * S

CREAM = (250, 238, 220)
GLOW = (255, 247, 233)
FUR = (233, 166, 98)
FUR_DARK = (211, 134, 62)
FUR_LIGHT = (250, 226, 192)
PINK = (244, 164, 168)
PINK_DARK = (228, 120, 128)
AMBER = (214, 138, 38)
PUPIL = (42, 30, 20)
LINE = (96, 62, 34)
YARN = (214, 72, 72)
YARN_DARK = (178, 48, 48)


def new_buffer():
    return bytearray([0]) * (W2 * H2 * 3)


def set_px(buf, x, y, color):
    if 0 <= x < W2 and 0 <= y < H2:
        i = (y * W2 + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = color


def blend_px(buf, x, y, color, alpha):
    if 0 <= x < W2 and 0 <= y < H2 and 0.0 < alpha <= 1.0:
        i = (y * W2 + x) * 3
        buf[i] = int(buf[i] * (1 - alpha) + color[0] * alpha)
        buf[i + 1] = int(buf[i + 1] * (1 - alpha) + color[1] * alpha)
        buf[i + 2] = int(buf[i + 2] * (1 - alpha) + color[2] * alpha)


def disc(buf, cx, cy, r, color):
    r2 = r * r
    for y in range(int(cy - r), int(cy + r) + 1):
        dy = y - cy
        dx = int((r2 - dy * dy) ** 0.5) if r2 - dy * dy > 0 else 0
        for x in range(int(cx - dx), int(cx + dx) + 1):
            set_px(buf, x, y, color)


def ellipse(buf, cx, cy, rx, ry, color):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = 1 - ((y - cy) / ry) ** 2
        if t <= 0:
            continue
        dx = int(rx * t ** 0.5)
        for x in range(int(cx - dx), int(cx + dx) + 1):
            set_px(buf, x, y, color)


def poly(buf, pts, color):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs_at = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs_at.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs_at.sort()
        for i in range(0, len(xs_at) - 1, 2):
            for x in range(int(xs_at[i]), int(xs_at[i + 1]) + 1):
                set_px(buf, x, y, color)


def thick_line(buf, x1, y1, x2, y2, width, color):
    import math
    n = int(max(abs(x2 - x1), abs(y2 - y1)) * 2) + 1
    for i in range(n + 1):
        t = i / n
        disc(buf, x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, width / 2, color)


def arc(buf, cx, cy, r, a0, a1, width, color):
    import math
    n = int(abs(a1 - a0) * r) + 1
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        disc(buf, cx + r * math.cos(a), cy + r * math.sin(a), width / 2, color)


def draw_details(buf):
    # Forehead stripes: three short darker strokes.
    for dx in (-120, 0, 120):
        thick_line(buf, 768 + dx - 26, 430, 768 + dx + 26, 500, 26, FUR_DARK)
    # Cheek stripes.
    thick_line(buf, 380, 900, 470, 940, 18, FUR_DARK)
    thick_line(buf, 1156, 900, 1066, 940, 18, FUR_DARK)
    # Mouth: a tiny "w" under the nose.
    arc(buf, 740, 930, 34, 0.15 * 3.14159, 0.85 * 3.14159, 10, LINE)
    arc(buf, 796, 930, 34, 0.15 * 3.14159, 0.85 * 3.14159, 10, LINE)
    # Whiskers: three fine lines each side.
    for i, dy in enumerate((-30, 0, 30)):
        thick_line(buf, 560, 950 + dy, 300, 900 + dy + i * 14, 5, (120, 84, 52))
        thick_line(buf, 976, 950 + dy, 1236, 900 + dy + i * 14, 5, (120, 84, 52))
    # Front paws peeking up at the bottom.
    ellipse(buf, 590, 1420, 130, 90, FUR)
    ellipse(buf, 946, 1420, 130, 90, FUR)
    thick_line(buf, 590, 1360, 590, 1420, 6, FUR_DARK)
    thick_line(buf, 946, 1360, 946, 1420, 6, FUR_DARK)
    # A red yarn ball the kitten is eyeing, bottom right.
    disc(buf, 1290, 1300, 118, YARN)
    arc(buf, 1290, 1300, 84, 0.3, 2.6, 12, YARN_DARK)
    arc(buf, 1290, 1300, 52, 3.4, 5.6, 12, YARN_DARK)
    arc(buf, 1290, 1300, 108, 1.2, 3.0, 10, YARN_DARK)
    thick_line(buf, 1210, 1380, 1060, 1480, 10, YARN_DARK)
    # Soft vignette: darken the corners a touch.
    for y in range(0, H2, 4):
        for x in range(0, W2, 4):
            d = ((x - W2 / 2) ** 2 + (y - H2 / 2) ** 2) ** 0.5 / (W2 * 0.72)
            if d > 0.92:
                a = min(0.22, (d - 0.92) * 1.1)
                for dy in range(4):
                    for dx in range(4):
                        blend_px(buf, x + dx, y + dy, (120, 80, 50), a)


def draw():
    buf = new_buffer()
    # Warm background with a soft radial glow behind the kitten.
    for y in range(H2):
        for x in range(W2):
            d = ((x - W2 / 2) ** 2 + (y - H2 * 0.42) ** 2) ** 0.5 / (W2 * 0.62)
            t = max(0.0, min(1.0, d))
            set_px(buf, x, y, tuple(int(GLOW[i] + (CREAM[i] - GLOW[i]) * t) for i in range(3)))
    # Ears.
    poly(buf, [(430, 560), (330, 180), (700, 330)], FUR)
    poly(buf, [(1106, 560), (1206, 180), (836, 330)], FUR)
    poly(buf, [(470, 500), (400, 260), (640, 370)], PINK)
    poly(buf, [(1066, 500), (1136, 260), (896, 370)], PINK)
    # Head.
    disc(buf, 768, 780, 430, FUR)
    # Cream muzzle and chest patch.
    ellipse(buf, 768, 980, 250, 170, FUR_LIGHT)
    ellipse(buf, 768, 1420, 420, 220, FUR_LIGHT)
    # Eyes: big amber eyes with dark pupils and a catch-light.
    for cx in (600, 936):
        ellipse(buf, cx, 720, 108, 122, (255, 255, 255))
        disc(buf, cx, 730, 82, AMBER)
        disc(buf, cx, 730, 40, PUPIL)
        disc(buf, cx - 28, 700, 24, (255, 255, 255))
        disc(buf, cx + 30, 762, 10, (255, 255, 255))
    # Nose: a small pink triangle, and the mouth below it.
    poly(buf, [(738, 880), (798, 880), (768, 918)], PINK_DARK)
    draw_details(buf)
    return buf


def encode_png(buf):
    # Downsample 2x2 box average to 768x768, then encode (filter 0).
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        for x in range(W):
            for c in range(3):
                s = 0
                for dy in range(S):
                    for dx in range(S):
                        s += buf[((y * S + dy) * W2 + (x * S + dx)) * 3 + c]
                raw.append(s // (S * S))

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    return png


def main():
    png = encode_png(draw())
    assert len(png) <= 1048576, len(png)
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "entry.png"), "wb") as f:
        f.write(png)


if __name__ == "__main__":
    main()
