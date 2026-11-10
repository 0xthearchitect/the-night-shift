#!/usr/bin/env python3
"""Sala de segurança com um só tamanho de píxel: 240x135, 8x exato em 1080p.
Os personagens são os sprites de 48 px tal como foram aprovados, sem aumentar; a letra é a do jogo.
Escreve art/concepts/sala_seguranca_240.pxo e .png (1920x1080). Nada aqui pode ser redimensionado."""
import json
import re
import sys
from pathlib import Path
from PIL import Image, ImageDraw

SRC = Path(__file__).resolve().parent
ROOT = SRC.parents[2]
sys.path[:0] = [str(ROOT / 'tools'), str(SRC)]
import monitor_frame as mf
from monitor_frame import INK, SHELL, WOOD, WALL, PAPER, GLASS, RED, LED, BAYER, stamp, stamp_c, text_w
import security_room as v1

W, H = 240, 135
FLOOR_Y, FEET, PANEL = 86, 97, 102
DESK_X0, DESK_X1, DESK_TOP = 171, 236, 69
K = 0.08  # 1 px da vista das câmaras são 0,08 px aqui: 500 px de monitor são 40
MON = (175, DESK_TOP - 24, 215, DESK_TOP)
GUARD_X, HERO_X = 84, 147
SUSP = (174, 7, 236, 27)


def layer():
    im = Image.new('RGBA', (W, H))
    return im, ImageDraw.Draw(im)


def box(d, x0, y0, x1, y1, fill, edge=INK):
    d.rectangle((x0, y0, x1, y1), edge)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill)


