"""Studio card for the opening splash: python3 tools/studio_logo.py path/to/thearchitect.png
The input is the full-size logo from 0xthearchitect.github.io/assets/thearchitect.png. It gets traced
onto a 440 px wide grid at 1x (nearly the whole screen, any smaller and the strokes break up): the cream faces stay cream, and the hollow 3D sides become dark with a
cream rim, like the drawing. "a game by" sits above it in the game font.
Writes art/studio_logo.png, a strip of frames for splash.gd: the triangle (the GitHub avatar) alone
first, then the rest wiped in from the left; the last frame is the whole card."""
import sys
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from logo_dots import lit, span

ROOT = Path(__file__).resolve().parent.parent
W = 440
CREAM, DARK = (255, 249, 203, 255), (13, 17, 23, 255)  # the site's colours
DIM = (176, 171, 140, 255)
FRAMES = 12


def trace(path):
    src = Image.open(path).convert('RGBA')
    src = src.crop(src.getbbox())
    a = np.array(src)
    cream = (a[..., 3] > 128) & (a[..., :3].astype(int).sum(2) > 400)
    # the logo is whatever a flood fill from outside can't reach, sides and the A's insides included
    m = Image.fromarray(np.pad(~cream, 4, constant_values=True).astype(np.uint8) * 255).copy()  # fromarray shares a read-only buffer and floodfill silently does nothing
    ImageDraw.floodfill(m, (0, 0), 128)
    logo = (np.array(m) != 128)[4:-4, 4:-4]
    # faces are the thick cream parts: an opening wipes out the thin outline strokes
    small = Image.fromarray(cream.astype(np.uint8) * 255).resize((src.width // 4, src.height // 4), Image.BOX)
    small = small.point(lambda v: 255 * (v > 127)).filter(ImageFilter.MinFilter(9)).filter(ImageFilter.MaxFilter(9))
    face = np.array(small.resize(src.size, Image.NEAREST)) > 127
    h = round(src.height * W / src.width)
    cov = lambda b: np.array(Image.fromarray(b.astype(np.uint8) * 255).resize((W, h), Image.BOX)) / 255
    c_logo, c_cream, c_face = cov(logo), cov(cream), cov(face)
    inside = c_logo > 0.5
    lit_ = inside & ((c_face > 0.5) | (c_cream - c_face > 0.3))  # 0.3: keeps the strokes without fattening them
    pad = lambda b: np.pad(b, 1)
    n4 = lambda b: sum(np.roll(pad(b), s, ax)[1:-1, 1:-1].astype(int) for s in (1, -1) for ax in (0, 1))
    rim = inside & (n4(inside) < 4)
    lit_ |= rim
    lit_ &= ~(inside & ~rim & (n4(lit_) <= 1))  # stray cream specks in the dark sides
    lit_ |= inside & (n4(lit_) == 4)  # pinholes in the faces
    out = np.zeros((h, W, 4), np.uint8)
    out[inside] = DARK
    out[lit_] = CREAM
    return Image.fromarray(out), triangle(out, lit_)


def triangle(out, lit_):
    """Puts back the A's counter, which is too small to survive the trace. Returns the triangle's columns."""
    h = lit_.shape[0]
    ay, ax = min(((y, x) for y in range(h) for x in range(W // 2) if lit_[y, x]))
    seen, todo = {(ay, ax)}, [(ay, ax)]
    while todo:
        y, x = todo.pop()
        for p in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
            if 0 <= p[0] < h and 0 <= p[1] < W and p not in seen and lit_[p]:
                seen.add(p); todo.append(p)
    by = max(y for y, _ in seen)
    xs = [x for y, x in seen if y == by]
    # where the trace leaves a single speck of it, measured on the 440 px trace
    cx, cy = ax + 3, ay + 38
    for i in range(8):
        for x in range(cx - i // 2, cx + i // 2 + 1): out[cy + i, x] = CREAM
    return min(xs) - 1, max(xs) + 1


def card(path):
    logo, tri = trace(path)
    label = 'a game by'
    xs, lw = span(label, 1)
    top = 14
    im = Image.new('RGBA', (W, top + logo.height), (0, 0, 0, 0))
    x0 = (W - lw) // 2
    for c, x in zip(label, xs):
        for gx, gy in lit(c):
            im.putpixel((x0 + x + gx, gy), DIM)
    im.alpha_composite(logo, (0, top))
    return im, top, tri


if __name__ == '__main__':
    im, top, (t0, t1) = card(sys.argv[1])
    frames = []
    for i in range(FRAMES):
        f = im.copy()
        upto = round(W * i / (FRAMES - 1))
        for x in range(W):
            if x < upto or t0 <= x <= t1: continue
            for y in range(top, im.height): f.putpixel((x, y), (0, 0, 0, 0))
        frames.append(f)
    strip = Image.new('RGBA', (W * FRAMES, im.height), (0, 0, 0, 0))
    for i, f in enumerate(frames): strip.alpha_composite(f, (i * W, 0))
    strip.save(ROOT / 'art/studio_logo.png')
    print('art/studio_logo.png', FRAMES, 'frames of', im.size, 'triangle columns', (t0, t1))
