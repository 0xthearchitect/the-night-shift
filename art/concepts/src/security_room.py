#!/usr/bin/env python3
"""Conceito da sala de segurança (conceito_prespetivas.png): vista lateral, 480x270, 4x exato em 1080p.
Escreve art/concepts/sala_seguranca_v3.pxo (camadas editáveis) e sala_seguranca_v3.png (1920x1080).

Os personagens são os sprites aprovados a 3x (117 px, cabeça grande), e a mobília cresce com eles.
A secretária é a mesma da vista das câmaras: tudo o que está lá entra cá multiplicado por K."""
import json
import re
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / 'tools'), str(Path(__file__).resolve().parent)]
import monitor_frame as mf
import guards48
import guard_anim48 as rig
from thief_anim48 import ANKLE, DARK_SHOE, HIP, PAL, SHOE_SIDE, SIZE, blit, limb
from characters import hx
from monitor_frame import INK, SHELL, WOOD, WALL, PAPER, GLASS, RED, LED, GOLD, BAYER
from font7 import FONT, stamp, stamp_c, text_w

W, H = 480, 270
K = 0.18  # 1 px da vista das câmaras são 0,18 px aqui: 500 px de monitor são 90
CEIL, FLOOR_Y, FEET, PANEL = 8, 178, 196, 206  # teto, parede/chão, pés, painel de diálogo
DESK_X0, DESK_X1, DESK_TOP = 344, 476, 138
MON = (350, DESK_TOP - 53, 440, DESK_TOP)
GUARD_X, HERO_X = 170, 295
ANSWER_X1 = 376


def layer():
    im = Image.new('RGBA', (W, H))
    return im, ImageDraw.Draw(im)


def box(d, x0, y0, x1, y1, fill, edge=INK):
    d.rectangle((x0, y0, x1, y1), edge)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill)


# ---------- personagens: redesenhados a 3x a partir das zonas de cor do sprite, sem aumentar píxeis ----------
INK_RGBA = (0x14, 0x0e, 0x1a, 255)
HEAD_ROWS = 78  # acima disto ficam olhos e bocas, mesmo pequenos


def drop_specks(mask, keep_above, smallest=9):
    """Pontos soltos de contorno nas pernas e nas mãos não são desenho: são restos do sprite pequeno."""
    h, w = mask.shape
    seen = np.zeros(mask.shape, bool)
    for y0 in range(keep_above, h):
        for x0 in range(w):
            if not mask[y0, x0] or seen[y0, x0]:
                continue
            todo, part = [(x0, y0)], []
            seen[y0, x0] = True
            while todo:
                x, y = todo.pop()
                part.append((x, y))
                for X, Y in ((x + a, y + b) for a in (-1, 0, 1) for b in (-1, 0, 1)):  # as linhas diagonais do braço contam
                    if 0 <= X < w and 0 <= Y < h and mask[Y, X] and not seen[Y, X]:
                        seen[Y, X] = True
                        todo.append((X, Y))
            if len(part) < smallest:
                for x, y in part:
                    mask[y, x] = False
    return mask


