"""Constrói a cópia de teste: atlas da Great Gallery e levels/museum_gallery_test.tscn."""
import base64, re, struct, sys
from pathlib import Path
SP = Path(sys.argv[1]); REPO = Path(sys.argv[3])
src = (SP/'concepts.py').read_text().split('# ---------- correr ----------')[0]
exec(src)
OUTD = REPO/'art/gallery_test'
RX, RY = 2, 1
wall = '#'+'.'*28+'#'
N = '####....####......####....####'
door = '#'*14+'...'+'#'*13
rows = [door]*4 + [wall]*3 + ['.'*30]*3 + [wall]*3 + ['##'+'.'*26+'##', N, N, '#'*30]
g = grid(rows); L = layers()
floor_checker(L, g)
runner(L, mitre(L, 0, 7, 30, 3) + mitre(L, 14, 0, 3, 7))
for j in range(-18,19):
    for i in range(-18,19):
        d = abs(i)+abs(j)
        if d <= 18:
            k = 'gold3' if d >= 17 else 'red2' if d >= 14 else 'gold' if d >= 12 else 'red3' if d >= 7 else 'gold2' if d >= 5 else 'red2'
            px(L['Tapete'], 248+i, 136+j, C[k])
draw_walls(L, g, 3)
f, la, se, po, st, st2 = (ns[k] for k in ('frame','landscape','sea','portrait','still','still2'))
for args, fn in (((26,25,32,23),po),((72,24,68,24),la),((152,25,32,23),st),((304,25,32,23),st2),((348,24,68,24),se),((428,25,32,23),lambda *a: po(*a, dress='red2', hair='gold3'))):
    fn(*f(*args))
    x,y,w,h = args
    rect(L['Quadros'], x+w//2-3, y+h+1, 6, 1, C['gold2'])
for x in (63, 145, 340, 420):
    rect(L['Quadros'], x, 33, 3, 6, C['gold']); rect(L['Quadros'], x-1, 30, 5, 3, C['gold2']); rect(L['Quadros'], x, 28, 3, 2, C['white'])
S, A, B, M, BR = ns['statue'], ns['amphora'], ns['bust'], ns['MARBLE'], ns['BRONZE']
ns['rope'](72, 144, 80); ns['rope'](352, 408, 80)
bl = [(2,5),(26,5),(4,11),(25,11),(14,14)]
for b_ in bl: dais(b_[0], b_[1], 2, 2)
S(3*T, 7*T-6, BR); S(27*T, 7*T-6, M)
ns['column'](9*T+8, 6*T+15); ns['column'](21*T+8, 6*T+15)
A(5*T, 13*T-6); S(26*T, 13*T-6, BR)
ns['column'](9*T+8, 11*T+15); ns['column'](21*T+8, 11*T+15)
S(15*T, 16*T-6, M)
vitrine(5*T-6, 15*T+12, 44, ns['coins'], 26); vitrine(23*T-6, 15*T+12, 44, ns['crown'], 26)
ns['plant'](12*T+8, 15*T+14); ns['plant'](17*T+8, 15*T+14)
extra = cells2(bl) + [(9,6),(21,6),(9,11),(21,11),(12,15),(17,15)]
extra += [(x,y) for x0 in (4,22) for x in range(x0,x0+4) for y in (14,15)]
extra += [(x,4) for x in range(4,9)] + [(x,4) for x in range(22,26)]  # cordões
solid = {(x,y) for y in range(17) for x in range(30) if g[y][x]=='#'} | set(extra)

# fatiar: cada célula dá um tile, repetidos só uma vez
floor_im = L['Chao'].copy(); floor_im.alpha_composite(L['Tapete'])
wall_im = new()
for k in ('Paredes','Quadros','Sombras'): wall_im.alpha_composite(L[k])
over_im = new()
for y in range(17):
    for x in range(30):
        box = (x*T, y*T, x*T+T, y*T+T)
        cell = L['Objetos'].crop(box)
        (wall_im if (x,y) in solid else over_im).alpha_composite(cell, (x*T, y*T))
atlas = {}   # (bytes, solido) -> índice
tiles_px = []
def tile_of(im, x, y, sol):
    c = im.crop((x*T, y*T, x*T+T, y*T+T))
    key = (c.tobytes(), sol)
    if key not in atlas:
        atlas[key] = len(tiles_px); tiles_px.append((c, sol))
    return atlas[key]
ACOLS = 32
def pos(i): return (i % ACOLS, i // ACOLS)
floor_cells, wall_cells, over_cells = {}, {}, {}
for y in range(17):
    for x in range(30):
        c = (RX*30+x, RY*17+y)
        floor_cells[c] = pos(tile_of(floor_im, x, y, False))
        wall_cells[c] = pos(tile_of(wall_im, x, y, (x,y) in solid))
        if over_im.crop((x*T, y*T, x*T+T, y*T+T)).getbbox():
            over_cells[c] = pos(tile_of(over_im, x, y, False))
rows_a = len(tiles_px)//ACOLS + 1
sheet = Image.new('RGBA', (ACOLS*T, rows_a*T))
for i, (c, _) in enumerate(tiles_px):
    sheet.paste(c, (pos(i)[0]*T, pos(i)[1]*T))
sheet.save(OUTD/'atlas.png')
print('tiles', len(tiles_px), 'atlas', sheet.size, 'solidos', sum(s for _, s in tiles_px))

# TileSet próprio do teste: o partilhado mais este atlas
SRC = 2
tres = (REPO/'art/tiles.tres').read_text()
tres = tres.replace('[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_2lwq0"]',
    '[ext_resource type="Texture2D" path="res://art/gallery_test/atlas.png" id="3_gal"]\n\n[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_2lwq0"]', 1)
body = ['[sub_resource type="TileSetAtlasSource" id="TileSetAtlasSource_gal"]', 'texture = ExtResource("3_gal")']
for i, (_, sol) in enumerate(tiles_px):
    x, y = pos(i)
    body.append(f'{x}:{y}/0 = 0')
    if sol: body.append(f'{x}:{y}/0/physics_layer_0/polygon_0/points = PackedVector2Array(-8, -8, 8, -8, 8, 8, -8, 8)')
tres = tres.replace('[resource]', '\n'.join(body) + '\n\n[resource]', 1)
tres = tres.replace('sources/1 = SubResource("TileSetAtlasSource_museum")', f'sources/1 = SubResource("TileSetAtlasSource_museum")\nsources/{SRC} = SubResource("TileSetAtlasSource_gal")')
(OUTD/'tiles.tres').write_text(tres)

# Sprites e peças
thief = Image.new('RGBA', (64,16)); guardsheet = Image.new('RGBA', (64,16))
z = zipfile.ZipFile(REPO/'art/accomplice.pxo')
for fr in range(4):
    a_, b_ = Image.new('RGBA',(16,16)), Image.new('RGBA',(16,16))
    for l in (1,2,3):
        im = Image.frombytes('RGBA',(16,16),z.read(f'image_data/frames/{fr+1}/layer_{l}'))
        a_.alpha_composite(im)
        if l != 2: b_.alpha_composite(im)
    for yy in range(16):
        for xx in range(16):
            r_,g_,bb,al = b_.getpixel((xx,yy))
            if al < 200: continue
            if (r_,g_,bb) in ((46,44,66),(74,72,104)): b_.putpixel((xx,yy),(38,52,110,255))
            if (r_,g_,bb) in ((58,58,92),(92,94,140)): b_.putpixel((xx,yy),(70,90,170,255))
            if (r_,g_,bb) == (255,140,38): b_.putpixel((xx,yy),(222,170,130,255))
    thief.paste(a_,(fr*16,0)); guardsheet.paste(b_,(fr*16,0))
thief.save(OUTD/'thief.png'); guardsheet.save(OUTD/'guard.png')
def piece_art(name, pal):
    L2 = layers()
    if pal is None: ns['pedestal'](16, 46, 8, 18)
    else: B(16, 46, pal)
    im = L2['Objetos'].crop((0,0,32,48)); im = im.crop((0, im.getbbox()[1], 32, 48)); im.save(OUTD/f'{name}.png')
piece_art('piece_marble', M); piece_art('piece_bronze', BR); piece_art('piece_empty', None)

# ---------- cena ----------
def enc(cells, src=SRC):
    out = struct.pack('<H', 0)
    for (x,y),(ax,ay) in sorted(cells.items()):
        out += struct.pack('<hhHHHH', x, y, src, ax, ay, 0)
    return base64.b64encode(out).decode()
def dec(b):
    raw = base64.b64decode(b); out = {}
    for i in range(2, len(raw), 12):
        x,y,s,ax,ay,alt = struct.unpack('<hhHHHH', raw[i:i+12]); out[(x,y)] = (s,ax,ay,alt)
    return out
def enc_full(cells):
    out = struct.pack('<H', 0)
    for (x,y),v in sorted(cells.items()):
        out += struct.pack('<hhHHHH', x, y, *v)
    return base64.b64encode(out).decode()
t = (REPO/'levels/museum.tscn').read_text()
t = t.replace('smart_guards = true\n', '')  # o teste continua com a patrulha fixa; a IA nova é outra experiência
def in_room(c): return c[0]//30 == RX and c[1]//17 == RY
m_w = re.search(r'(\[node name="Walls"[^\n]*\n)tile_map_data = PackedByteArray\("([^"]+)"\)\n', t)
w_all = {c:v for c,v in dec(m_w.group(2)).items() if not in_room(c)}
w_all.update({c:(SRC,a[0],a[1],0) for c,a in wall_cells.items()})
t = t.replace(m_w.group(0), f'{m_w.group(1)}tile_map_data = PackedByteArray("{enc_full(w_all)}")\ntile_set = ExtResource("tiles")\n')
m_d = re.search(r'(\[node name="Decor"[^\n]*\nz_index = -1\n)tile_map_data = PackedByteArray\("([^"]+)"\)\n', t)
d_all = {c:v for c,v in dec(m_d.group(2)).items() if not in_room(c)}
t = t.replace(m_d.group(0), f'{m_d.group(1)}tile_map_data = PackedByteArray("{enc_full(d_all)}")\n')
t = t.replace('path="res://guard.gd"', 'path="res://art/gallery_test/guard_lit.gd"')
t = t.replace('path="res://art/tiles.tres"', 'path="res://art/gallery_test/tiles.tres"')
t = t.replace('[ext_resource type="TileSet"', '''[ext_resource type="Script" path="res://art/gallery_test/piece_lit.gd" id="6_plit"]
[ext_resource type="Script" path="res://art/gallery_test/accomplice_lit.gd" id="7_acc"]
[ext_resource type="Script" path="res://art/gallery_test/scanlines.gd" id="8_scan"]
[ext_resource type="Shader" path="res://art/gallery_test/scanlines.gdshader" id="9_scan"]
[ext_resource type="Texture2D" path="res://art/gallery_test/piece_marble.png" id="10_pm"]
[ext_resource type="Texture2D" path="res://art/gallery_test/piece_bronze.png" id="11_pb"]
[ext_resource type="Texture2D" path="res://art/gallery_test/piece_empty.png" id="12_pe"]
[ext_resource type="TileSet"''', 1)
t = t.replace('[node name="Main" unique_id', '[sub_resource type="ShaderMaterial" id="ShaderMaterial_scan"]\nshader = ExtResource("9_scan")\n\n[node name="Main" unique_id', 1)
t = t.replace('[node name="Walls" parent="." index="1"]', '[node name="CanvasModulate" parent="." index="0"]\ncolor = Color(0.46, 0.58, 0.5, 1)\n\n[node name="Walls" parent="." index="1"]', 1)
for name, tex in (('SadClown','10_pm'),('Sneeze','11_pb')):
    pat = re.compile(rf'(\[node name="{name}"[^\n]*\nposition = [^\n]*\n)script = ExtResource\("5_piece"\)\n')
    assert pat.search(t), name
    t = pat.sub(rf'\1script = ExtResource("6_plit")\nart = ExtResource("{tex}")\nart_empty = ExtResource("12_pe")\n', t, 1)
assert 'position = Vector2(1320, 456)' in t
t = t.replace('position = Vector2(1320, 456)', 'position = Vector2(1336, 456)', 1)  # longe da coluna
acc = re.compile(r'\[node name="Accomplice" parent="." index="3"\]\nposition = [^\n]*\n')
assert acc.search(t)
t = acc.sub(f'[node name="Accomplice" parent="." index="3"]\nposition = Vector2({(RX*30+6)*16+8}, {(RY*17+12)*16+8})\nscript = ExtResource("7_acc")\n', t, 1)
# cada objeto alto é uma camada própria, para desvanecer sozinho
def opaque(c):
    x, y = c[0]-RX*30, c[1]-RY*17
    return over_im.crop((x*T, y*T, x*T+T, y*T+T)).getchannel('A').point(lambda a: 255 if a > 200 else 0).getbbox()
def objects(cells):
    # pés de cordão têm 1 px de altura e colavam postes às colunas: não ligam nada
    feet = {c for c in cells if (b := opaque(c)) is None or b[3]-b[1] <= 2}
    out = [{c: cells[c]} for c in feet]
    left = set(cells) - feet
    while left:
        stack, comp = [left.pop()], {}
        while stack:
            c = stack.pop(); comp[c] = cells[c]
            for d in ((1,0),(-1,0),(0,1),(0,-1)):
                n = (c[0]+d[0], c[1]+d[1])
                if n in left: left.remove(n); stack.append(n)
        out.append(comp)
    return sorted(out, key=min)
def solid_box(comp):
    # só os píxeis opacos: as sombras no chão não contam como esconder alguém
    xs, ys = [], []
    for (cx, cy) in comp:
        b = opaque((cx, cy))
        if b:
            xs += [cx*T+b[0], cx*T+b[2]]; ys += [cy*T+b[1], cy*T+b[3]]
    return (min(xs), min(ys), max(xs)-min(xs), max(ys)-min(ys)) if xs else None
over_nodes = ''
for i, comp in enumerate(objects(over_cells)):
    box = solid_box(comp)
    if box is None:
        box = (0, 0, 0, 0)
    print('objeto', i, 'celulas', len(comp), 'caixa', box)
    over_nodes += f"""
[node name="Obj{i}" type="TileMapLayer" parent="GalleryOver"]
tile_map_data = PackedByteArray("{enc(comp)}")
tile_set = ExtResource("tiles")
metadata/box = Rect2({box[0]}, {box[1]}, {box[2]}, {box[3]})
"""
t = t.replace('[ext_resource type="TileSet"', '[ext_resource type="Script" path="res://art/gallery_test/over_fade.gd" id="13_fade"]\n[ext_resource type="TileSet"', 1)
t = t.rstrip('\n') + f'''

[node name="GalleryFloor" type="TileMapLayer" parent="."]
z_index = -2
tile_map_data = PackedByteArray("{enc(floor_cells)}")
tile_set = ExtResource("tiles")

[node name="GalleryOver" type="Node2D" parent="."]
z_index = 1
script = ExtResource("13_fade")
{over_nodes}
[node name="Scanlines" type="ColorRect" parent="."]
z_index = 3
material = SubResource("ShaderMaterial_scan")
offset_right = 480.0
offset_bottom = 272.0
mouse_filter = 2
script = ExtResource("8_scan")
'''
(REPO/'levels/museum_gallery_test.tscn').write_text(t)
print('cena ok; sólidos na sala', len(solid))
