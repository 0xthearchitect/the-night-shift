#!/usr/bin/env python3
"""Protagonista sentado, à escala do Frank de frank_78.py e desenhado ponto a ponto.
O boné e a farda são os do guarda, porque são roubados; o que o denuncia é o cabelo ruivo, a falta de bigode
e a camisola às riscas (a do cúmplice) a espreitar pela camisa.
Escreve art/concepts/protagonista_78.pxo e .png: os dois frente a frente, no mesmo chão."""
from pathlib import Path
from PIL import Image, ImageDraw

import frank_78 as frank
import monitor_frame as mf
from monitor_frame import INK, SHELL, WALL

ROOT = frank.ROOT
frank.PAL.update(o='b4532a', O='8c3d1f', w='f2ead6', n='2a3260')

# Cabeça e tronco do Frank: só muda o que está marcado em baixo.
HEAD = [r.replace('h', 'o') for r in frank.FRANK[:24]]
HEAD[16] = 'koooo' + 'D' * 12 + 'OOOOOO' + 'DDDDk'
HEAD[17] = 'koooo' + 'DDTT' + 'S' * 8 + 'OOOOOO' + 'SSSSk'
FACE = [
    '..kDDTT' + 'S' * 21 + 'k',
    '..kDDTT' + 'S' * 21 + 'k',
    '..kDDTT' + 'S' * 10 + 'zzz' + 'SS' + 'zzz' + 'SS' + 'k',  # sorriso nervoso
    '...kDDTT' + 'S' * 12 + 'zz' + 'SSSS' + 'k',
    '....kDDTT' + 'S' * 13 + 'TTk',
    '.....kkDDTTTTTTTTTTTTDDkk',
]
CHEST = [
    '.......kDDDkkkkkkkkkkkkkk',
    '....kkkkkk111122' + 'w' * 9 + 'k',
    '..k11111k112222222kk' + 'n' * 6 + 'k',
    '.k111111k1122222222kk' + 'w' * 5 + 'k',
    '.k111111k112222222222kk' + 'nnn' + 'k',
    'k1111111k11222222222222k' + 'ww' + 'k',
    'k11111112k11' + '2' * 13 + 'knk',
    'k111111122k11' + '2' * 14 + 'kk',
    'k1111111222k11' + '2' * 14 + 'kk',
    'k11111112222k11' + '2' * 15 + 'kk',
    'k111111122222k11' + '2' * 11 + '3333' + 'kkkk',
    'k1111111222222k11' + '2' * 11 + '333' + 'k' + 'TTT' + 'k',
]
# A mão pousa em cima da coxa; a coxa é horizontal e o joelho fica por baixo da mão.
LAP = [
    'k445555' + '4' * 12 + 'k' + '22222' + '33333' + 'k' + 'TTTT' + 'k',
    'k445555' + '4' * 13 + 'k' + '2222' + '3333' + 'k' + 'TTTTT' + 'k',
    '.k5555' + '4' * 15 + 'kk' + '3333' + 'k' + 'TTTTT' + 'DD' + 'k',
    '.k5555' + '4' * 16 + 'kk' + '33' + 'k' + 'T' * 6 + 'DD' + 'k',
    '..k' + '7' * 6 + '8' * 11 + 'aaa' + 'kkkk' + 'TTTT' + 'DDDD' + 'k' + 'kk',
    '..k' + '7' * 6 + '8' * 11 + 'aaaa' + 'kkk' + 'TTT' + 'D' * 5 + 'k' + '77' + 'k',
    '..k' + '7' * 6 + '8' * 15 + '777' + 'k' + 'D' * 5 + 'k' + '7777' + '8' + 'k',
    '..k' + '7' * 6 + '8' * 16 + '7777' + 'k' + 'DDD' + 'k' + '777' + '888' + 'k',
    '..k' + '7' * 6 + '8' * 21 + 'kkkk' + '8' * 5 + 'a' + 'k',
    '..k' + '7' * 6 + '8' * 30 + 'a' + 'k',
    '..k' + '7' * 6 + '8' * 29 + 'aa' + 'k',
    '..k' + '7' * 6 + '8' * 28 + 'aaa' + 'k',
    '...k' + '7' * 5 + '8' * 16 + 'a' * 15 + 'k',
]
SHIN = (
    ['....' + 'k' * 22 + 'kaak' + '77' + '8' * 5 + 'aaa' + 'k'] +
    ['.' * 26 + 'kaak' + '77' + '8' * 5 + 'aaa' + 'k'] * 4
)
SHOE = ['.' * 17 + r for r in frank.FRANK[66:]]
HERO = HEAD + FACE + CHEST + LAP + SHIN + SHOE
SEAT_ROW = len(HEAD + FACE + CHEST + LAP)  # a coxa assenta aqui


def chair(d, x, floor):
    """Virada à direita como o desenho do protagonista; espelha-se com ele."""
    top = floor - len(HERO) + SEAT_ROW
    d.rectangle((x - 9, top - 33, x - 2, top + 2), INK)  # costas
    d.rectangle((x - 8, top - 32, x - 3, top + 1), SHELL[2])
    d.line((x - 8, top - 32, x - 3, top - 32), SHELL[4])
    d.line((x - 8, top - 31, x - 8, top + 1), SHELL[3])
    d.rectangle((x - 2, top, x + 26, top + 4), INK)  # assento
    d.rectangle((x - 1, top + 1, x + 25, top + 3), SHELL[3])
    d.line((x - 1, top + 1, x + 25, top + 1), SHELL[4])
    d.rectangle((x + 9, top + 5, x + 13, floor - 3), INK)  # coluna
    d.line((x + 11, top + 5, x + 11, floor - 3), SHELL[2])
    d.rectangle((x - 2, floor - 3, x + 24, floor - 2), INK)  # base com rodas
    d.line((x - 1, floor - 3, x + 23, floor - 3), SHELL[2])
    for wheel in (x - 2, x + 10, x + 22):
        d.rectangle((wheel, floor - 1, wheel + 2, floor), INK)


def build():
    W, H, FLOOR = 150, 96, 90
    wall = Image.new('RGBA', (W, H), WALL[2])
    ImageDraw.Draw(wall).rectangle((0, 84, W, H), SHELL[1])
    g = Image.new('RGBA', (W, H))
    frank.paint(g, frank.FRANK, 4, FLOOR - len(frank.FRANK) + 1)
    # desenha-se virado à direita e espelha-se para olhar para o guarda; o pé fica no mesmo chão
    c = Image.new('RGBA', (W, H))
    chair(ImageDraw.Draw(c), 9, FLOOR)
    h = Image.new('RGBA', (W, H))
    frank.paint(h, HERO, 9, FLOOR - len(HERO) + 1)
    return {'Fundo': wall, 'Frank': g, 'Cadeira': c.transpose(Image.FLIP_LEFT_RIGHT), 'Protagonista': h.transpose(Image.FLIP_LEFT_RIGHT)}, W, H


if __name__ == '__main__':
    layers, W, H = build()
    mf.W, mf.H = W, H
    mf.write_pxo(layers, ROOT / 'art/concepts/protagonista_78.pxo')
    flat = Image.new('RGBA', (W, H))
    for im in layers.values():
        flat.alpha_composite(im)
    flat.convert('RGB').resize((W * 8, H * 8), Image.NEAREST).save(ROOT / 'art/concepts/protagonista_78.png')
    print(len(HERO), 'filas,', max(map(len, HERO)), 'de largura; assento na fila', SEAT_ROW)
