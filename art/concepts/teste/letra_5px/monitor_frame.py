#!/usr/bin/env python3
"""Moldura do monitor CCTV (640x360, 3x exato em 1080p), com um buraco de 480x270 para a sala.
Escreve art/monitor_frame.pxo (camadas editáveis), art/gallery_test/monitor_frame.png
e a letra pixel art/gallery_test/pixel_font.fnt/.png: a arte e o jogo usam a mesma letra.
Correr outra vez apaga retoques feitos à mão no .pxo."""
import io, json, zipfile
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
W, H = 640, 360

# A grelha toda sai daqui. monitor.gd tem de bater certo com estes valores.
FEED = (12, 12, 480, 270)
CASE = (2, 2, 501, 298)  # a mesma margem de 10 px à volta do ecrã, em cima e dos lados
CONSOLE = (2, 305, 501, 357)  # a mesma largura do monitor
COL = (508, 634)  # coluna da direita, 6 px para cada lado
CLIP = (508, 8, 634, 88)
SUSP = (508, 94, 634, 124)
DOOR = (508, 130, 634, 168)
DESK_TOP = 293
DESK_FRONT = 302
FLOOR = 298  # onde assentam os objetos em cima da secretária

INK = '#140e1a'
SHELL = ['#1b171f', '#262430', '#34323f', '#4a4855', '#6a6c7c']  # do escuro ao claro
WOOD = ['#21130d', '#2f1c15', '#452a1c', '#6a4129', '#84563a']
WALL = ['#10131a', '#151b22', '#1b252b', '#223029']
PAPER = ['#6f6a58', '#8f8a72', '#aaa48a', '#c4bea2']  # à sombra da sala: não pode brilhar mais do que o ecrã
GLASS = '#0a120e'
RED, LED, GOLD = '#b0383c', '#7fe08a', '#d9ab3e'
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

MUG_R, MUG_H = 20, 48
MUG_RIM = (10, 15, 17, 19, 20, 20, 20, 19, 17, 15, 10)  # meias larguras da borda, linha a linha
MUG_MOUTH = ((9, None), (14, PAPER[0]), (16, PAPER[0]), (17, WOOD[3]), (16, WOOD[1]), (14, WOOD[0]), (9, None))
MUG_HANDLE = [  # à sombra da própria caneca; 0-3 são os tons de PAPER
    'kkkkkkkkk....',
    '222111110kk..',
    '22211111000k.',
    '211111110000k',
    'kkkkkkkk1000k',
    *['.......k1000k'] * 14,
    'kkkkkkkk1000k',
    '111111100000k',
    '11100000000k.',
    '000000000kk..',
    'kkkkkkkkk....',
]

