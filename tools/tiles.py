#!/usr/bin/env python3
"""Tileset do museu (estilo de art/museum_room.pxo).

  python3 tools/tiles.py art               gera art/tiles_museum.{png,pxo} e art/tiles.tres
  python3 tools/tiles.py paint levels/x.tscn   escolhe os tiles certos para o mapa pintado

"paint" só olha para o que já é parede ou chão, por isso podes correr as vezes que quiseres.
"""
import base64, io, json, re, struct, sys, zipfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
COLS = 16
ROOM_W, ROOM_H = 30, 17
SOURCE = 1  # o atlas 0 de tiles.tres é o provisório


def hx(s, a=255):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), a)


C = {k: hx(v) for k, v in dict(
    cream='dcd2b8', cream2='c9bea3', taupe='a3987f', taupe2='8f8570', grout='7d7360',
    red='8e2430', red2='6d1a28', red3='b0383c', gold='d9ab3e', gold2='f4dc80', gold3='9a6f22', gold4='5f4216',
    paper='28504f', paper2='325e5c', paper3='1e3c3d',
    wood='6a4129', wood2='84563a', wood4='2f1c15',
    stone='4a4144', stone2='5f5558', stone3='332c31', stone4='221d24',
    white='f5f1e6', marble='d8d4ca', marble2='a9a8ad', marble3='76798a',
    sky='7fb2cf', sky2='b4d3d6', hill='5f8f55', mount='7b7f96',
    sea='23506e', sea2='3a7a94', dark='2a2420', skin='e0ae85', dress='3c2740', fruit='c9402f', fruit2='e0963a', jar='89a9bf',
).items()}
SHADOW = (20, 14, 26, 80)


class Tile:
    def __init__(self, size=16):
        self.im = Image.new('RGBA', (size, 16))

    def rect(self, x, y, w, h, c):
        for j in range(y, y + h):
            for i in range(x, x + w):
                if 0 <= i < self.im.width and 0 <= j < 16:
                    self.im.putpixel((i, j), c)
        return self

    def px(self, x, y, c):
        return self.rect(x, y, 1, 1, c)


# ---------- chão ----------
def floor_tile(light, variant):
    base, vein = (C['cream'], C['cream2']) if light else (C['taupe'], C['taupe2'])
    t = Tile().rect(0, 0, 16, 16, base)
    t.rect(0, 15, 16, 1, C['grout']).rect(15, 0, 1, 15, C['grout'])
    # veios à mão, sem dois tiles iguais; a variante 0 é lisa para o chão descansar a vista
    for x, y in {0: [], 1: [(3,3),(4,4),(5,4),(6,5),(7,6)], 2: [(11,2),(10,3),(9,3),(9,4),(8,5),(7,5)],
                 3: [(4,10),(5,10),(6,11),(7,12),(8,12),(9,13)]}[variant]:
        t.px(x, y, vein)
    return t


