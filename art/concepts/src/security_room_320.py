#!/usr/bin/env python3
"""Sala de segurança: 320x180, 6x exato em 1080p, tudo desenhado a este tamanho e sem nada redimensionado.
Frank e protagonista são os desenhos validados; a secretária segue a ordem da vista das câmaras.
Escreve art/concepts/sala_seguranca_320.pxo e .png (1920x1080). Correr outra vez apaga retoques no .pxo."""
import json
import re
from PIL import Image, ImageDraw

import frank_78 as frank
import protagonist_roupas as roupas
import monitor_frame as mf
from monitor_frame import INK, SHELL, WOOD, WALL, PAPER, GLASS, RED, LED, BAYER
from font7 import FONT, stamp, stamp_c, text_w

ROOT = frank.ROOT
W, H = 320, 180
FLOOR_Y, FEET, PANEL = 119, 131, 138
FRANK_X, HERO_X = 70, 150
DESK_X0, DESK_X1, DESK_TOP = 212, 316, 94
MON = (216, DESK_TOP - 36, 276, DESK_TOP)
SUSP = (236, 8, 316, 33)
QUESTION = ("You're new, right? Haven't seen", 'you on the night shift before.')
ANSWERS = ("Transferred from the day shift. Boss's orders.", "I've always been here. Always.", 'New-ish. Long story.')


def layer():
    im = Image.new('RGBA', (W, H))
    return im, ImageDraw.Draw(im)


def box(d, x0, y0, x1, y1, fill, edge=INK):
    d.rectangle((x0, y0, x1, y1), edge)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill)