# Altura 5 + 1 para as pernas (g, p, y...).
FONT = {
    'A': '.#./#.#/###/#.#/#.#', 'B': '##./#.#/##./#.#/##.', 'C': '.##/#../#../#../.##', 'D': '##./#.#/#.#/#.#/##.',
    'E': '###/#../##./#../###', 'F': '###/#../##./#../#..', 'G': '.##/#../#.#/#.#/.##', 'H': '#.#/#.#/###/#.#/#.#',
    'I': '###/.#./.#./.#./###', 'J': '..#/..#/..#/#.#/.#.', 'K': '#.#/#.#/##./#.#/#.#', 'L': '#../#../#../#../###',
    'M': '#...#/##.##/#.#.#/#...#/#...#', 'N': '#..#/##.#/#.##/#..#/#..#', 'O': '.#./#.#/#.#/#.#/.#.', 'P': '##./#.#/##./#../#..',
    'Q': '.#./#.#/#.#/##./.##', 'R': '##./#.#/##./#.#/#.#', 'S': '.##/#../.#./..#/##.', 'T': '###/.#./.#./.#./.#.',
    'U': '#.#/#.#/#.#/#.#/###', 'V': '#...#/#...#/.#.#./.#.#./..#..', 'W': '#...#/#...#/#.#.#/##.##/#...#', 'X': '#.#/#.#/.#./#.#/#.#',
    'Y': '#.#/#.#/.#./.#./.#.', 'Z': '###/..#/.#./#../###',
    'a': '.../.##/#.#/#.#/.##', 'b': '#../##./#.#/#.#/##.', 'c': '.../.##/#../#../.##', 'd': '..#/.##/#.#/#.#/.##',
    'e': '.../.#./#.#/##./.##', 'f': '.##/#../##./#../#..', 'g': '.../.##/#.#/.##/..#/##.', 'h': '#../##./#.#/#.#/#.#',
    'i': '#/./#/#/#', 'j': '.#/../.#/.#/.#/#.', 'k': '#../#.#/##./##./#.#', 'l': '#/#/#/#/#',
    'm': '...../##.#./#.#.#/#.#.#/#.#.#', 'n': '.../##./#.#/#.#/#.#', 'o': '.../.#./#.#/#.#/.#.', 'p': '.../##./#.#/#.#/##./#..',
    'q': '.../.##/#.#/#.#/.##/..#', 'r': '.../.##/#../#../#..', 's': '.../.##/##./..#/##.', 't': '.#./###/.#./.#./..#',
    'u': '.../#.#/#.#/#.#/.##', 'v': '.../#.#/#.#/#.#/.#.', 'w': '...../#...#/#.#.#/#.#.#/.#.#.', 'x': '.../#.#/.#./.#./#.#',
    'y': '.../#.#/#.#/.##/..#/##.', 'z': '.../###/..#/.#./###',
    '0': '###/#.#/#.#/#.#/###', '1': '.#./##./.#./.#./###', '2': '##./..#/.#./#../###', '3': '##./..#/.#./..#/##.',
    '4': '#.#/#.#/###/..#/..#', '5': '###/#../##./..#/##.', '6': '.##/#../###/#.#/###', '7': '###/..#/.#./.#./.#.',
    '8': '###/#.#/###/#.#/###', '9': '###/#.#/###/..#/##.',
    ' ': '../../../../..', '.': '././././#', ',': '././././#/#', '!': '#/#/#/./#', '?': '##./..#/.#./.../.#.',
    "'": '#/#/./.', '"': '#.#/#.#/.../.../...', ':': './#/./#/.', ';': './#/././#/#', '-': '.../.../###/.../...',
    '+': '.../.#./###/.#./...', '=': '.../###/.../###/...', '(': '.#/#./#./#./.#', ')': '#./.#/.#/.#/#.',
    '[': '##/#./#./#./##', ']': '##/.#/.#/.#/##', '/': '..#/..#/.#./#../#..', '*': '#.#/.#./#.#/.../...',
    '%': '#.#/..#/.#./#../#.#', '&': '.#./#.#/.#./#.#/.##', '#': '#.#/###/#.#/###/#.#', '_': '.../.../.../.../###',
    '<': '..#/.#./#../.#./..#', '>': '#../.#./..#/.#./#..', '·': '././#/./.',
    '—': '.../.../###/.../...', '’': '#/#/./.',
}


def rows(ch):
    return FONT[ch].split('/')


def text_w(text):
    return sum(len(rows(c)[0]) + 1 for c in text) - 1


def stamp(d, x, y, text, col):
    for ch in text:
        g = rows(ch)
        for j, row in enumerate(g):
            for i, b in enumerate(row):
                if b == '#':
                    d.point((x + i, y + j), col)
        x += len(g[0]) + 1