def hi_res(sprite, n=3, blur=.9, ink_thr=.48):
    """Cada cor vira uma zona de contornos suaves e o contorno é refeito com 1 px, como o da sala."""
    a = np.array(sprite.convert('RGBA'))
    h, w = a.shape[:2]
    solid = a[..., 3] == 255
    a[~solid] = 0
    ink = solid & (a[..., 0] < 40) & (a[..., 1] < 36) & (a[..., 2] < 48)
    gap = ~solid
    outer = ink & (np.roll(gap, 1, 0) | np.roll(gap, -1, 0) | np.roll(gap, 1, 1) | np.roll(gap, -1, 1))
    known = solid & ~outer
    for _ in range(4):  # o contorno antigo fica com a cor de dentro
        grown = known.copy()
        for y, x in zip(*np.nonzero(solid & ~known)):
            for X, Y in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if 0 <= X < w and 0 <= Y < h and known[Y, X] and not ink[Y, X]:
                    a[y, x] = a[Y, X]
                    grown[y, x] = True
                    break
        known = grown

    def up(mask):
        im = Image.fromarray((mask * 255).astype('uint8')).resize((w * n, h * n), Image.BICUBIC).filter(ImageFilter.GaussianBlur(blur))
        return np.array(im, dtype=float) / 255
    filled = solid & ~(ink & ~outer)
    best = np.zeros((h * n, w * n))
    out = np.zeros((h * n, w * n, 4), 'uint8')
    for c in {tuple(int(v) for v in px) for px in a[filled & known]}:
        if c[3] == 0 or (c[0] < 40 and c[1] < 36 and c[2] < 48):
            continue
        soft = up(np.all(a == np.array(c), -1) & filled)
        take = soft > best
        out[take] = c
        best[take] = soft[take]
    out[drop_specks(up(ink & ~outer) > ink_thr, HEAD_ROWS)] = INK_RGBA
    body = up(solid) > .5
    out[~body] = 0
    core = body.copy()
    core[1:-1, 1:-1] = body[1:-1, 1:-1] & body[:-2, 1:-1] & body[2:, 1:-1] & body[1:-1, :-2] & body[1:-1, 2:]
    out[body & ~core] = INK_RGBA
    return Image.fromarray(out)


def guard_side(name):
    return hi_res(Image.open(ROOT / f'art/gallery_test/guards/{name}.png').convert('RGBA').crop((0, 96, 48, 144)))


SIT = 2  # quanto a anca desce em px de 48: a coxa fica na horizontal


def protagonist_48():
    """Farda roubada: o boné e a camisa são os do Frank, mas sem bigode e com a camisola às riscas por baixo."""
    guards48.use('frank')
    PAL.update({k: hx(v) for k, v in {'h': 'b4532a', 'D': '8c3d1f', 'T': '8c3d1f', '8': 'c9a083'}.items()})
    L = rig.side({**rig.SIDE, 'y': SIT, 'near': (9, 7), 'far': (7, 8)})
    cx = rig.SCX
    legs = Image.new('RGBA', (SIZE, SIZE))
    hip_y = HIP + SIT
    for dx, paint, far in ((-2, rig.PANTS_FAR, True), (0, rig.PANTS, False)):
        knee, ankle = (cx + 8 + dx, hip_y), (cx + 8 + dx, ANKLE)
        limb(legs, [(cx, hip_y), knee, ankle], rig.G['leg'], lambda t, l, paint=paint: paint(l))
        shoe = SHOE_SIDE['flat'].translate(rig.G['shoe'])
        blit(legs, shoe.translate(DARK_SHOE) if far else shoe, ankle[0] - 3, ankle[1])
    L['Pernas'] = legs
    out = Image.new('RGBA', (SIZE, SIZE))
    for n, im in L.items():
        if n not in ('Lanterna', 'Efeitos'):
            out.alpha_composite(im)
    for x in range(cx + 1, cx + 5):  # gola às riscas, a mesma camisola do cúmplice
        out.putpixel((x, 24 + SIT), hx('f2ead6'))
        out.putpixel((x, 25 + SIT), hx('2a3260'))
    return out.transpose(Image.FLIP_LEFT_RIGHT)


def protagonist():
    return hi_res(protagonist_48())


def feet_row(sprite):
    """Última fila com pixéis opacos: a sombra do guarda é translúcida e não conta."""
    a = sprite.getchannel('A').point(lambda v: 255 if v == 255 else 0)
    for y in range(sprite.height - 1, -1, -1):
        if any(a.getpixel((x, y)) and not sprite.getpixel((x, y))[:3] == (0, 0, 0) for x in range(sprite.width)):
            return y
    return sprite.height - 1