# ---------- tapete ----------
def carpet_tile(n=False, e=False, s=False, w=False, concave=None, motif=False):
    t = Tile().rect(0, 0, 16, 16, C['red'])
    # orla: 1 vermelho, 1 dourado, 2 escuro, de fora para dentro
    if n: t.rect(0, 2, 16, 2, C['red2']).rect(0, 1, 16, 1, C['gold3']).rect(0, 0, 16, 1, C['red'])
    if s: t.rect(0, 12, 16, 2, C['red2']).rect(0, 14, 16, 1, C['gold3']).rect(0, 15, 16, 1, C['red'])
    if w: t.rect(2, 0, 2, 16, C['red2']).rect(1, 0, 1, 16, C['gold3']).rect(0, 0, 1, 16, C['red'])
    if e: t.rect(12, 0, 2, 16, C['red2']).rect(14, 0, 1, 16, C['gold3']).rect(15, 0, 1, 16, C['red'])
    if n and w: t.rect(0, 0, 4, 4, C['red2']).rect(1, 1, 3, 1, C['gold3']).rect(1, 1, 1, 3, C['gold3']).rect(0, 0, 4, 1, C['red']).rect(0, 0, 1, 4, C['red'])
    if n and e: t.rect(12, 0, 4, 4, C['red2']).rect(12, 1, 3, 1, C['gold3']).rect(14, 1, 1, 3, C['gold3']).rect(12, 0, 4, 1, C['red']).rect(15, 0, 1, 4, C['red'])
    if s and w: t.rect(0, 12, 4, 4, C['red2']).rect(1, 14, 3, 1, C['gold3']).rect(1, 12, 1, 3, C['gold3']).rect(0, 15, 4, 1, C['red']).rect(0, 12, 1, 4, C['red'])
    if s and e: t.rect(12, 12, 4, 4, C['red2']).rect(12, 14, 3, 1, C['gold3']).rect(14, 12, 1, 3, C['gold3']).rect(12, 15, 4, 1, C['red']).rect(15, 12, 1, 4, C['red'])
    if concave == 'nw': t.rect(0, 0, 4, 4, C['red2']).rect(1, 0, 1, 2, C['gold3']).rect(0, 1, 2, 1, C['gold3']).px(0, 0, C['red'])
    if concave == 'ne': t.rect(12, 0, 4, 4, C['red2']).rect(14, 0, 1, 2, C['gold3']).rect(14, 1, 2, 1, C['gold3']).px(15, 0, C['red'])
    if concave == 'sw': t.rect(0, 12, 4, 4, C['red2']).rect(1, 14, 1, 2, C['gold3']).rect(0, 14, 2, 1, C['gold3']).px(0, 15, C['red'])
    if concave == 'se': t.rect(12, 12, 4, 4, C['red2']).rect(14, 14, 1, 2, C['gold3']).rect(14, 14, 2, 1, C['gold3']).px(15, 15, C['red'])
    if motif:
        for dx, dy in ((0,-2),(-2,0),(2,0),(0,2)): t.px(8+dx, 8+dy, C['gold3'])
        t.px(8, 8, C['gold'])
    return t


# ---------- paredes ----------
def top_tile(n, e, w, ne, nw):
    """Topo de pedra. n/e/w = chão desse lado; ne/nw = chão só na diagonal (canto côncavo)."""
    t = Tile().rect(0, 0, 16, 16, C['stone'])
    t.rect(8, 3, 1, 10, C['stone3'])  # junta; fora da 1.ª e da última linha, que o ecrã pode cortar
    if n: t.rect(0, 1, 16, 1, C['stone2']).rect(0, 0, 16, 1, C['stone4'])
    if w: t.rect(1, 0, 1, 16, C['stone2']).rect(0, 0, 1, 16, C['stone4'])
    if e: t.rect(14, 0, 1, 16, C['stone2']).rect(15, 0, 1, 16, C['stone4'])
    if ne: t.px(15, 0, C['stone4']).px(14, 0, C['stone2']).px(15, 1, C['stone2'])
    if nw: t.px(0, 0, C['stone4']).px(1, 0, C['stone2']).px(0, 1, C['stone2'])
    return t


def face_tile(left, right, n_floor):
    """Face da parede, comprimida num tile. left/right: cont(inua), abut (encosta a parede), free (ponta)."""
    t = Tile()
    if n_floor: t.rect(0, 0, 16, 1, C['stone4']).rect(0, 1, 16, 1, C['stone2']).rect(0, 2, 16, 1, C['stone4'])
    else: t.rect(0, 0, 16, 1, C['stone']).rect(0, 1, 16, 1, C['stone3']).rect(0, 2, 16, 1, C['stone4'])
    t.rect(0, 3, 16, 1, C['white'])
    for x in range(0, 16, 4): t.rect(x, 4, 2, 1, C['marble2'])
    t.rect(0, 5, 16, 7, C['paper'])
    for x, y in ((3,6),(11,6),(7,9),(15,9)): t.px(x, y, C['paper2']).px(x-1, y, C['paper2']).px(x, y+1, C['paper3'])
    t.rect(0, 12, 16, 1, C['gold2'])
    t.rect(0, 13, 16, 2, C['wood']).rect(2, 13, 12, 1, C['wood2'])
    t.rect(0, 15, 16, 1, C['wood4'])
    if left == 'abut': t.rect(0, 5, 1, 11, C['stone4'])
    if right == 'abut': t.rect(15, 5, 1, 11, C['stone4'])
    if left == 'free':  # pilastra de mármore: lê-se como ombreira nas portas
        t.rect(0, 2, 1, 14, C['stone4']).rect(1, 3, 1, 13, C['white']).rect(2, 3, 1, 13, C['marble']).rect(3, 3, 1, 13, C['marble3'])
    if right == 'free':
        t.rect(15, 2, 1, 14, C['stone4']).rect(12, 3, 1, 13, C['white']).rect(13, 3, 1, 13, C['marble']).rect(14, 3, 1, 13, C['marble3'])
    return t


