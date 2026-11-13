#!/usr/bin/env python3
"""Os nove guardas a 78 px, para a sala de segurança, todos a partir do Frank desenhado à mão (frank_78.py).
Cada um muda só o que o distingue a 48 px: cabeça (boné, cabelo, cara), cores do papel e o objeto na mão.
A cor diz a função (azul, amarelo corredor, roxo detalhista, verde porteiro); a cabeça diz quem é.
Uso: python3 art/concepts/src/guards_78.py [pasta de revisão]
Escreve art/gallery_test/sr_guards/<nome>.png e faces.json (onde ficam o olho e a boca de cada um)."""
import json
import sys
from pathlib import Path
from PIL import Image

import frank_78 as frank

ROOT = frank.ROOT
PAD = 9  # colunas a mais à esquerda, para o cabelo e as costas poderem crescer para trás
EYE = (17 + PAD, 18, 6, 4)  # olho do Frank: x, y, largura, altura
SKINS = dict(frank=('f7d3ad', 'e8b48a', 'c98f6a', 'a8714f'), pale=('f7dfca', 'ecc6aa', 'c9a083', 'a87d62'),
             tan=('e8bb90', 'd19e72', 'aa7a54', '875b3c'), olive=('dcae82', 'c29060', 'a06f48', '7f5435'),
             brown=('c98a5e', 'a86d45', '86502f', '673a20'), dark=('946042', '74492d', '5a341f', '432514'))
BLUE, PURPLE, GREEN, YELLOW = ('c3d6f5', '93aee0', '6683c2'), ('b79be0', '8d6fc2', '654a9a'), ('4fa58c', '2f7f6b', '1f5c50'), ('fff07a', 'f0cc2e', 'c0961a')


class Guard:
    def __init__(self):
        self.g = [list('.' * PAD + r + '.' * (60 - len(r))) for r in frank.FRANK]
        self.pal = dict(frank.PAL)
        self.mouth = (17 + PAD, 28, 5, 1)  # por baixo do bigode

    def get(self, x, y):
        return self.g[y][x] if 0 <= y < len(self.g) and 0 <= x < len(self.g[0]) else '.'

    def set(self, x, y, c):
        if 0 <= y < len(self.g) and 0 <= x < len(self.g[0]):
            self.g[y][x] = c

    def stamp(self, x, y, rows):
        """'.' deixa o que lá está, '_' apaga."""
        for j, row in enumerate(rows.split()):
            for i, c in enumerate(row):
                if c != '.':
                    self.set(x + i, y + j, '.' if c == '_' else c)

    def recolor(self, **kw):
        self.pal.update({k.replace('n', '0') if False else k: v for k, v in kw.items()})

    def colors(self, shirt=None, skin=None, **kw):
        if shirt:
            self.pal.update(zip('123', shirt))
        if skin:
            self.pal.update(zip('STDz', SKINS[skin]))
        self.pal.update(kw)

    def blob(self, cx, cy, rx, ry, c, over='.h', shade=None, rows=None):
        """Elipse cheia, só por cima das letras de `over`; contorno nas pontas que ficam ao ar."""
        new = []
        for y in range(int(cy - ry), int(cy + ry) + 1):
            for x in range(int(cx - rx), int(cx + rx) + 1):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1 and self.get(x, y) in over and (rows is None or y in rows):
                    lit = shade and (x - cx) / rx + (y - cy) / ry < -0.6
                    self.set(x, y, shade if lit else c)
                    new.append((x, y))
        self.outline(new)

    def outline(self, cells):
        for x, y in cells:
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if self.get(*n) == '.':
                    self.set(*n, 'k')

    def shave(self, lip='z'):
        """Sem bigode: pele no lugar dele e a linha da boca, de perfil, junto à frente da cara."""
        for y in range(24, 28):
            for x in range(len(self.g[0])):
                if self.g[y][x] == 'A':
                    self.g[y][x] = 'S'
        self.stamp(PAD + 21, 26, lip * 5)
        self.mouth = (PAD + 21, 27, 4, 1)

    def small_nose(self):
        for y in (20, 21, 22, 23):
            for x in range(PAD + 29, PAD + 33):
                self.set(x, y, '.')
        for y in (22, 23):
            self.set(PAD + 29, y, 'k')

    def no_cap(self, hair, light, top=6):
        """Tira o boné: a cabeça acaba numa cúpula de cabelo, com a testa à frente."""
        for y in range(0, 16):
            for x in range(len(self.g[0])):
                self.g[y][x] = '.'
        for y in range(12, 18):  # a aba fazia sombra na testa e passava à frente da cara
            for x in range(len(self.g[0])):
                if self.g[y][x] in 'Yyk' and y < 16:
                    self.g[y][x] = '.'
        cx, cy, rx, ry = PAD + 13.5, 17, 14.5, 17 - top
        cells = []
        for y in range(top, 18):
            for x in range(PAD, PAD + 29):
                if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1 and self.get(x, y) in '.hDk':
                    front = x >= PAD + 21 and y >= 12  # testa
                    c = 'S' if front else (light if (x - cx) / rx + (y - cy) / ry < -0.75 else hair)
                    self.set(x, y, c)
                    cells.append((x, y))
        for y in (16, 17):  # a sombra da aba passa a pele
            for x in range(PAD + 5, PAD + 29):
                if self.g[y][x] == 'D':
                    self.g[y][x] = 'S'
        self.outline(cells)
        for y in range(top, 18):  # contorno de cima
            for x in range(len(self.g[0])):
                if self.g[y][x] != '.' and self.get(x, y - 1) == '.':
                    self.g[y][x] = 'k' if self.g[y][x] in (hair, light, 'S') and self.get(x, y - 1) == '.' else self.g[y][x]

    def hand_free(self):
        """Tira o rádio da mão da frente."""
        for y in range(42, 49):
            for x in range(PAD + 35, PAD + 46):
                self.set(x, y, '.')
        for y in range(42, 49):  # fecha a mão onde o rádio encostava
            if self.get(PAD + 34, y) in 'TD':
                self.set(PAD + 35, y, 'k')

    def back_wider(self, n=2, rows=range(32, 51)):
        """Costas mais largas: o contorno de trás recua n colunas, a frente fica onde está."""
        for y in rows:
            row = self.g[y]
            i = next((k for k, c in enumerate(row) if c != '.'), None)
            if i is None or i < n:
                continue
            fill = row[i + 1] if row[i + 1] not in '.k' else row[i + 2]
            row[i - n] = 'k'
            for k in range(i - n + 1, i + 1):
                row[k] = fill

    def image(self):
        rows = [''.join(r).rstrip('.') for r in self.g]
        w = max(map(len, rows))
        im = Image.new('RGBA', (w, len(rows)))
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch != '.':
                    im.putpixel((i, j), tuple(int(self.pal[ch][k:k + 2], 16) for k in (0, 2, 4)) + (255,))
        return im