# ---------- camadas ----------
def wall():
    im, d = layer()
    d.rectangle((0, 0, W, CEIL - 1), SHELL[0])
    d.line((0, CEIL - 1, W, CEIL - 1), INK)
    d.rectangle((0, CEIL, W, FLOOR_Y - 1), WALL[1])
    p = im.load()
    r, g, b = [int(WALL[2][i:i + 2], 16) for i in (1, 3, 5)]
    r2, g2, b2 = [int(WALL[3][i:i + 2], 16) for i in (1, 3, 5)]
    # a luz vem do monitor: dither a morrer com a distância, como na vista das câmaras
    mx, my = (MON[0] + MON[2]) // 2, (MON[1] + MON[3]) // 2
    for y in range(CEIL, FLOOR_Y):
        for x in range(W):
            s = 1 - (((x - mx) / 300) ** 2 + ((y - my) / 170) ** 2) ** .5
            t = BAYER[y % 4][x % 4] / 16
            if s * 2.2 > t + 1:
                p[x, y] = (r2, g2, b2, 255)
            elif s * 2.2 > t:
                p[x, y] = (r, g, b, 255)
    # lambril: a madeira velha da vista das câmaras, à sombra
    d.rectangle((0, 150, W, FLOOR_Y - 1), WOOD[1])
    d.line((0, 149, W, 149), INK)
    d.line((0, 150, W, 150), WOOD[2])
    for x in range(12, W, 42):
        d.rectangle((x, 155, x + 34, FLOOR_Y - 7), WOOD[0])
        d.rectangle((x + 1, 156, x + 34, FLOOR_Y - 7), WOOD[1])
    d.rectangle((0, FLOOR_Y - 3, W, FLOOR_Y - 1), WOOD[0])
    # calha de cabos a correr por baixo do teto
    d.rectangle((0, 9, W, 11), SHELL[2])
    d.line((0, 9, W, 9), SHELL[3])
    d.line((0, 12, W, 12), WALL[0])
    for x in range(30, W, 90):
        d.rectangle((x, 8, x + 3, 12), SHELL[1])
    # chão: linóleo com juntas a fugir para o centro
    d.rectangle((0, FLOOR_Y, W, H), SHELL[1])
    d.line((0, FLOOR_Y, W, FLOOR_Y), INK)
    for y in (184, 192):
        d.line((0, y, W, y), SHELL[0])
    for i in range(-12, 13):
        x0 = 240 + i * 44
        d.line((x0, FLOOR_Y + 1, 240 + i * 56, H), SHELL[0])
    p = im.load()
    r, g, b = [int(SHELL[2][i:i + 2], 16) for i in (1, 3, 5)]
    for y in range(FLOOR_Y + 1, H):  # o reflexo do monitor no chão
        for x in range(W):
            s = 1 - abs(x - mx) / 130 - (y - FLOOR_Y) / 40
            if s > BAYER[y % 4][x % 4] / 16:
                p[x, y] = (r, g, b, 255)
    return im


