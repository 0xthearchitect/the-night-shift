#!/usr/bin/env python3
"""Gera art/thief.pxo e art/guard.pxo: 32x32, 4 frames a andar para baixo, cima e lado (virado à direita)."""
import io, json, sys, zipfile
from pathlib import Path
from PIL import Image

SIZE = 32
REPO = Path(__file__).resolve().parent.parent


def hx(s):
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def pal(**kw):
    return {k: hx(v) for k, v in kw.items()}


def put(im, grid, x, y, colors):
    for j, row in enumerate(grid.split()):
        for i, ch in enumerate(row):
            if ch != '.':
                im.putpixel((x + i, y + j), colors[ch])


def shadow(im, w=9):
    for y, half in ((28, w - 2), (29, w), (30, w), (31, w - 3)):
        for x in range(16 - half, 16 + half):
            im.putpixel((x, y), (10, 10, 20, 90))


# ---------- pernas: em baixo/cima desenham-se a partir de uma coluna; a que não apoia sobe ----------
LEG_ROWS = ['kOpPk', 'kOpPk', 'kppPk', 'kppPk', 'kpPPk', 'kjjWk', 'kkkkk']
LEGS_SIDE = {
    'stand': """.....kppppPPk... .....kOppPk..... .....kOppPk..... .....kpppPk..... .....kppPPk..... .....kppPPk..... .....kjjjWWk.... .....kkkkkkk....""",
    'near': """.....kppppPPk... ....kPPkOppk.... ...kPPPkOpppk... ...kPPk..kOppk.. ..kPPk...kpppk.. ..kPPk....kpPPk. .kWWWk....kjjjWk .kkkkk....kkkkkk""",
    'far': """.....kppppPPk... ....kOpkPPPk.... ...kOppkkPPPk... ...kOpk...kPPk.. ..kOpk....kPPk.. ..kppk....kPPPk. .kjjWk....kWWWWk .kkkkk....kkkkkk""",
}


def legs_front(im, f, colors, x0, gap=1):
    """f: 0/2 juntas, 1 sobe a da direita, 3 sobe a da esquerda."""
    lift = {0: (0, 0), 1: (0, 2), 2: (0, 0), 3: (2, 0)}[f]
    for side, xl in enumerate((x0 + 2, x0 + 6 + gap)):
        for j, row in enumerate(LEG_ROWS):
            yy = 24 + j - lift[side]
            put(im, row, xl, yy, colors)
    put(im, 'k' + 'p' * (5 + gap) + 'P' * 3 + 'k', x0 + 2, 23, colors)


# ---------- ladrão de museu: gorro, máscara de olhos, camisola às riscas, luvas, bolsa e tela enrolada ----------
THIEF = pal(k='15131e', R='ffa24a', r='e67a24', Q='a8521a', f='ffc27a', m='1a1820', M='3c3a52', w='f5f1e6', e='15131e',
            z='f2c9a2', s='e0ae85', S='b67f5d', c='e8e0c8', C='b5ad9f', n='2a3358', N='3f4c7c', g='8a5a30', G='5e3c20',
            x='a8713c', j='d8d0bc', L='1f1e30', y='d9ab3e', i='f4dc80', p='37405f', O='4c5880', P='262c47', W='3a2820', H='4a4860', A='26242f',
            t='9a7a44', a='d8b98a', u='b0383c', U='6d1a28', d='7a5230', D='3e2815')
