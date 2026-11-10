#!/usr/bin/env python3
"""Esboço: os 4 guardas por função, a partir do frame parado do guarda aprovado (48x48).
Só escreve art/concepts/guardas_funcoes.png; não toca nos sprites do jogo."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[3]
OUTLINE = (0x15, 0x13, 0x1e, 255)
SKIN, SKIN2 = (0xe8, 0xb4, 0x8a, 255), (0xc9, 0x8f, 0x6a, 255)
GOLD = (0xd9, 0xab, 0x3e, 255)
CAP, CAP2 = (0x41, 0x54, 0x8f, 255), (0x2f, 0x40, 0x75, 255)
BRIM = (0x0f, 0x14, 0x30, 255)
BEARD = (0x6f, 0x4a, 0x2c, 255)
SHIRT, SHIRT_HI, SHIRT_LO = (0x93, 0xae, 0xe0, 255), (0xc3, 0xd6, 0xf5, 255), (0x66, 0x83, 0xc2, 255)
TIE = (0x1f, 0x2b, 0x55, 255)
TROUSERS, TROUSERS_HI, TROUSERS_LO = (0x2a, 0x32, 0x60, 255), (0x3c, 0x47, 0x78, 255), (0x1c, 0x22, 0x48, 255)
SHOE = (0x4f, 0x4d, 0x66, 255)
CLEAR = (0, 0, 0, 0)
WHITE = (0xf5, 0xf1, 0xe6, 255)


def rgb(h):
    return (h >> 16, (h >> 8) & 255, h & 255, 255)


def recolor(im, swaps, box=None):
    px = im.load()
    x0, y0, x1, y1 = box or (0, 0, im.width, im.height)
    x1 = min(x1, im.width)
    for y in range(y0, y1):
        for x in range(x0, x1):
            if px[x, y] in swaps:
                px[x, y] = swaps[px[x, y]]


def paint(im, color, points):
    px = im.load()
    for x, y in points:
        px[x, y] = color


def cap(im, light, dark, brim, band, badge):
    """Pinta o boné todo, incluindo os tons de sombra do original."""
    px = im.load()
    for y in range(9, 16):
        for x in range(im.width):
            c = px[x, y]
            if c[3] == 0 or c == OUTLINE:
                continue
            if y >= 14:
                px[x, y] = brim
            elif y == 13:
                px[x, y] = band
            elif c[0] > 150:
                px[x, y] = badge
            else:
                px[x, y] = light if sum(c[:3]) > 190 else dark


def shave(im):
    """Tira o bigode e deixa uma boca pequena."""
    recolor(im, {BEARD: SKIN}, (17, 18, 31, 23))
    paint(im, SKIN2, [(23, 21), (24, 21), (25, 21)])


def balanced(base):
    return base.copy()


def runner(base):
    im = base.copy()
    cap(im, rgb(0xd9662a), rgb(0xa8481c), rgb(0x6e2b10), WHITE, WHITE)
    shave(im)
    # mangas curtas: antebraços à vista
    arms = {SHIRT: SKIN, SHIRT_HI: SKIN, SHIRT_LO: SKIN2}
    recolor(im, arms, (10, 27, 18, 33))
    recolor(im, arms, (30, 27, 38, 33))
    # sapatilhas brancas e risca laranja nas calças
    recolor(im, {SHOE: WHITE, (0x6f, 0x6d, 0x86, 255): WHITE}, (0, 40, 48, 45))
    stripe = rgb(0xd9662a)
    px = im.load()
    for y in range(33, 41):
        for x in (20, 28):
            if px[x, y] != OUTLINE and px[x, y][3] == 255:
                px[x, y] = stripe
    return im


def inspector(base):
    im = base.copy()
    # sem boné: cabelo grisalho apanhado em carrapito
    hair, hair2 = rgb(0xa9a7b8), rgb(0x77758a)
    cap(im, hair, hair2, hair2, hair, hair)
    paint(im, CLEAR, [(16, 14), (31, 14)])
    paint(im, OUTLINE, [(17, 14), (30, 14)])
    for y, xs in {5: range(22, 26), 8: range(21, 27)}.items():
        paint(im, OUTLINE, [(x, y) for x in xs])
    for y in (6, 7):
        paint(im, OUTLINE, [(21, y), (26, y)])
        paint(im, hair, [(x, y) for x in range(22, 26)])
    shave(im)
    # óculos redondos
    for x0 in (19, 25):
        paint(im, OUTLINE, [(x, 19) for x in range(x0 + 1, x0 + 4)])
        paint(im, OUTLINE, [(x0, 17), (x0, 18), (x0 + 4, 17), (x0 + 4, 18)])
    paint(im, OUTLINE, [(24, 17)])
    # casaco roxo com camisa branca
    recolor(im, {SHIRT: rgb(0x7a5aa8), SHIRT_HI: rgb(0x9f80cc), SHIRT_LO: rgb(0x5a3f85), TIE: WHITE}, (0, 22, 48, 32))
    # lupa na mão livre
    ring = [(9, 28), (10, 28), (11, 28), (8, 29), (12, 29), (8, 30), (12, 30), (8, 31), (12, 31), (9, 32), (10, 32), (11, 32)]
    paint(im, GOLD, ring)
    paint(im, rgb(0xcfe6f2), [(9, 29), (10, 29), (11, 29), (9, 30), (10, 30), (11, 30), (9, 31), (10, 31), (11, 31)])
    paint(im, OUTLINE, [(12, 32), (12, 33), (13, 33)])
    return im


def doorman(base):
    # corpo largo: repete colunas ao lado da gravata, para ela e a fivela não engordarem
    cols = list(range(0, 19)) + [19, 19, 19] + list(range(20, 29)) + [29, 29, 29] + list(range(30, 48))
    im = Image.new('RGBA', (len(cols), 48), CLEAR)
    for nx, ox in enumerate(cols):
        im.paste(base.crop((ox, 0, ox + 1, 48)), (nx, 0))
    # boné alto, escuro, de porteiro: a copa sobe 2 linhas
    crown, crown2 = rgb(0x24242f), rgb(0x15151c)
    cap(im, crown, crown2, crown2, GOLD, GOLD)
    px = im.load()
    edge = [x for x in range(im.width) if px[x, 9][3] == 255]
    left, right = edge[0], edge[-1]
    for x in range(left, right + 1):
        px[x, 5] = OUTLINE
        for y in (6, 7, 8):
            px[x, y] = crown if left < x < right else OUTLINE
    # barba cerrada
    dark = rgb(0x3a2a1e)
    recolor(im, {BEARD: dark}, (0, 18, 54, 23))
    recolor(im, {SKIN: dark, SKIN2: dark}, (0, 20, 54, 22))
    # sobretudo verde escuro, dragonas douradas, calças escuras
    recolor(im, {SHIRT: rgb(0x2f6a62), SHIRT_HI: rgb(0x46897f), SHIRT_LO: rgb(0x1f4a45), TIE: GOLD}, (0, 22, 54, 32))
    paint(im, GOLD, [(16, 24), (17, 24), (18, 24), (35, 24), (36, 24), (37, 24)])
    recolor(im, {TROUSERS: rgb(0x1c1c28), TROUSERS_HI: rgb(0x2c2c3c), TROUSERS_LO: rgb(0x121219)}, (0, 30, 54, 41))
    return im


def main():
    sheet = Image.open(REPO / 'art/gallery_test/guard_48.png').convert('RGBA')
    base = sheet.crop((0, 0, 48, 48))
    roles = [('Equilibrado', 'Frank', balanced), ('Corredor', 'Gus', runner), ('Detalhista', 'Dolores', inspector), ('Porteiro', 'Big Tony', doorman)]
    ZOOM, W = 6, 56
    out = Image.new('RGBA', (W * ZOOM * 4, 48 * ZOOM + 70), (0x2a, 0x2c, 0x30, 255))
    d = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype('/usr/share/fonts/TTF/DejaVuSans.ttf', 20)
    except OSError:
        font = ImageFont.load_default()
    for i, (role, name, f) in enumerate(roles):
        im = f(base)
        big = im.resize((im.width * ZOOM, im.height * ZOOM), Image.NEAREST)
        ox = i * W * ZOOM + (W * ZOOM - big.width) // 2
        out.alpha_composite(big, (ox, 10))
        d.text((i * W * ZOOM + W * ZOOM // 2, 48 * ZOOM + 34), f'{role} ({name})', fill=(240, 240, 235), font=font, anchor='mm')
        out.alpha_composite(im, (i * W * ZOOM + 6, 48 * ZOOM + 18))  # tamanho real
    path = REPO / 'art/concepts/guardas_funcoes.png'
    out.save(path)
    print(path)


if __name__ == '__main__':
    main()
