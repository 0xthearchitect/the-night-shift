#!/usr/bin/env python3
"""Variantes do diálogo da sala de segurança, na sala aprovada e à mesma escala (320x180), para comparar.
Escreve art/concepts/dialogo/<letra>.png (6x) e art/concepts/dialogo/comparacao.png (as quatro a 3x)."""
from PIL import Image, ImageDraw

import security_room_320 as room
from security_room_320 import W, H, PANEL, FRANK_X, QUESTION, ANSWERS, box
from monitor_frame import INK, SHELL, PAPER, GLASS, RED, LED
from font7 import rows

OUT = room.ROOT / 'art/concepts/dialogo'


def bold(c):
    """Negrito automático: cada traço ganha um píxel à direita. Só para comparar; se for o escolhido, redesenha-se à mão.
    Letras com vãos de um píxel (m, w, M, W, N...) fechavam-se: essas ficam finas, com um píxel de folga."""
    src = rows(c)
    if any('#.#' in r for r in src):
        return [r + '.' for r in src]
    return [''.join('#' if r[i:i + 1] == '#' or (i > 0 and r[i - 1] == '#') else '.' for i in range(len(r) + 1)) for r in src]


def wrap(text, w, glyph, track):
    out = []
    for word in text.split(' '):
        if out and text_w(out[-1] + ' ' + word, glyph, track) <= w:
            out[-1] += ' ' + word
        else:
            out.append(word)
    return out


def text_w(text, glyph, track):
    return sum(len(glyph(c)[0]) + track for c in text) - track if text else 0


def stamp(d, x, y, text, col, glyph, track):
    for c in text:
        g = glyph(c)
        for j, r in enumerate(g):
            for i, on in enumerate(r):
                if on == '#':
                    d.point((x + i, y + j), col)
        x += len(g[0]) + track


VARIANTS = {
    'A_atual': dict(glyph=rows, track=1, lead=10, pad=6, name_gap=10, rows_box=True, dim=PAPER[1]),
    'B_mais_ar': dict(glyph=rows, track=1, lead=12, pad=8, name_gap=12, rows_box=False, dim=PAPER[3]),
    'C_negrito': dict(glyph=bold, track=1, lead=12, pad=8, name_gap=12, rows_box=False, dim=PAPER[3]),
    'D_espacada': dict(glyph=rows, track=2, lead=12, pad=8, name_gap=12, rows_box=False, dim=PAPER[3]),
}


def dialogue(v):
    im = Image.new('RGBA', (W, H))
    d = ImageDraw.Draw(im)
    g, t = v['glyph'], v['track']
    room.chrome(d)
    # suspicion e relógio iguais em todas
    d.rectangle((room.SUSP[0] + 4, room.SUSP[1] + 13, room.SUSP[0] + 20, room.SUSP[3] - 4), RED)
    room.stamp_c(d, room.SUSP[0] + 3, room.SUSP[2] - 3, room.SUSP[1] + 14, '23%', PAPER[3])
    room.stamp_c(d, 10, 44, 11, '01:48', LED)
    # balão
    p, lead = v['pad'], v['lead']
    bx0, by0 = 58 - (p - 6), 8
    lines = wrap(' '.join(QUESTION), room.SUSP[0] - 4 - bx0 - 2 * p, g, t)  # o balão acaba antes da placa
    bx1 = bx0 + 2 * p + max(text_w(l, g, t) for l in lines)
    by1 = by0 + p - 3 + v['name_gap'] + lead * (len(lines) - 1) + 7 + p - 3 + 2
    d.rectangle((bx0 + 1, by0, bx1 - 1, by1), INK)
    d.rectangle((bx0, by0 + 1, bx1, by1 - 1), INK)
    d.rectangle((bx0 + 1, by0 + 1, bx1 - 1, by1 - 1), PAPER[3])
    tx = FRANK_X + 18
    tail = min(5, 55 - by1)
    for i in range(tail):
        hw = tail - 1 - i
        d.line((tx - hw, by1 + i, tx + hw, by1 + i), PAPER[3])
        d.point((tx - hw - 1, by1 + i), INK)
        d.point((tx + hw + 1, by1 + i), INK)
    d.point((tx, by1 + tail), INK)
    y = by0 + p - 3
    stamp(d, bx0 + p, y, 'FRANK', RED, g, t)
    for i, line in enumerate(lines):
        stamp(d, bx0 + p, y + v['name_gap'] + i * lead, line, INK, g, t)
    # respostas
    for i, text_ in enumerate(ANSWERS):
        y = PANEL + 3 + i * 13
        sel = i == 0
        if v['rows_box']:
            box(d, 4, y, W - 5, y + 12, GLASS if sel else SHELL[1], LED if sel else INK)
            stamp(d, 9, y + 2, text_, LED if sel else v['dim'], g, t)
        else:
            if sel:
                box(d, 4, y, W - 5, y + 12, GLASS, LED)
                for k in range(4):  # seta da escolha
                    d.line((8 + k, y + 3 + k, 8 + k, y + 9 - k), LED)
            stamp(d, 16, y + 2, text_, LED if sel else v['dim'], g, t)
    return im


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    base = Image.new('RGBA', (W, H))
    for layer in (room.wall(), room.furniture(), room.desk(), room.figures()):
        base.alpha_composite(layer)
    grid = Image.new('RGB', (W * 6, H * 6), INK)
    for k, (name, v) in enumerate(VARIANTS.items()):
        im = base.copy()
        im.alpha_composite(dialogue(v))
        im = im.convert('RGB')
        im.resize((W * 6, H * 6), Image.NEAREST).save(OUT / f'{name}.png')
        grid.paste(im.resize((W * 3, H * 3), Image.NEAREST), ((k % 2) * W * 3, (k // 2) * H * 3))
        widest = max(text_w(a, v['glyph'], v['track']) for a in ANSWERS)
        print(name, 'resposta mais larga', widest, 'de', W - 16 - 9)
    grid.save(OUT / 'comparacao.png')
