# O logótipo do ecrã de título: THE na fonte do jogo, espaçado, e NIGHT SHIFT em matriz de pontos.
# Cada píxel da letra é um ponto 2x2 numa grelha de 3, com sombra INK a 1 px: vê-se a grelha, não
# uma letra ampliada, por isso o ecrã continua com um só tamanho de píxel.
# Uso: python3 tools/logo_dots.py  ->  art/gallery_test/logo_dots.png
import re
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
G = ROOT / 'art/gallery_test'
H = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)
INK, OSD, LIT, LIT_DIM = H('140e1a'), H('dcebe0'), H('7fe08a'), H('3f7a4a')
STEP, DOT = 3, 2
THE_SP = 3  # espaço extra entre as letras de THE, como o título antigo

FONT = Image.open(G / 'pixel_font.png').convert('RGBA')
GLYPH = {}
for line in open(G / 'pixel_font.fnt'):
    if line.startswith('char '):
        d = dict((k, int(v)) for k, v in re.findall(r'(\w+)=(-?\d+)', line))
        GLYPH[chr(d['id'])] = d


def lit(c):  # píxeis acesos da letra, com y medido do topo da maiúscula
    g = GLYPH[c]
    return [(gx, g['yoffset'] + gy) for gy in range(g['height']) for gx in range(g['width'])
            if FONT.getpixel((g['x'] + gx, g['y'] + gy))[3] > 0]


def span(t, sp):  # x de cada letra e largura da 1.ª à última coluna acesa
    xs, x = [], 0
    for c in t:
        xs.append(x)
        x += GLYPH[c]['xadvance'] + sp
    return xs, xs[-1] + max(gx for gx, _ in lit(t[-1])) + 1


def build():
    big = 'NIGHT SHIFT'
    bx, bw = span(big, 1)  # 1 coluna vazia a mais entre letras, para os pontos respirarem
    dots_w = (bw - 1) * STEP + DOT
    tx, tw = span('THE', THE_SP)
    DOTS_Y = 12
    rule_y = DOTS_Y + 7 * STEP + 2
    im = Image.new('RGBA', (dots_w + 1, rule_y + 1), (0, 0, 0, 0))
    x0 = (dots_w - tw) // 2
    for c, x in zip('THE', tx):
        for gx, gy in lit(c):
            im.putpixel((x0 + x + gx, gy), OSD)
    for layer in ('shadow', 'dot'):
        for c, x in zip(big, bx):
            for gx, gy in lit(c):
                px, py = (x + gx) * STEP, DOTS_Y + gy * STEP
                for dy in range(DOT):
                    for dx in range(DOT):
                        if layer == 'shadow':
                            im.putpixel((px + dx + 1, py + dy + 1), INK)
                        else:
                            im.putpixel((px + dx, py + dy), LIT_DIM if (dx, dy) == (1, 1) else LIT)
    for x in range(dots_w):
        im.putpixel((x, rule_y), LIT_DIM)
    return im, dots_w


if __name__ == '__main__':
    im, w = build()
    # o centro do logótipo é o dos pontos, sem a coluna da sombra
    assert im.width == w + 1 and all(im.getpixel((w, y))[:3] in (INK[:3], (0, 0, 0)) for y in range(im.height))
    im.save(G / 'logo_dots.png')
    print('logo_dots.png', im.size)
