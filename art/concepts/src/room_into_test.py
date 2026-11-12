"""Põe uma sala desenhada (ex.: egypt.py) na cena de teste, sem a reconstruir.
Uso: python3 art/concepts/src/room_into_test.py egypt 1 1
Só troca as células dessa sala: Walls, Decor, GalleryFloor e os objetos altos (nós <Sala>Obj<n> em GalleryOver).
Os tiles novos juntam-se ao atlas do teste; os repetidos reaproveitam-se. Pode correr-se de novo depois de mexer no desenho."""
import base64, re, struct, sys
from pathlib import Path
from PIL import Image

name, RX, RY = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
REPO = Path('.').resolve()
SRC_DIR = REPO/'art/concepts/src'
ns = {'__name__': 'room'}
sys.argv = [str(SRC_DIR/f'{name}.py'), str(SRC_DIR), str(REPO/'art/concepts/teste'), str(REPO)]
exec(compile((SRC_DIR/f'{name}.py').read_text(), sys.argv[0], 'exec'), ns)
L, g, extra, T = ns['L'], ns['g'], ns['extra'], ns['T']
solid = {(x, y) for y in range(17) for x in range(30) if g[y][x] == '#'} | set(extra)

# as mesmas camadas que o gallery.py: chão, parede (com o que está em células sólidas) e objetos altos por cima
floor_im = L['Chao'].copy(); floor_im.alpha_composite(L['Tapete'])
wall_im = Image.new('RGBA', floor_im.size)
for k in ('Paredes', 'Quadros', 'Sombras'): wall_im.alpha_composite(L[k])
over_im = Image.new('RGBA', floor_im.size)
topdown = ns.get('TOPDOWN', False)
for y in range(17):
    for x in range(30):
        cell = L['Objetos'].crop((x*T, y*T, x*T+T, y*T+T))
        # TOPDOWN: o objeto inteiro é objeto alto (passa-se por trás dele); a colisão fica só na base, no extra da sala
        (over_im if topdown or (x, y) not in solid else wall_im).alpha_composite(cell, (x*T, y*T))

OUTD = REPO/'art/gallery_test'
ACOLS, SRC = 32, 2
atlas_im = Image.open(OUTD/'atlas.png').convert('RGBA')
tres = (OUTD/'tiles.tres').read_text()
head, gal = tres.split('[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_gal"]')
gal_body, tail = gal.split('\n\n[resource]', 1)
used = [tuple(map(int, m.groups())) for m in re.finditer(r'\n(\d+):(\d+)/0 = 0', gal_body)]
solid_t = {tuple(map(int, m.groups())) for m in re.finditer(r'\n(\d+):(\d+)/0/physics_layer_0', gal_body)}
known = {}
for p in used:
    known.setdefault((atlas_im.crop((p[0]*T, p[1]*T, p[0]*T+T, p[1]*T+T)).tobytes(), p in solid_t), p)
n_used = max(p[1]*ACOLS + p[0] for p in used) + 1
new_tiles = []

