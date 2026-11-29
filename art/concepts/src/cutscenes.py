#!/usr/bin/env python3
"""Every cutscene: still 320x180 images with text, in the security room style, nothing rescaled.
The people come from the existing grids (frank_78, protagonista_78, protagonista_roupas).
Writes art/gallery_test/cutscenes/<name>.png with no text, clock, static or guards: cutscene.gd draws those.
Give it a folder and it writes the review sheet there. The first sketch is in intro_esboco.py."""
import random
import sys
from pathlib import Path
from PIL import Image, ImageDraw

import frank_78 as frank
import intro_esboco as base
import protagonist_78 as hero
import protagonist_roupas as roupas
import security_room_320 as room
from font7 import stamp, stamp_c, text_w
from monitor_frame import BAYER, GLASS, GOLD, INK, LED, PAPER, RED, SHELL, WALL, WOOD

base.GAME = True
OUT = frank.ROOT / 'art/gallery_test/cutscenes'
BAG = 18  # room left of the partner for the backpack
PACK = [  # the backpack from the side, its right edge tucked behind the partner's back
    '.....kkk.....',
    '....k...k....',
    '...kkkkkkkk..',
    '..kllllllllk.',
    '.kllllllllllk',
    '.klllllllllLk',
    '.kLlllllllLLk',
    '.kkkkkk9kkkkk',
    '.kLLLLL9LLLLk',
    '.kLLLLLLLLLLk',
    '.kLLLLLLLLLLk',
    'kkkkkkkLLLLLk',
    'klllllkLLLLLk',
    'kLLLLLkLLLLLk',
    'kLLLLLkLLLLLk',
    'kLLLLLkLLLLLk',
    'khhhhhkLLLLhk',
    'kkkkkkkLLLLhk',
    '.kLLLLLLLLLhk',
    '.khhhhhhhhhhk',
    '..khhhhhhhhk.',
    '...kkkkkkkk..',
]
W, H, PANEL, FEET, FLOOR_Y = 320, 180, 138, room.FEET, room.FLOOR_Y
ART = frank.ROOT / 'art/gallery_test'
POLO = roupas.OUTFITS['A']['pal']
SKY = ('#0c1018', '#121a28', '#1a2638', '#24344a')
STONE = ('#1d2230', '#2b3244', '#3c465c', '#525e78')


def dither(d, box, f, cols):
    """Fills `box` with the colours in `cols`, picked by the 0 to 1 that `f(x, y)` gives, dithered, no gradient."""
    x0, y0, x1, y1 = box
    n = len(cols) - 1
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            v = max(0, min(.999, f(x, y))) * n
            c = cols[min(n, int(v) + (v % 1 > (BAYER[y % 4][x % 4] + .5) / 16))]
            if c:
                d.point((x, y), c)


def canvas():
    im = Image.new('RGBA', (W, H), INK)
    return im, ImageDraw.Draw(im)


def figure(rows, pal, flip=False, pad=0):
    rows = ['.' * pad + r for r in rows]
    saved = dict(frank.PAL)
    frank.PAL.update(pal)
    im = Image.new('RGBA', (max(map(len, rows)), len(rows)))
    frank.paint(im, rows, 0, 0)
    frank.PAL.clear()
    frank.PAL.update(saved)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im


def stand(im, who, x, feet=FEET):
    x0, _, x1, _ = who.crop((0, who.height - 8, who.width, who.height)).getbbox()  # shadow under the feet
    cx = x + (x0 + x1) // 2
    ImageDraw.Draw(im).ellipse((cx - 18, feet - 2, cx + 18, feet + 3), SHELL[0])
    im.alpha_composite(who, (x, feet - who.height + 1))


def grid(rows):
    return [list(r.ljust(48, '.')) for r in rows]


def join(rows):
    return [''.join(r).rstrip('.') or '.' for r in rows]


def free_hand(rows):
    """Without Frank's flashlight: the hand stays closed."""
    for y in range(42, 49):
        for x in range(35, 48):
            rows[y][x] = '.'
        if rows[y][34] in 'TD':
            rows[y][35] = 'k'


HAIRS = {'w': 'fff0d8', 'm': '5f4027', 'H': '8a6342'}  # the shine on the bald head and the moustache hairs
# Barry in profile, like the photo on his badge: bald, horseshoe hair behind the ear and a bushy moustache.
BARRY = """
.
..........kkkkkkkkk
.......kkkSSSSSSSSSkkk
.....kkSSSSSSSSSSSSSSSkk
....kSSSSwwwSSSSSSSSSSSSk
...kTSSwwwwSSSSSSSSSSSSSSk
..kTSSSwwSSSSSSSSSSSSSSSSSk
..kTSSSwSSSSSSSSSSSSSSSSSSk
.kTTSSSSSSSSSSSSSSSSSSSSSSSk
.kTTSSSSSSSSSSSSSSSSSSSSSSSk
.khTTSSSSSSSSSSSSSSSSSSSSSSk
khhhTTSSSSSSSSSSSSSSSSSSSSSk
khhhhhTTSSSSSSSSSSSSSSSSSSSk
khhhhhhhTTSSSSSSSSSSSSSSSSSk
khhhhhhhhhTSSSSSSSSSSSSSSSSk
khhhhhhhhhhSSSSSSShhhhhSSSSk
khhhhhkkkkhSSSSSSSSSSSSSSSSk
khhhhkTSSSkTSSSSSsskkssSSSSk
khhhhkSDDTkTSSSSSsskkssSSSSTTk
khhhhkSTDTkTSSSSSsskkssSSSSTTk
.khhhkTSDTkTSSSSSSSSSSSSSTTTTTTk
.khhhhkTTkDTSSSSSSDDDDSSSTTTTTTk
..khhhhkkDDTTSSSSSSSSSHHHmmmk
..kDhhDDDDTTSSSSSSSSHHmmmHmmmk
...kDDDDTTTSSSSSSSHHmmHmmmHmmmk
...kDDDTTTSSSSSSSHmmmHmmhmmhmmk
....kDDTTSSSSSSSmmhhmmhhmhhhhk
....kDDTTTSSSSSShhSSSSzzzzTSk
.....kkDDTTTSSSSSSSSTTTTTSkk
.......kkDDDTTTTTTTTTTDDkk
""".split()


