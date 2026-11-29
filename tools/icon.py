"""Game icon and animated logo: python3 tools/icon.py
Writes icon.png (the partner's masked face, 32x32 shown at 4x) and art/the_night_shift_logo.gif
(face, camera static, the same face on a CCTV monitor, static, loop; 8x) for the itch page and README,
plus art/logo_frames.png, the same frames with the name under them in the game font, for the splash
screen (splash.gd). Everything is a whole-pixel upscale of 1x art, one scale per screen."""
import random
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
H = lambda s: tuple(int(s[i:i + 2], 16) for i in (1, 3, 5)) + (255,)
INK, NAVY, NAVY2 = H('#140e1a'), H('#2a3150'), H('#3a4675')
OR, OR2, OR3 = H('#e67a24'), H('#8f4516'), H('#f0a050')
SKIN, SKIN2 = H('#e8b48a'), H('#c98c62')
MASK, CREAM = H('#15131e'), H('#c9c0aa')
G1, G2, G3, G4 = H('#7fe08a'), H('#3f7a4a'), H('#223029'), H('#0a120e')
M2, M3, M4 = H('#6a6878'), H('#4a4855'), H('#34323f')
RED = H('#e04040')
N = 32


def canvas(): return Image.new('RGBA', (N, N), (0, 0, 0, 0))


def rect(im, x0, y0, x1, y1, c):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1): im.putpixel((x, y), c)


def px(im, pts, c):
    for x, y in pts: im.putpixel((x, y), c)


def rounded(im, x0, y0, x1, y1, c, r=2):
    rect(im, x0, y0, x1, y1, c)
    for i in range(r):
        for j in range(r - i):
            for x, y in ((x0 + j, y0 + i), (x1 - j, y0 + i), (x0 + j, y1 - i), (x1 - j, y1 - i)):
                im.putpixel((x, y), (0, 0, 0, 0))