def furniture(rooms):
    im, d = layer()
    # porta para o Lobby: 2 m, com a luz quente do corredor no vidro
    x0, x1, y0 = 10, 82, FLOOR_Y - 146
    box(d, x0 - 4, y0 - 4, x1 + 4, FLOOR_Y - 1, WOOD[2])
    d.line((x0 - 3, y0 - 3, x1 + 3, y0 - 3), WOOD[3])
    box(d, x0, y0, x1, FLOOR_Y - 1, SHELL[2])
    d.line((x0 + 1, y0 + 1, x0 + 1, FLOOR_Y - 2), SHELL[3])
    d.line((x1 - 1, y0 + 1, x1 - 1, FLOOR_Y - 2), SHELL[1])
    box(d, x0 + 18, y0 + 12, x1 - 18, y0 + 50, '#8a6f3e')
    for y in range(y0 + 13, y0 + 50):
        for x in range(x0 + 19, x1 - 18):
            if (x + y) % 8 == 0:
                d.point((x, y), '#a58648')
            elif (x - y) % 8 == 0:
                d.point((x, y), '#6f5a34')
    box(d, x1 - 9, y0 + 66, x1 - 4, y0 + 78, SHELL[3])
    d.rectangle((x1 - 14, y0 + 70, x1 - 6, y0 + 72), SHELL[4])
    d.line((x1 - 14, y0 + 73, x1 - 6, y0 + 73), INK)
    d.rectangle((x0 + 6, FLOOR_Y - 18, x1 - 6, FLOOR_Y - 8), SHELL[1])

    # cacifos: 1,6 m. No do meio está quem devia estar sentado naquela cadeira
    for lx in (92, 121, 150):
        ly = FLOOR_Y - 124
        box(d, lx, ly, lx + 28, FLOOR_Y - 1, SHELL[2])
        d.line((lx + 1, ly + 1, lx + 27, ly + 1), SHELL[3])
        d.line((lx + 1, ly + 1, lx + 1, FLOOR_Y - 2), SHELL[3])
        d.line((lx + 27, ly + 2, lx + 27, FLOOR_Y - 2), SHELL[1])
        for y in range(ly + 7, ly + 23, 3):
            d.line((lx + 7, y, lx + 21, y), SHELL[0])
        box(d, lx + 9, ly + 27, lx + 19, ly + 34, PAPER[1])
        d.rectangle((lx + 22, ly + 52, lx + 24, ly + 62), SHELL[4])
        d.line((lx + 22, ly + 63, lx + 24, ly + 63), INK)
    # as solas do vigilante verdadeiro, atadas, a sair pela porta mal fechada do cacifo do meio
    lx = 121
    d.rectangle((lx + 2, FLOOR_Y - 26, lx + 26, FLOOR_Y - 2), INK)
    SOLE = ('..kkkkkk..', '.kssssssk.', 'kssttttssk', 'ksttttttsk', 'kssttttssk', 'ksttttttsk', 'kssttttssk', 'ksttttttsk', 'kssttttssk', '.kssssssk.',
            '..kkkkkk..', '...k..k...', '..kkkkkk..', '.kssssssk.', '.ksttttsk.', '.ksttttsk.', '.kssssssk.', '..kkkkkk..')
    cols = dict(k=INK, s='#7a5a3c', t='#4f3a28')
    for sx0 in (lx + 3, lx + 15):
        for j, row in enumerate(SOLE):
            for i, ch in enumerate(row):
                if ch != '.':
                    d.point((sx0 + i, FLOOR_Y - 17 + j), cols[ch])
    d.rectangle((lx + 2, FLOOR_Y - 8, lx + 26, FLOOR_Y - 7), '#d9c79a')  # corda, nos tornozelos
    d.line((lx + 2, FLOOR_Y - 6, lx + 26, FLOOR_Y - 6), '#8c7a55')

    # máquina de café avariada ("Coffee machine's broken again"), debaixo da planta
    cx0, cx1 = 224, 262
    box(d, cx0, 150, cx1, FLOOR_Y - 1, SHELL[2])
    d.line((cx0 + 1, 151, cx1 - 1, 151), SHELL[3])
    d.line((cx0 + 19, 152, cx0 + 19, FLOOR_Y - 2), INK)
    box(d, cx0 + 6, 112, cx1 - 6, 150, SHELL[1])
    d.rectangle((cx0 + 7, 113, cx1 - 7, 116), SHELL[3])
    box(d, cx0 + 11, 131, cx1 - 11, 149, INK)
    box(d, cx0 + 8, 119, cx1 - 8, 128, PAPER[2])
    d.line((cx0 + 10, 122, cx1 - 10, 122), RED)
    d.line((cx0 + 10, 125, cx1 - 14, 125), RED)

    # planta do museu: as 14 salas de verdade
    px0, py0 = 221, 60
    xs, ys = [r[0] for r in rooms], [r[1] for r in rooms]
    cw, ch = 7, 5
    pw, ph = (max(xs) - min(xs) + 1) * cw + 5, (max(ys) - min(ys) + 1) * ch + 15
    d.rectangle((px0 + pw + 1, py0 + 2, px0 + pw + 2, py0 + ph + 1), WALL[0])
    box(d, px0, py0, px0 + pw, py0 + ph, '#2c4560')
    d.rectangle((px0 + pw // 2 - 1, py0 - 2, px0 + pw // 2 + 1, py0), RED)
    stamp_c(d, px0, px0 + pw, py0 + 3, 'MUSEUM', '#8fb0cf')
    for rx, ry in rooms:
        cx, cy = px0 + 3 + (rx - min(xs)) * cw, py0 + 12 + (ry - min(ys)) * ch
        d.rectangle((cx, cy, cx + cw - 2, cy + ch - 2), '#6f93b5')
    return im


def desk():
    im, d = layer()
    # relógio e prateleira: acima do que se vê da cadeira
    box(d, 378, 22, 412, 36, GLASS)
    stamp_c(d, 378, 412, 26, '01:48', LED)
    box(d, MON[0] - 2, 74, MON[2] + 2, 77, WOOD[2])
    bx = MON[0] + 4
    for w_, h_, col in ((6, 18, RED), (6, 18, SHELL[3]), (6, 20, '#2c4560'), (6, 16, WOOD[3]), (6, 18, '#3e6a56'), (6, 20, SHELL[3])):
        box(d, bx, 73 - h_, bx + w_, 73, col)
        d.rectangle((bx + 2, 73 - h_ + 3, bx + 4, 73 - h_ + 6), PAPER[1])
        bx += w_ + 1

    # tampo, a 75 cm, com a consola
    dy = FLOOR_Y + 10
    for lx in (DESK_X0 + 3, DESK_X1 - 8):
        box(d, lx, DESK_TOP + 4, lx + 5, dy, WOOD[1])
    box(d, DESK_X0 + 11, DESK_TOP + 4, DESK_X1 - 11, FLOOR_Y - 4, WOOD[0])
    box(d, DESK_X0, DESK_TOP, DESK_X1, DESK_TOP + 11, WOOD[3])
    d.line((DESK_X0 + 1, DESK_TOP + 1, DESK_X1 - 1, DESK_TOP + 1), WOOD[4])
    d.line((DESK_X0 + 1, DESK_TOP + 10, DESK_X1 - 1, DESK_TOP + 10), WOOD[2])
    box(d, MON[0], DESK_TOP + 2, MON[2], DESK_TOP + 9, SHELL[2])
    for i in range(14):
        kx = MON[0] + 3 + i * 6
        d.rectangle((kx, DESK_TOP + 4, kx + 2, DESK_TOP + 5), LED if i == 3 else SHELL[4])
    d.rectangle((MON[0] + 2, DESK_TOP + 7, MON[2] - 2, DESK_TOP + 7), GLASS)

    # monitor: o mesmo da vista das câmaras, a 67/500
    box(d, MON[0], MON[1], MON[2], MON[3], SHELL[2])
    d.line((MON[0] + 1, MON[1] + 1, MON[2] - 1, MON[1] + 1), SHELL[3])
    box(d, MON[0] + 2, MON[1] + 2, MON[2] - 2, MON[3] - 4, GLASS)
    # a imagem é desenhada a este tamanho, nunca uma captura encolhida
    sx0, sy0, sx1, sy1 = MON[0] + 3, MON[1] + 3, MON[2] - 3, MON[3] - 5
    for y in range(sy0, sy1 + 1):
        for x in range(sx0, sx1 + 1):
            d.point((x, y), '#6c8a68' if ((x - sx0) // 4 + (y - sy0) // 4) % 2 else '#566f53')
    d.rectangle((sx0, sy0, sx1, sy0 + 12), '#2b4a42')
    d.rectangle((sx0, sy0 + 12, sx1, sy0 + 14), '#4a3524')
    for fx in (sx0 + 4, sx0 + 15, sx0 + 58, sx0 + 69):
        d.rectangle((fx, sy0 + 3, fx + 7, sy0 + 8), '#a58648')
        d.rectangle((fx + 1, sy0 + 4, fx + 6, sy0 + 7), '#35504a')
    mid = (sx0 + sx1) // 2
    d.rectangle((sx0, sy0 + 20, sx1, sy0 + 28), '#7a2c30')
    d.rectangle((mid - 6, sy0, mid + 6, sy0 + 20), '#7a2c30')
    d.rectangle((sx0, sy0 + 19, mid - 7, sy0 + 19), '#a58648')
    d.rectangle((mid + 7, sy0 + 19, sx1, sy0 + 19), '#a58648')
    d.rectangle((sx0, sy0 + 29, sx1, sy0 + 29), '#a58648')
    d.point((MON[2] - 4, MON[3] - 2), LED)

    # o que está na coluna à direita do monitor, com as mesmas posições
    sx = lambda x: MON[0] + round((x - 2) * K)
    sy = lambda y: DESK_TOP - round((298 - y) * K)
    box(d, sx(508), sy(8), sx(634), sy(88), WOOD[2])
    d.rectangle((sx(508) + 2, sy(8) + 2, sx(634) - 2, sy(88) - 2), PAPER[2])
    d.rectangle((sx(571) - 3, sy(8) - 1, sx(571) + 3, sy(8) + 1), SHELL[3])
    for y0_, y1_ in ((94, 124), (130, 168)):
        box(d, sx(508), sy(y0_), sx(634), sy(y1_), SHELL[1])
    box(d, sx(514), sy(178), sx(562), sy(240), PAPER[2])
    d.point((sx(538), sy(178) - 1), RED)
    for y in range(sy(178) + 3, sy(240) - 1, 2):
        d.line((sx(514) + 2, y, sx(562) - 2, y), PAPER[0])
    # caneca e rádio, com a mesma relação de tamanhos da vista das câmaras
    mx0, mx1, my0 = sx(518), sx(558), DESK_TOP - round(48 * K)
    box(d, mx0, my0, mx1, DESK_TOP - 1, PAPER[2])
    d.line((mx0 + 1, my0, mx1 - 1, my0), WOOD[1])
    d.line((mx0 + 1, my0 + 3, mx1 - 1, my0 + 3), SHELL[3])
    box(d, mx1, my0 + 2, mx1 + 2, my0 + 6, WALL[2], PAPER[1])
    rx0, rx1 = sx(592), sx(628)
    box(d, rx0, sy(238), rx1, DESK_TOP - 1, SHELL[2])
    d.line((rx1 - 1, sy(208), rx1 - 1, sy(238)), SHELL[3])
    d.rectangle((rx0 + 1, sy(238) + 6, rx1 - 1, sy(238) + 7), GLASS)
    return im


def figures():
    im, d = layer()
    # cadeira: de lado, as costas ficam atrás do protagonista
    hero = protagonist()
    hx0 = HERO_X - hero.width // 2
    hy0 = FEET - feet_row(hero)
    seat = hy0 + (HIP + SIT + 3) * 3
    sx0, sx1 = HERO_X - 14, HERO_X + 26
    box(d, HERO_X + 22, seat - 58, HERO_X + 32, seat + 3, SHELL[2])  # costas, atrás dele
    d.line((HERO_X + 23, seat - 57, HERO_X + 31, seat - 57), SHELL[4])
    d.line((HERO_X + 23, seat - 56, HERO_X + 23, seat + 2), SHELL[3])
    box(d, HERO_X + 3, seat + 6, HERO_X + 8, FEET - 6, SHELL[1])
    d.rectangle((HERO_X - 12, FEET - 6, HERO_X + 23, FEET - 4), INK)
    d.rectangle((HERO_X - 11, FEET - 5, HERO_X + 22, FEET - 5), SHELL[3])
    for x in (HERO_X - 12, HERO_X + 5, HERO_X + 20):
        box(d, x, FEET - 3, x + 3, FEET, INK)
    box(d, sx0, seat, sx1, seat + 6, SHELL[3])
    d.line((sx0 + 1, seat + 1, sx1 - 1, seat + 1), SHELL[4])

    for cx_ in (GUARD_X - 3, HERO_X - 3):
        d.ellipse((cx_ - 30, FEET - 3, cx_ + 30, FEET + 4), SHELL[0])
    im.alpha_composite(hero, (hx0, hy0))
    frank = guard_side('frank')
    im.alpha_composite(frank, (GUARD_X - frank.width // 2, FEET - feet_row(frank) ))
    return im


def wrap_bubble(d, x0, y0, x1, y1, tail):
    d.rectangle((x0 + 1, y0, x1 - 1, y1), INK)
    d.rectangle((x0, y0 + 1, x1, y1 - 1), INK)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), PAPER[3])
    tx, ty = tail
    for i in range(ty - y1):
        hw = max(0, 4 - i)
        d.line((tx - hw, y1 + i, tx + hw, y1 + i), PAPER[3])
        d.point((tx - hw - 1, y1 + i), INK)
        d.point((tx + hw + 1, y1 + i), INK)
    d.point((tx, ty), INK)


def ui():
    im, d = layer()
    # balão: a pergunta é o texto de dialogue.json
    lines = ("You're new, right? Haven't seen", 'you on the night shift before.')
    bx0, by0, by1 = 86, 15, 55
    bx1 = bx0 + 12 + max(text_w(l) for l in lines)
    wrap_bubble(d, bx0, by0, bx1, by1, (GUARD_X + 8, 65))
    stamp(d, bx0 + 6, by0 + 5, 'FRANK', RED)
    for i, line in enumerate(lines):
        stamp(d, bx0 + 6, by0 + 15 + i * 12, line, INK)
    # painel: a mesma placa da consola
    mf.plate(d, 0, PANEL, W - 1, H - 1)
    answers = ("Transferred from the day shift. Boss's orders.", "I've always been here. Always.", 'New-ish. Long story.')
    for i, text in enumerate(answers):
        y = PANEL + 5 + i * 19
        sel = i == 0
        box(d, 8, y, ANSWER_X1, y + 17, GLASS if sel else SHELL[1], LED if sel else INK)
        stamp(d, 15, y + 5, text, LED if sel else PAPER[1])
    x0, y0, x1 = ANSWER_X1 + 6, PANEL + 5, W - 9
    box(d, x0, y0, x1, y0 + 55, SHELL[1])
    stamp_c(d, x0, x1, y0 + 8, 'SUSPICION', PAPER[1])
    box(d, x0 + 6, y0 + 24, x1 - 6, y0 + 44, GLASS)
    d.rectangle((x0 + 7, y0 + 25, x0 + 7 + 18, y0 + 43), RED)
    stamp_c(d, x0 + 6, x1 - 6, y0 + 31, '23%', PAPER[3])
    return im


def rooms_from_level():
    text = (ROOT / 'levels/museum_gallery_test.tscn').read_text()
    block = text[text.index('room_names = {'):]
    block = block[:block.index('}')]
    return [(int(a), int(b)) for a, b in re.findall(r'Vector2i\((-?\d+), (-?\d+)\):', block)]


def build():
    return {'Parede': wall(), 'Mobilia': furniture(rooms_from_level()), 'Secretaria': desk(), 'Personagens': figures(), 'Dialogo': ui()}


if __name__ == '__main__':
    layers = build()
    mf.W, mf.H = W, H
    mf.write_pxo(layers, ROOT / 'art/concepts/sala_seguranca_v3.pxo')
    flat = Image.new('RGBA', (W, H))
    for im in layers.values():
        flat.alpha_composite(im)
    flat.convert('RGB').resize((W * 4, H * 4), Image.NEAREST).save(ROOT / 'art/concepts/sala_seguranca_v3.png')
    questions = json.loads((ROOT / 'dialogue.json').read_text())['questions']
    longest = max((a[0] for q in questions for a in q['answers']), key=text_w)
    room = ANSWER_X1 - 15 - 7
    print('resposta mais longa:', text_w(longest), 'de', room, '-', longest)
    assert text_w(longest) <= room
    assert not ({c for q in questions for c in q['text'] + ''.join(a[0] for a in q['answers'])} - set(FONT)), 'falta uma letra'
