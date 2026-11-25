#!/usr/bin/env python3
"""Esboço da intro: três imagens paradas de 320x180 com texto, na sala aprovada e sem nada redimensionado.
As pessoas saem das grelhas já validadas (frank_78, protagonista_78, protagonista_roupas).
Escreve art/concepts/intro/1..3.png (a 4x) e intro.png (as três de seguida, a 3x). 
As imagens do jogo, com estas e as outras cenas, saem do cutscenes.py."""
import random
from PIL import Image, ImageDraw

import frank_78 as frank
import protagonist_78 as hero
import protagonist_roupas as roupas
import security_room_320 as room
from font7 import stamp, stamp_c, text_w
from monitor_frame import GLASS, INK, LED, PAPER, RED, SHELL, WOOD

OUT = frank.ROOT / 'art/concepts/intro'
W, H, PANEL, FEET = room.W, room.H, room.PANEL, room.FEET
POLO = ('#5f75b0', '#43558f', '#2f3c6b')  # a roupa A aprovada
JERSEY = ('#f2ead6', '#2a3260')
HINT = '[Space] next   [Esc] skip'
GAME = False  # True: só o que está parado


def scene(clock):
    """A sala sem a placa da suspeita nem as respostas, que são do jogo e não da história."""
    im = room.wall()
    im.alpha_composite(room.furniture())
    im.alpha_composite(room.desk())
    d = ImageDraw.Draw(im)
    d.rectangle((11, 9, 43, 20), GLASS)
    if GAME:
        d.rectangle((219, 61, 273, 89), GLASS)
        return im
    stamp_c(d, 10, 44, 11, clock, LED)
    rng = random.Random(4)  # monitor em standby: neve, como no ecrã de título
    for y in range(61, 90):
        for x in range(219, 274):
            d.point((x, y), SHELL[rng.randint(0, 3)])
    return im


def caption(im, lines):
    d = ImageDraw.Draw(im)
    d.rectangle((0, PANEL, W, H), SHELL[0])
    d.line((0, PANEL, W, PANEL), INK)
    d.line((0, PANEL + 1, W, PANEL + 1), SHELL[3])
    if GAME:
        return im
    for i, l in enumerate(lines):
        assert text_w(l) <= W - 24, (l, text_w(l))
        stamp(d, 12, PANEL + 8 + i * 12, l, PAPER[3])
    stamp(d, W - 12 - text_w(HINT), H - 11, HINT, PAPER[0])
    return im


def shadow(im, x0, x1):
    ImageDraw.Draw(im).ellipse((x0, FEET - 2, x1, FEET + 3), SHELL[0])


def standing():
    """O protagonista de pé, ainda de assaltante: cabeça dele, corpo do Frank, camisola às riscas e mascarilha."""
    rows = [list(r.ljust(48, '.')) for r in roupas.HEAD + hero.FACE + frank.FRANK[30:]]
    for y in range(42, 49):  # sem a lanterna: a mão fica livre e fechada
        for x in range(35, 48):
            rows[y][x] = '.'
        if rows[y][34] in 'TD':
            rows[y][35] = 'k'
    for y in range(31, 46):  # riscas de 2 px
        for x, c in enumerate(rows[y]):
            if c in '123':
                rows[y][x] = ('w' if c != '3' else 'e') if y // 2 % 2 else 'n'
    for y in range(17, 23):  # mascarilha à volta do olho, com a fita até à nuca; o nariz e o olho ficam como estão
        for x in range(1 if y in (19, 20) else 12, 27):
            if rows[y][x] not in 's.' and not (rows[y][x] == 'k' and 18 <= y <= 21):
                rows[y][x] = 'M'
    saved = dict(frank.PAL)
    frank.PAL.update(e='cfc6b0', M='201d2c', **{k: roupas.OUTFITS['A']['pal'][k] for k in '78a'})  # as calças são dele: só troca a camisa
    im = Image.new('RGBA', (48, len(rows)))
    frank.paint(im, [''.join(r) for r in rows], 0, 0)
    frank.PAL.clear()
    frank.PAL.update(saved)
    return im


def headset(d, x, y):
    """Os auscultadores em cima da secretária, à espera de dono (na imagem 3 já estão na cabeça dele)."""
    d.arc((x, y, x + 10, y + 12), 180, 360, INK)
    d.arc((x + 1, y + 1, x + 9, y + 11), 180, 360, SHELL[4])
    for ex in (x - 1, x + 8):
        room.box(d, ex, y + 4, ex + 3, y + 8, SHELL[3])


def one():
    im = scene('01:41')
    d = ImageDraw.Draw(im)
    c = Image.new('RGBA', (56, 96))  # a cadeira do vigia, vazia e virada para a secretária
    hero.chair(ImageDraw.Draw(c), 9, 90)
    shadow(im, 156, 192)
    im.alpha_composite(c, (156, FEET - 90))  # no mesmo sítio da imagem 3
    headset(d, 301, 85)
    who = standing().transpose(Image.FLIP_LEFT_RIGHT)  # a mão empurra a porta do cacifo 1
    shadow(im, 72, 110)
    im.alpha_composite(who, (59, FEET - who.height + 1))
    return caption(im, ('01:41 AM.', "Somebody's shift just ended early."))