def wall():
    im, d = layer()
    d.rectangle((0, 0, W, 2), SHELL[0])
    d.line((0, 3, W, 3), INK)
    d.rectangle((0, 4, W, FLOOR_Y - 1), WALL[1])
    d.rectangle((0, 5, W, 6), SHELL[2])
    d.line((0, 7, W, 7), WALL[0])
    mx, my = (MON[0] + MON[2]) // 2, (MON[1] + MON[3]) // 2
    for y in range(8, 72):
        for x in range(W):  # a luz vem do monitor e morre em padrão, como na vista das câmaras
            s = 1.15 - (((x - mx) / 150) ** 2 + ((y - my) / 90) ** 2) ** .5
            if s > .5 + BAYER[y % 4][x % 4] / 32:
                d.point((x, y), WALL[3] if s > .85 + BAYER[y % 4][x % 4] / 32 else WALL[2])
    # lambril
    d.line((0, 72, W, 72), INK)
    d.rectangle((0, 73, W, FLOOR_Y - 1), WOOD[1])
    d.line((0, 73, W, 73), WOOD[2])
    for x in range(4, W, 21):
        d.rectangle((x, 76, x + 17, 83), WOOD[0])
        d.rectangle((x + 1, 77, x + 16, 83), WOOD[1])
    # chão
    d.rectangle((0, FLOOR_Y, W, H), SHELL[1])
    d.line((0, FLOOR_Y, W, FLOOR_Y), INK)
    d.line((0, 92, W, 92), SHELL[0])
    for x in range(-10, W + 20, 26):
        d.line((x + (x - 120) // 12, FLOOR_Y + 1, x + (x - 120) // 12, 91), SHELL[0])
        d.line((x + 13 + (x - 120) // 8, 93, x + 13 + (x - 120) // 8, 101), SHELL[0])
    return im


def furniture():
    im, d = layer()
    # porta: 48 px, mais alta do que o guarda
    x0, x1, y0 = 6, 33, FLOOR_Y - 49
    box(d, x0 - 2, y0 - 2, x1 + 2, FLOOR_Y - 1, WOOD[2])
    box(d, x0, y0, x1, FLOOR_Y - 1, SHELL[2])
    d.line((x0 + 1, y0 + 1, x1 - 1, y0 + 1), SHELL[3])
    box(d, x0 + 8, y0 + 5, x1 - 8, y0 + 20, '#8a6f3e')
    d.line((x0 + 9, y0 + 6, x1 - 9, y0 + 6), '#a58648')
    d.rectangle((x1 - 6, y0 + 25, x1 - 3, y0 + 26), SHELL[4])
    # cacifos
    for lx in (38, 51, 64):
        ly = FLOOR_Y - 41
        box(d, lx, ly, lx + 12, FLOOR_Y - 1, SHELL[2])
        d.line((lx + 1, ly + 1, lx + 11, ly + 1), SHELL[3])
        for y in range(ly + 3, ly + 9, 2):
            d.line((lx + 3, y, lx + 9, y), SHELL[0])
        d.rectangle((lx + 4, ly + 11, lx + 8, ly + 13), PAPER[1])
        d.rectangle((lx + 10, ly + 18, lx + 10, ly + 22), SHELL[4])
    # as solas do vigilante verdadeiro, atadas, no cacifo do meio
    d.rectangle((52, FLOOR_Y - 10, 62, FLOOR_Y - 2), INK)
    for sx in (53, 58):
        box(d, sx, FLOOR_Y - 9, sx + 3, FLOOR_Y - 1, '#7a5a3c')
        d.line((sx + 1, FLOOR_Y - 5, sx + 2, FLOOR_Y - 5), INK)
    d.line((52, FLOOR_Y - 4, 62, FLOOR_Y - 4), '#d9c79a')
    # planta do museu: as 14 salas de verdade
    text = (ROOT / 'levels/museum_gallery_test.tscn').read_text()
    block = text[text.index('room_names = {'):]
    rooms = [(int(a), int(b)) for a, b in re.findall(r'Vector2i\((-?\d+), (-?\d+)\):', block[:block.index('}')])]
    xs, ys = [r[0] for r in rooms], [r[1] for r in rooms]
    px0, py0 = 107, 44
    pw, ph = (max(xs) - min(xs) + 1) * 3 + 3, (max(ys) - min(ys) + 1) * 3 + 3
    box(d, px0, py0, px0 + pw, py0 + ph, '#2c4560')
    d.point((px0 + pw // 2, py0 - 1), RED)
    for rx, ry in rooms:
        cx, cy = px0 + 2 + (rx - min(xs)) * 3, py0 + 2 + (ry - min(ys)) * 3
        d.rectangle((cx, cy, cx + 1, cy + 1), '#6f93b5')
    # máquina de café avariada
    box(d, 106, FLOOR_Y - 16, 122, FLOOR_Y - 1, SHELL[2])
    d.line((107, FLOOR_Y - 15, 121, FLOOR_Y - 15), SHELL[3])
    box(d, 108, FLOOR_Y - 13, 120, FLOOR_Y - 9, PAPER[2])
    d.line((110, FLOOR_Y - 11, 118, FLOOR_Y - 11), RED)
    box(d, 111, FLOOR_Y - 7, 117, FLOOR_Y - 2, INK)
    # relógio, por cima da porta
    box(d, 8, 15, 31, 24, GLASS)
    stamp_c(d, 8, 31, 17, '01:48', LED)
    return im


def desk():
    im, d = layer()
    # prateleira
    d.rectangle((MON[0] - 1, 39, MON[2] + 1, 40), WOOD[2])
    d.line((MON[0] - 1, 41, MON[2] + 1, 41), WALL[0])
    bx = MON[0] + 2
    for h_, col in ((9, RED), (9, SHELL[3]), (10, '#2c4560'), (8, WOOD[3]), (9, '#3e6a56'), (10, SHELL[3])):
        box(d, bx, 38 - h_, bx + 3, 38, col)
        bx += 4
    # secretária com a consola
    for lx in (DESK_X0 + 2, DESK_X1 - 4):
        box(d, lx, DESK_TOP + 4, lx + 2, FLOOR_Y + 5, WOOD[1])
    box(d, DESK_X0 + 6, DESK_TOP + 4, DESK_X1 - 6, FLOOR_Y - 3, WOOD[0])
    box(d, DESK_X0, DESK_TOP, DESK_X1, DESK_TOP + 5, WOOD[3])
    d.line((DESK_X0 + 1, DESK_TOP + 1, DESK_X1 - 1, DESK_TOP + 1), WOOD[4])
    box(d, MON[0], DESK_TOP + 1, MON[2], DESK_TOP + 4, SHELL[2])
    for i in range(14):  # as 14 teclas, com a CAM 04 acesa
        d.point((MON[0] + 3 + i * 5 // 2, DESK_TOP + 2), LED if i == 3 else SHELL[4])
    # monitor
    box(d, MON[0], MON[1], MON[2], MON[3], SHELL[2])
    d.line((MON[0] + 1, MON[1] + 1, MON[2] - 1, MON[1] + 1), SHELL[3])
    sx0, sy0, sx1, sy1 = MON[0] + 2, MON[1] + 2, MON[2] - 2, MON[3] - 3
    box(d, sx0, sy0, sx1, sy1, GLASS)
    # imagem desenhada a este tamanho: o T vermelho e o xadrez da Great Gallery
    for y in range(sy0 + 1, sy1):
        for x in range(sx0 + 1, sx1):
            d.point((x, y), '#6c8a68' if (x // 2 + y // 2) % 2 else '#52704f')
    d.rectangle((sx0 + 1, sy0 + 1, sx1 - 1, sy0 + 4), '#2b4a42')
    d.rectangle((sx0 + 1, sy0 + 8, sx1 - 1, sy0 + 12), '#7a2c30')
    mid = (sx0 + sx1) // 2
    d.rectangle((mid - 2, sy0 + 1, mid + 2, sy0 + 8), '#7a2c30')
    d.point((MON[2] - 2, MON[3] - 1), LED)
    # a coluna à direita do monitor, pela mesma ordem da vista das câmaras: prancheta, folha, caneca e rádio
    cx0, cx1 = MON[2] + 2, DESK_X1 - 1
    box(d, cx0, MON[1], cx1, MON[1] + 8, PAPER[2])
    d.rectangle((cx0 + 8, MON[1] - 1, cx1 - 8, MON[1] + 1), SHELL[3])
    for y in (MON[1] + 3, MON[1] + 5):
        d.line((cx0 + 2, y, cx1 - 3, y), PAPER[0])
    box(d, cx0 + 1, MON[1] + 10, cx0 + 7, MON[1] + 17, PAPER[2])
    d.point((cx0 + 4, MON[1] + 9), RED)
    for y in (MON[1] + 12, MON[1] + 14):
        d.line((cx0 + 3, y, cx0 + 5, y), PAPER[0])
    # 8x9,5 cm e 7x12 cm: a mesma relação entre caneca e rádio
    mx = cx0 + 1
    box(d, mx, DESK_TOP - 5, mx + 4, DESK_TOP - 1, PAPER[2])
    d.line((mx + 1, DESK_TOP - 5, mx + 3, DESK_TOP - 5), WOOD[1])
    d.line((mx + 1, DESK_TOP - 3, mx + 3, DESK_TOP - 3), SHELL[3])
    d.point((mx + 5, DESK_TOP - 3), PAPER[1])
    rx = cx1 - 5
    box(d, rx, DESK_TOP - 7, rx + 4, DESK_TOP - 1, SHELL[2])
    d.line((rx + 3, DESK_TOP - 11, rx + 3, DESK_TOP - 8), SHELL[3])
    d.line((rx + 1, DESK_TOP - 3, rx + 3, DESK_TOP - 3), GLASS)
    return im


def figures():
    im, d = layer()
    hero = v1.protagonist_48()
    hy0 = FEET - v1.feet_row(hero)
    seat = hy0 + v1.HIP + v1.SIT + 3
    # cadeira de lado: as costas ficam atrás dele
    box(d, HERO_X + 9, seat - 19, HERO_X + 12, seat + 1, SHELL[2])
    d.line((HERO_X + 10, seat - 18, HERO_X + 11, seat - 18), SHELL[4])
    d.line((HERO_X + 3, seat + 3, HERO_X + 3, FEET - 2), INK)
    d.line((HERO_X + 2, seat + 3, HERO_X + 2, FEET - 2), SHELL[1])
    d.line((HERO_X - 3, FEET - 1, HERO_X + 8, FEET - 1), INK)
    d.point((HERO_X - 3, FEET), INK)
    d.point((HERO_X + 8, FEET), INK)
    box(d, HERO_X - 4, seat, HERO_X + 10, seat + 2, SHELL[3])
    im.alpha_composite(hero, (HERO_X - 24, hy0))
    frank = Image.open(ROOT / 'art/gallery_test/guards/frank.png').convert('RGBA').crop((0, 96, 48, 144))
    im.alpha_composite(frank, (GUARD_X - 24, FEET - v1.feet_row(frank)))
    return im


def ui():
    im, d = layer()
    lines = ("You're new, right? Haven't seen", 'you on the night shift before.')
    x0, y0, y1 = 40, 13, 40
    x1 = x0 + 6 + max(text_w(l) for l in lines)
    d.rectangle((x0 + 1, y0, x1 - 1, y1), INK)
    d.rectangle((x0, y0 + 1, x1, y1 - 1), INK)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), PAPER[3])
    tx = GUARD_X + 2
    for i, hw in enumerate((3, 2, 1, 0)):
        d.line((tx - hw, y1 + i, tx + hw, y1 + i), PAPER[3])
        d.point((tx - hw - 1, y1 + i), INK)
        d.point((tx + hw + 1, y1 + i), INK)
    d.point((tx, y1 + 4), INK)
    stamp(d, x0 + 3, y0 + 2, 'FRANK', RED)
    for i, line in enumerate(lines):
        stamp(d, x0 + 3, y0 + 10 + i * 8, line, INK)
    # a mesma placa da suspeita, presa à parede por cima da secretária
    mf.plate(d, *SUSP)
    stamp(d, SUSP[0] + 3, SUSP[1] + 3, 'SUSPICION', SHELL[4])
    box(d, SUSP[0] + 3, SUSP[1] + 10, SUSP[2] - 3, SUSP[3] - 3, GLASS)
    d.rectangle((SUSP[0] + 4, SUSP[1] + 11, SUSP[0] + 16, SUSP[3] - 4), RED)
    stamp_c(d, SUSP[0] + 3, SUSP[2] - 3, SUSP[1] + 12, '23%', PAPER[3])
    # respostas
    d.rectangle((0, PANEL, W, H), SHELL[0])
    d.line((0, PANEL, W, PANEL), INK)
    d.line((0, PANEL + 1, W, PANEL + 1), SHELL[3])
    answers = ("Transferred from the day shift. Boss's orders.", "I've always been here. Always.", 'New-ish. Long story.')
    for i, text_ in enumerate(answers):
        y = PANEL + 2 + i * 10
        box(d, 3, y, W - 4, y + 9, GLASS if i == 0 else SHELL[1], LED if i == 0 else INK)
        stamp(d, 6, y + 2, text_, LED if i == 0 else SHELL[4])
    return im


if __name__ == '__main__':
    layers = {'Parede': wall(), 'Mobilia': furniture(), 'Secretaria': desk(), 'Personagens': figures(), 'Dialogo': ui()}
    mf.W, mf.H = W, H
    mf.write_pxo(layers, ROOT / 'art/concepts/sala_seguranca_240.pxo')
    flat = Image.new('RGBA', (W, H))
    for im in layers.values():
        flat.alpha_composite(im)
    flat.convert('RGB').resize((W * 8, H * 8), Image.NEAREST).save(ROOT / 'art/concepts/sala_seguranca_240.png')
    dialogue = json.loads((ROOT / 'dialogue.json').read_text())['questions']
    longest = max((a[0] for q in dialogue for a in q['answers']), key=text_w)
    print('resposta mais longa:', text_w(longest), 'px de', W - 12, '-', longest)