T_HEAD = {
    'down': """....kkkkkk.... ..kkRRrrrrkk.. .kRRrrrrrrrQk. .kfrfrfrfrfQk. .kfrfrfrfrfrk. .kQQQQQQQQQQk. .kmMmmmmmmmmk. .kmwemmmmwemk. .kzsmmssmmsSk. .kzssSSSsssSk. ..ksssAAssSk.. ...kSSSSSSk...""",
    'up': """....kkkkkk.... ..kkRRrrrrkk.. .kRRrrrrrrrQk. .kRrrrrrrrrQk. .kRrrrrrrrQQk. .kfrfrfrfrfQk. .kfrfrfrfrfrk. .kQQQQQQQQQQk. .kddddddDDDk.. ..kdddDDDDk... ..ksssssSSk... ...kSSSSSk....""",
    'side': """....kkkkkkk... ..kkRRRrrrrk.. .kRRRrrrrrrrk. .kRrrrrrrrrrk. .kfrfrfrfrfrk. .kfrfrfrfrfrk. .kQQQQQQQQQQk. .kddmmmmmmmmk. .kdDmMmwemmmk. .kdDssssssssk. ..kDsssssAAk.. ...kSSSSSSk...""",
}
T_BODY = {
    'down': """....kNNnnk.... ..kccccccCCk.. ..knNNNgnnnk.. ..kcccccgCCk.. ..knNNNNngnk.. ..kccccccCgk.. ..knNNNNnnnk.. ..kccccccCCk.. ..kLLLyyLLLk.. ..kppppPPPPk..""",
    'up': """....kNNnnk.... ..kccccccCCk.. ..knNNNNnnnk.. ..kccccccCCk.. ..knNNNNnnnk.. ..kccccccCCk.. ..knNNNNnnnk.. ..kccccccCCk.. ..kLLLLLLLLk.. ..kppppPPPPk..""",
    'side': """....kNNNnk.... ...kcccccCk... ...knNNgnnk... ...kcccgcCk... ...knNgnnnk... ...kcgcccCk... ...kgNNnnnk... ...kcccccCk... ...kLLLLLyk... ...kpppPPPk...""",
}
ARM_L = ".kk. kNnk kcCk kNnk kcCk kNnk kcCk kHAk kAAk .kk."
ARM_R = ".kk. knnk kCCk knnk kCCk knnk kCCk kHAk kAAk .kk."
ARM_S = ".kk. kNnk kcCk kNnk kcCk kNnk kcCk kHAk kAAk .kk."
BAG = """.kkkkkkk. kxxxxxxgk kxggggggk kGGGyGGGk kGGGiGGGk kgggggGGk kgggGGGGk kggGGGdGk .kkkkkkk."""
ROLL = """.kkkk. kaatak kauUak .kkkk. .kaatk .kaatk .kuuUk .kaatk .kaatk"""
BACK_BAG = """....kkkkkkkk.... ...kxxxxxxxgk... ..kxgggggggggk.. ..kxgggggggGGk.. ..kGGGGGGGGGGk.. ..kgggyyggGGGk.. ..kgggiiggGGGk.. ..kgggggggGGGk.. ..kggggGGGGGdk.. ..kgggGGGGGdGk.. ...kkkkkkkkkk..."""
FRAME_CORNER = """kkkkkkk. kiyyyyyk kyGGGGGk kyGuuuuk kyGuUUUk kyGuUUUk"""


def thief_frame(direction, f):
    L = {n: Image.new('RGBA', (SIZE, SIZE)) for n in ('Sombra', 'Bolsa atras', 'Pernas', 'Corpo', 'Bracos', 'Cabeca', 'Bolsa frente')}
    shadow(L['Sombra'])
    bob = -1 if f % 2 == 0 else 0
    y0 = 4 + bob
    x0 = 9
    swing = {0: 0, 1: 1, 2: 0, 3: -1}[f]
    put(L['Corpo'], T_BODY[direction], x0, y0 + 11, THIEF)
    put(L['Cabeca'], T_HEAD[direction], x0, y0, THIEF)
    if direction == 'side':
        put(L['Pernas'], LEGS_SIDE[('stand', 'near', 'stand', 'far')[f]], x0 - 1, 23, THIEF)
        put(L['Bolsa atras'], ROLL, 4, y0 + 2, THIEF)
        put(L['Bolsa atras'], BAG, 3, y0 + 11, THIEF)
        put(L['Bracos'], ARM_S, x0 + 5 + {0: 0, 1: 2, 2: 0, 3: -2}[f], y0 + 12, THIEF)
    else:
        legs_front(L['Pernas'], f, THIEF, x0)
        put(L['Bracos'], ARM_L, x0 - 1, y0 + 12 + swing, THIEF)
        put(L['Bracos'], ARM_R, x0 + 10, y0 + 12 - swing, THIEF)
        if direction == 'down':
            put(L['Bolsa atras'], ROLL, 24, y0 + 4, THIEF)
            put(L['Bolsa atras'], BAG, 21, y0 + 12, THIEF)
        else:
            put(L['Bolsa frente'], FRAME_CORNER, x0 - 1, y0 + 9, THIEF)
            put(L['Bolsa frente'], ROLL, x0 + 10, y0 + 6, THIEF)
            put(L['Bolsa frente'], BACK_BAG, x0 - 1, y0 + 10, THIEF)
    return L


