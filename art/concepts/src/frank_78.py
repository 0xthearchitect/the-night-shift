#!/usr/bin/env python3
"""Frank de lado com o dobro do tamanho (78 px de altura), desenhado ponto a ponto a partir do sprite aprovado.
Escreve art/concepts/frank_78.pxo (aprovado e novo lado a lado, na mesma grelha de píxeis) e frank_78.png."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools'))
import monitor_frame as mf

# As mesmas cores do sprite aprovado.
PAL = {'k': '15131e', 'Z': '41548f', '0': '2f4075', 'y': '1f2b55', 'Y': '0f1430', 't': 'f4dc80', '9': 'd9ab3e', 'i': 'a67c28',
       'h': '3e2815', 'S': 'f7d3ad', 'T': 'e8b48a', 'D': 'c98f6a', 'z': 'a8714f', 'A': '6f4a2c', 's': 'f5f1e6',
       '1': 'c3d6f5', '2': '93aee0', '3': '6683c2', '4': '1f1e30', '5': '4f4d66', '6': '2b2736',
       '7': '3c4778', '8': '2a3260', 'a': '1c2248', 'b': 'ffe25a'}

FRANK = """
........kkkkkkkkkkkkkk
.....kkkZZZZZZZZZZZ000kkk
...kkZZZZZZZZZZZZZZZ00000kk
..kZZZZZZZZZZZZZtttt000000k
.kZZZZZZZZZZZZZZt99t000000yk
.kZZZZZZZZZZZZZZ9999000000yyk
kZZZZZZZZZZZZZZZZ99000000yyyyk
kZZZZZZZZZZZZZZZ00000000yyyyyk
kZZZZZZZZZZZZZZ00000000yyyyyyk
kZZZZZZZZZZZZZ00000000yyyyyyyk
ki9999999999999999999999999iik
kiiiiiiiiiiiiiiiiiiiiiiiiiiiik
kYYYYYYYYYYYYYYYYYYYYYYYyyyyyykk
kYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYYk
khhhhYYYYYYYYYYYYYYYYYYYYYYYYYYYk
khhhhYYYYYYYYYYYYYYYYYYYYYYYYYkk
khhhhDDDDDDDDDDDDhhhhhhDDDDk
khhhhDDTTSSSSSSSShhhhhhSSSSk
khhhhDDTTSSSSSSSSsskkssSSSSk
khhhhDDTTSSSSSSSSsskkssSSSSk
khhzzDDTTSSSSSSSSsskkssSSSSTTk
khhzzDDTTSSSSSSSSsskkssSSSSTTk
khhzzDDTTSSSSSSSSSSSSSSSSTTTTTTk
khhzzDDTTSSSSSSSSSSSSSSSSTTTTTTk
..kDDTTSSSSSSAAAAAAAAAAAAAAAk
..kDDTTSSSSSSAAAAAAAAAAAAAAAAk
..kDDTTSSSSSSSAAAAAAAAAAAAAk
...kDDTTSSSSSSAAAAAAAAASSSk
....kDDTTSSSSSSSSSSSSSTTk
.....kkDDTTTTTTTTTTTTDDkk
.......kDDDkkkkkkkkkkkkkk
....kkkkkk111122kkkkkkkkkk
..k11111k112222222kk333333k
.k111111k1122222222kk33333k
.k111111k112222222222kk333k
k1111111k11222222222222k33k
k11111112k112222222222222k3k
k111111122k1122222222222222kk
k1111111222k1122222222222222kk
k11111112222k11222222222222222kk
k111111122222k11222222222223333kkkk
k1111111222222k1122222222222333kTTTk
k445555444444444444k2222233333kTTTTkkkkkkkkkk
k4455554444444444444k22223333kTTTTTk555566ttk
.k5555444444444444444kk3333kTTTTTDDk555566ttk
.k55554444444444444444kk33kTTTTTTDDk666666bbk
..k77777788888888888aaakkkkTTTTDDDDk666666bbk
..k77777788888888888aaaakkkTTTDDDDDk666666bbk
...k777777888888888aaak.....kDDDDDkkkkkkkkkkk
....k7777788888888aaaak......kDDDk
......k77777888888aakk........kkkk
.......k77778888888aak
.........kak778888888k
.........kak778888888k
.........kak77888888ak
.........kak77888888ak
.........kak7788888aak
.........kak7788888aak
.........kak7777888aak
.........kak7777888aak
.........kak7777888aak
.........kak778888aaak
.........k8k778888aaak
.........k8k778888aaak
.........k8k77888aaaak
.........k8k77888aaaak
.........kkkkkkkkkkkkkkk
.........k55k555555555kk
.........k55k55555555556kk
.........k55k55555555555566k
.........k55k555555555555566k
.........k55k5555555555555666k
.........kkkkk444444444444444k
.........k44kk444444444444444k
..........kkkkkkkkkkkkkkkkkkk
""".split()


def paint(im, rows, x, y):
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != '.':
                im.putpixel((x + i, y + j), tuple(int(PAL[ch][k:k + 2], 16) for k in (0, 2, 4)) + (255,))


def build():
    W, H = 110, 96
    wall = Image.new('RGBA', (W, H), mf.WALL[2])
    ImageDraw.Draw(wall).rectangle((0, 86, W, H), mf.SHELL[1])
    old = Image.open(ROOT / 'art/gallery_test/guards/frank.png').convert('RGBA').crop((0, 96, 48, 144))
    a = Image.new('RGBA', (W, H))
    a.alpha_composite(old, (0, 90 - 46))  # pés no mesmo chão
    b = Image.new('RGBA', (W, H))
    paint(b, FRANK, 52, 90 - len(FRANK))
    return {'Fundo': wall, 'Aprovado': a, 'Novo': b}, W, H


if __name__ == '__main__':
    layers, W, H = build()
    mf.W, mf.H = W, H
    mf.write_pxo(layers, ROOT / 'art/concepts/frank_78.pxo')
    flat = Image.new('RGBA', (W, H))
    for im in layers.values():
        flat.alpha_composite(im)
    flat.convert('RGB').resize((W * 8, H * 8), Image.NEAREST).save(ROOT / 'art/concepts/frank_78.png')
    print(len(FRANK), 'filas,', max(map(len, FRANK)), 'de largura')