def cap(g, crown, mid, dark, brim, band=None):
    g.colors(Z=crown, **{'0': mid}, y=dark, Y=brim)
    if band:
        g.colors(**{'9': band[0], 'i': band[1], 't': band[2]})


MUG = """
_kkkkkk_
kggggggk
kccccCkkk
kccccCk.k
kccccCk.k
kccccCkkk
kCCCCCk
_kkkkk_"""
BOARD = """
...kkk....
..kyyyk...
kkkkkkkkkk
kxccccccxk
kxcEEEEcxk
kxccccccxk
kxcEEEccxk
kxccccccxk
kxcEEEEcxk
kxccccccxk
kkkkkkkkkk"""
LENS = """
_kkkkkk_
kyBBBBik
kBBwBBik
kBBBBBik
kBBBBbik
kiiiiiik
_kkkkkk_
...kgk..
...kgk..
...kgk..
...kkk.."""


def build(name):
    g = Guard()
    if name == 'frank':
        return g
    if name == 'marge':  # cabelo ruivo cheio por baixo do boné, caneca de café
        g.colors(h='d0663a', H='ea8a5a', q='7d3420', p='e08070', c='f2ead6', C='c9c0aa', g='5a3a24')
        g.blob(PAD + 2, 22, 10, 13, 'h', over='.h', shade='H', rows=range(11, 36))
        g.blob(PAD + 1, 10, 4, 3, 'h', over='.', shade='H')  # o cabelo espreita por trás do boné
        g.shave('p')
        g.small_nose()
        g.set(PAD + 23, 17, 'k')  # pestana
        g.hand_free()
        g.stamp(PAD + 34, 41, MUG)
    elif name == 'pearl':  # pele escura, cabelo preto cheio
        g.colors(('7f96c9', '5d76ad', '415a8c'), 'dark', h='2a2530', H='4a4250', p='7a3a34', s='f5f1e6')
        g.blob(PAD + 2, 20, 11, 14, 'h', over='.h', shade='H', rows=range(8, 35))
        g.shave('p')
        g.small_nose()
        g.set(PAD + 23, 17, 'k')
    elif name == 'gus':  # corredor: amarelo, sorriso, calções e ténis
        cap(g, 'fff07a', 'f0cc2e', 'c0961a', '86600f', ('86600f', '5a3f08', 'f5f1e6'))
        g.colors(YELLOW, 'brown', h='1c1922', w='f5f1e6', C='c9c0aa', E='9c9484')
        g.shave()
        g.stamp(PAD + 20, 26, 'kkkkkk')
        g.stamp(PAD + 21, 27, 'wwwww')
        g.stamp(PAD + 21, 28, 'kkkk')
        g.mouth = (PAD + 21, 27, 5, 1)
        for y in range(58, 66):  # calções até ao joelho: pernas à mostra e meias brancas
            for x in range(len(g.g[0])):
                c = g.g[y][x]
                if c in '78a':
                    g.g[y][x] = ({'7': 'T', '8': 'D', 'a': 'z'} if y < 62 else {'7': 'w', '8': 'C', 'a': 'E'})[c]
        for y in range(66, 75):  # ténis brancos
            for x in range(len(g.g[0])):
                c = g.g[y][x]
                if c in '456':
                    g.g[y][x] = {'5': 'w', '6': 'C', '4': 'E'}[c]
        g.stamp(PAD + 9, 57, 'kkkkkkkkkkkkk')  # bainha dos calções
    elif name == 'rookie':  # corredor novato: louro, sardas, prancheta
        cap(g, 'fff07a', 'f0cc2e', 'c0961a', '86600f', ('86600f', '5a3f08', 'f5f1e6'))
        g.colors(YELLOW, 'pale', h='e0b94f', c='f5f1e6', E='6f6a58', x='8a5a30')
        g.shave()
        g.stamp(PAD + 22, 26, '_')  # sorriso pequeno
        for x, y in ((PAD + 18, 23), (PAD + 20, 24), (PAD + 22, 23)):
            g.set(x, y, 'D')
        g.hand_free()
        g.stamp(PAD + 33, 37, BOARD)
    elif name == 'dolores':  # detalhista: grisalha, carrapito, óculos, lupa
        g.colors(PURPLE, 'pale', h='c9c8d6', H='eeeef4', G='3a2a5e', p='8f3050', B='96cdeb', b='5c9ac4', w='f5f1e6', x='8a5a30', g='8a5a30', y='e8c25a', i='a67c28')
        g.no_cap('h', 'H', top=6)
        g.blob(PAD + 4, 7, 5, 5, 'h', over='.', shade='H')  # carrapito
        g.blob(PAD + 3, 18, 4, 8, 'h', over='.h', rows=range(12, 27))
        g.shave('p')
        g.small_nose()
        g.stamp(PAD + 15, 17, 'GGGGGGGGG')
        for y in range(18, 22):
            g.set(PAD + 15, y, 'G')
            g.set(PAD + 23, y, 'G')
        g.stamp(PAD + 15, 22, 'GGGGGGGGG')
        g.stamp(PAD + 7, 18, 'GGGGGGGG')  # haste até à orelha
        g.set(PAD + 20, 24, 'D')  # ruga
        g.hand_free()
        g.stamp(PAD + 34, 40, LENS)
    elif name == 'night_owl':  # detalhista da noite: cabelo preto espetado, óculos redondos, mala
        g.colors(('8f7ab8', '6b5696', '4a3a70'), 'tan', h='1c1922', H='3a3440', G='e8c25a', B='96cdeb', v='6f6a7c', V='4f4a5c')
        g.no_cap('h', 'H', top=5)
        for x, h_ in ((PAD + 6, 3), (PAD + 10, 4), (PAD + 14, 4), (PAD + 18, 3), (PAD + 22, 2)):  # espetado
            for k in range(h_):
                g.set(x, 6 - k, 'h')
                g.set(x + 1, 6 - k, 'h')
            g.outline([(x, 6 - k) for k in range(h_)] + [(x + 1, 6 - k) for k in range(h_)])
        for y in range(16, 24):  # óculos redondos, grandes
            for x in range(PAD + 14, PAD + 26):
                d = ((x - (PAD + 19.5)) / 5.5) ** 2 + ((y - 19.5) / 4) ** 2
                if 0.6 < d <= 1.0:
                    g.set(x, y, 'G')
                elif d <= 0.6 and g.get(x, y) in 'STDzh':
                    g.set(x, y, 'B')
        g.stamp(PAD + 7, 18, 'GGGGGGG')
        g.shave()
        for y in range(36, 48):  # correia a tiracolo
            g.set(PAD + 6 + (y - 36) // 2, y, 'V')
        g.stamp(PAD + 0, 44, """
kkkkkkkkk
kvvvvvvvk
kvVVVVVvk
kvvvvvvvk
kvvvvvvvk
kVVVVVVVk
kkkkkkkkk""")
    elif name == 'big_tony':  # porteiro: grande, barba, boné preto, verde
        cap(g, '2a2c3a', '1d1e2a', '14141e', '0b0b12')
        g.colors(GREEN, 'olive', h='262022', A='262022', **{'4': '4a4b5e', '5': '33344a', '6': '23243a', '7': '26283a', '8': '1d1e2c', 'a': '121320'})
        for y in range(22, 30):  # a barba cobre o queixo e o maxilar
            for x in range(PAD + 2, PAD + 28):
                if g.get(x, y) in 'STDz' and not (y < 24 and x > PAD + 23):
                    g.set(x, y, 'A')
        g.back_wider(4, rows=range(33, 50))
        g.mouth = (PAD + 21, 26, 4, 1)
    elif name == 'walt':  # o mais velho: boné cinzento, cabelo e bigode brancos, bengala
        cap(g, '7a86a4', '5d6a8c', '47526f', '353e57')
        g.colors(('b8c6da', '8e9fbc', '66779a'), 'pale', h='eeeae0', A='eeeae0', x='8a5a30', X='5a3a1c')
        for y in range(26, 30):  # barba curta branca no queixo
            for x in range(PAD + 8, PAD + 26):
                if g.get(x, y) in 'STDz':
                    g.set(x, y, 'A')
        for x, y in ((PAD + 22, 22), (PAD + 23, 22), (PAD + 16, 17), (PAD + 15, 22)):  # rugas
            g.set(x, y, 'D')
        g.mouth = (PAD + 17, 28, 5, 1)
        g.hand_free()
        g.stamp(PAD + 33, 42, """
.kkkkk.
kxxxxxk
kXkkkxk
kk..kxk
....kxk""")
        for y in range(47, 75):
            g.stamp(PAD + 36, y, 'kxk')
        g.stamp(PAD + 36, 74, 'kkk')
    return g


NAMES = ['frank', 'marge', 'pearl', 'gus', 'rookie', 'dolores', 'night_owl', 'big_tony', 'walt']

if __name__ == '__main__':
    out = ROOT / 'art/gallery_test/sr_guards'
    out.mkdir(exist_ok=True)
    faces = {}
    ims = {}
    for n in NAMES:
        g = build(n)
        ims[n] = g.image()
        ims[n].save(out / f'{n}.png')
        lid = g.pal['B'] if g.get(EYE[0] + 1, EYE[1] + 1) == 'B' else g.pal['S']
        faces[n] = dict(eye=list(EYE), lid='#' + lid, mouth=list(g.mouth))
    (out / 'faces.json').write_text(json.dumps(faces, indent=1))
    # o Frank tem de sair igual ao aprovado
    old = Image.new('RGBA', ims['frank'].size)
    frank.paint(old, frank.FRANK, PAD, 0)
    assert old.tobytes() == ims['frank'].tobytes(), 'o Frank mudou'
    if len(sys.argv) > 1:  # fila de revisão a 4x sobre a parede da sala
        W = sum(im.width for im in ims.values()) + 8 * len(ims)
        row = Image.new('RGBA', (W, 84), (37, 35, 46, 255))
        x = 4
        for im in ims.values():
            row.alpha_composite(im, (x, 84 - im.height - 4))
            x += im.width + 8
        row.resize((row.width * 4, row.height * 4), Image.NEAREST).save(Path(sys.argv[1]) / 'fila_78.png')
    print('guardas:', ', '.join(f'{n} {im.size}' for n, im in ims.items()))