# ---------- decoração (sem colisão, camada Decor) ----------
def shadow_tile(n, w):
    t = Tile()
    for y in range(16):
        for x in range(16):
            if n and (y < 4 or (y < 7 and (x + y) % 2 == 0)): t.px(x, y, SHADOW)
            elif w and (x < 2 or (x < 4 and (x + y) % 2 == 0)): t.px(x, y, SHADOW)
    return t


def frame(t, x, y, w, h):
    t.rect(x, y, w, h, C['gold3']).rect(x, y, w, 1, C['gold2']).rect(x, y, 1, h, C['gold2'])
    t.rect(x+1, y+1, w-2, h-2, C['gold']).rect(x+1, y+1, w-2, h-2, C['dark'])
    return x+1, y+1, w-2, h-2


def painting(kind, wide=False):
    t = Tile(32 if wide else 16)
    x, y, w, h = frame(t, 2, 3, 28 if wide else 12, 10)
    if kind == 'land':
        t.rect(x, y, w, 3, C['sky']).rect(x, y+2, w, 1, C['sky2'])
        for i in range(w):
            m = abs(i % 10 - 5) // 2
            t.rect(x+i, y+1+m, 1, 3, C['mount'])
        t.rect(x, y+h-3, w, 3, C['hill'])
    elif kind == 'sea':
        t.rect(x, y, w, h-4, C['sky']).rect(x, y+h-4, w, 4, C['sea'])
        for i in range(x, x+w, 5): t.rect(i, y+h-2, 2, 1, C['sea2'])
        t.rect(x+w//2, y+1, 1, h-5, C['white']).rect(x+w//2-3, y+h-5, 7, 1, C['wood'])
    elif kind == 'portrait':
        t.rect(x+1, y+h-3, w-2, 3, C['dress']).rect(x+w//2-2, y+1, 4, 4, C['skin']).rect(x+w//2-2, y, 4, 1, C['wood'])
    else:
        t.rect(x, y+h-2, w, 2, C['wood']).rect(x+w//2-2, y+1, 3, h-3, C['jar'])
        t.px(x+1, y+h-3, C['fruit']).px(x+w-2, y+h-3, C['fruit2'])
    return t


def sconce():
    t = Tile()
    t.rect(7, 7, 2, 4, C['gold']).px(7, 7, C['gold2']).rect(6, 6, 4, 1, C['gold2']).rect(7, 5, 2, 1, C['white'])
    return t


def rosette():
    """48x48, sobre o tapete: 9 tiles no centro da sala."""
    im = Image.new('RGBA', (48, 48))
    for j in range(-18, 19):
        for i in range(-18, 19):
            d = abs(i) + abs(j)
            if d <= 18:
                k = 'gold3' if d >= 17 else 'red2' if d >= 14 else 'gold' if d >= 12 else 'red3' if d >= 7 else 'gold2' if d >= 5 else 'red2'
                im.putpixel((24+i, 24+j), C[k])
    return [[im.crop((x*16, y*16, x*16+16, y*16+16)) for x in range(3)] for y in range(3)]


# ---------- registo ----------
TILES = {}      # nome -> (ax, ay)
SOLID = set()   # nomes dos tiles de parede (com colisão)
IMAGES = []     # (ax, ay, camada, imagem)


class Atlas:
    x = y = 0
    @classmethod
    def section(cls):
        if cls.x: cls.x, cls.y = 0, cls.y + 1
    @classmethod
    def add(cls, name, im, layer, solid=False):
        cells = im.width // 16
        if cls.x + cells > COLS: cls.x, cls.y = 0, cls.y + 1
        TILES[name] = (cls.x, cls.y)
        for i in range(cells):
            IMAGES.append((cls.x + i, cls.y, layer, im.crop((i*16, 0, i*16+16, 16))))
            if cells > 1: TILES[f'{name}{i}'] = (cls.x + i, cls.y)
        if solid: SOLID.add(name)
        cls.x += cells


def build():
    add = Atlas.add
    for light in (True, False):
        for v in range(4): add(f'floor_{int(light)}_{v}', floor_tile(light, v).im, 'Chao')
    Atlas.section()
    add('carpet', carpet_tile().im, 'Tapete'); add('carpet_motif', carpet_tile(motif=True).im, 'Tapete')
    for edges in ('n','e','s','w','ne','nw','se','sw'):
        add(f'carpet_{edges}', carpet_tile(**{k: True for k in edges}).im, 'Tapete')
    for c in ('ne','nw','se','sw'):
        add(f'carpet_c{c}', carpet_tile(concave=c).im, 'Tapete')
    Atlas.section()
    for n in (0, 1):
        for e in (0, 1):
            for w in (0, 1):
                for ne in ((0, 1) if not n and not e else (0,)):
                    for nw in ((0, 1) if not n and not w else (0,)):
                        add(f'top_{n}{e}{w}{ne}{nw}', top_tile(n, e, w, ne, nw).im, 'Paredes', True)
    Atlas.section()
    for nf in (0, 1):
        for l in ('cont', 'abut', 'free'):
            for r in ('cont', 'abut', 'free'):
                add(f'face_{l}_{r}_{nf}', face_tile(l, r, nf).im, 'Paredes', True)
    Atlas.section()
    add('shadow_n', shadow_tile(True, False).im, 'Decor')
    add('shadow_w', shadow_tile(False, True).im, 'Decor')
    add('shadow_nw', shadow_tile(True, True).im, 'Decor')
    add('sconce', sconce().im, 'Decor')
    for k in ('land', 'sea', 'portrait', 'still'):
        add(f'pic_{k}', painting(k).im, 'Decor')
    add('wide_land', painting('land', True).im, 'Decor')
    add('wide_sea', painting('sea', True).im, 'Decor')
    Atlas.section()
    for y, row in enumerate(rosette()):
        for x, im in enumerate(row):
            add(f'rosette_{x}_{y}', im, 'Decor')


# ---------- art ----------
def write_tres():
    lines = ['[gd_resource type="TileSet" format=3]', '',
             '[ext_resource type="Texture2D" path="res://art/placeholder_tiles.png" id="1_fgxyd"]',
             '[ext_resource type="Texture2D" path="res://art/tiles_museum.png" id="2_museum"]', '',
             '[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_2lwq0"]',
             'texture = ExtResource("1_fgxyd")', '0:0/0 = 0', '1:0/0 = 0',
             '1:0/0/physics_layer_0/polygon_0/points = PackedVector2Array(-8, -8, 8, -8, 8, 8, -8, 8)', '',
             '[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_museum"]',
             'texture = ExtResource("2_museum")']
    placed = {}
    for name, pos in TILES.items():
        placed.setdefault(pos, name)
    for (x, y), name in sorted(placed.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        lines.append(f'{x}:{y}/0 = 0')
        if name in SOLID:
            lines.append(f'{x}:{y}/0/physics_layer_0/polygon_0/points = PackedVector2Array(-8, -8, 8, -8, 8, 8, -8, 8)')
    lines += ['', '[resource]', 'physics_layer_0/collision_layer = 1', 'physics_layer_0/collision_mask = 0',
              'sources/0 = SubResource("TileSetAtlasSource_2lwq0")',
              f'sources/{SOURCE} = SubResource("TileSetAtlasSource_museum")', '']
    (ROOT / 'art/tiles.tres').write_text('\n'.join(lines))


def write_pxo(layers, w, h):
    def layer(n):
        return {"blend_mode":0,"clipping_mask":False,"effects":[],"locked":False,"metadata":{},"name":n,
                "new_cels_linked":False,"opacity":1.0,"parent":-1,"type":0,"ui_color":"(0.0, 0.0, 0.0, 0.0)","visible":True}
    cel = {"metadata":{},"opacity":1.0,"ui_color":"(0.0, 0.0, 0.0, 0.0)","z_index":0}
    data = {"brushes":[],"color_mode":5,"current_frame":0,"current_layer":0,"export_file_format":0,
            "export_file_name":"tiles_museum","fps":6.0,"frames":[{"cels":[cel]*len(layers),"duration":1.0,"metadata":{}}],
            "guides":[],"layers":[layer(n) for n in layers],"metadata":{},"palettes":[],
            "pixelorama_version":"v1.1.8-stable","project_current_palette_name":"","pxo_version":5,"reference_images":[],
            "size_x":w,"size_y":h,"symmetry_points":[w-0.5,h-0.5],"tags":[],"tile_mode_x_basis_x":w,"tile_mode_x_basis_y":0,
            "tile_mode_y_basis_x":0,"tile_mode_y_basis_y":h,"tilesets":[],"user_data":"","vanishing_points":[]}
    flat = Image.new('RGBA', (w, h))
    for im in layers.values(): flat.alpha_composite(im)
    with zipfile.ZipFile(ROOT / 'art/tiles_museum.pxo', 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('data.json', json.dumps(data)); z.writestr('mimetype', 'image/pxo')
        b = io.BytesIO(); flat.save(b, 'PNG'); z.writestr('preview.png', b.getvalue())
        for i, im in enumerate(layers.values(), 1):
            z.writestr(f'image_data/frames/1/layer_{i}', im.tobytes())
            z.writestr(f'image_data/frames/1/indices_layer_{i}', b'\0')
    flat.save(ROOT / 'art/tiles_museum.png')


def art():
    h = (max(y for _, y, _, _ in IMAGES) + 1) * 16
    layers = {n: Image.new('RGBA', (COLS*16, h)) for n in ('Chao', 'Tapete', 'Paredes', 'Decor')}
    for x, y, name, im in IMAGES:
        layers[name].paste(im, (x*16, y*16))
    write_pxo(layers, COLS*16, h)
    write_tres()
    print(f'{len(IMAGES)} tiles, atlas {COLS*16}x{h}, {len(SOLID)} de parede')


# ---------- paint ----------
def wall_tile(solid, painted_or_void, x, y):
    is_s = lambda a, b: (a, b) in solid or (a, b) not in painted_or_void
    n, e, w = not is_s(x, y-1), not is_s(x+1, y), not is_s(x-1, y)
    if not is_s(x, y+1):
        def side(dx):
            if not is_s(x+dx, y): return 'free'
            return 'abut' if is_s(x+dx, y+1) else 'cont'
        return f'face_{side(-1)}_{side(1)}_{int(n)}'
    ne = not n and not e and not is_s(x+1, y-1)
    nw = not n and not w and not is_s(x-1, y-1)
    return f'top_{int(n)}{int(e)}{int(w)}{int(ne)}{int(nw)}'


def carpet_cells(floor):
    out = set()
    for rx, ry in {(x // ROOM_W, y // ROOM_H) for x, y in floor}:
        ox, oy = rx * ROOM_W, ry * ROOM_H
        west = [y for y in range(ROOM_H) if (ox, oy+y) in floor]
        east = [y for y in range(ROOM_H) if (ox+ROOM_W-1, oy+y) in floor]
        north = [x for x in range(ROOM_W) if (ox+x, oy) in floor]
        south = [x for x in range(ROOM_W) if (ox+x, oy+ROOM_H-1) in floor]
        spans = [(0, 17, y, y+1) for y in west] + [(14, ROOM_W, y, y+1) for y in east]
        spans += [(x, x+1, 0, 10) for x in north] + [(x, x+1, 7, ROOM_H) for x in south]
        spans.append((14, 17, 7, 10))
        for x0, x1, y0, y1 in spans:
            out |= {(ox+x, oy+y) for x in range(x0, x1) for y in range(y0, y1) if (ox+x, oy+y) in floor}
    return out


def carpet_name(c, x, y):
    n, e, s, w = (x, y-1) not in c, (x+1, y) not in c, (x, y+1) not in c, (x-1, y) not in c
    if n and s: s = False  # tapete com 1 tile de largura só acontece encostado a parede interior
    if e and w: w = False
    edges = ('n' if n else '') + ('s' if s else '') + ('e' if e else '') + ('w' if w else '')
    if edges: return f'carpet_{edges}'
    for key, dx, dy in (('ne',1,-1),('nw',-1,-1),('se',1,1),('sw',-1,1)):
        if (x+dx, y+dy) not in c: return f'carpet_c{key}'
    # losango a cada dois tiles na linha ou coluna central
    if (y % ROOM_H == 8 and x % 2 == 0) or (x % ROOM_W == 15 and y % 2 == 0): return 'carpet_motif'
    return 'carpet'


def encode(cells):
    out = struct.pack('<H', 0)
    for (x, y), (ax, ay) in sorted(cells.items()):
        out += struct.pack('<hhHHHH', x, y, SOURCE, ax, ay, 0)
    return base64.b64encode(out).decode()


def paint(path):
    wall_atlas = {TILES[n] for n in SOLID}
    text = Path(path).read_text()
    m = re.search(r'(\[node name="Walls"[^\n]*\n)tile_map_data = PackedByteArray\("([^"]+)"\)\n', text)
    raw = base64.b64decode(m.group(2))
    solid, floor = set(), set()
    for i in range(2, len(raw), 12):
        x, y, src, ax, ay, _ = struct.unpack('<hhHHHH', raw[i:i+12])
        is_wall = (ax, ay) == (1, 0) if src == 0 else (ax, ay) in wall_atlas
        (solid if is_wall else floor).add((x, y))
    painted = solid | floor
    carpet = carpet_cells(floor)
    walls, decor = {}, {}
    for x, y in solid:
        walls[(x, y)] = TILES[wall_tile(solid, painted, x, y)]
    for x, y in floor:
        if (x, y) in carpet:
            walls[(x, y)] = TILES[carpet_name(carpet, x, y)]
        else:
            v = ((x * 73856093) ^ (y * 19349663)) % 7
            walls[(x, y)] = TILES[f'floor_{int((x + y) % 2 == 0)}_{v if v < 4 else 0}']
        # sombra projetada pela parede de cima e pela da esquerda
        n, w = (x, y-1) in solid, (x-1, y) in solid
        if n or w:
            decor[(x, y)] = TILES['shadow_nw' if n and w else 'shadow_n' if n else 'shadow_w']
    # rosácea e quadros: por sala
    pics = ['pic_land', 'pic_portrait', 'pic_sea', 'pic_still']
    for rx, ry in sorted({(x // ROOM_W, y // ROOM_H) for x, y in floor}):
        ox, oy = rx * ROOM_W, ry * ROOM_H
        cells = [(ox+14+i, oy+7+j) for j in range(3) for i in range(3)]
        if all(c in carpet for c in cells):
            for j in range(3):
                for i in range(3):
                    decor[(ox+14+i, oy+7+j)] = TILES[f'rosette_{i}_{j}']
        k = rx * 3 + ry
        # parede norte: quadro, candeeiro, quadro largo, candeeiro, quadro; espelhado à direita
        for col, name in ((3, pics[k % 4]), (5, 'sconce'), (6, 'wide_land0'), (7, 'wide_land1'), (8, 'sconce'), (10, pics[(k+1) % 4]),
                          (19, pics[(k+2) % 4]), (21, 'sconce'), (22, 'wide_sea0'), (23, 'wide_sea1'), (24, 'sconce'), (26, pics[(k+3) % 4])):
            c = (ox+col, oy)
            if c in solid and (ox+col, oy+1) in floor:
                decor[c] = TILES[name]
    text = text.replace(m.group(0), f'{m.group(1)}tile_map_data = PackedByteArray("{encode(walls)}")\n')
    # camada Decor: mesmo z da Walls (-1), por baixo das peças e das personagens
    text = re.sub(r'\[node name="Decor".*?\n\n', '', text, flags=re.S)
    if 'id="tiles"' not in text:
        text = re.sub(r'(\[ext_resource[^\n]*\n)(\n\[node name="Main")',
                      r'\1[ext_resource type="TileSet" path="res://art/tiles.tres" id="tiles"]\n\2', text, count=1)
    node = ('[node name="Decor" type="TileMapLayer" parent="."]\nz_index = -1\n'
            f'tile_map_data = PackedByteArray("{encode(decor)}")\ntile_set = ExtResource("tiles")\n\n')
    walls_end = text.index('[node name="Walls"')
    next_node = text.index('[node name=', walls_end + 1)
    text = text[:next_node] + node + text[next_node:]
    Path(path).write_text(text)
    print(f'{path}: {len(walls)} tiles, {len(decor)} decor, {len(carpet)} de tapete')


if __name__ == '__main__':
    build()
    if sys.argv[1:2] == ['art']:
        art()
    elif sys.argv[1:2] == ['paint']:
        for p in sys.argv[2:]: paint(p)
    else:
        sys.exit(__doc__)