# ---------- guarda: boné, bigode, dragonas, gravata, crachá, lanterna ----------
GUARD = pal(k='14162a', a='b6cdf2', b='8aa6dc', c='5f7cbd', D='4a66ab', E='1f2b55', T='1f2b55', t='33437e',
            N='3a4d8a', I='2f4075', M='1f2b55', V='0f1430', v='44558f', i='f4dc80', Y='d9ab3e',
            w='f5f1e6', e='15131e', z='f2c9a2', s='e0ae85', S='b67f5d', h='6a4129', H='4a2c1e', B='3a3a48',
            L='1a1820', y='d9ab3e', p='2a3260', O='3e4a88', P='1c2248', j='4a4860', W='1a1820', R='6a6a7c', Q='3a3a48', l='fff2b0', g='ffe07a')
G_HEAD = {
    'down': """...kkkkkkkk... ..kNNNNNNNNk.. .kNNNNiiNNIIk. .kNNNNYYNIIMk. .kIIIIIIIIMMk. .kVvvVVVVVVVk. ..kzsssssSSk.. .kkweksswekSk. .kSzssSSssSkk. ..khhhhhhhhk.. ..kshHHHHhSk.. ...kssSSSSk...""",
    'up': """...kkkkkkkk... ..kNNNNNNNNk.. .kNNNNNNNIIIk. .kNNNNNNIIIMk. .kIIIIIIIMMMk. .kMMMMMMMMMMk. ..khhhhhhhHk.. .SkhhhhhHHHkS. .kShhhhHHHHSk. ..kHHHHHHHHk.. ..ksssssSSSk.. ...kSSSSSSk...""",
    'side': """...kkkkkkkk... ..kNNNNNNiNNk. .kNNNNNNNYIIk. .kNNNNNIIIIMk. .kIIIIIIIMMMk. .kMMMMMMVVVVVk ..kHHhzzzzsk.. ..kHhhsswesk.. ..kHkSssssSsk. ..kHHHshhhhk.. ...kSssssSk... ....kSSSSk....""",
}
G_BODY = {
    'down': """....kaaTTaak.... ..kEEaaTTbbEEk.. ..kaaabTTbbbck.. ..kaYYbTTbbbck.. ..kaYibTTbbDck.. ..kaabbTTbbbck.. ..kaabbbTbbbck.. ..kabbbbbbbbck.. ..kLLLLyyLLLLk.. ..kppppppPPPPk..""",
    'up': """....kaaaabbk.... ..kEEaaaabbEEk.. ..kaaabbbbbbck.. ..kaaabbbbbbck.. ..kaabbbbbbbck.. ..kaabbbbbbbck.. ..kaabbbbbbcck.. ..kabbbbbbbcck.. ..kLLLLLLLLLLk.. ..kppppppPPPPk..""",
    'side': """....kaabbk...... ...kEEaabbbk.... ...kaaabbYck.... ...kaaabbick.... ...kaabbbbck.... ...kaabbbbck.... ...kabbbbbbk.... ...kabbbbbbk.... ...kLLLLLLyk.... ...kpppPPPPk....""",
}
G_ARM_L = ".kk. kaak kabk kbbk kbck kcDk kDDk kssk kSSk .kk."
G_ARM_R = ".kk. kbck kbck kbck kcck kcDk kDDk kssk kSSk .kk."
G_ARM_S = ".kk. kaak kabk kbbk kbck kcDk kDDk kssk kSSk .kk."
TORCH_DOWN = "kkkkkk .kRQk. .kRQk. kQQQQk kllggk"
TORCH_SIDE = ".....kk. kkkkkkgk kRQQQklk kRQQQklk kkkkkkgk .....kk."