def asleep(rows):
    """Eye shut: the lid and the lash line, curving down."""
    rows = grid(rows)
    for y in range(17, 21):
        for x in range(17, 23):
            rows[y][x] = 'T' if y == 17 else 'S'
    for x, y in ((17, 18), (18, 19), (19, 19), (20, 19), (21, 19), (22, 18)):
        rows[y][x] = 'k'
    return join(rows)


def barry_seated():
    rows = ['.'] * 30 + hero.CHEST + hero.LAP + hero.SHIN + hero.SHOE
    rows = roupas.overlay(rows, roupas.MARKS['lanyard'])
    for y in range(30, 37):  # the polo actually worn: no stripes underneath
        rows[y] = rows[y].replace('w', '2').replace('n', '3')
    im = Image.new('RGBA', (56, 96))
    hero.chair(ImageDraw.Draw(im), 9, 90)
    im.alpha_composite(figure(rows, POLO), (9, 90 - len(rows) + 1))
    im.alpha_composite(figure(asleep(BARRY), HAIRS), (11, 90 - len(rows) + 3))  # head dropped forward
    return im


def barry_standing():
    """Untied, in his undershirt."""
    rows = grid(BARRY + frank.FRANK[30:])
    free_hand(rows)
    return figure(join(rows), {**HAIRS, '1': 'f5f1e6', '2': 'd8d0bd', '3': 'b0a68f', '7': POLO['7'], '8': POLO['8'], 'a': POLO['a']})


def cut_rope(d, x):
    for k in range(6):
        d.rectangle((x + k * 3, 133 + k % 2, x + 2 + k * 3, 134 + k % 2), '#d9c79a')


def hero_polo(flip=False, pockets=False):
    rows = grid(roupas.overlay(roupas.HEAD + hero.FACE + frank.FRANK[30:], {} if pockets else roupas.MARKS['lanyard']))
    free_hand(rows)
    if pockets:  # pocket turned inside out
        for y, a, b in ((47, 10, 15), (48, 9, 15), (49, 9, 15), (50, 9, 14), (51, 10, 14), (52, 11, 13)):
            for x in range(a, b + 1):
                rows[y][x] = 'k' if x in (a, b) or y == 52 else 'w'
    return figure(join(rows), POLO, flip)


def partner(flip=False, frame=True, gear=True):
    """The partner at 78 px, with the colours and backpack of the game sprite (thief_48.png)."""
    rows = grid(roupas.HEAD + hero.FACE + frank.FRANK[30:])
    free_hand(rows)
    for y in range(0, 14):
        for x, c in enumerate(rows[y]):
            if c == '.' or c == 'k':
                continue
            rows[y][x] = ('G' if x < 17 else 'g') if y < 10 else ('r' if x % 3 else 'R')
    for y in range(14, 24):  # brown hair and eyebrow
        for x, c in enumerate(rows[y]):
            if c in 'oO':
                rows[y][x] = 'h'
    for y in range(17, 23) if gear else ():
        for x in range(1 if y in (19, 20) else 12, 27):
            if rows[y][x] not in 's.' and not (rows[y][x] == 'k' and 18 <= y <= 21):
                rows[y][x] = 'M'
    for y in range(31, 46):
        for x, c in enumerate(rows[y]):
            if c in '123':
                rows[y][x] = ('w' if c != '3' else 'e') if y // 2 % 2 else 'n'
    for y in (43, 44):  # belt buckle
        for x in (17, 18, 19):
            rows[y][x] = '9'
    for y in range(67, 74):  # white sneakers
        for x, c in enumerate(rows[y]):
            rows[y][x] = {'5': 'E', '6': 'e', '4': 'B'}.get(c, c)
    for y in range(40, 51) if gear else ():  # gloves
        for x in range(24, 36):
            if rows[y][x] in 'TD':
                rows[y][x] = 'u' if rows[y][x] == 'T' else 'U'
    pad = BAG if gear else 10
    rows = [['.'] * pad + r for r in rows]
    if gear:
        # Side view, so the strap is only seen where the arm doesn't cover it: over the shoulder and down the
        # front of the chest, then again coming out under the arm back to the bottom of the pack.
        strap = [(1, 35), (2, 34), (3, 34), (4, 33), (5, 33), (6, 32), (7, 32), (10, 31), (11, 31), (12, 31),
                 (13, 31), (14, 31), (15, 31), (20, 32), (21, 33), (22, 33), (23, 34), (24, 35), (25, 35),
                 (1, 41), (2, 41), (3, 41), (4, 40), (5, 40), (6, 40), (7, 39), (8, 39), (9, 38), (10, 38)]
        for x, y in strap:
            for yy in (y, y + 1):
                if rows[yy][pad + x] not in '.k':
                    rows[yy][pad + x] = 'L' if yy == y else 'h'
        top = 28
        if frame:  # the stolen painting sticks out of the top of the pack
            for y in range(23, 31):
                for x in range(pad - 9, pad):
                    edge = y == 23 or x in (pad - 9, pad - 1)
                    rows[y][x] = 'k' if edge else 'f' if y == 24 or x in (pad - 8, pad - 2) else 'v'
        for dy, line in enumerate(PACK[0 if not frame else 2:], 0 if not frame else 2):
            for dx, c in enumerate(line):
                x, y = pad - 10 + dx, top + dy
                if c != '.' and (rows[y][x] == '.' or rows[y][x] in 'fv' and dy >= 2):
                    rows[y][x] = c
    return figure(join(rows), {'G': 'e67a24', 'g': 'c4611c', 'r': 'ffa24a', 'R': '8f4516', 'M': '1d1a26', 'e': 'c9c0aa', 'E': 'efe7d0',
                               'B': '5b4030', 'u': '7f7d9c', 'U': '5b5a75', 'l': '8a5a30', 'L': '573820', 'f': 'd9ab3e', 'i': 'a67c28',
                               'v': '8fb0c0', '7': '5364a0', '8': '3d4769', 'a': '28315a'}, flip)