def stamp_c(d, x0, x1, y, text, col):
    """Texto centrado entre x0 e x1, inclusive."""
    stamp(d, x0 + (x1 - x0 + 1 - text_w(text)) // 2, y, text, col)


def write_font():
    chars = list(FONT)
    cw, ch = 6, 7
    im = Image.new('RGBA', (cw * 16, ch * (len(chars) // 16 + 1)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    lines = []
    for n, c in enumerate(chars):
        x, y = n % 16 * cw, n // 16 * ch
        stamp(d, x, y, c, '#ffffff')
        w = len(rows(c)[0])
        lines.append(f'char id={ord(c)} x={x} y={y} width={w} height=6 xoffset=0 yoffset=0 xadvance={w + 1} page=0 chnl=15')
    im.save(ROOT / 'art/gallery_test/pixel_font.png')
    (ROOT / 'art/gallery_test/pixel_font.fnt').write_text('\n'.join([
        'info face="NightShift" size=8 bold=0 italic=0 charset="" unicode=1 stretchH=100 smooth=0 aa=0 padding=0,0,0,0 spacing=0,0 outline=0',
        f'common lineHeight=8 base=5 scaleW={im.width} scaleH={im.height} pages=1 packed=0 alphaChnl=0 redChnl=4 greenChnl=4 blueChnl=4',
        'page id=0 file="pixel_font.png"',
        f'chars count={len(chars)}',
        *lines, '']), encoding='utf-8')


def layer():
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def dither_h(d, x0, x1, y0, y1, col, strong=1.0):
    """Mancha de `col` que se desvanece da esquerda para a direita, em padrão ordenado."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if BAYER[y % 4][x % 4] / 16 < strong * (1 - (x - x0) / (x1 - x0 + 1)):
                d.point((x, y), col)


def dither_v(d, x0, x1, y0, y1, col, strong=1.0):
    """O mesmo, de cima para baixo."""
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            if BAYER[y % 4][x % 4] / 16 < strong * (1 - (y - y0) / (y1 - y0 + 1)):
                d.point((x, y), col)


def plate(d, x0, y0, x1, y1, fill=None, screws=False):
    """Peça de metal: contorno, cantos cortados, luz em cima, sombra em baixo. Todas iguais."""
    d.rectangle((x0 + 1, y0, x1 - 1, y1), INK)
    d.rectangle((x0, y0 + 1, x1, y1 - 1), INK)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), fill or SHELL[1])
    d.line((x0 + 2, y0 + 1, x1 - 2, y0 + 1), SHELL[3])
    d.line((x0 + 1, y0 + 2, x0 + 1, y1 - 2), SHELL[2])
    d.line((x0 + 2, y1 - 1, x1 - 2, y1 - 1), SHELL[0])
    d.line((x1 - 1, y0 + 2, x1 - 1, y1 - 2), SHELL[0])
    if screws:
        for x, y in ((x0 + 3, y0 + 3), (x1 - 3, y0 + 3), (x0 + 3, y1 - 3), (x1 - 3, y1 - 3)):
            d.point((x, y), SHELL[4])


def cast(d, x0, y0, x1, y1):
    """Sombra na parede: a luz vem do ecrã, à esquerda, logo cai sempre para a direita."""
    d.rectangle((x1 + 1, y0 + 2, x1 + 2, y1 + 1), WALL[0])
    d.line((x0 + 2, y1 + 1, x1, y1 + 1), WALL[0])


def mug(d, cx, y1):
    """Na escala dos outros objetos (5 px = 1 cm): 8 cm de largura por 9,5 de altura. O rádio mede 7 por 12."""
    y0 = y1 - MUG_H + 1
    arc = lambda x: round(3 * (1 - ((x - cx) / MUG_R) ** 2) ** .5)  # risca e base curvam como a boca
    for x in range(cx - MUG_R, cx + MUG_R + 1):
        u = x - cx + MUG_R
        d.line((x, y0 + 5, x, y1 - 3 + arc(x)), INK)
        if 0 < u < 2 * MUG_R:
            for y in range(y0 + 5, y1 - 3 + arc(x)):
                tone = PAPER[1] if u > 24 else PAPER[2]
                if 3 <= u <= 8:
                    tone = PAPER[3]
                elif u >= 35:
                    tone = PAPER[0]
                d.point((x, y), tone)
            d.line((x, y0 + 14 + arc(x), x, y0 + 18 + arc(x)), SHELL[3] if u <= 24 else SHELL[2])
    for i, hw in enumerate(MUG_RIM):
        y = y0 + i
        d.line((cx - hw, y, cx + hw, y), INK)
        if 0 < i < len(MUG_RIM) - 1:
            lip = min(MUG_RIM[i - 1:i + 2]) - 1  # o contorno fecha mesmo onde a curva dá um degrau
            d.line((cx - lip, y, cx + 4, y), PAPER[3])
            d.line((cx + 5, y, cx + lip, y), PAPER[2])
    for i, (hw, col) in enumerate(MUG_MOUTH):
        y = y0 + 2 + i
        d.line((cx - hw, y, cx + hw, y), INK)
        if col:
            inner = min(m[0] for m in MUG_MOUTH[i - 1:i + 2]) - 1
            d.line((cx - inner, y, cx + inner, y), col)
    for j, row in enumerate(MUG_HANDLE):
        for i, ch in enumerate(row):
            if ch != '.':
                d.point((cx + MUG_R + 1 + i, y0 + 13 + j), INK if ch == 'k' else PAPER[int(ch)])


def wall():
    im, d = layer()
    d.rectangle((0, 0, W, H), WALL[1])
    dither_h(d, 502, 575, 0, DESK_TOP, WALL[2], .9)
    dither_h(d, 502, 530, 0, DESK_TOP, WALL[3], .7)
    dither_v(d, 502, W - 1, 0, 40, WALL[0], .6)
    return im


def desk():
    im, d = layer()
    d.rectangle((0, DESK_TOP, W, DESK_FRONT - 1), WOOD[3])
    d.line((0, DESK_TOP, W, DESK_TOP), INK)
    d.line((0, DESK_TOP + 1, W, DESK_TOP + 1), WOOD[4])
    d.line((0, DESK_FRONT - 1, W, DESK_FRONT - 1), WOOD[2])
    d.rectangle((0, DESK_FRONT, W, H), WOOD[1])
    d.line((0, DESK_FRONT, W, DESK_FRONT), INK)
    dither_v(d, 0, W - 1, DESK_FRONT + 1, DESK_FRONT + 8, WOOD[0], .9)
    for y, x0, n in ((314, 512, 60), (324, 548, 74), (337, 506, 48), (348, 560, 66)):  # veio da madeira, só onde se vê
        d.line((x0, y, x0 + n, y), WOOD[2])
    # o ecrã ilumina o tampo por baixo e à frente dele; à direita a luz morre
    dither_h(d, 502, 575, DESK_TOP + 2, DESK_FRONT - 2, WOOD[4], 1)
    return im


def monitor():
    im, d = layer()
    x0, y0, x1, y1 = CASE
    fx, fy, fw, fh = FEED
    plate(d, x0, y0, x1, y1, SHELL[1])
    dither_v(d, x0 + 2, x1 - 2, y0 + 2, fy - 5, SHELL[2], 1)
    # rebordo em degrau à volta do vidro
    d.rectangle((fx - 4, fy - 4, fx + fw + 3, fy + fh + 3), SHELL[0])
    d.line((fx - 4, fy + fh + 3, fx + fw + 3, fy + fh + 3), SHELL[3])
    d.line((fx + fw + 3, fy - 3, fx + fw + 3, fy + fh + 3), SHELL[2])
    d.rectangle((fx - 2, fy - 2, fx + fw + 1, fy + fh + 1), INK)
    d.rectangle((fx, fy, fx + fw - 1, fy + fh - 1), (0, 0, 0, 0))
    # vidro curvo: os quatro cantos do ecrã iguais
    for cx, cy, sx, sy in ((fx, fy, 1, 1), (fx + fw - 1, fy, -1, 1), (fx, fy + fh - 1, 1, -1), (fx + fw - 1, fy + fh - 1, -1, -1)):
        for a, b in ((0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (0, 2), (0, 3)):
            d.point((cx + sx * a, cy + sy * b), INK)
    # Base: tudo centrado na mesma linha, com a mesma margem do ecrã dos dois lados
    mid = (fy + fh + 4 + y1 - 1) // 2
    name = 'VIGIL CCTV'
    pw = text_w(name) + 8
    d.rectangle((fx, mid - 4, fx + pw - 1, mid + 4), INK)
    d.rectangle((fx + 1, mid - 3, fx + pw - 2, mid + 3), SHELL[0])
    stamp_c(d, fx, fx + pw - 1, mid - 2, name, SHELL[4])
    right = fx + fw - 1
    box_x = right - 8
    d.rectangle((box_x, mid - 4, right, mid + 4), INK)
    d.rectangle((box_x + 2, mid - 2, right - 2, mid + 2), LED)
    for x in (box_x - 12, box_x - 24):  # botões: mesma altura da luz
        d.ellipse((x - 4, mid - 4, x + 4, mid + 4), INK)
        d.ellipse((x - 3, mid - 3, x + 3, mid + 3), SHELL[3])
        d.line((x, mid - 3, x, mid - 1), SHELL[4])
    return im


def clutter():
    im, d = layer()
    # Prancheta (o texto é o Label Objectives)
    x0, y0, x1, y1 = CLIP
    cast(d, x0, y0, x1, y1)
    d.rectangle((x0 + 1, y0, x1 - 1, y1), INK)
    d.rectangle((x0, y0 + 1, x1, y1 - 1), INK)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y1 - 1), WOOD[2])
    dither_h(d, x0 + 1, x0 + 30, y0 + 1, y1 - 1, WOOD[3], .9)
    d.rectangle((x0 + 4, y0 + 4, x1 - 4, y1 - 4), PAPER[2])
    d.line((x0 + 4, y0 + 4, x0 + 4, y1 - 5), PAPER[3])
    d.line((x0 + 4, y0 + 4, x1 - 5, y0 + 4), PAPER[3])
    d.line((x1 - 4, y0 + 5, x1 - 4, y1 - 4), PAPER[0])
    d.line((x0 + 4, y1 - 4, x1 - 4, y1 - 4), PAPER[0])
    cx = (x0 + x1) // 2
    d.rectangle((cx - 12, y0 - 4, cx + 12, y0 + 6), INK)
    d.rectangle((cx - 11, y0 - 3, cx + 11, y0 + 5), SHELL[3])
    d.line((cx - 11, y0 - 3, cx + 11, y0 - 3), SHELL[4])
    d.line((cx - 11, y0 + 5, cx + 11, y0 + 5), SHELL[2])

    # Medidor e painel da porta: mesma peça, título no mesmo sítio
    for x0_, y0_, x1_, y1_ in (SUSP, DOOR):
        cast(d, x0_, y0_, x1_, y1_)
        plate(d, x0_, y0_, x1_, y1_)
    stamp(d, DOOR[0] + 6, DOOR[1] + 5, 'DOOR', SHELL[4])

    # Escala da noite presa à parede, na metade esquerda da coluna
    nx0, ny0, nx1, ny1 = 514, 178, 562, 240
    cast(d, nx0, ny0, nx1, ny1)
    d.rectangle((nx0, ny0, nx1, ny1), INK)
    d.rectangle((nx0 + 1, ny0 + 1, nx1 - 1, ny1 - 1), PAPER[2])
    d.line((nx0 + 1, ny0 + 1, nx0 + 1, ny1 - 1), PAPER[3])
    d.line((nx1 - 1, ny0 + 1, nx1 - 1, ny1 - 1), PAPER[0])
    ncx = (nx0 + nx1) // 2
    d.rectangle((ncx - 1, ny0 - 2, ncx + 1, ny0), RED)
    stamp_c(d, nx0 + 1, nx1 - 1, ny0 + 5, 'NIGHT', INK)
    stamp_c(d, nx0 + 1, nx1 - 1, ny0 + 11, 'SHIFT', INK)
    for y in range(ny0 + 20, ny1 - 3, 5):
        d.line((nx0 + 5, y, nx0 + 7, y), PAPER[0])
        d.line((nx0 + 10, y, nx1 - 5 - (y * 7 % 11), y), PAPER[0])

    # Caneca, por baixo da escala: o corpo fica centrado com a folha, a asa fica de fora
    mug(d, ncx, FLOOR - 1)

    # Rádio, na metade direita, encostado à mesma margem da coluna
    rx0, rx1 = 592, 628
    ry0 = 238
    d.line((rx0 + 2, FLOOR, rx1 + 3, FLOOR), WOOD[1])
    plate(d, rx0, ry0, rx1, FLOOR - 1)
    d.rectangle((rx1 - 8, ry0 - 30, rx1 - 6, ry0), INK)
    d.line((rx1 - 7, ry0 - 29, rx1 - 7, ry0 - 1), SHELL[3])
    for y in range(ry0 + 6, ry0 + 26, 3):
        d.line((rx0 + 5, y, rx1 - 5, y), SHELL[0])
    d.rectangle((rx0 + 5, ry0 + 29, rx1 - 5, ry0 + 39), INK)
    d.rectangle((rx0 + 6, ry0 + 30, rx1 - 6, ry0 + 38), GLASS)
    stamp_c(d, rx0, rx1, ry0 + 45, 'RADIO', SHELL[4])

    # Consola, com a largura do monitor: teclas (monitor.gd), visor e ajuda
    plate(d, *CONSOLE, screws=False)
    lx0, lx1 = FEED[0], FEED[0] + FEED[2] - 1
    d.rectangle((lx0, 325, lx1, 338), INK)
    d.rectangle((lx0 + 1, 326, lx1 - 1, 337), GLASS)
    return im


def write_pxo(layers, path):
    def meta(n):
        return {"blend_mode": 0, "clipping_mask": False, "effects": [], "locked": False, "metadata": {}, "name": n,
                "new_cels_linked": False, "opacity": 1.0, "parent": -1, "type": 0, "ui_color": "(0.0, 0.0, 0.0, 0.0)", "visible": True}
    cel = {"metadata": {}, "opacity": 1.0, "ui_color": "(0.0, 0.0, 0.0, 0.0)", "z_index": 0}
    data = {"brushes": [], "color_mode": 5, "current_frame": 0, "current_layer": 0, "export_file_format": 0,
            "export_file_name": path.stem, "fps": 6.0, "frames": [{"cels": [cel] * len(layers), "duration": 1.0, "metadata": {}}],
            "guides": [], "layers": [meta(n) for n in layers], "metadata": {}, "palettes": [],
            "pixelorama_version": "v1.1.8-stable", "project_current_palette_name": "", "pxo_version": 5, "reference_images": [],
            "size_x": W, "size_y": H, "symmetry_points": [W - 0.5, H - 0.5], "tags": [], "tile_mode_x_basis_x": W, "tile_mode_x_basis_y": 0,
            "tile_mode_y_basis_x": 0, "tile_mode_y_basis_y": H, "tilesets": [], "user_data": "", "vanishing_points": []}
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('data.json', json.dumps(data))
        z.writestr('mimetype', 'image/pxo')
        b = io.BytesIO()
        flatten(layers).save(b, 'PNG')
        z.writestr('preview.png', b.getvalue())
        for i, im in enumerate(layers.values(), 1):
            z.writestr(f'image_data/frames/1/layer_{i}', im.tobytes())
            z.writestr(f'image_data/frames/1/indices_layer_{i}', b'\0')


def flatten(layers):
    out = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for im in layers.values():
        out.alpha_composite(im)
    return out


def build():
    layers = {'Parede': wall(), 'Secretaria': desk(), 'Monitor': monitor(), 'Objetos': clutter()}
    # O monitor fura as camadas de baixo: é por ali que se vê o jogo.
    x, y, w, h = FEED
    for name in ('Parede', 'Secretaria'):
        layers[name].paste((0, 0, 0, 0), (x, y, x + w, y + h))
    flat = flatten(layers)
    assert flat.getpixel((x + w // 2, y + h // 2))[3] == 0, 'o buraco do ecrã tem de ser transparente'
    return layers, flat


if __name__ == '__main__':
    layers, flat = build()
    write_pxo(layers, ROOT / 'art/monitor_frame.pxo')
    flat.save(ROOT / 'art/gallery_test/monitor_frame.png')
    write_font()