def wall():
    im, d = layer()
    d.rectangle((0, 0, W, 3), SHELL[0])
    d.line((0, 4, W, 4), INK)
    d.rectangle((0, 5, W, FLOOR_Y - 1), WALL[1])
    d.rectangle((0, 5, W, 6), SHELL[2])
    d.line((0, 7, W, 7), WALL[0])
    mx, my = (MON[0] + MON[2]) // 2, (MON[1] + MON[3]) // 2
    for y in range(8, 100):
        for x in range(W):  # a luz vem do monitor e morre em padrão, como na vista das câmaras
            s = 1.15 - (((x - mx) / 200) ** 2 + ((y - my) / 120) ** 2) ** .5
            if s > .5 + BAYER[y % 4][x % 4] / 32:
                d.point((x, y), WALL[3] if s > .85 + BAYER[y % 4][x % 4] / 32 else WALL[2])
    d.line((0, 100, W, 100), INK)  # lambril
    d.rectangle((0, 101, W, FLOOR_Y - 1), WOOD[1])
    d.line((0, 101, W, 101), WOOD[2])
    for x in range(5, W, 28):
        d.rectangle((x, 105, x + 23, 116), WOOD[0])
        d.rectangle((x + 1, 106, x + 22, 116), WOOD[1])
    d.rectangle((0, FLOOR_Y, W, H), SHELL[1])  # chão
    d.line((0, FLOOR_Y, W, FLOOR_Y), INK)
    d.line((0, 127, W, 127), SHELL[0])
    for x in range(-20, W + 40, 34):
        d.line((x + (x - 160) // 12, FLOOR_Y + 1, x + (x - 160) // 12, 126), SHELL[0])
        d.line((x + 17 + (x - 160) // 7, 128, x + 17 + (x - 160) // 7, PANEL), SHELL[0])
    return im


# Sola esquerda vista de baixo: biqueira larga virada para fora, cintura cortada do lado de dentro, salto à parte.
SOLE_PAL = {'k': INK, 's': '#c4a77d', 't': '#6b5138', 'h': '#8a6c4a'}
SOLE = ['.kkkk..', 'kssssk.', 'ksstssk', 'kststsk', 'ktssstk', 'ksstssk', 'kststsk', 'ktssstk',
        'ksssssk', 'kssssk.', 'ksssk..', 'ksssk..', 'kkkkkk.', 'khhhhk.', 'khhhhk.', '.kkkk..']


def furniture():
    im, d = layer()
    # porta para o Lobby: mais alta do que o Frank
    x0, x1, y0 = 6, 48, FLOOR_Y - 90
    box(d, x0 - 3, y0 - 3, x1 + 3, FLOOR_Y - 1, WOOD[2])
    d.line((x0 - 2, y0 - 2, x1 + 2, y0 - 2), WOOD[3])
    box(d, x0, y0, x1, FLOOR_Y - 1, SHELL[2])
    d.line((x0 + 1, y0 + 1, x1 - 1, y0 + 1), SHELL[3])
    d.line((x0 + 1, y0 + 1, x0 + 1, FLOOR_Y - 2), SHELL[3])
    box(d, x0 + 12, y0 + 9, x1 - 12, y0 + 34, '#8a6f3e')
    d.line((x0 + 13, y0 + 10, x1 - 13, y0 + 10), '#a58648')
    box(d, x1 - 9, y0 + 40, x1 - 3, y0 + 44, SHELL[4])
    d.rectangle((x0 + 5, FLOOR_Y - 12, x1 - 5, FLOOR_Y - 6), SHELL[1])
    # cacifos
    for lx in (54, 73, 92):
        ly = FLOOR_Y - 71
        box(d, lx, ly, lx + 18, FLOOR_Y - 1, SHELL[2])
        d.line((lx + 1, ly + 1, lx + 17, ly + 1), SHELL[3])
        d.line((lx + 1, ly + 1, lx + 1, FLOOR_Y - 2), SHELL[3])
        for y in range(ly + 5, ly + 15, 2):
            d.line((lx + 5, y, lx + 13, y), SHELL[0])
        box(d, lx + 6, ly + 18, lx + 12, ly + 22, PAPER[1])
        d.rectangle((lx + 15, ly + 30, lx + 16, ly + 37), SHELL[4])
    # as solas do vigilante verdadeiro, atadas, no primeiro cacifo: o Frank não as tapa
    top = FLOOR_Y - 17
    d.rectangle((56, FLOOR_Y - 19, 70, FLOOR_Y - 1), INK)
    for sx, flip in ((56, False), (64, True)):
        for j, row in enumerate(SOLE):
            for i, ch in enumerate(row[::-1] if flip else row):
                if ch != '.':
                    d.point((sx + i, top + j), SOLE_PAL[ch])
    # a corda só se vê no vão entre os dois tornozelos
    d.rectangle((61, top + 10, 65, top + 11), '#d9c79a')
    d.rectangle((62, top + 9, 64, top + 12), '#d9c79a')
    d.line((61, top + 11, 65, top + 11), '#8f7d55')
    d.point((63, top + 10), '#8f7d55')
    # planta do museu: as 14 salas de verdade
    text = (ROOT / 'levels/museum_gallery_test.tscn').read_text()
    block = text[text.index('room_names = {'):]
    rooms = [(int(a), int(b)) for a, b in re.findall(r'Vector2i\((-?\d+), (-?\d+)\):', block[:block.index('}')])]
    xs, ys = [r[0] for r in rooms], [r[1] for r in rooms]
    px0, py0 = 118, 54
    pw, ph = (max(xs) - min(xs) + 1) * 4 + 3, (max(ys) - min(ys) + 1) * 3 + 3
    box(d, px0, py0, px0 + pw, py0 + ph, '#2c4560')
    d.point((px0 + pw // 2, py0 - 1), RED)
    for rx, ry in rooms:
        cx, cy = px0 + 2 + (rx - min(xs)) * 4, py0 + 2 + (ry - min(ys)) * 3
        d.rectangle((cx, cy, cx + 2, cy + 1), '#6f93b5')
    # máquina de café avariada
    box(d, 118, FLOOR_Y - 34, 145, FLOOR_Y - 1, SHELL[2])
    d.line((119, FLOOR_Y - 33, 144, FLOOR_Y - 33), SHELL[3])
    box(d, 122, FLOOR_Y - 30, 141, FLOOR_Y - 22, PAPER[2])  # OUT OF ORDER
    d.line((124, FLOOR_Y - 28, 139, FLOOR_Y - 28), RED)
    d.line((124, FLOOR_Y - 25, 135, FLOOR_Y - 25), RED)
    box(d, 126, FLOOR_Y - 18, 137, FLOOR_Y - 4, INK)
    # relógio, por cima da porta
    box(d, 10, 8, 44, 21, GLASS)
    stamp_c(d, 10, 44, 11, '01:48', LED)
    return im


def desk():
    im, d = layer()
    d.rectangle((MON[0] - 2, 50, MON[2] + 2, 52), WOOD[2])  # prateleira
    d.line((MON[0] - 2, 53, MON[2] + 2, 53), WALL[0])
    bx = MON[0] + 20  # à direita do balão
    for h_, col in ((12, RED), (12, SHELL[3]), (14, '#2c4560'), (11, WOOD[3]), (12, '#3e6a56'), (14, SHELL[3])):
        box(d, bx, 49 - h_, bx + 4, 49, col)
        d.rectangle((bx + 2, 49 - h_ + 2, bx + 2, 49 - h_ + 4), PAPER[1])
        bx += 5
    # secretária com a consola
    for lx in (DESK_X0 + 2, DESK_X1 - 5):
        box(d, lx, DESK_TOP + 6, lx + 3, FLOOR_Y + 6, WOOD[1])
    box(d, DESK_X0 + 7, DESK_TOP + 6, DESK_X1 - 7, FLOOR_Y - 3, WOOD[0])
    box(d, DESK_X0, DESK_TOP, DESK_X1, DESK_TOP + 7, WOOD[3])
    d.line((DESK_X0 + 1, DESK_TOP + 1, DESK_X1 - 1, DESK_TOP + 1), WOOD[4])
    box(d, MON[0], DESK_TOP + 2, MON[2], DESK_TOP + 6, SHELL[2])
    for i in range(14):  # as 14 teclas, com a CAM 04 acesa
        d.rectangle((MON[0] + 3 + i * 4, DESK_TOP + 4, MON[0] + 4 + i * 4, DESK_TOP + 4), LED if i == 3 else SHELL[4])
    # monitor: imagem desenhada a este tamanho, parada, para o jogador continuar às cegas
    box(d, MON[0], MON[1], MON[2], MON[3], SHELL[2])
    d.line((MON[0] + 1, MON[1] + 1, MON[2] - 1, MON[1] + 1), SHELL[3])
    sx0, sy0, sx1, sy1 = MON[0] + 3, MON[1] + 3, MON[2] - 3, MON[3] - 5
    box(d, sx0 - 1, sy0 - 1, sx1 + 1, sy1 + 1, GLASS)
    for y in range(sy0, sy1 + 1):
        for x in range(sx0, sx1 + 1):
            d.point((x, y), '#6c8a68' if ((x - sx0) // 3 + (y - sy0) // 3) % 2 else '#566f53')
    d.rectangle((sx0, sy0, sx1, sy0 + 7), '#2b4a42')
    d.line((sx0, sy0 + 8, sx1, sy0 + 8), '#4a3524')
    for fx in (sx0 + 3, sx0 + 12, sx0 + 34, sx0 + 43):
        d.rectangle((fx, sy0 + 2, fx + 5, sy0 + 5), '#a58648')
        d.rectangle((fx + 1, sy0 + 3, fx + 4, sy0 + 4), '#35504a')
    mid = (sx0 + sx1) // 2
    d.rectangle((sx0, sy0 + 13, sx1, sy0 + 18), '#7a2c30')
    d.rectangle((mid - 4, sy0, mid + 4, sy0 + 13), '#7a2c30')
    d.point((MON[2] - 2, MON[3] - 2), LED)
    # à direita do monitor, pela ordem da vista das câmaras: prancheta, folha, caneca e rádio
    cx0, cx1 = MON[2] + 3, MON[2] + 19
    box(d, cx0, MON[1], cx1, MON[1] + 11, PAPER[2])
    d.rectangle((cx0 + 5, MON[1] - 1, cx1 - 5, MON[1] + 1), SHELL[3])
    for y in (MON[1] + 4, MON[1] + 6, MON[1] + 8):
        d.line((cx0 + 2, y, cx1 - 3, y), PAPER[0])
    box(d, cx0 + 1, MON[1] + 14, cx0 + 8, MON[1] + 23, PAPER[2])
    d.point((cx0 + 4, MON[1] + 13), RED)
    for y in (MON[1] + 16, MON[1] + 18, MON[1] + 20):
        d.line((cx0 + 3, y, cx0 + 6, y), PAPER[0])
    # 8x9,5 cm e 7x12 cm: a mesma relação entre caneca e rádio
    mx = cx0 + 1
    box(d, mx, DESK_TOP - 7, mx + 5, DESK_TOP - 1, PAPER[2])
    d.line((mx + 1, DESK_TOP - 7, mx + 4, DESK_TOP - 7), WOOD[1])
    d.line((mx + 1, DESK_TOP - 4, mx + 4, DESK_TOP - 4), SHELL[3])
    d.line((mx + 6, DESK_TOP - 5, mx + 6, DESK_TOP - 3), PAPER[1])
    rx = cx1 - 5
    box(d, rx, DESK_TOP - 9, rx + 5, DESK_TOP - 1, SHELL[2])
    d.line((rx + 4, DESK_TOP - 14, rx + 4, DESK_TOP - 10), SHELL[3])
    d.line((rx + 1, DESK_TOP - 4, rx + 4, DESK_TOP - 4), GLASS)
    return im


def figures():
    im, d = layer()
    for x0, x1 in ((FRANK_X - 4, FRANK_X + 32), (HERO_X - 2, HERO_X + 54)):  # sombras a este tamanho
        d.ellipse((x0, FEET - 2, x1, FEET + 3), SHELL[0])
    im.alpha_composite(roupas.draw('A'), (HERO_X, FEET - 90))
    g = Image.new('RGBA', (W, H))
    frank.paint(g, frank.FRANK, FRANK_X, FEET - len(frank.FRANK) + 1)
    im.alpha_composite(g)
    return im


def chrome(d):
    """O que não muda durante a conversa: a placa da suspeita, vazia, e o painel das respostas."""
    mf.plate(d, *SUSP)  # a mesma placa da vista das câmaras, na parede
    stamp_c(d, SUSP[0], SUSP[2], SUSP[1] + 3, 'SUSPICION', PAPER[1])
    box(d, SUSP[0] + 3, SUSP[1] + 12, SUSP[2] - 3, SUSP[3] - 3, GLASS)
    d.rectangle((0, PANEL, W, H), SHELL[0])
    d.line((0, PANEL, W, PANEL), INK)
    d.line((0, PANEL + 1, W, PANEL + 1), SHELL[3])


def game_background(layers):
    """Fundo para o jogo: a sala sem texto e sem as pessoas, só com as sombras delas. O jogo desenha o Frank e o
    protagonista por cima (sr_frank.png, sr_hero.png) para os animar, e escreve as horas, o balão, as respostas e a
    suspeita; põe estática no monitor, porque a conversar o jogador não vê as câmaras."""
    im = Image.new('RGBA', (W, H))
    for name in ('Parede', 'Mobilia', 'Secretaria'):
        im.alpha_composite(layers[name])
    d = ImageDraw.Draw(im)
    for x0, x1 in ((FRANK_X - 4, FRANK_X + 32), (HERO_X - 2, HERO_X + 54)):  # as mesmas sombras do figures()
        d.ellipse((x0, FEET - 2, x1, FEET + 3), SHELL[0])
    d = ImageDraw.Draw(im)
    d.rectangle((11, 9, 43, 20), GLASS)  # mostrador do relógio
    d.rectangle((MON[0] + 3, MON[1] + 3, MON[2] - 3, MON[3] - 5), GLASS)  # ecrã do monitor
    chrome(d)
    return im


def ui():
    im, d = layer()
    bx0, by0, by1 = 58, 8, 42
    bx1 = bx0 + 12 + max(text_w(l) for l in QUESTION)
    d.rectangle((bx0 + 1, by0, bx1 - 1, by1), INK)
    d.rectangle((bx0, by0 + 1, bx1, by1 - 1), INK)
    d.rectangle((bx0 + 1, by0 + 1, bx1 - 1, by1 - 1), PAPER[3])
    tx = FRANK_X + 18
    for i, hw in enumerate((4, 3, 2, 1, 0)):
        d.line((tx - hw, by1 + i, tx + hw, by1 + i), PAPER[3])
        d.point((tx - hw - 1, by1 + i), INK)
        d.point((tx + hw + 1, by1 + i), INK)
    d.point((tx, by1 + 5), INK)
    stamp(d, bx0 + 6, by0 + 3, 'FRANK', RED)
    for i, line in enumerate(QUESTION):
        stamp(d, bx0 + 6, by0 + 13 + i * 10, line, INK)
    chrome(d)
    d.rectangle((SUSP[0] + 4, SUSP[1] + 13, SUSP[0] + 4 + 16, SUSP[3] - 4), RED)
    stamp_c(d, SUSP[0] + 3, SUSP[2] - 3, SUSP[1] + 14, '23%', PAPER[3])
    for i, text_ in enumerate(ANSWERS):
        y = PANEL + 3 + i * 13
        sel = i == 0
        box(d, 4, y, W - 5, y + 12, GLASS if sel else SHELL[1], LED if sel else INK)
        stamp(d, 9, y + 2, text_, LED if sel else PAPER[1])
    return im


if __name__ == '__main__':
    layers = {'Parede': wall(), 'Mobilia': furniture(), 'Secretaria': desk(), 'Personagens': figures(), 'Dialogo': ui()}
    mf.W, mf.H = W, H
    mf.write_pxo(layers, ROOT / 'art/concepts/sala_seguranca_320.pxo')
    game_background(layers).save(ROOT / 'art/gallery_test/security_room.png')
    # o protagonista à parte, para o jogo o animar; os guardas vêm de guards_78.py (art/gallery_test/sr_guards/)
    hero = roupas.draw('A')
    hero.save(ROOT / 'art/gallery_test/sr_hero.png')
    fr = Image.new('RGBA', (max(map(len, frank.FRANK)), len(frank.FRANK)))
    frank.paint(fr, frank.FRANK, 0, 0)
    check = game_background(layers)  # o fundo com as duas por cima tem de dar a sala de antes, píxel a píxel
    check.alpha_composite(hero, (HERO_X, FEET - 90))
    check.alpha_composite(fr, (FRANK_X, FEET - len(frank.FRANK) + 1))
    before = Image.new('RGBA', (W, H))
    for name in ('Parede', 'Mobilia', 'Secretaria', 'Personagens'):
        before.alpha_composite(layers[name])
    ImageDraw.Draw(before).rectangle((11, 9, 43, 20), GLASS)
    ImageDraw.Draw(before).rectangle((MON[0] + 3, MON[1] + 3, MON[2] - 3, MON[3] - 5), GLASS)
    chrome(ImageDraw.Draw(before))
    assert check.tobytes() == before.tobytes(), 'a sala separada não bate com a de antes'
    print('Frank em', (FRANK_X, FEET - len(frank.FRANK) + 1), 'protagonista em', (HERO_X, FEET - 90))
    flat = Image.new('RGBA', (W, H))
    for im in layers.values():
        flat.alpha_composite(im)
    flat.convert('RGB').resize((W * 6, H * 6), Image.NEAREST).save(ROOT / 'art/concepts/sala_seguranca_320.png')
    questions = json.loads((ROOT / 'dialogue.json').read_text())['questions']
    assert not ({c for q in questions for c in q['text'] + ''.join(a[0] for a in q['answers'])} - set(FONT)), 'falta uma letra'
    room = W - 18
    answers = [a[0] for q in questions for a in q['answers']]
    print('respostas:', len(answers), 'não cabem numa linha:', [(text_w(a), a) for a in answers if text_w(a) > room], 'de', room)
    print('perguntas mais largas do que 2 linhas de', 300, ':', [q['text'] for q in questions if text_w(q['text']) > 600])