# Intro.

def night_sky(d, y1, stars=60, seed=2):
    dither(d, (0, 0, W - 1, y1), lambda x, y: y / y1 * .9, SKY)
    rng = random.Random(seed)
    for _ in range(stars):
        d.point((rng.randrange(W), rng.randrange(y1 * 2 // 3)), PAPER[rng.randint(0, 3)])


def moon(d, cx, cy, r):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), PAPER[3])
    for x, y, q in ((-4, -3, 2), (3, 2, 3), (-2, 5, 1), (5, -5, 1)):
        d.ellipse((cx + x - q, cy + y - q, cx + x + q, cy + y + q), PAPER[2])


def tiny(d, x, y, hat, shirt, legs):
    """A person seen from far away, drawn at this size from the start."""
    d.rectangle((x, y, x + 4, y + 4), '#e8b48a')
    d.rectangle((x - 1, y - 1, x + 5, y + 1), hat)
    d.rectangle((x - 1, y + 5, x + 5, y + 11), shirt)
    for k in (6, 8, 10):
        d.line((x - 1, y + k, x + 5, y + k), PAPER[3])
    d.rectangle((x, y + 12, x + 1, y + 18), legs)
    d.rectangle((x + 3, y + 12, x + 4, y + 18), legs)


def facade():
    im, d = canvas()
    night_sky(d, 112)
    moon(d, 284, 24, 13)
    for x0, x1, h in ((0, 34, 84), (36, 60, 74), (292, 320, 80), (268, 290, 90)):  # the city in the background
        d.rectangle((x0, h, x1, 112), SKY[0])
        for y in range(h + 4, 110, 7):
            for x in range(x0 + 3, x1 - 2, 6):
                if (x * 7 + y * 3) % 11 == 0:
                    d.rectangle((x, y, x + 1, y + 2), '#8a6f3e')
    x0, x1 = 52, 268
    room.box(d, x0, 58, x1, 118, STONE[1])  # body
    for y in range(64, 118, 9):
        d.line((x0 + 1, y, x1 - 1, y), STONE[0])
    cx = 160
    d.polygon([(cx - 78, 42), (cx + 78, 42), (cx, 14)], STONE[2], INK)  # pediment
    d.polygon([(cx - 62, 39), (cx + 62, 39), (cx, 18)], STONE[1])
    d.ellipse((cx - 7, 25, cx + 7, 38), STONE[3], INK)
    d.line((cx, 32, cx, 36), INK)  # half past one
    d.line((cx, 32, cx + 2, 29), INK)
    room.box(d, cx - 78, 42, cx + 78, 56, STONE[2])
    d.line((cx - 77, 43, cx + 77, 43), STONE[3])
    stamp_c(d, cx - 78, cx + 78, 46, 'THE MUSEUM', PAPER[3])
    d.rectangle((cx - 70, 57, cx + 70, 112), STONE[0])
    room.box(d, cx - 13, 74, cx + 13, 112, WOOD[1])  # closed door
    d.line((cx, 75, cx, 111), INK)
    for px in (cx - 8, cx + 5):
        room.box(d, px, 79, px + 4, 92, WOOD[2])
    for px in (-70, -43, 30, 57):  # columns
        d.rectangle((cx + px, 57, cx + px + 13, 111), INK)
        d.rectangle((cx + px + 1, 57, cx + px + 12, 111), STONE[2])
        for k in (3, 4, 10, 11):
            d.line((cx + px + k, 60, cx + px + k, 108), STONE[3] if k < 5 else STONE[1])
        room.box(d, cx + px - 2, 56, cx + px + 15, 60, STONE[3])
        room.box(d, cx + px - 2, 108, cx + px + 15, 112, STONE[3])
    for i in range(4):  # steps
        d.rectangle((cx - 78 - i * 5, 112 + i * 4, cx + 78 + i * 5, 115 + i * 4), STONE[3 - (i > 1)])
        d.line((cx - 78 - i * 5, 112 + i * 4, cx + 78 + i * 5, 112 + i * 4), INK)
    for wx, lit in ((58, 1), (72, 0), (240, 0), (254, 0)):  # only the security room has its light on
        room.box(d, wx, 78, wx + 8, 94, '#5f9a68' if lit else SKY[0])
        d.line((wx + 4, 79, wx + 4, 93), INK)
        d.line((wx + 1, 86, wx + 7, 86), INK)
    d.rectangle((0, 124, W, PANEL), '#161a22')  # pavement
    d.rectangle((cx - 93, 124, cx + 93, 127), STONE[2])
    d.line((0, 128, W, 128), INK)
    d.line((0, 129, W, 129), STONE[1])
    d.rectangle((18, 66, 30, 70), INK)
    d.rectangle((20, 69, 28, 71), '#ffe9a8')
    dither(d, (2, 72, 48, 136), lambda x, y: max(0, (1 - abs(x - 24) / max(1, (y - 66) * .36))) * .55, (None, '#6a5f3a'))
    room.box(d, 22, 71, 26, 134, SHELL[3])  # lamp post
    room.box(d, 20, 131, 28, 134, SHELL[3])
    tiny(d, 8, 116, '#e67a24', '#2a3260', '#5364a0')
    tiny(d, 37, 116, '#b4532a', '#2a3260', SHELL[4])
    return im


def plan():
    im, d = canvas()
    d.rectangle((0, 0, W, PANEL), WOOD[2])  # table top
    for y in range(0, PANEL, 23):
        d.line((0, y, W, y), WOOD[1])
        for x in range((y * 5) % 47, W, 61):
            d.line((x, y + 7, x + 17, y + 7), WOOD[3])
            d.line((x + 9, y + 14, x + 38, y + 14), WOOD[1])
    bx0, by0, bx1, by1 = 12, 10, 196, 128
    d.rectangle((bx0 + 3, by0 + 3, bx1 + 3, by1 + 3), WOOD[0])
    room.box(d, bx0, by0, bx1, by1, '#2c4560')
    for x in range(bx0 + 8, bx1, 8):
        d.line((x, by0 + 1, x, by1 - 1), '#31506e')
    for y in range(by0 + 8, by1, 8):
        d.line((bx0 + 1, y, bx1 - 1, y), '#31506e')
    stamp(d, bx0 + 8, by0 + 6, 'THE PLAN', PAPER[3])
    rooms = [(0, 1), (1, 1), (1, 2), (2, 0), (2, 1), (2, 2), (2, 3), (3, 1), (3, 2), (3, 3), (3, 4), (4, 1), (4, 2), (5, 2)]
    links = (((2, 0), (2, 1)), ((0, 1), (1, 1)), ((1, 1), (2, 1)), ((1, 1), (1, 2)), ((2, 1), (3, 1)), ((3, 1), (4, 1)), ((3, 1), (3, 2)),
             ((1, 2), (2, 2)), ((2, 2), (3, 2)), ((2, 2), (2, 3)), ((3, 2), (4, 2)), ((3, 2), (3, 3)), ((4, 2), (5, 2)), ((2, 3), (3, 3)), ((3, 3), (3, 4)))

    def mid(r):
        return bx0 + 22 + r[0] * 28, by0 + 24 + r[1] * 20
    for a, b in links:
        d.line((*mid(a), *mid(b)), '#6f93b5', 5)
    d.line((*mid((3, 4)), *mid((4, 4))), '#6f93b5', 5)
    for r in rooms + [(4, 4)]:  # the 14 rooms and the security room, next to the Lobby
        x, y = mid(r)
        d.rectangle((x - 11, y - 7, x + 11, y + 7), '#6f93b5')
        d.rectangle((x - 10, y - 6, x + 10, y + 6), '#3d5f80')
    route = [(0, 1), (1, 1), (2, 1), (3, 1), (3, 2), (4, 2), (5, 2)]
    for a, b in zip(route, route[1:]):  # in red pencil, dashed
        (xa, ya), (xb, yb) = mid(a), mid(b)
        n = max(abs(xb - xa), abs(yb - ya))
        for k in range(n + 1):
            if k % 6 < 4:
                x, y = xa + (xb - xa) * k // n, ya + (yb - ya) * k // n
                d.rectangle((x, y, x + 1, y + 1), RED)
    for r, txt in (((0, 1), 'IN'), ((5, 2), 'OUT'), ((4, 4), 'YOU')):
        x, y = mid(r)
        d.rectangle((x - 10, y - 6, x + 10, y + 6), RED if txt != 'YOU' else '#2f7f6b')
        stamp_c(d, x - 10, x + 10, y - 3, txt, PAPER[3])
    for i, (name, x, y) in enumerate((('golden_duck', 214, 8), ('ming_vase', 262, 14), ('cat_mummy', 224, 70))):  # possible targets
        pic = Image.open(ART / f'piece_{name}.png').convert('RGBA')
        d.rectangle((x + 2, y + 2, x + 44, y + 58), WOOD[0])
        room.box(d, x, y, x + 42, y + 56, PAPER[3])
        room.box(d, x + 3, y + 3, x + 39, y + 50, STONE[1])
        im.alpha_composite(pic, (x + 5, y + 50 - pic.height))
        d.rectangle((x + 18, y - 3, x + 24, y + 3), '#a8984c')
    room.box(d, 280, 80, 309, 124, PAPER[2])  # the notepad
    for k, y in enumerate(range(88, 120, 6)):
        d.line((285, y, 303 - k % 3 * 4, y), PAPER[0])
    d.line((285, 88, 303, 88), RED)
    d.polygon([(204, 132), (206, 130), (218, 98), (214, 97)], RED, INK)  # the red pencil for the route
    d.polygon([(204, 132), (208, 124), (205, 122)], '#e8c79a', INK)
    d.rectangle((204, 130, 205, 132), RED)
    return im


def sleeping():
    im = base.scene('01:38')
    d = ImageDraw.Draw(im)
    d.rectangle((7, 30, 47, FLOOR_Y - 1), INK)  # the door open: the corridor in the dark
    d.rectangle((8, 31, 46, FLOOR_Y - 1), '#0c1018')
    dither(d, (8, 31, 46, FLOOR_Y - 1), lambda x, y: (y - 31) / 120, ('#0c1018', '#1a2638'))
    room.box(d, 2, 29, 8, FLOOR_Y + 3, SHELL[3])
    d.ellipse((155, FEET - 2, 209, FEET + 3), SHELL[0])
    im.alpha_composite(barry_seated(), (156, FEET - 90))
    base.headset(d, 301, 85)
    # his feet aren't in the locker yet: whole door
    d.rectangle((56, FLOOR_Y - 19, 70, FLOOR_Y - 2), SHELL[2])
    d.line((55, FLOOR_Y - 19, 55, FLOOR_Y - 2), SHELL[3])
    who = base.standing()
    stand(im, who, 22)
    for x, y, s in ((196, 52, 0), (206, 44, 1), (218, 34, 1)):
        for k, row in enumerate(('#####', '...#.', '..#..', '.#...', '#####') if s else ('####', '..#.', '.#..', '####')):
            for i, c in enumerate(row):
                if c == '#':
                    d.point((x + i, y + k), PAPER[3])
    return im


def storage():
    im, d = canvas()
    d.rectangle((0, 0, W, FLOOR_Y), WALL[1])
    for y in range(0, FLOOR_Y, 10):  # brick wall, nearly dark
        d.line((0, y, W, y), WALL[0])
        for x in range((y // 10 % 2) * 11, W, 22):
            d.line((x, y, x, y + 10), WALL[0])
    dither(d, (90, 22, 255, FLOOR_Y + 14), lambda x, y: .6 * max(0, 1 - abs(x - (196 - (y - 22) * .28)) / (18 + (y - 22) * .25)), (None, '#2a3c52', '#3a536e'))
    room.box(d, 168, 3, 224, 21, SKY[3])  # the high window, left half open
    d.rectangle((169, 4, 195, 20), SKY[0])
    room.box(d, 163, 2, 168, 24, SKY[3])
    d.ellipse((204, 6, 212, 14), PAPER[3])
    for x, y in ((175, 8), (184, 15), (190, 6), (219, 16)):
        d.point((x, y), PAPER[2])
    d.line((196, 4, 196, 20), INK)
    d.rectangle((0, FLOOR_Y, W, PANEL), SHELL[1])
    d.line((0, FLOOR_Y, W, FLOOR_Y), INK)
    dither(d, (110, FLOOR_Y + 1, 230, PANEL), lambda x, y: .9 * max(0, 1 - abs(x - 168) / 52), (None, '#34465a'))
    for x, y, w, h in ((8, 79, 44, 40), (54, 91, 34, 28), (16, 47, 34, 32), (266, 69, 46, 50), (272, 37, 32, 32), (236, 95, 28, 24)):  # crates
        room.box(d, x, y, x + w, y + h - 1, WOOD[2])
        d.line((x + 1, y + 1, x + w - 1, y + 1), WOOD[3])
        for k in range(y + 8, y + h - 2, 8):
            d.line((x + 1, k, x + w - 1, k), WOOD[1])
        d.rectangle((x + 4, y + 1, x + 6, y + h - 2), WOOD[1])
        d.rectangle((x + w - 6, y + 1, x + w - 4, y + h - 2), WOOD[1])
    for x, y, txt in ((8, 93, 'FRAGILE'), (268, 84, 'FRAGILE')):
        w = text_w(txt)
        d.rectangle((x + 1 + (0), y, x + w + 4, y + 10), PAPER[2])
        stamp(d, x + 3, y + 2, txt, RED)
    for y in range(21, 98):  # the rope
        d.point((190, y), '#d9c79a' if y % 3 else '#8f7d55')
        d.point((191, y), '#8f7d55' if y % 3 else '#d9c79a')
    d.rectangle((189, 97, 192, 101), '#d9c79a')
    room.box(d, 187, 18, 194, 22, SHELL[4])  # the hook on the sill
    d.line((190, 19, 190, 22), '#d9c79a')
    stand(im, partner(frame=False), 130)
    return im


# Endings.

def van():
    im, d = canvas()
    night_sky(d, FLOOR_Y, 30, 5)
    moon(d, 22, 18, 9)
    d.rectangle((56, 10, W, FLOOR_Y), STONE[1])  # back of the museum
    d.rectangle((54, 8, W, 12), INK)
    d.rectangle((55, 9, W, 11), STONE[3])
    for y in range(20, FLOOR_Y, 9):
        d.line((56, y, W, y), STONE[0])
        for x in range(56 + (y % 2) * 9, W, 18):
            d.line((x, y, x, y + 9), STONE[0])
    room.box(d, 222, 34, 306, FLOOR_Y, INK)  # the dock, open and lit
    d.rectangle((225, 37, 303, FLOOR_Y), '#8a6f3e')
    dither(d, (225, 37, 303, FLOOR_Y), lambda x, y: (y - 37) / 100, ('#a58648', '#6a4f2a'))
    for y in range(37, 52, 4):
        d.rectangle((225, y, 303, y + 2), SHELL[3])
        d.line((225, y + 3, 303, y + 3), SHELL[1])
    room.box(d, 226, 18, 302, 31, '#2c4560')
    stamp_c(d, 226, 302, 21, 'LOADING DOCK', PAPER[3])
    d.rectangle((0, FLOOR_Y, W, PANEL), '#161a22')
    d.line((0, FLOOR_Y, W, FLOOR_Y), INK)
    dither(d, (190, FLOOR_Y + 1, 319, PANEL), lambda x, y: .8 * max(0, 1 - abs(x - 262) / 70), (None, '#5a4a2c'))
    body, dark, light = '#8f8a72', '#6f6a58', '#c4bea2'  # van facing left, at the people's scale
    d.ellipse((2, 127, 206, 137), INK)  # shadow
    d.polygon([(64, 26), (198, 26), (200, 28), (200, 122), (4, 122), (4, 94), (12, 84), (40, 77), (60, 28)], body, INK)
    d.line((65, 27, 198, 27), light)
    d.line((14, 85, 41, 78), light)
    d.rectangle((5, 111, 199, 121), dark)
    d.line((5, 110, 199, 110), INK)
    d.rectangle((1, 112, 8, 120), SHELL[3], INK)  # bumper
    glass = [(62, 32), (100, 32), (100, 73), (45, 73)]
    d.polygon(glass, SKY[2], INK)
    mask = Image.new('L', (W, H), 0)
    ImageDraw.Draw(mask).polygon([(63, 33), (99, 33), (99, 72), (46, 72)], 255)
    cab = Image.new('RGBA', (W, H))  # the protagonist at the wheel: whole head and shoulders inside the window
    c = ImageDraw.Draw(cab)
    c.rectangle((92, 48, 98, 73), SHELL[2], INK)  # headrest
    who = hero_polo(True)
    cab.alpha_composite(who, (90 - who.width, 37))
    c.polygon([(50, 73), (54, 61), (57, 61), (53, 73)], SHELL[4], INK)  # steering wheel, side-on
    im.paste(cab, (0, 0), Image.composite(cab.getchannel('A'), Image.new('L', (W, H), 0), mask))
    for k in range(9):  # window reflection behind the head
        d.point((94 + k // 3, 44 - k), SKY[3])
        d.point((96 + k // 3, 46 - k), SKY[3])
    d.line((104, 27, 104, 109), INK)  # door
    d.line((43, 79, 43, 109), INK)
    room.box(d, 93, 82, 100, 85, SHELL[3])
    room.box(d, 34, 64, 40, 74, SHELL[3])  # mirror
    d.rectangle((4, 96, 10, 103), '#ffe9a8', INK)
    d.rectangle((196, 90, 200, 104), RED, INK)
    stamp_c(d, 105, 199, 52, 'DEFINITELY', RED)
    stamp_c(d, 105, 199, 64, 'JUST FLOWERS', RED)
    for fx in (128, 152, 176):  # the flowers
        d.line((fx, 90, fx, 100), '#3e6a56')
        for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
            d.rectangle((fx + ox - 1, 87 + oy - 1, fx + ox + 1, 87 + oy + 1), '#b48fd0')
        d.rectangle((fx - 1, 86, fx + 1, 88), GOLD)
    for wx in (40, 164):  # wheels, with the dark arch above
        d.ellipse((wx - 18, 102, wx + 18, 138), INK)
        d.ellipse((wx - 12, 109, wx + 12, 133), SHELL[2])
        d.ellipse((wx - 5, 116, wx + 5, 126), SHELL[4])
    stand(im, partner(flip=True), 228, 133)
    return im


def found():
    """06:00: the locker open. Frank (drawn by the game) finds Barry."""
    im = base.scene('06:00')
    d = ImageDraw.Draw(im)
    d.rectangle((55, FLOOR_Y - 70, 71, FLOOR_Y - 2), INK)  # locker 1 open and empty
    d.line((58, FLOOR_Y - 60, 68, FLOOR_Y - 60), SHELL[3])
    room.box(d, 48, FLOOR_Y - 71, 54, FLOOR_Y + 2, SHELL[3])
    c = Image.new('RGBA', (56, 96))
    hero.chair(ImageDraw.Draw(c), 9, 90)
    d.ellipse((190, FEET - 2, 226, FEET + 3), SHELL[0])
    im.alpha_composite(c, (190, FEET - 90))
    base.headset(d, 301, 85)
    stand(im, barry_standing().transpose(Image.FLIP_LEFT_RIGHT), 128)
    d.ellipse((62, FEET - 2, 98, FEET + 3), SHELL[0])  # Frank's shadow
    cut_rope(d, 108)
    return im


def newspaper():
    """The morning paper: the game adds the pieces' photos and their titles."""
    im, d = canvas()
    d.rectangle((0, 0, W, PANEL), WOOD[2])
    for y in range(0, PANEL, 23):
        d.line((0, y, W, y), WOOD[1])
    x0, y0, x1, y1 = 26, 6, 294, PANEL
    d.rectangle((x0 + 4, y0 + 4, x1 + 4, y1), WOOD[0])
    room.box(d, x0, y0, x1, y1 + 2, PAPER[3])
    stamp_c(d, x0, x1, y0 + 6, 'T H E   M O R N I N G   S H I F T', INK)
    d.line((x0 + 8, y0 + 17, x1 - 8, y0 + 17), INK)
    d.line((x0 + 8, y0 + 19, x1 - 8, y0 + 19), INK)
    stamp_c(d, x0, x1, y0 + 24, 'MUSEUM ROBBED BY FAKE NIGHT WATCH', RED)
    d.line((x0 + 8, y0 + 35, x1 - 8, y0 + 35), PAPER[1])
    for cx in (34, 242):  # text columns
        for k, y in enumerate(range(48, 132, 5)):
            d.line((cx, y, cx + 43 - (9 if k % 5 == 4 else k % 2 * 2), y), PAPER[1])
    d.line((84, 112, 235, 112), PAPER[1])
    for k, y in enumerate(range(118, 134, 5)):
        d.line((84, y, 235 - k * 11, y), PAPER[1])
    return im


def alarm():
    """The room the moment it all goes wrong: the game adds the guard (or Barry)."""
    im = base.scene('02:00')
    d = ImageDraw.Draw(im)
    room.box(d, 150, 4, 166, 12, SHELL[2])  # the alarm light on the ceiling
    d.ellipse((152, 8, 164, 18), RED, INK)
    d.point((156, 11), '#ffb0a0')
    dither(d, (60, 8, 256, FLOOR_Y - 1), lambda x, y: .5 * max(0, 1 - ((x - 158) ** 2 / 9000 + (y - 14) ** 2 / 6500) ** .5), (None, '#6a2228'))
    d.ellipse((66, FEET - 2, 102, FEET + 3), SHELL[0])
    d.ellipse((148, FEET - 2, 204, FEET + 3), SHELL[0])
    im.alpha_composite(Image.open(ART / 'sr_hero.png').convert('RGBA'), (room.HERO_X, FEET - 90))
    return im


def barry_out():
    """Same scene for when it was Barry who got out of the locker."""
    im = alarm()
    d = ImageDraw.Draw(im)
    d.rectangle((55, FLOOR_Y - 70, 71, FLOOR_Y - 2), INK)
    d.line((58, FLOOR_Y - 60, 68, FLOOR_Y - 60), SHELL[3])
    room.box(d, 48, FLOOR_Y - 71, 54, FLOOR_Y + 2, SHELL[3])
    im.alpha_composite(barry_standing(), (74, FEET - 74))
    cut_rope(d, 52)
    return im


def mugshots():
    im, d = canvas()
    d.rectangle((0, 0, W, PANEL), '#8f8a72')
    for i, y in enumerate(range(10, PANEL, 16)):  # the height chart
        d.line((0, y, W, y), '#6f6a58')
        d.line((0, y + 8, W, y + 8), '#7f7a66')
        stamp(d, 6, y - 9, str(20 - i) + '0', INK)
        stamp(d, W - 6 - text_w('190'), y - 9, str(20 - i) + '0', INK)
    dither(d, (28, 0, W - 29, PANEL), lambda x, y: .55 * max(0, 1 - ((x - 160) ** 2 / 14000 + (y - 60) ** 2 / 7000) ** .5), (None, '#aaa48a'))
    d.line((160, 0, 160, PANEL), INK)
    for who, x, num in ((hero_polo(), 62, 'NS-0147'), (partner(gear=False), 202, 'NS-0148')):
        im.alpha_composite(who, (x, 56))
        cx = x + (22 if num.endswith('7') else 26)
        room.box(d, cx - 27, 98, cx + 27, 120, SHELL[1])  # at hand height
        stamp_c(d, cx - 27, cx + 27, 101, 'CITY P.D.', PAPER[3])
        stamp_c(d, cx - 27, cx + 27, 110, num, GOLD)
    d.rectangle((0, 130, W, PANEL), '#6f6a58')
    return im


def caught():
    """The partner at the end of the flashlight beam, in a museum room seen from the side."""
    im, d = canvas()
    d.rectangle((0, 0, W, FLOOR_Y), '#1c3a38')
    for y in range(2, 100, 8):  # the Great Gallery's teal wallpaper
        for x in range((y // 8 % 2) * 6, W, 12):
            d.rectangle((x, y, x + 1, y + 1), '#24484a')
    d.rectangle((0, 92, W, FLOOR_Y), WOOD[1])
    d.line((0, 92, W, 92), WOOD[3])
    for x in range(4, W, 30):
        room.box(d, x, 97, x + 24, 114, WOOD[2], WOOD[0])
    d.rectangle((0, FLOOR_Y, W, PANEL), '#5a1f26')  # runner
    d.line((0, FLOOR_Y, W, FLOOR_Y), INK)
    d.line((0, FLOOR_Y + 2, W, FLOOR_Y + 2), '#a67c28')
    d.line((0, PANEL - 3, W, PANEL - 3), '#a67c28')
    for x, w, h, col in ((20, 46, 36, '#43558f'), (126, 60, 44, '#6b4424'), (252, 46, 36, '#2f7f6b')):  # paintings
        room.box(d, x, 22, x + w, 22 + h, GOLD)
        room.box(d, x + 4, 26, x + w - 4, 18 + h, col)
        d.line((x + 1, 23, x + w - 1, 23), '#f4dc80')
    d.rectangle((136, 34, 176, 48), '#8a5a30')
    d.ellipse((164, 32, 172, 40), '#d9ab3e')
    d.polygon([(130, 61), (148, 40), (166, 61)], '#3e6a56')
    d.polygon([(152, 61), (168, 46), (181, 61)], '#2f5a48')
    d.rectangle((24, 44, 62, 54), '#2c3a6b')  # a boat
    d.polygon([(43, 30), (43, 42), (33, 42)], '#e9e2cf')
    d.polygon([(45, 33), (45, 42), (52, 42)], '#c9c0aa')
    d.polygon([(32, 44), (54, 44), (50, 48), (36, 48)], '#6b4424')
    d.rectangle((256, 48, 294, 54), '#6b4424')  # a vase of flowers
    d.polygon([(269, 40), (281, 40), (279, 51), (271, 51)], '#c9c0aa')
    for fx, fy, col in ((268, 35, RED), (275, 31, GOLD), (282, 35, '#b48fd0')):
        d.line((275, 40, fx, fy), '#274f3a')
        d.ellipse((fx - 3, fy - 3, fx + 3, fy + 3), col)
    dither(d, (0, 0, W - 1, PANEL), lambda x, y: .35, (None, INK))  # the night
    cone = lambda x, y: max(0, 1 - (x - 104) / 260) * max(0, 1 - abs(y - 102 + (x - 104) * .1) / (3 + (x - 104) * .28))
    dither(d, (104, 20, W - 1, PANEL), cone, (None, '#8f7f46', '#d8c070'))
    d.ellipse((55, FEET - 2, 93, FEET + 3), INK)
    stand(im, partner(flip=True), 206)
    for y0, h in ((40, 8), (50, 2)):  # the jump scare
        room.box(d, 232, y0, 235, y0 + h + 1, '#ffe9a8')
    return im


def leaving():
    im = base.scene('02:00')
    d = ImageDraw.Draw(im)
    d.rectangle((7, 30, 47, FLOOR_Y - 1), INK)
    dither(d, (8, 31, 46, FLOOR_Y - 1), lambda x, y: (y - 31) / 120, ('#0c1018', '#1a2638'))
    room.box(d, 2, 29, 8, FLOOR_Y + 3, SHELL[3])
    c = Image.new('RGBA', (56, 96))
    hero.chair(ImageDraw.Draw(c), 9, 90)
    d.ellipse((190, FEET - 2, 226, FEET + 3), SHELL[0])
    im.alpha_composite(c, (190, FEET - 90))
    base.headset(d, 301, 85)
    stand(im, hero_polo(True), 14)
    return im


def bus_stop():
    im, d = canvas()
    dither(d, (0, 0, W - 1, 112), lambda x, y: y / 112, ('#24344a', '#43506e', '#8a6470', '#c98a5e', '#e8b46a'))
    rng = random.Random(4)
    for x0, x1, h in ((0, 40, 70), (42, 66, 84), (120, 170, 78), (172, 204, 60), (206, 236, 88), (238, 320, 74)):
        d.rectangle((x0, h, x1, 112), '#2c2a3c')
        for y in range(h + 4, 106, 8):
            for x in range(x0 + 4, x1 - 4, 7):
                d.rectangle((x, y, x + 2, y + 3), '#8a6f5e' if rng.random() < .25 else '#232130')
    d.rectangle((0, 110, W, PANEL), '#34323f')
    d.line((0, 110, W, 110), INK)
    d.line((0, 111, W, 111), SHELL[4])
    for x in range(22, W, 48):  # pavement slabs
        d.line((x, 112, x, 132), SHELL[1])
    d.rectangle((0, 133, W, 134), SHELL[4])  # kerb and road
    d.rectangle((0, 135, W, PANEL), '#1b171f')
    d.rectangle((68, 22, 70, 128), INK)  # bus stop
    room.box(d, 56, 22, 82, 40, '#2c4560')
    stamp_c(d, 56, 82, 28, 'BUS', PAPER[3])
    room.box(d, 60, 48, 78, 66, PAPER[2])
    for y in range(52, 64, 3):
        d.line((62, y, 76, y), PAPER[0])
    for y in (92, 98):  # bench
        room.box(d, 196, y - 10, 280, y - 7, WOOD[3])
    room.box(d, 192, 108, 284, 112, WOOD[4])
    for x in (200, 272):
        d.rectangle((x, 82, x + 3, 126), INK)
    stand(im, hero_polo(True, pockets=True), 116, 130)
    return im


def intro(n):
    return lambda: (base.one, base.two, base.three)[n]()


SCENES = {'intro_museum': facade, 'intro_plan': plan, 'intro_asleep': sleeping, 'intro_locker': intro(0), 'intro_badge': intro(1),
          'intro_storage': storage, 'intro_desk': intro(2), 'win_van': van, 'win_found': found, 'win_paper': newspaper,
          'busted_alarm': alarm, 'busted_barry': barry_out, 'busted_mugshots': mugshots,
          'empty_caught': caught, 'empty_leaving': leaving, 'empty_bus': bus_stop}

if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    done = {}
    for name, f in SCENES.items():
        im = done[name] = f().convert('RGBA')
        d = ImageDraw.Draw(im)  # the text panel, same in all of them
        d.rectangle((0, PANEL, W, H), SHELL[0])
        d.line((0, PANEL, W, PANEL), INK)
        d.line((0, PANEL + 1, W, PANEL + 1), SHELL[3])
        assert im.size == (W, H), name
        im.convert('RGB').save(OUT / f'{name}.png')
    if len(sys.argv) > 1:
        names = list(done)
        for part in range(0, len(names), 6):
            sheet = Image.new('RGB', (W * 4 + 8, (PANEL * 2 + 8) * 3), INK)
            for i, n in enumerate(names[part:part + 6]):
                sheet.paste(done[n].convert('RGB').crop((0, 0, W, PANEL)).resize((W * 2, PANEL * 2), Image.NEAREST), (i % 2 * (W * 2 + 8), i // 2 * (PANEL * 2 + 8)))
            sheet.save(Path(sys.argv[1]) / f'cenas_{part // 6 + 1}.png')
    print(len(done), 'scenes')
