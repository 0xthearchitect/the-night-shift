# Title screen logo: THE in the game font, spaced out, and NIGHT SHIFT as a dot matrix.
# Each pixel of a letter is a 2x2 dot on a 3 px grid with a 1 px INK shadow. You see the grid, not
# a scaled-up letter, so the screen keeps a single pixel size.
# Usage: python3 tools/logo_dots.py  ->  art/gallery_test/logo_dots.png
import re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
G = ROOT / 'art/gallery_test'
H = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
INK, OSD, LIT, LIT_DIM = H('140e1a'), H('dcebe0'), H('7fe08a'), H('3f7a4a')
STEP, DOT = 3, 2
THE_SP = 3  # extra space between the letters of THE, like the old title

FONT = Image.open(G / 'pixel_font.png').convert('RGBA')
GLYPH = {}
for line in open(G / 'pixel_font.fnt'):
    if line.startswith('char '):
        d = dict((k, int(v)) for k, v in re.findall(r'(\w+)=(-?\d+)', line))
        GLYPH[chr(d['id'])] = d


def lit(c):  # lit pixels of the letter, y measured from the top of the capital
    g = GLYPH[c]
    return [(gx, g['yoffset'] + gy) for gy in range(g['height']) for gx in range(g['width'])
            if FONT.getpixel((g['x'] + gx, g['y'] + gy))[3] > 0]


def span(t, sp):  # x of each letter and width from the first to the last lit column
    xs, x = [], 0
    for c in t:
        xs.append(x)
        x += GLYPH[c]['xadvance'] + sp
    return xs, xs[-1] + max(gx for gx, _ in lit(t[-1])) + 1


def build():
    big = 'NIGHT SHIFT'
    bx, bw = span(big, 1)  # one more empty column between letters so the dots can breathe
    dots_w = (bw - 1) * STEP + DOT
    tx, tw = span('THE', THE_SP)
    DOTS_Y = 12
    rule_y = DOTS_Y + 7 * STEP + 2
    im = Image.new('RGBA', (dots_w + 1, rule_y + 1), (0, 0, 0, 0))
    x0 = (dots_w - tw) // 2
    for c, x in zip('THE', tx):
        for gx, gy in lit(c):
            im.putpixel((x0 + x + gx, gy), OSD)
    for layer in ('shadow', 'dot'):
        for c, x in zip(big, bx):
            for gx, gy in lit(c):
                px, py = (x + gx) * STEP, DOTS_Y + gy * STEP
                for dy in range(DOT):
                    for dx in range(DOT):
                        if layer == 'shadow':
                            im.putpixel((px + dx + 1, py + dy + 1), INK)
                        else:
                            im.putpixel((px + dx, py + dy), LIT_DIM if (dx, dy) == (1, 1) else LIT)
    for x in range(dots_w):
        im.putpixel((x, rule_y), LIT_DIM)
    return im, dots_w


if __name__ == '__main__':
    im, w = build()
    # the logo's centre is the dots' centre, ignoring the shadow column
    assert im.width == w + 1 and all(im.getpixel((w, y))[:3] in (INK[:3], (0, 0, 0)) for y in range(im.height))
    im.save(G / 'logo_dots.png')
    print('logo_dots.png', im.size)