def outline(im, c=INK):
    src = im.copy()
    for y in range(N):
        for x in range(N):
            if src.getpixel((x, y))[3]: continue
            if any(0 <= x + dx < N and 0 <= y + dy < N and src.getpixel((x + dx, y + dy))[3]
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                im.putpixel((x, y), c)


def figure(ox, oy, tint=lambda k: k, look=0):
    """The partner's head and shoulders on a layer of their own. look: -1 eyes left, +1 right."""
    L = canvas()
    t = tint
    for y in range(oy + 17, N):  # striped jumper, shoulders widening downwards
        w = min(11, 7 + (y - oy - 17) * 2)
        for x in range(ox + 8 - w, ox + 8 + w):
            if 0 <= x < N: L.putpixel((x, y), t(CREAM) if (y - oy) % 4 < 2 else t(NAVY2))
    rect(L, ox + 6, oy + 16, ox + 9, oy + 17, t(SKIN2))  # neck
    rect(L, ox + 4, oy + 0, ox + 11, oy + 0, t(OR)); rect(L, ox + 2, oy + 1, ox + 13, oy + 5, t(OR))  # beanie
    rect(L, ox + 4, oy + 1, ox + 6, oy + 2, t(OR3))
    rect(L, ox + 13, oy + 2, ox + 13, oy + 5, t(OR2)); px(L, [(ox + 12, oy + 4), (ox + 12, oy + 5), (ox + 11, oy + 0)], t(OR2))
    rect(L, ox + 1, oy + 6, ox + 14, oy + 7, t(OR2))
    rect(L, ox + 2, oy + 8, ox + 13, oy + 14, t(SKIN)); rect(L, ox + 4, oy + 15, ox + 11, oy + 15, t(SKIN))  # face
    rect(L, ox + 12, oy + 12, ox + 13, oy + 14, t(SKIN2)); px(L, [(ox + 11, oy + 15)], t(SKIN2))
    rect(L, ox + 1, oy + 9, ox + 14, oy + 11, t(MASK))  # eye mask
    rect(L, ox + 4, oy + 10, ox + 5, oy + 10, t(CREAM)); rect(L, ox + 10, oy + 10, ox + 11, oy + 10, t(CREAM))
    if look:
        for ex in (ox + 4, ox + 10):
            rect(L, ex, oy + 10, ex + 1, oy + 10, t(MASK)); rect(L, ex + look, oy + 10, ex + 1 + look, oy + 10, t(CREAM))
    px(L, [(ox + 8, oy + 12), (ox + 8, oy + 13)], t(SKIN2))  # nose
    rect(L, ox + 6, oy + 14, ox + 9, oy + 14, t(SKIN2))  # mouth
    outline(L, t(INK))
    return L


def face(look=0):
    im = canvas(); rounded(im, 1, 1, 30, 30, NAVY, 3)
    for y in range(3, 29, 4): rect(im, 3, y, 28, y, H('#262d4a'))
    im.alpha_composite(figure(8, 5, look=look))
    tile = canvas(); rounded(tile, 1, 1, 30, 30, NAVY, 3)
    im = Image.composite(im, canvas(), tile.split()[3]); outline(im)
    return im


def monitor(rec=True):
    green = {OR: G1, OR3: H('#c8f5cc'), OR2: G2, SKIN: G2, SKIN2: G3, MASK: G4, CREAM: H('#c8f5cc'), NAVY2: G3, INK: G4}
    im = canvas(); rounded(im, 1, 2, 30, 26, M3, 2)
    rect(im, 3, 4, 28, 22, H('#0f1a14'))
    screen = canvas(); rect(screen, 3, 4, 28, 22, (255, 255, 255, 255))
    im.alpha_composite(Image.composite(figure(8, 5, lambda k: green[k]), canvas(), screen.split()[3]))
    for y in range(5, 23, 2):  # scanlines
        for x in range(3, 29):
            r, g, b, a = im.getpixel((x, y)); im.putpixel((x, y), (r * 4 // 5, g * 4 // 5, b * 4 // 5, a))
    rect(im, 3, 24, 28, 24, M2); px(im, [(25, 24), (27, 24)], G1)
    px(im, [(26, 6)], RED if rec else H('#0f1a14'))
    rect(im, 12, 27, 19, 28, M4); rect(im, 9, 29, 22, 29, M4)
    outline(im)
    return im


def static(shape):
    im = canvas()
    for y in range(N):
        for x in range(N):
            if shape.getpixel((x, y))[3]:
                im.putpixel((x, y), random.choice((G4, G3, G2, H('#9c9484'), H('#dcebe0'))))
    for y in random.sample(range(N), 3): rect(im, 0, y, N - 1, y, H('#dcebe0'))
    m = Image.new('L', (N, N)); m.paste(shape.split()[3])
    return Image.composite(im, canvas(), m)


if __name__ == '__main__':
    random.seed(7)
    face().resize((N * 4, N * 4), Image.NEAREST).save(ROOT / 'icon.png')
    both = canvas(); both.alpha_composite(face()); both.alpha_composite(monitor())
    snow = lambda: [(static(both), 70) for _ in range(3)]
    frames = [(face(), 700), (face(-1), 350), (face(), 150), (face(1), 350), (face(), 500)] + snow()
    frames += [(monitor(True), 400), (monitor(False), 400)] * 2 + [(monitor(True), 300)] + snow()
    # splash card: the mark over the name in the game font, at 1x; splash.gd scales the whole card so
    # the icon and the letters share one pixel size
    import re
    font = Image.open(ROOT / 'art/gallery_test/pixel_font.png').convert('RGBA')
    glyphs = {}
    for line in open(ROOT / 'art/gallery_test/pixel_font.fnt'):
        if line.startswith('char '):
            d = dict((k, int(v)) for k, v in re.findall(r'(\w+)=(-?\d+)', line))
            glyphs[chr(d['id'])] = d
    name = 'THE NIGHT SHIFT'
    tw = sum(glyphs[ch]['xadvance'] for ch in name) - 1
    W = max(N, tw + 1) + 1
    name_y = N + 3
    text = Image.new('RGBA', (W, name_y + 8), (0, 0, 0, 0))
    x = (W - tw) // 2
    for ch in name:
        g = glyphs[ch]
        for gy in range(g['height']):
            for gx in range(g['width']):
                if font.getpixel((g['x'] + gx, g['y'] + gy))[3]:
                    for dx, dy, col in ((1, 1, INK), (0, 0, G1)):
                        text.putpixel((x + g['xoffset'] + gx + dx, name_y + g['yoffset'] + gy + dy), col)
        x += g['xadvance']
    strip = Image.new('RGBA', (W * len(frames), text.height), (0, 0, 0, 0))
    for i, (im, _) in enumerate(frames):
        strip.alpha_composite(text, (i * W, 0))
        strip.alpha_composite(im, (i * W + (W - N) // 2, 0))
    strip.save(ROOT / 'art/logo_frames.png')
    print('frame times (ms), keep splash.gd in step:', [ms for _, ms in frames])
    big = []
    for im, _ in frames:  # GIF transparency is unreliable, so flatten onto a dark grey that sits well on itch
        flat = Image.new('RGBA', (N, N), H('#1b1b1f')); flat.alpha_composite(im)
        big.append(flat.resize((N * 8, N * 8), Image.NEAREST).convert('RGB'))
    big[0].save(ROOT / 'art/the_night_shift_logo.gif', save_all=True, append_images=big[1:],
                duration=[ms for _, ms in frames], loop=0, optimize=False)
    print('icon.png, art/logo_frames.png and art/the_night_shift_logo.gif written')