FACE = '''
.......kkkkkkkkkkkkkk.......
.....kkSSSSSSSSSSSSSSkk.....
....kSSSSSSSSSSSSSSSSSTk....
...kSSSwSSSSSSSSSSSSSSTTk...
..kSSSwwSSSSSSSSSSSSSSTTTk..
..kSSSSSSSSSSSSSSSSSSSTTTk..
.kkSSSSSSSSSSSSSSSSSSSSTTkk.
.khSSSSSSSSSSSSSSSSSSSSTThk.
.khSSSSSSSSSSSSSSSSSSSSTThk.
kkhSShhhhhhSSSSSShhhhhhTThkk
kThSSSSSSSSSSSSSSSSSSSSTThTk
kThSSSkkkkSSSSSSSSkkkkSTThTk
kTTSSSsskkSSSSSSSSkkssSTTTTk
kTTSSSSSSSSSSSSSSSSSSSSTTTDk
.kTSSSDDDDSSSTTSSSDDDDSTTDk.
..kSSSSSSSSSSTTSSSSSSSSTTk..
..kSSSSSSSSSTTTTSSSSSSSTTk..
..kSSSSSSSSDTTTTDSSSSSSTTk..
..kSSSSSSSHHmTTmHHSSSSSTTk..
..kSSSSSHHmmmmmmmmHHSSSTTk..
..kTSSSHmmHmmhhmmHmmHSSTTk..
...kTSHmmhhkzzzzkhhmmHSTk...
...kTTSSSSSSSSSSSSSSSTTTk...
....kTTSSSSSSSSSSSSSTTTk....
.....kkTTTTTTTTTTTTTTkk.....
.......kkDDDDDDDDDDkk.......
....kkkk1kDDDDDDDDk1kkkk....
..kk111111kkDDDDkk111111kk..
.k111111111kkkkkk111111112k.
k11111111111k22k11111111122k
'''.split()


def two():
    """Plano de perto: o cartão do vigia ao peito do polo roubado. A fotografia não engana ninguém que a veja."""
    im = Image.new('RGBA', (W, H), POLO[1])
    d = ImageDraw.Draw(im)
    for y in range(PANEL):  # a luz do monitor vem da direita e morre em padrão, como na parede da sala
        for x in range(W):
            b = room.BAYER[y % 4][x % 4] / 16
            if x / W > .72 + b * .25:
                d.point((x, y), POLO[0])
            elif x / W < .06 + b * .22:
                d.point((x, y), POLO[2])
    neck = [(118, 0), (202, 0), (160, 46)]  # o decote: a camisola às riscas espreita
    d.polygon(neck, JERSEY[0])
    for y in range(0, 48, 10):
        for yy in range(y + 5, y + 10):
            half = int(42 * (1 - yy / 46))
            if half > 0:
                d.line((160 - half, yy, 160 + half, yy), JERSEY[1])
    for side in (-1, 1):  # gola
        pts = [(160 + side * 42, 0), (160 + side * 66, 0), (160 + side * 30, 56), (160, 46)]
        d.polygon(pts, POLO[0] if side > 0 else POLO[1], INK)
    d.line((160, 48, 160, PANEL), INK)  # carcela
    d.line((161, 48, 161, PANEL), POLO[2])
    for side in (-1, 1):  # a fita vermelha do cartão
        for k in range(5):
            d.line((160 + side * (30 - k), 0, 160 + side * (4 - k), 50), INK if k in (0, 4) else RED)
    x0, y0, x1, y1 = 85, 50, 235, 130
    d.rectangle((x0 + 3, y1 + 1, x1 + 3, y1 + 3), POLO[2])  # sombra do cartão na camisa
    d.rectangle((x1 + 1, y0 + 3, x1 + 3, y1 + 3), POLO[2])
    room.box(d, x0, y0, x1, y1, PAPER[3])
    room.box(d, 153, y0 - 6, 167, y0 + 3, SHELL[4])  # mola
    d.rectangle((x0 + 1, y0 + 6, x1 - 1, y0 + 20), '#2c4560')
    stamp_c(d, x0, x1, y0 + 10, 'VIGIL SECURITY', PAPER[3])
    room.box(d, x0 + 10, y0 + 27, x0 + 47, y0 + 70, '#6f93b5')  # a fotografia
    face = Image.new('RGBA', (len(FACE[0]), len(FACE)))
    saved = dict(frank.PAL)
    frank.PAL.update(w='fff0d8', m='5f4027', H='8a6342', **{'1': '5f75b0', '2': '43558f'})
    frank.paint(face, FACE, 0, 0)
    frank.PAL.clear()
    frank.PAL.update(saved)
    im.alpha_composite(face, (x0 + 15, y0 + 70 - len(FACE)))
    for i, (txt, col) in enumerate((('BARRY DOZE', INK), ('NIGHT WATCH', RED), ('CCTV ROOM', PAPER[0]))):
        stamp(d, x0 + 57, y0 + 30 + i * 13, txt, col)
    for i in range(38):  # código de barras
        if (i * 7 + i // 3) % 5 < 3:
            d.line((x0 + 57 + i * 2, y0 + 68, x0 + 57 + i * 2, y0 + 74), INK)
    return caption(im, ('New shirt. New badge. New shift.', 'Nobody ever looks at the photo.'))


def three():
    im = scene('01:47')
    h = Image.open(frank.ROOT / 'art/gallery_test/sr_hero.png').convert('RGBA').transpose(Image.FLIP_LEFT_RIGHT)
    shadow(im, 155, 209)
    im.alpha_composite(h, (156, FEET - 90))
    return caption(im, ('01:47 AM. Your partner is inside.', "You are the night watch now. Act like it."))


if __name__ == '__main__':
    OUT.mkdir(exist_ok=True)
    frames = [one(), two(), three()]
    sheet = Image.new('RGB', (W * 3, H * 9 + 24), INK)
    for i, f in enumerate(frames):
        assert f.size == (W, H)
        f.convert('RGB').resize((W * 4, H * 4), Image.NEAREST).save(OUT / f'{i + 1}.png')
        sheet.paste(f.convert('RGB').resize((W * 3, H * 3), Image.NEAREST), (0, i * (H * 3 + 12)))
    sheet.save(OUT / 'intro.png')
