#!/usr/bin/env python3
"""Three CCTV operator outfits for the protagonist: Frank's uniform is for patrols, not the desk.
Same body, same pose, different clothes. No cap, operator headset on.
Writes art/concepts/protagonista_roupas.pxo (one layer per outfit) and .png."""
from PIL import Image, ImageDraw

import frank_78 as frank
import monitor_frame as mf
import protagonist_78 as hero
from monitor_frame import INK, LED, PAPER, SHELL, WALL
from font7 import stamp_c

ROOT = frank.ROOT
frank.PAL.update(g='4a4855', G='6a6c7c', r='b0383c', W='f5f1e6', Y='0f1430')

# Hair instead of the cap, fringe falling onto the forehead
HAIR = [
    '........kkkkkkkkkkk',
    '.....kkkoooooooooookkk',
    '...kkoooooooooooooOOOOkk',
    '..koooooooooooooooOOOOOOk',
    '.koooooooooooooooOOOOOOOOk',
    '.koooooooooooooooOOOOOOOOOk',
    'kooooooooooooooooOOOOOOOOOk',
    'koooooooooooooooOOOOOOOOOOOk',
    'kooooooooooooooOOOOOOOOOOOOk',
    'koooooooooooooOOOOOOOOOOOOOk',
    'koooooooooOOOOOOOSSSSOSSSSSk',
    'kooooooooOOOOTSSSSSSSSSSSSSk',
    'koooooooOOOTTSSSSSSSSSSSSSSk',
    'kooooooODDTTSSSSSSSSSSSSSSSk',
    'kooooooDDTTSSSSSSSSSSSSSSSSk',
    'koooooDDTTSSSSSSSSSSSSSSSSSk',
    'koooo' + 'DDTT' + 'S' * 18 + 'k',
    'koooo' + 'DDTT' + 'S' * 8 + 'OOOOOO' + 'SSSSk',
]
HEAD = HAIR + [r.replace('h', 'o') for r in frank.FRANK[18:24]]
BASE = HEAD + hero.FACE + hero.CHEST + hero.LAP + hero.SHIN + hero.SHOE

# Drawing letter -> colour for each outfit: 1 2 3 shirt, 4 5 belt, 7 8 a trousers
OUTFITS = {
    'A': dict(name='POLO', pal={'1': '5f75b0', '2': '43558f', '3': '2f3c6b', '7': '4f4d66', '8': '3a3848', 'a': '2b2736'}, badge='lanyard'),
    'B': dict(name='BLAZER', pal={'1': '6a6c7c', '2': '4a4855', '3': '34323f', '4': '34323f', '5': '4a4855', '7': '34323f', '8': '262430', 'a': '1b171f'}, badge='lapel'),
    'C': dict(name='SWEATER', pal={'1': 'a7adb0', '2': '83898d', '3': '62686c', '7': '3c4778', '8': '2a3260', 'a': '1c2248'}, badge='patch'),
}




def overlay(rows, marks):
    rows = [list(r) for r in rows]
    for (col, row), ch in marks.items():
        while len(rows[row]) <= col:
            rows[row].append('.')
        rows[row][col] = ch
    return [''.join(r) for r in rows]


# Headband and earpiece over the ear; the mic comes down towards the mouth
HEADSET = {}
for row, col in zip(range(0, 18), (12, 12, 11, 11, 11, 10, 10, 10, 10, 9, 9, 9, 8, 8, 8, 7, 7, 7)):
    HEADSET[(col, row)] = 'k'
    HEADSET[(col + 1, row)] = 'G'
    HEADSET[(col + 2, row)] = 'g'
    HEADSET[(col + 3, row)] = 'k'
for row in range(16, 25):
    for col in range(3, 10):
        edge = row in (16, 24) or col in (3, 9)
        HEADSET[(col, row)] = 'k' if edge else 'g'
    if 17 <= row <= 19:
        HEADSET[(5, row)] = 'G'
        HEADSET[(6, row)] = 'G'
for col, row in zip(range(10, 20), (25, 25, 26, 26, 27, 27, 27, 28, 28, 28)):  # the mic passes under the mouth
    HEADSET[(col, row)] = 'k'
for col in range(19, 23):
    HEADSET[(col, 28)] = 'k'
    HEADSET[(col, 29)] = 'g' if col < 22 else 'k'

# The mouth: a straight line with one corner up, not touching the mic
for col in range(17, 25):
    HEADSET[(col, 26)] = 'S'
for col in (20, 21):
    HEADSET[(col, 27)] = 'S'
for col in range(18, 24):
    HEADSET[(col, 26)] = 'A'
HEADSET[(24, 25)] = 'A'

# The striped jumper always shows at the chest; what changes is the sign that you work there
MARKS = {
    'lanyard': {(c, r): 'r' for c, r in zip((19, 20, 20, 21, 21, 22, 22), range(31, 38))} | {
        (c, r): ('k' if c in (20, 25) or r in (38, 43) else 'W') for c in range(20, 26) for r in range(38, 44)},
    'lapel': {(c, r): ('k' if c in (18, 23) or r in (36, 40) else 'W') for c in range(18, 24) for r in range(36, 41)},
    'patch': {(c, r): ('k' if c in (2, 7) or r in (35, 40) else 'b') for c in range(2, 8) for r in range(35, 41)},
}


def draw(key):
    spec = OUTFITS[key]
    rows = overlay(BASE, {**HEADSET, **MARKS[spec['badge']]})
    saved = dict(frank.PAL)
    frank.PAL.update(spec['pal'])
    im = Image.new('RGBA', (56, 96))
    hero.chair(ImageDraw.Draw(im), 9, 90)
    frank.paint(im, rows, 9, 90 - len(rows) + 1)
    frank.PAL.clear()
    frank.PAL.update(saved)
    return im.transpose(Image.FLIP_LEFT_RIGHT)


def build():
    W, H = 56 * 3 + 12, 108
    wall = Image.new('RGBA', (W, H), WALL[2])
    ImageDraw.Draw(wall).rectangle((0, 84, W, H), SHELL[1])
    layers = {'Fundo': wall}
    for i, key in enumerate(OUTFITS):
        layer = Image.new('RGBA', (W, H))
        layer.alpha_composite(draw(key), (i * 60, 0))
        stamp_c(ImageDraw.Draw(layer), i * 60, i * 60 + 55, 96, f"{key} {OUTFITS[key]['name']}", PAPER[3])
        layers[f"{key} {OUTFITS[key]['name'].lower()}"] = layer
    return layers, W, H


if __name__ == '__main__':
    layers, W, H = build()
    mf.W, mf.H = W, H
    mf.write_pxo(layers, ROOT / 'art/concepts/protagonista_roupas.pxo')
    flat = Image.new('RGBA', (W, H))
    for im in layers.values():
        flat.alpha_composite(im)
    flat.convert('RGB').resize((W * 8, H * 8), Image.NEAREST).save(ROOT / 'art/concepts/protagonista_roupas.png')