def guard_frame(direction, f):
    L = {n: Image.new('RGBA', (SIZE, SIZE)) for n in ('Sombra', 'Pernas', 'Corpo', 'Bracos', 'Cabeca', 'Lanterna')}
    shadow(L['Sombra'], 10)
    bob = -1 if f % 2 == 0 else 0
    y0 = 4 + bob
    x0 = 8
    swing = {0: 0, 1: 1, 2: 0, 3: -1}[f]
    put(L['Corpo'], G_BODY[direction], x0, y0 + 11, GUARD)
    put(L['Cabeca'], G_HEAD[direction], x0 + 1, y0, GUARD)
    if direction == 'side':
        put(L['Pernas'], LEGS_SIDE[('stand', 'near', 'stand', 'far')[f]], x0, 23, GUARD)
        ax, ay = x0 + 6 + {0: 0, 1: 1, 2: 0, 3: -1}[f], y0 + 12
        put(L['Bracos'], G_ARM_S, ax, ay, GUARD)
        put(L['Lanterna'], TORCH_SIDE, ax + 3, ay + 6, GUARD)
    else:
        legs_front(L['Pernas'], f, GUARD, x0, gap=3)
        put(L['Bracos'], G_ARM_L, x0 - 1, y0 + 12 + swing, GUARD)
        rx, ry = x0 + 13, y0 + 12 - swing
        put(L['Bracos'], G_ARM_R, rx, ry, GUARD)
        if direction == 'down':  # de costas fica à frente do corpo, escondida
            put(L['Lanterna'], TORCH_DOWN, rx - 1, ry + 8, GUARD)
    return L


# ---------- .pxo ----------
DIRS = ('down', 'up', 'side')


def write_pxo(path, frames, tags, fps=8.0):
    """frames: lista de {camada: imagem}. tags: lista de (nome, cor, primeira, última), a contar de 1."""
    names = list(frames[0])
    SIZE = frames[0][names[0]].width

    def layer(n):
        return {"blend_mode": 0, "clipping_mask": False, "effects": [], "locked": False, "metadata": {}, "name": n,
                "new_cels_linked": False, "opacity": 1.0, "parent": -1, "type": 0,
                "ui_color": "(0.0, 0.0, 0.0, 0.0)", "visible": True}
    cel = {"metadata": {}, "opacity": 1.0, "ui_color": "(0.0, 0.0, 0.0, 0.0)", "z_index": 0}
    data = {"brushes": [], "color_mode": 5, "current_frame": 0, "current_layer": len(names) - 1,
            "export_file_format": 0, "export_file_name": path.stem, "fps": fps,
            "frames": [{"cels": [cel] * len(names), "duration": 1.0, "metadata": {}} for _ in frames],
            "guides": [], "layers": [layer(n) for n in names], "metadata": {}, "palettes": [],
            "pixelorama_version": "v1.1.8-stable", "project_current_palette_name": "", "pxo_version": 5,
            "reference_images": [], "size_x": SIZE, "size_y": SIZE, "symmetry_points": [SIZE / 2 - .5, SIZE / 2 - .5],
            "tags": [{"name": n, "color": c, "from": a, "to": b, "user_data": ""} for n, c, a, b in tags],
            "tile_mode_x_basis_x": SIZE, "tile_mode_x_basis_y": 0, "tile_mode_y_basis_x": 0,
            "tile_mode_y_basis_y": SIZE, "tilesets": [], "user_data": "", "vanishing_points": []}

    def flat(fr):
        out = Image.new('RGBA', (SIZE, SIZE))
        for n in names:
            out.alpha_composite(fr[n])
        return out
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('data.json', json.dumps(data))
        z.writestr('mimetype', 'image/pxo')
        b = io.BytesIO()
        flat(frames[0]).save(b, 'PNG')
        z.writestr('preview.png', b.getvalue())
        for i, fr in enumerate(frames, 1):
            for j, n in enumerate(names, 1):
                z.writestr(f'image_data/frames/{i}/layer_{j}', fr[n].tobytes())
                z.writestr(f'image_data/frames/{i}/indices_layer_{j}', b'\0')
    return [flat(fr) for fr in frames]


def walk(frame_fn, color):
    frames = [frame_fn(d, f) for d in DIRS for f in range(4)]
    return frames, [(f'walk_{d}', color, 4 * i + 1, 4 * i + 4) for i, d in enumerate(DIRS)]


if __name__ == '__main__':
    t = write_pxo(REPO / 'art/thief.pxo', *walk(thief_frame, 'ff8c26ff'))
    g = write_pxo(REPO / 'art/guard.pxo', *walk(guard_frame, '6f8fd0ff'))
    if len(sys.argv) > 1:  # folha de revisão
        sheet = Image.new('RGBA', (SIZE * 12, SIZE * 4))
        for k, fr in enumerate(t + g):
            sheet.paste(fr, ((k % 12) * SIZE, (k // 12) * SIZE * 2))
        sheet.save(sys.argv[1])