def tile_of(im, x, y, sol):
    global n_used
    c = im.crop((x*T, y*T, x*T+T, y*T+T))
    key = (c.tobytes(), sol)
    if key not in known:
        known[key] = (n_used % ACOLS, n_used // ACOLS); n_used += 1
        new_tiles.append((known[key], c, sol))
    return known[key]

# Objetos altos separados pelo desenho, não pela grelha: duas coisas só são o mesmo objeto se os píxeis
# se tocarem (com 1 px de folga). Assim um tile pode ter metade de um objeto e metade de outro, e cada
# um desvanece sozinho. As sombras e os brilhos soltos vão para o objeto opaco mais perto.
W_, H_ = over_im.size
A = over_im.getchannel('A').tobytes()
def label(seeds, ok):
    lab, q = dict(seeds), list(seeds)
    for i, j in q:  # cresce a partir das sementes, em largura
        for dj in (-1, 0, 1):
            for di in (-1, 0, 1):
                n = (i+di, j+dj)
                if n not in lab and 0 <= n[0] < W_ and 0 <= n[1] < H_ and ok(n):
                    lab[n] = lab[(i, j)]; q.append(n)
    return lab
solid_px = {(i, j) for j in range(H_) for i in range(W_) if A[j*W_+i] > 200}
comp_of, ids = {}, iter(range(10**6))
for p in solid_px:  # componentes opacas, ligadas também na diagonal
    if p not in comp_of:
        comp_of.update(label({p: next(ids)}, lambda n: n in solid_px))
# a folga de 1 px: une componentes cujos píxeis distam 2 (há um píxel vazio entre eles)
parent = {k: k for k in set(comp_of.values())}
def root(k):
    while parent[k] != k: parent[k] = parent[parent[k]]; k = parent[k]
    return k
for (i, j), k in comp_of.items():
    for di, dj in ((2, 0), (0, 2), (2, 2), (2, -2), (2, 1), (1, 2), (2, -1), (-1, 2)):
        o = comp_of.get((i+di, j+dj))
        if o is not None and root(o) != root(k): parent[root(o)] = root(k)
comp_of = {p: root(k) for p, k in comp_of.items()}
size = {}
for k in comp_of.values(): size[k] = size.get(k, 0) + 1
big = {p: k for p, k in comp_of.items() if size[k] >= 12}  # menos que isto é um brilho solto: junta-se ao vizinho
owner_px = label(big, lambda n: A[n[1]*W_+n[0]] > 0)
src = over_im.load()
pieces = {}  # componente -> imagem só com os píxeis dela
for p, k in owner_px.items():
    if k not in pieces: pieces[k] = Image.new('RGBA', over_im.size)
    pieces[k].putpixel(p, src[p])

floor_cells, wall_cells, over_parts = {}, {}, []
for y in range(17):
    for x in range(30):
        c = (RX*30+x, RY*17+y)
        floor_cells[c] = tile_of(floor_im, x, y, False)
        wall_cells[c] = tile_of(wall_im, x, y, (x, y) in solid)
for k, im in pieces.items():
    part = {}
    for y in range(17):
        for x in range(30):
            if im.crop((x*T, y*T, x*T+T, y*T+T)).getbbox():
                part[(RX*30+x, RY*17+y)] = (tile_of(im, x, y, False), im)
    over_parts.append(part)

rows = n_used // ACOLS + 1
if rows * T > atlas_im.height:
    bigger = Image.new('RGBA', (ACOLS*T, rows*T)); bigger.paste(atlas_im); atlas_im = bigger
for (ax, ay), c, _ in new_tiles:
    atlas_im.paste(c, (ax*T, ay*T))
atlas_im.save(OUTD/'atlas.png')
lines = []
for (ax, ay), _, sol in new_tiles:
    lines.append(f'{ax}:{ay}/0 = 0')
    if sol: lines.append(f'{ax}:{ay}/0/physics_layer_0/polygon_0/points = PackedVector2Array(-8, -8, 8, -8, 8, 8, -8, 8)')
gal_body = gal_body + ('\n' + '\n'.join(lines) if lines else '')
(OUTD/'tiles.tres').write_text(head + '[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_gal"]' + gal_body + '\n\n[resource]' + tail)
print('tiles novos', len(new_tiles), 'atlas', atlas_im.size)

# ---------- cena ----------
def dec(b):
    raw = base64.b64decode(b); out = {}
    for i in range(2, len(raw), 12):
        x, y, s, ax, ay, alt = struct.unpack('<hhHHHH', raw[i:i+12]); out[(x, y)] = (s, ax, ay, alt)
    return out
def enc(cells):
    out = struct.pack('<H', 0)
    for (x, y), v in sorted(cells.items()):
        out += struct.pack('<hhHHHH', x, y, *v)
    return base64.b64encode(out).decode()
def in_room(c): return c[0]//30 == RX and c[1]//17 == RY

scene = REPO/'levels/museum_gallery_test.tscn'
t = scene.read_text()
def patch(node_re, cells):
    global t
    m = re.search(node_re + r'tile_map_data = PackedByteArray\("([^"]*)"\)', t)
    assert m, node_re
    data = {c: v for c, v in dec(m.group(1)).items() if not in_room(c)}
    data.update({c: (SRC, a[0], a[1], 0) for c, a in cells.items()})
    t = t[:m.start(1)] + enc(data) + t[m.end(1):]
patch(r'\[node name="Walls"[^\n]*\n', wall_cells)
patch(r'\[node name="Decor"[^\n]*\nz_index = -1\n', {})
patch(r'\[node name="GalleryFloor"[^\n]*\nz_index = -2\n', floor_cells)

# objetos altos: cada um na sua camada, para desvanecer sozinho quando tapa alguém
prefix = name.capitalize() + 'Obj'
t = re.sub(rf'\n\[node name="{prefix}\d+" type="TileMapLayer" parent="GalleryOver"\]\n(?:[^\[\n][^\n]*\n)*', '\n', t)
def opaque(c, im):
    x, y = c[0]-RX*30, c[1]-RY*17
    return im.crop((x*T, y*T, x*T+T, y*T+T)).getchannel('A').point(lambda a: 255 if a > 200 else 0).getbbox()
comps = []
for part in over_parts:
    # a base que só espreita 1 ou 2 px para o tile de baixo fica à parte, para a caixa do objeto não descer por ela
    feet = {c for c, (_, im) in part.items() if (b := opaque(c, im)) is None or b[3]-b[1] <= 2}
    comps += [{c: part[c]} for c in feet]
    if len(feet) < len(part):
        comps.append({c: v for c, v in part.items() if c not in feet})
nodes = ''
for i, comp in enumerate(sorted(comps, key=lambda comp: min(comp))):
    xs, ys = [], []
    for (cx, cy), (_, im) in comp.items():
        b = opaque((cx, cy), im)
        if b: xs += [cx*T+b[0], cx*T+b[2]]; ys += [cy*T+b[1], cy*T+b[3]]
    box = (min(xs), min(ys), max(xs)-min(xs), max(ys)-min(ys)) if xs else (0, 0, 0, 0)
    nodes += f'''
[node name="{prefix}{i}" type="TileMapLayer" parent="GalleryOver"]
tile_map_data = PackedByteArray("{enc({c: (SRC, *v[0], 0) for c, v in comp.items()})}")
tile_set = ExtResource("tiles")
metadata/box = Rect2({box[0]}, {box[1]}, {box[2]}, {box[3]})
'''
t = t.rstrip('\n') + '\n' + nodes

# peças da sala com arte própria (piece_lit.gd, como as da Great Gallery)
for node, file in ns.get('PIECES', {}).items():
    rid = f'p_{file}'
    if f'id="{rid}"' not in t:
        t = t.replace('[sub_resource', f'[ext_resource type="Texture2D" path="res://art/gallery_test/{file}.png" id="{rid}"]\n\n[sub_resource', 1)
    m = re.search(rf'(\[node name="{node}" type="StaticBody2D" parent="Pieces"[^\n]*\]\nposition = [^\n]*\n)((?:[^\[\n][^\n]*\n)*)', t)
    assert m, node
    body = re.sub(r'(script|art|art_empty) = [^\n]*\n', '', m.group(2))
    t = t[:m.start(2)] + f'script = ExtResource("6_plit")\nart = ExtResource("{rid}")\nart_empty = ExtResource("12_pe")\n' + body + t[m.end(2):]
scene.write_text(t)
print('cena ok:', name, 'objetos', len(comps))
