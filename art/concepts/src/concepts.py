"""Maquetes de conceito. Nada aqui toca no jogo."""
import io, json, math, sys, zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
SP = Path(sys.argv[1]); OUT = Path(sys.argv[2]); REPO = Path(sys.argv[3])
ns = {}
exec(open(SP/'make_museum.py').read().split('# desenha de cima')[0], ns)
C, hx, new, rect, px, sprite, lathe = (ns[k] for k in ('C','hx','new','rect','px','sprite','lathe'))
C.update({k: hx(v) for k, v in dict(
    pale='e8e2d2', pale2='dfd8c6', paleline='cdc4ae', key='a3987f',
    sand='dcc08a', sand2='d2b47c', sand3='a8895a',
    oak='b58c60', oak2='987347',
    tc='bb7a52', tc2='ac6d48', tcline='7d4a30', slate='4a4854',
    fl='5f5d6a', fl2='53515e', flline='3e3d48',
    tz='d8d5cb', tzline='b9b6ab',
    vault='2f2c37', vault2='3d3945', vaultline='1f1d26',
    conc='8f8d86', conc2='86847d', concline='6f6d67', haz='e0b23a',
).items()})
BASE = dict(C)
W, H = 480, 272
T = 16

def layers():
    L = {k: new() for k in ('Chao','Tapete','Luz','Paredes','Quadros','Sombras','Objetos','Personagens')}
    ns['objs'] = L['Objetos']; ns['shadow'] = L['Sombras']; ns['art'] = L['Quadros']
    return L

def grid(rows):
    rows = [r.ljust(30, '#')[:30] for r in rows]
    assert len(rows) == 17
    return rows
def is_solid(g, x, y):
    if x < 0 or x >= 30 or y < 0 or y >= 17: return True
    return g[y][x] == '#'

# ---------- chão ----------
def floor_checker(L, g, a='cream', b='taupe', va='cream2', vb='taupe2', grout='grout', veins=True):
    import random
    r = random.Random(5)
    for y in range(17):
        for x in range(30):
            light = (x + y) % 2 == 0
            rect(L['Chao'], x*T, y*T, T, T, C[a] if light else C[b])
            rect(L['Chao'], x*T, y*T+15, T, 1, C[grout]); rect(L['Chao'], x*T+15, y*T, 1, T, C[grout])
            if veins and r.random() < .35:
                vx, vy, st = x*T+r.randint(3,11), y*T+r.randint(2,8), r.choice((-1,1))
                for _ in range(r.randint(3,6)):
                    px(L['Chao'], vx, vy, C[va] if light else C[vb]); vx += st; vy += r.choice((0,1,1))

def floor_slab(L, g, col='cream', col2='cream2', line='cream2', border='taupe', gold='gold3'):
    """Lajes grandes e calmas, com banda de pedra junto às paredes."""
    for y in range(17):
        for x in range(30):
            sx, sy = x // 2, y // 2
            c = C[col] if (sx + sy) % 2 == 0 else C[col2]
            rect(L['Chao'], x*T, y*T, T, T, c)
    for x in range(0, 480, 32): rect(L['Chao'], x, 0, 1, 272, C[line])
    for y in range(0, 272, 32): rect(L['Chao'], 0, y, 480, 1, C[line])
    for y in range(17):
        for x in range(30):
            if g[y][x] == '#': continue
            near = any(is_solid(g, x+dx, y+dy) for dx in (-1,0,1) for dy in (-1,0,1))
            if near:
                rect(L['Chao'], x*T, y*T, T, T, C[border])
                rect(L['Chao'], x*T, y*T+15, T, 1, C['grout']); rect(L['Chao'], x*T+15, y*T, 1, T, C['grout'])
    # filete dourado entre a banda e o centro
    for y in range(17):
        for x in range(30):
            if g[y][x] == '#': continue
            if any(is_solid(g, x+dx, y+dy) for dx in (-1,0,1) for dy in (-1,0,1)): continue
            for dx, dy, r in ((-1,0,(0,0,1,16)),(1,0,(15,0,1,16)),(0,-1,(0,0,16,1)),(0,1,(0,15,16,1))):
                nb = (x+dx, y+dy)
                if g[nb[1]][nb[0]] != '#' and any(is_solid(g, nb[0]+a, nb[1]+b) for a in (-1,0,1) for b in (-1,0,1)):
                    rect(L['Chao'], x*T+r[0], y*T+r[1], r[2], r[3], C[gold])

def floor_parquet(L, g, a='wood2', b='wood'):
    for y in range(0, 272, 8):
        for x in range(0, 480, 8):
            big = ((x//16) + (y//16)) % 2 == 0
            if big: # espinha simples: tábuas horizontais ou verticais por bloco
                rect(L['Chao'], x, y, 8, 8, C[a]); rect(L['Chao'], x, y+7, 8, 1, C[b])
            else:
                rect(L['Chao'], x, y, 8, 8, C[a]); rect(L['Chao'], x+7, y, 1, 8, C[b])

def inlay(L, cx, cy, r=26):
    """Rosácea embutida no mármore, em vez de em cima do tapete."""
    for j in range(-r, r+1):
        for i in range(-r, r+1):
            d = abs(i) + abs(j)
            if d <= r:
                c = C['gold3'] if d >= r-1 else C['taupe'] if d >= r-6 else C['cream'] if d >= r-8 else C['taupe2'] if d >= r-15 else C['gold'] if d >= r-17 else C['cream'] if d >= 3 else C['gold3']
                px(L['Tapete'], cx+i, cy+j, c)

# ---------- família de pisos: mesma grelha de 16 px, juntas de 1 px, mesmas rampas ----------
import random as _r
def f_diamond(L, g):
    im = L['Chao']
    for y in range(H):
        for x in range(W):
            u, v = (x+y)//32, (x-y+3200)//32
            c = C['cream'] if (u+v) % 2 == 0 else C['taupe']
            if (x+y) % 32 == 0 or (x-y) % 32 == 0: c = C['grout']
            px(im, x, y, c)
    for y in range(0, H, 32):
        for x in range(0, W, 32):
            for ox, oy in ((0,0),(16,16)):
                for dx, dy in ((0,0),(1,0),(-1,0),(0,1),(0,-1)):
                    px(im, x+ox+dx, y+oy+dy, C['gold'] if (dx,dy)==(0,0) else C['gold3'])

KEY = ["XXXXXXX.","X.....X.","X.XXX.X.","X.X.X.X.","X.X...X.","X.XXXXX.","X......."]
def f_pale(L, g):
    floor_slab(L, g, 'pale', 'pale2', 'paleline', 'paleline', 'gold3')
    im = L['Chao']
    for y in range(17):
        for x in range(30):
            if g[y][x] == '#': continue
            hor = is_solid(g,x,y-1) or is_solid(g,x,y+1)
            ver = is_solid(g,x-1,y) or is_solid(g,x+1,y)
            if hor == ver: continue
            for j, row in enumerate(KEY):
                for i in range(16):
                    if row[i % 8] == 'X':
                        px(im, x*T+i, y*T+4+j, C['key']) if hor else px(im, x*T+4+j, y*T+i, C['key'])

def f_sand(L, g):
    im = L['Chao']
    for row in range(17):
        off = 16 if row % 2 else 0
        for k in range(-1, 16):
            X = k*32 + off; Y = row*16
            c = C['sand'] if (k*7 + row*3) % 3 else C['sand2']
            rect(im, X, Y, 32, 16, c); rect(im, X, Y+15, 32, 1, C['sand3']); rect(im, X+31, Y, 1, 16, C['sand3'])

def f_parquet(L, g):
    im = L['Chao']
    for y in range(0, H, 16):
        for x in range(0, W, 16):
            hor = ((x//16)+(y//16)) % 2 == 0
            rect(im, x, y, 16, 16, C['oak'])
            for k in range(0, 16, 4):
                if hor: rect(im, x, y+k+3, 16, 1, C['oak2'])
                else: rect(im, x+k+3, y, 1, 16, C['oak2'])

def f_terra(L, g):
    im = L['Chao']
    for y in range(17):
        for x in range(30):
            rect(im, x*T, y*T, T, T, C['tc'] if (x+y)%2==0 else C['tc2'])
            rect(im, x*T, y*T+15, T, 1, C['tcline']); rect(im, x*T+15, y*T, 1, T, C['tcline'])
    for y in range(18):
        for x in range(31):
            for j in range(-2,3):
                for i in range(-2,3):
                    if abs(i)+abs(j) <= 2: px(im, x*T+i, y*T+j, C['tcline'])

def f_flag(L, g):
    im = L['Chao']
    for row in range(17):
        x = -((row*11) % 24)
        k = row
        while x < W:
            w = (32, 48, 24)[k % 3]
            rect(im, x, row*16, w, 16, C['fl'] if (k%2) else C['fl2'])
            rect(im, x, row*16+15, w, 1, C['flline']); rect(im, x+w-1, row*16, 1, 16, C['flline'])
            x += w; k += 1

def f_terrazzo(L, g):
    im = L['Chao']; rect(im, 0, 0, W, H, C['tz'])
    r = _r.Random(3); pal = [hx('a8a39a'), hx('8c8f96'), hx('c9896a'), hx('7f9c9a')]
    for _ in range(1900): px(im, r.randrange(W), r.randrange(H), r.choice(pal))
    for x in range(0, W, 48): rect(im, x, 0, 1, H, C['tzline'])
    for y in range(0, H, 48): rect(im, 0, y, W, 1, C['tzline'])

def f_vault(L, g):
    im = L['Chao']
    for y in range(17):
        for x in range(30):
            rect(im, x*T, y*T, T, T, C['vault2'] if (x+y)%2==0 else C['vault'])
            rect(im, x*T, y*T+15, T, 1, C['vaultline']); rect(im, x*T+15, y*T, 1, T, C['vaultline'])
    for y in range(0, H, 32):
        for x in range(0, W, 32):
            px(im, x, y, C['gold'])
            for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)): px(im, x+dx, y+dy, C['gold3'])

def f_concrete(L, g):
    im = L['Chao']; rect(im, 0, 0, W, H, C['conc'])
    r = _r.Random(9)
    for _ in range(1200): px(im, r.randrange(W), r.randrange(H), C['conc2'])
    for x in range(0, W, 64): rect(im, x, 0, 1, H, C['concline'])
    for y in range(0, H, 64): rect(im, 0, y, W, 1, C['concline'])

def hazard(L, cells):
    """Sem passadeira na zona de serviço: faixa de perigo na soleira."""
    im = L['Tapete']
    for x, y in cells:
        for j in range(T):
            for i in range(T):
                px(im, x*T+i, y*T+j, C['haz'] if ((i+j)//4) % 2 == 0 else C['black'])

FLOORS = {
 'xadrez': ('Xadrez clássico', floor_checker), 'diamantes': ('Xadrez em diamante', f_diamond),
 'meandro': ('Mármore claro com meandro', f_pale), 'arenito': ('Arenito', f_sand),
 'parquet': ('Parquet', f_parquet), 'terracota': ('Terracota', f_terra),
 'lajeado': ('Lajeado de ardósia', f_flag), 'terrazzo': ('Terrazzo', f_terrazzo),
 'cofre': ('Xadrez negro e ouro', f_vault), 'betao': ('Betão', f_concrete),
}
ZONES = {
 'Lobby':('xadrez','nobre'), 'Great Gallery':('xadrez','nobre'), 'Grand Hall':('diamantes','nobre'), 'Rotunda':('diamantes','nobre'),
 'Greek':('meandro','clara'), 'Sculpture':('meandro','clara'),
 'Egypt':('arenito','oeste'), 'Natural History':('parquet','oeste'), 'Asian Art':('terracota','oeste'),
 'Armory':('lajeado','este'), 'Modern Art':('terrazzo','este'),
 'Jewel Vault':('cofre','tesouro'), 'Storage':('betao','servico'), 'Loading Dock':('betao','servico'),
}
ZONE_COL = dict(nobre=(217,171,62), clara=(232,226,210), oeste=(224,138,74), este=(127,168,201), tesouro=(190,140,225), servico=(160,160,150))

# ---------- tapete ----------
def runner(L, cells):
    im = L['Tapete']
    S = set(cells)
    for x, y in S:
        rect(im, x*T, y*T, T, T, C['red'])
    for x, y in S:
        X, Y = x*T, y*T
        if (x, y-1) not in S: rect(im, X, Y+1, T, 1, C['gold3']); rect(im, X, Y+2, T, 2, C['red2'])
        if (x, y+1) not in S: rect(im, X, Y+14, T, 1, C['gold3']); rect(im, X, Y+12, T, 2, C['red2'])
        if (x-1, y) not in S: rect(im, X+1, Y, 1, T, C['gold3']); rect(im, X+2, Y, 2, T, C['red2'])
        if (x+1, y) not in S: rect(im, X+14, Y, 1, T, C['gold3']); rect(im, X+12, Y, 2, T, C['red2'])
    # textura: losangos discretos em todo o campo
    for x, y in S:
        if all((x+a, y+b) in S for a, b in ((0,-1),(0,1),(-1,0),(1,0))) and (x + y) % 2 == 0:
            for dx, dy in ((0,-2),(-2,0),(2,0),(0,2)): px(im, x*T+8+dx, y*T+8+dy, C['gold3'])
            px(im, x*T+8, y*T+8, C['gold'])

def mitre(L, x, y, w, h):
    return [(x+i, y+j) for i in range(w) for j in range(h)]

# ---------- paredes ----------
def face_pixel(h, H, x, X, column_x):
    if H == 16:
        if h == 0: return C['stone']
        if h == 1: return C['stone3']
        if h == 2: return C['stone4']
        if h == 3: return C['white']
        if h == 4: return C['marble2'] if column_x % 4 < 2 else C['paper3']
        if h <= 11: return C['paper2'] if (h == 7 and (column_x % 8) == 3) or (h == 10 and (column_x % 8) == 7) else C['paper']
        if h == 12: return C['gold2']
        if h <= 14: return C['wood']
        return C['wood4']
    if H == 32:
        if h == 0: return C['white']
        if h == 1: return C['marble']
        if h == 2: return C['marble3']
        if h == 3: return C['marble2'] if column_x % 4 < 2 else C['paper3']
        if h <= 22: return C['paper2'] if (h % 6 == 2 and (column_x + (h//6 % 2)*4) % 8 == 2) else C['paper']
        if h == 23: return C['gold2']
        if h <= 29: return C['wood2'] if h == 25 and 2 <= column_x % 16 <= 13 else C['wood']
        return C['wood4']
    if h == 0: return C['white']
    if h <= 2: return C['marble']
    if h == 3: return C['marble3']
    if h == 4: return C['marble2'] if column_x % 4 < 2 else C['paper3']
    if h == 5: return C['paper3']
    if h < H-15:
        return C['paper2'] if (h % 6 == 2 and (column_x + (h//6 % 2)*4) % 8 == 2) else C['paper']
    if h == H-15: return C['gold2']
    if h == H-14: return C['gold3']
    if h >= H-2: return C['wood4']
    if h == H-13: return C['wood4']
    if H-11 <= h <= H-5 and 2 <= column_x % 16 <= 13:
        return C['wood2'] if h in (H-11, H-5) or column_x % 16 in (2, 13) else C['wood']
    return C['wood']

def draw_walls(L, g, face_rows):
    im = L['Paredes']
    for y in range(17):
        for x in range(30):
            if g[y][x] != '#': continue
            X, Y = x*T, y*T
            k = None
            for d in range(1, face_rows+1):
                if y+d < 17 and g[y+d][x] != '#': k = d; break
            side = x in (0, 29) and face_rows >= 1
            if k is not None and side and not (is_solid(g, x, y-1) and face_rows == 1 and y == 0):
                # sobre as portas laterais: lintel de mármore em vez de um pedaço de parede a flutuar
                if k == 1 and y > 0:
                    rect(im, X, Y, T, T, C['stone']); rect(im, X, Y+10, T, 1, C['white']); rect(im, X, Y+11, T, 3, C['marble']); rect(im, X, Y+14, T, 1, C['marble3']); rect(im, X, Y+15, T, 1, C['stone4'])
                    continue
                if y > 0: k = None
            if k is not None:
                H = face_rows*16
                row = face_rows - k
                for j in range(T):
                    for i in range(T):
                        px(im, X+i, Y+j, face_pixel(row*16 + j, H, i, X, X+i))
                lf, rf = not is_solid(g, x-1, y), not is_solid(g, x+1, y)
                la = not lf and is_solid(g, x-1, y+k)
                ra = not rf and is_solid(g, x+1, y+k)
                if la: rect(im, X, Y, 1, T, C['stone4'])
                if ra: rect(im, X+15, Y, 1, T, C['stone4'])
                if lf: rect(im, X, Y, 1, T, C['stone4']); rect(im, X+1, Y, 1, T, C['white']); rect(im, X+2, Y, 1, T, C['marble']); rect(im, X+3, Y, 1, T, C['marble3'])
                if rf: rect(im, X+15, Y, 1, T, C['stone4']); rect(im, X+14, Y, 1, T, C['marble3']); rect(im, X+13, Y, 1, T, C['marble']); rect(im, X+12, Y, 1, T, C['white'])
                continue
            rect(im, X, Y, T, T, C['stone'])
            rect(im, X+8, Y+3, 1, 10, C['stone3'])
            if not is_solid(g, x, y-1): rect(im, X, Y+1, T, 1, C['stone2']); rect(im, X, Y, T, 1, C['stone4'])
            if not is_solid(g, x-1, y): rect(im, X+1, Y, 1, T, C['stone2']); rect(im, X, Y, 1, T, C['stone4'])
            if not is_solid(g, x+1, y): rect(im, X+14, Y, 1, T, C['stone2']); rect(im, X+15, Y, 1, T, C['stone4'])
    # sombra das paredes no chão
    s = L['Sombras']
    for y in range(17):
        for x in range(30):
            if g[y][x] == '#': continue
            X, Y = x*T, y*T
            if is_solid(g, x, y-1):
                for j in range(7):
                    for i in range(T):
                        if j < 4 or (i+j) % 2 == 0: px(s, X+i, Y+j, (20,14,26,80))
            if is_solid(g, x-1, y) and x > 0:
                for j in range(T):
                    for i in range(4):
                        if i < 2 or (i+j) % 2 == 0: px(s, X+i, Y+j, (20,14,26,60))

# ---------- mobília ----------
def dais(x, y, w, h, kind='marble'):
    """9-slice: qualquer retângulo de tiles com colisão vira um estrado baixo."""
    X, Y, WW, HH = x*T, y*T, w*T, h*T
    im = ns['objs']
    top, top2, front, front2, line = (C['marble'], C['white'], C['marble2'], C['marble3'], C['ink']) if kind == 'marble' else (C['wood2'], hx('a06e4a'), C['wood'], hx('4a2c1e'), C['wood4'])
    ns['cast'](X+WW//2, Y+HH-1, WW//2, 3)
    rect(im, X, Y, WW, HH, line)
    rect(im, X+1, Y+1, WW-2, HH-7, top)
    rect(im, X+1, Y+1, WW-2, 1, top2); rect(im, X+1, Y+1, 1, HH-7, top2)
    rect(im, X+1, Y+HH-6, WW-2, 3, front); rect(im, X+1, Y+HH-3, WW-2, 2, front2)
    for i in range(X+6, X+WW-3, 8): px(im, i, Y+HH-5, front2)

def vitrine(x, base, w, jewel=None, h=28):
    im = ns['objs']
    y = base-h
    ns['cast'](x+w//2, base, w//2+1, 3)
    rect(im, x, y, w, h, C['wood4']); rect(im, x+1, y+1, w-2, h-11, C['wood2'])
    rect(im, x+3, y+3, w-6, h-15, C['velvet']); rect(im, x+3, y+3, w-6, 2, C['velvet2'])
    if jewel: jewel(x+w//2, y+3+(h-15)//2)
    for j in range(h-16):
        px(im, x+w-5-j, y+3+j, C['glass2'] if j % 2 else C['glass'])
        px(im, x+w-8-j, y+3+j, C['glass'] if j % 2 else C['glass2'])
    rect(im, x+1, y+h-10, w-2, 1, C['gold3']); rect(im, x+1, y+h-9, w-2, 8, C['wood'])
    for i in range(x+3, x+w-10, 12):
        rect(im, i, y+h-7, 9, 4, ns['hx']('4a2c1e')); rect(im, i, y+h-7, 9, 1, C['wood2'])

def tile_column(x, y):
    """Coluna num único tile: base no tile, fuste a subir pela vista."""
    ns['column'](x*T+8, y*T+15)

def thief_frames(ls=(1,2,3)):
    z = zipfile.ZipFile(REPO/'art/accomplice.pxo')
    fr = Image.new('RGBA', (16,16))
    for l in ls: fr.alpha_composite(Image.frombytes('RGBA',(16,16),z.read(f'image_data/frames/1/layer_{l}')))
    return fr

THIEF = thief_frames()
def guard_sprite():
    g = thief_frames((1,3))
    for yy in range(16):
        for xx in range(16):
            r,gg,b,a = g.getpixel((xx,yy))
            if a < 200: continue
            if (r,gg,b) in ((46,44,66),(74,72,104)): g.putpixel((xx,yy),(38,52,110,255)) # boné
            if (r,gg,b) in ((58,58,92),(92,94,140)): g.putpixel((xx,yy),(70,90,170,255))
            if (r,gg,b) == (255,140,38): g.putpixel((xx,yy),(222,170,130,255))
    return g
GUARD = guard_sprite()

def actors(L, thief=(10,8), guard=(15,14), cone=True):
    im = L['Personagens']
    if cone:
        ov = Image.new('RGBA', (W,H)); d = ImageDraw.Draw(ov)
        gx, gy = guard[0]*T+8, guard[1]*T+4
        d.polygon([(gx,gy),(gx-34,gy-70),(gx+34,gy-70)], fill=(255,240,180,64))
        im.alpha_composite(ov)
    im.alpha_composite(THIEF, (thief[0]*T, thief[1]*T))
    im.alpha_composite(GUARD, (guard[0]*T, guard[1]*T))

def hud(im, room='CAM 05 · Sculpture'):
    d = ImageDraw.Draw(im); d.fontmode = '1'
    f = ImageFont.load_default(size=9)
    bar = Image.new('RGBA', (W, 13), (10,10,16,120)); im.alpha_composite(bar, (0,1))
    d.text((5,2), room, fill=(235,235,225,255), font=f)
    d.text((W-98,2), 'SUSPICION', fill=(235,235,225,255), font=f)
    d.rounded_rectangle((W-40,3,W-6,11), 3, fill=(40,36,44,255))

# ---------- saída ----------
def compose(L):
    f = new()
    for k in L: f.alpha_composite(L[k])
    return f

def collision_overlay(g, extra):
    ov = new()
    d = ImageDraw.Draw(ov)
    solid = {(x,y) for y in range(17) for x in range(30) if g[y][x] == '#'} | set(extra)
    for x, y in solid:
        rect(ov, x*T, y*T, T, T, (230,50,60,130))
    for x in range(0, 480, 16): d.line([(x,0),(x,272)], fill=(255,255,255,40))
    for y in range(0, 272, 16): d.line([(0,y),(480,y)], fill=(255,255,255,40))
    return ov

def write_pxo(path, L):
    names = list(L)
    def layer(n):
        return {"blend_mode":0,"clipping_mask":False,"effects":[],"locked":False,"metadata":{},"name":n,"new_cels_linked":False,"opacity":1.0,"parent":-1,"type":0,"ui_color":"(0.0, 0.0, 0.0, 0.0)","visible":True}
    cel = {"metadata":{},"opacity":1.0,"ui_color":"(0.0, 0.0, 0.0, 0.0)","z_index":0}
    data = {"brushes":[],"color_mode":5,"current_frame":0,"current_layer":0,"export_file_format":0,"export_file_name":path.stem,"fps":6.0,"frames":[{"cels":[cel]*len(names),"duration":1.0,"metadata":{}}],"guides":[],"layers":[layer(n) for n in names],"metadata":{},"palettes":[],"pixelorama_version":"v1.1.8-stable","project_current_palette_name":"","pxo_version":5,"reference_images":[],"size_x":W,"size_y":H,"symmetry_points":[W-0.5,H-0.5],"tags":[],"tile_mode_x_basis_x":W,"tile_mode_x_basis_y":0,"tile_mode_y_basis_x":0,"tile_mode_y_basis_y":H,"tilesets":[],"user_data":"","vanishing_points":[]}
    flat = compose(L)
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('data.json', json.dumps(data)); z.writestr('mimetype','image/pxo')
        b = io.BytesIO(); flat.save(b,'PNG'); z.writestr('preview.png', b.getvalue())
        for i,n in enumerate(names,1):
            z.writestr(f'image_data/frames/1/layer_{i}', L[n].tobytes())
            z.writestr(f'image_data/frames/1/indices_layer_{i}', b'\0')

def save(name, L, g, extra, room='CAM 05 · Sculpture'):
    write_pxo(OUT/f'{name}.pxo', L)
    f = compose(L); hud(f, room)
    f.crop((0,1,480,271)).save(OUT/f'{name}.png')
    c = compose(L); c.alpha_composite(collision_overlay(g, extra))
    c.crop((0,1,480,271)).save(OUT/f'{name}_col.png')

# ---------- geometria real da Sculpture ----------
PERIM = grid(['#'*30] + ['#'+'.'*28+'#']*6 + ['.'*30]*3 + ['#'+'.'*28+'#']*6 + ['#'*14+'...'+'#'*13])
BLOCKS = [(4,3),(9,3),(20,3),(25,3),(4,12),(9,12),(20,12),(25,12)]
def cells2(bl, w=2, h=2): return [(x+i,y+j) for x,y in bl for i in range(w) for j in range(h)]

def scene_a(theme=None, floor='slab', wall_only=False, thief=True):
    L = layers(); g = PERIM
    if floor == 'slab': floor_slab(L, g)
    elif floor == 'parquet': floor_parquet(L, g)
    elif floor == 'stone': floor_slab(L, g, 'taupe', 'taupe2', 'grout', 'grout', 'gold4')
    # tapete só à entrada das portas; o centro fica para a rosácea embutida
    runner(L, mitre(L, 0, 7, 6, 3) + mitre(L, 24, 7, 6, 3) + mitre(L, 14, 12, 3, 5))
    inlay(L, 240, 136)
    draw_walls(L, g, 1)
    for bl in BLOCKS: dais(bl[0], bl[1], 2, 2)
    S, b, a, v = ns['statue'], ns['bust'], ns['amphora'], vitrine
    M, B = ns['MARBLE'], ns['BRONZE']
    # fila de trás, com os objetos a sair do estrado para cima, como na vista 3/4
    S(5*T+8-8+8, 5*T-6, M); a(10*T, 5*T-6); v(20*T+1, 5*T-5, 30, ns['crown'], 24); S(26*T, 5*T-6, B)
    b(12*T+8, 7*T-3, M); b(18*T+8, 11*T-3, B)
    v(4*T+1, 14*T-5, 30, ns['coins'], 24); S(10*T, 14*T-6, B); a(21*T, 14*T-6); S(26*T, 14*T-6, M)
    if thief: actors(L)
    extra = cells2(BLOCKS) + [(12,6),(18,10)]
    return L, g, extra

def scene_b():
    rows = ['#'*30]*4 + ['#'+'.'*28+'#']*3 + ['.'*30]*3 + ['#'+'.'*28+'#']*6 + ['#'*14+'...'+'#'*13]
    g = grid(rows); L = layers()
    floor_checker(L, g)
    runner(L, mitre(L, 0, 7, 30, 3) + mitre(L, 14, 10, 3, 7))
    # rosácea original
    for j in range(-18,19):
        for i in range(-18,19):
            d = abs(i)+abs(j)
            if d <= 18:
                k = 'gold3' if d >= 17 else 'red2' if d >= 14 else 'gold' if d >= 12 else 'red3' if d >= 7 else 'gold2' if d >= 5 else 'red2'
                px(L['Tapete'], 248+i, 136+j, C[k])
    draw_walls(L, g, 3)
    # quadros grandes, como na sala base
    f, la, se, po, st, st2 = (ns[k] for k in ('frame','landscape','sea','portrait','still','still2'))
    for args, fn in (((26,25,32,23),po),((72,24,68,24),la),((152,25,32,23),st),((304,25,32,23),st2),((348,24,68,24),se),((428,25,32,23),lambda *a: po(*a, dress='red2', hair='gold3'))):
        fn(*f(*args))
        x,y,w,h = args
        rect(L['Quadros'], x+w//2-3, y+h+1, 6, 1, C['gold2'])
    for x in (63, 145, 340, 420):
        rect(L['Quadros'], x, 33, 3, 6, C['gold']); rect(L['Quadros'], x-1, 30, 5, 3, C['gold2']); rect(L['Quadros'], x, 28, 3, 2, C['white'])
    ns['rope'](72, 144, 80); ns['rope'](348, 416, 80)
    bl = [(4,5),(25,5),(4,12),(9,12),(20,12),(25,12)]
    for b_ in bl: dais(b_[0], b_[1], 2, 2)
    S, a, b, M, BR = ns['statue'], ns['amphora'], ns['bust'], ns['MARBLE'], ns['BRONZE']
    S(5*T, 7*T-6, M); S(26*T, 7*T-6, BR)
    ns['column'](9*T+8, 7*T-2); ns['column'](21*T+8, 7*T-2)
    b(12*T+8, 7*T-2, M); b(18*T+8, 11*T-3, BR)
    vitrine(4*T+1, 14*T-5, 30, ns['coins'], 24); S(10*T, 14*T-6, BR); a(21*T, 14*T-6); S(26*T, 14*T-6, M)
    actors(L, thief=(11,8), guard=(15,14))
    extra = cells2(bl) + [(9,6),(21,6),(12,6),(18,10)]
    extra += [(x,4) for x in range(4,10)] + [(x,4) for x in range(21,27)]  # cordões
    return L, g, extra

def scene_c():
    N = '####....####......####....####'
    a = '##..........................##'
    b = '#............................#'
    def colrow():
        r = list(b)
        for c in (4,9,20,25): r[c] = 'o'
        return ''.join(r)
    rows = ['#'*30,'#'*30,N,N,a,b,colrow(),'.'*30,'.'*30,'.'*30,colrow(),b,a,N,N,N,'#'*14+'...'+'#'*13]
    rows = [r.replace('o','.') for r in rows]  # as colunas desenham-se por cima, com colisão só no tile da base
    g = grid(rows); L = layers()
    floor_slab(L, g)
    runner(L, mitre(L, 0, 7, 30, 3) + mitre(L, 14, 10, 3, 7))
    for x,y in mitre(L,14,7,3,3): pass
    for j in range(-18,19):
        for i in range(-18,19):
            d = abs(i)+abs(j)
            if d <= 18:
                k = 'gold3' if d >= 17 else 'red2' if d >= 14 else 'gold' if d >= 12 else 'red3' if d >= 7 else 'gold2' if d >= 5 else 'red2'
                px(L['Tapete'], 248+i, 136+j, C[k])
    draw_walls(L, g, 2)
    f, la, se, po, st, st2 = (ns[k] for k in ('frame','landscape','sea','portrait','still','still2'))
    for args, fn in (((134,37,52,17),la),((294,37,52,17),se)):
        fn(*f(*args))
    S, A, B, M, BR = ns['statue'], ns['amphora'], ns['bust'], ns['MARBLE'], ns['BRONZE']
    # um objeto por nicho: o nicho enquadra a peça
    S(6*T, 4*T-1, M); A(15*T, 4*T-1); S(24*T, 4*T-1, BR)
    vitrine(5*T-6, 15*T+12, 44, ns['coins'], 26); vitrine(23*T-6, 15*T+12, 44, ns['crown'], 26)
    ns['plant'](12*T+8, 15*T+14); ns['plant'](17*T+8, 15*T+14)
    cols = [(c,y) for c in (4,9,20,25) for y in (6,11)]
    cols += [(12,15),(17,15)]
    for c,y in sorted(cols[:8], key=lambda t: t[1]): ns['column'](c*T+8, y*T+15)
    actors(L, thief=(11,8), guard=(15,12))
    return L, g, cols

def scene_mix(fl='checker', carpet=True, thief=(11,8), guard=(15,12), cone=True, carpet_cells=None):
    N = '####....####......####....####'
    wall = '#'+'.'*28+'#'
    rows = ['#'*30]*3 + ['#'*12+'.'*6+'#'*12] + [wall]*3 + ['.'*30]*3 + [wall]*3 + ['##'+'.'*26+'##', N, N, '#'*14+'...'+'#'*13]
    g = grid(rows); L = layers()
    if callable(fl): fl(L, g)
    elif fl == 'checker': floor_checker(L, g)
    else: floor_slab(L, g)
    if carpet:
        runner(L, carpet_cells or (mitre(L, 0, 7, 30, 3) + mitre(L, 14, 10, 3, 7)))
        for j in range(-18,19):
            for i in range(-18,19):
                d = abs(i)+abs(j)
                if d <= 18:
                    k = 'gold3' if d >= 17 else 'red2' if d >= 14 else 'gold' if d >= 12 else 'red3' if d >= 7 else 'gold2' if d >= 5 else 'red2'
                    px(L['Tapete'], 248+i, 136+j, C[k])
    else:
        hazard(L, [(0,y) for y in (7,8,9)] + [(29,y) for y in (7,8,9)] + [(x,16) for x in (14,15,16)])
    draw_walls(L, g, 3)
    f, la, se, po, st, st2 = (ns[k] for k in ('frame','landscape','sea','portrait','still','still2'))
    for args, fn in (((26,25,32,23),po),((72,24,68,24),la),((152,25,32,23),st),((304,25,32,23),st2),((348,24,68,24),se),((428,25,32,23),lambda *a: po(*a, dress='red2', hair='gold3'))):
        fn(*f(*args))
        x,y,w,h = args
        rect(L['Quadros'], x+w//2-3, y+h+1, 6, 1, C['gold2'])
    for x in (63, 145, 340, 420):
        rect(L['Quadros'], x, 33, 3, 6, C['gold']); rect(L['Quadros'], x-1, 30, 5, 3, C['gold2']); rect(L['Quadros'], x, 28, 3, 2, C['white'])
    S, A, B, M, BR = ns['statue'], ns['amphora'], ns['bust'], ns['MARBLE'], ns['BRONZE']
    bl = [(2,5),(26,5),(4,11),(25,11)]
    S(15*T, 4*T-1, M)                     # nicho central: a peça principal da sala
    ns['rope'](72, 144, 80); ns['rope'](352, 408, 80)
    for b_ in bl: dais(b_[0], b_[1], 2, 2)
    S(3*T, 7*T-6, BR); S(27*T, 7*T-6, M)
    ns['column'](9*T+8, 6*T+15); ns['column'](21*T+8, 6*T+15)
    B(12*T+8, 7*T-2, M); B(18*T+8, 11*T-3, BR)
    A(5*T, 13*T-6); S(26*T, 13*T-6, BR)
    ns['column'](9*T+8, 11*T+15); ns['column'](21*T+8, 11*T+15)
    vitrine(5*T-6, 15*T+12, 44, ns['coins'], 26); vitrine(23*T-6, 15*T+12, 44, ns['crown'], 26)
    ns['plant'](12*T+8, 15*T+14); ns['plant'](17*T+8, 15*T+14)
    actors(L, thief=thief, guard=guard, cone=cone)
    extra = cells2(bl) + [(9,6),(21,6),(9,11),(21,11),(12,6),(18,10),(12,15),(17,15),(14,3),(15,3)]
    extra += [(x,y) for x0 in (4,22) for x in range(x0,x0+4) for y in (14,15)]
    extra += [(x,4) for x in range(4,10)] + [(x,4) for x in range(22,26)]  # cordões
    return L, g, extra

def theme(over):
    C.clear(); C.update(BASE)
    for k, v in over.items(): C[k] = hx(v)

THEMES = {
 'egypt': (dict(cream='e0c488', cream2='d4b474', taupe='b08c54', taupe2='9c7a48', grout='8a6a3e', paper='a0562e', paper2='b56a3a', paper3='78401f', red='1f4f7e', red2='163a60', red3='2f6ba0', stone='5e4630', stone2='7a5c40', stone3='46321f', stone4='2e2013', wood='3b6a7e', wood2='4f8498', wood4='1e3844', marble='e6d4a0', white='f6e9c0', marble2='c4ad78', marble3='8e7648'), 'slab', 'CAM 02 · Egypt'),
 'natural': (dict(paper='3a5a34', paper2='47703e', paper3='2a4226', red='4f6a3a', red2='3c5230', red3='6d8c4c', wood2='a0704a', wood='7a5234', cream='a0704a', taupe='7a5234', grout='5f3f28'), 'parquet', 'CAM 07 · Natural History'),
 'modern': (dict(cream='e6e4de', cream2='dcdad4', taupe='c4c2bc', taupe2='b4b2ac', grout='a8a6a0', paper='f0eee8', paper2='f0eee8', paper3='c8c6c0', wood='d8d6d0', wood2='e6e4de', wood4='9a9892', gold2='d8d6d0', gold3='9a9892', gold='3c3c44', red='26262c', red2='1a1a20', red3='3c3c44', stone='8c8a86', stone2='a4a29e', stone3='74726e', stone4='504e4c'), 'slab', 'CAM 11 · Modern Art'),
 'armory': (dict(cream='6c6c74', cream2='62626a', taupe='4e4e58', taupe2='46464f', grout='3a3a42', paper='3c4658', paper2='4a556a', paper3='2c3442', wood='4a4038', wood2='5e5246', wood4='26201c', red='6e1c24', red2='52141c', red3='8c2a30', stone='34343c', stone2='4a4a54', stone3='26262c', stone4='16161c', marble='9ca0a8', white='c4c8ce', marble2='7c8088', marble3='565a62'), 'stone', 'CAM 12 · Armory'),
}

def treatments(src):
    """Três tratamentos de imagem sobre a mesma sala (src RGBA 480x270)."""
    def mul(im, r, g, b):
        out = im.copy(); p = out.load()
        for y in range(im.height):
            for x in range(im.width):
                a = p[x,y]; p[x,y] = (int(a[0]*r), int(a[1]*g), int(a[2]*b), a[3])
        return out
    mul(src, .75, 1, .8).save(OUT/'filtro_atual.png')
    # suave + linhas de varrimento
    soft = mul(src, .9, 1, .92); p = soft.load()
    for y in range(0, 270, 2):
        for x in range(480):
            a = p[x,y]; p[x,y] = (int(a[0]*.92), int(a[1]*.92), int(a[2]*.92), a[3])
    soft.save(OUT/'filtro_suave.png')
    # noite: sala escura, poças de luz em degraus (pixel art, sem gradiente)
    lights = [(5*16,5*16,70),(26*16,5*16,70),(5*16,14*16,62),(26*16,14*16,62),(240,136,96),(15*16,13*16,60)]
    night = src.copy(); p = night.load(); s = src.load()
    for y in range(270):
        for x in range(480):
            best = 0
            for lx, ly, r in lights:
                d = math.hypot((x-lx), (y-ly)*1.35)/r
                best = max(best, 1 if d < .55 else .72 if d < .8 else .45 if d < 1 else 0)
            f = .30 + .70*best
            tint = (.72, .82, 1.0) if best == 0 else (1, .97, .9) if best == 1 else (.92,.92,1)
            a = s[x,y]
            p[x,y] = (int(a[0]*f*tint[0]), int(a[1]*f*tint[1]), int(a[2]*f*tint[2]), 255)
    for y in range(0, 270, 2):
        for x in range(480):
            a = p[x,y]; p[x,y] = (int(a[0]*.93), int(a[1]*.93), int(a[2]*.93), 255)
    night.save(OUT/'filtro_noite.png')

def kit():
    """Prova de que o 9-slice cobre as formas que já existem no mapa."""
    L = layers(); g = grid(['.'*30]*17)
    floor_slab(L, grid(['.'*30]*17))
    L['Chao'] = L['Chao'].crop((0,0,480,272))
    dais(1,2,1,1); ns['bust'](1*T+8, 3*T-2, ns['MARBLE'])
    dais(3,1,2,2); ns['statue'](4*T, 3*T-6, ns['MARBLE'])
    dais(6,1,3,3); ns['amphora'](7*T+8, 4*T-8); 
    for i in range(1):
        pass
    dais(10,2,6,1,'wood')
    for x in range(10,16,2): vitrine(x*T+2, 3*T-1, 28, ns['coins'], 18)
    dais(1,5,8,4)
    ns['statue'](2*T+8, 9*T-8, ns['BRONZE']); vitrine(4*T, 9*T-7, 30, ns['crown'], 26); ns['statue'](7*T, 9*T-8, ns['MARBLE'])
    dais(10,5,1,3); ns['bust'](10*T+8, 6*T-2, ns['BRONZE']); ns['bust'](10*T+8, 8*T-2, ns['MARBLE'])
    dais(12,5,4,2); vitrine(12*T+1, 7*T-5, 62, ns['coins'], 24)
    ns['column'](16*T, 9*T+11)
    f = compose(L).crop((0,0,16*17,16*10))
    f.save(OUT/'kit_formas.png')

# ---------- correr ----------
L, g, e = scene_a(); save('A_mobilia', L, g, e)
src = compose(L).crop((0,1,480,271)); treatments(src)
L, g, e = scene_b(); save('B_parede_alta', L, g, e)
L, g, e = scene_c(); save('C_nichos_colunata', L, g, e)
kit()
L, g, e = scene_mix(); save('BC_mistura', L, g, e)
L, g, e = scene_mix('slab'); save('BC_mistura_lajes', L, g, e)
for name, (over, fl, room) in THEMES.items():
    theme(over)
    L, g, e = scene_a(floor=fl, thief=False)
    f = compose(L); hud(f, room); f.crop((0,1,480,271)).save(OUT/f'tema_{name}.png')
theme({})
raw = Image.open(SP/'concepts/hoje_raw.png').convert('RGBA')
raw.resize((480,270), Image.NEAREST).save(OUT/'hoje_sem_filtro.png')
print('ok')

# espaço livre e alcance: de cada porta chega-se a todo o chão?
def stats(name, g, extra):
    free = {(x,y) for y in range(17) for x in range(30) if g[y][x] != '#'} - set(extra)
    start = (0,8); seen = {start}; st = [start]
    while st:
        x,y = st.pop()
        for n in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if n in free and n not in seen: seen.add(n); st.append(n)
    doors = all(d in seen for d in ((0,8),(29,8),(15,16)))
    print(f'{name}: chão livre {len(free)} tiles, alcançáveis {len(seen)}, portas ligadas {doors}, por alcançar {sorted(free-seen)[:8]}')
stats('hoje', PERIM, cells2(BLOCKS)+[(12,6),(18,10)])
for nm, fn in (('B',scene_b),('C',scene_c),('mistura',scene_mix)):
    _, g_, e_ = fn(); stats(nm, g_, e_)

# ---------- pisos: amostras, salas e mapa ----------
print('pisos')
kit_layers = {}
for i, (key, (name, fn)) in enumerate(FLOORS.items()):
    L = layers(); fn(L, PERIM)
    sw = L['Chao'].crop((16, 16, 112, 84))
    sw.save(OUT/f'piso_{key}.png')
    lay = new(); lay.paste(sw.crop((0,0,96,68)), ((i%5)*96, (i//5)*68)); kit_layers[name] = lay
write_pxo(OUT/'pisos_familia.pxo', kit_layers)

ROOMS = {'Storage':(0,1),'Egypt':(1,1),'Natural History':(1,2),'Jewel Vault':(2,0),'Great Gallery':(2,1),'Rotunda':(2,2),'Asian Art':(2,3),'Sculpture':(3,1),'Grand Hall':(3,2),'Greek':(3,3),'Lobby':(3,4),'Armory':(4,1),'Modern Art':(4,2),'Loading Dock':(5,2)}
for key, room in (('xadrez','Lobby'),('diamantes','Grand Hall'),('meandro','Sculpture'),('arenito','Egypt'),('parquet','Natural History'),('terracota','Asian Art'),('lajeado','Armory'),('terrazzo','Modern Art'),('cofre','Jewel Vault'),('betao','Loading Dock')):
    L, g, e = scene_mix(FLOORS[key][1], carpet=key != 'betao')
    f = compose(L); hud(f, room); f.crop((0,1,480,271)).save(OUT/f'sala_{key}.png')

sys.path.insert(0, str(REPO/'tools'))
import tiles as TT, base64 as B64, re as RE, struct as ST
TT.build()
wall_at = {TT.TILES[n] for n in TT.SOLID}
tx = (REPO/'levels/museum.tscn').read_text()
raw = B64.b64decode(RE.search(r'\[node name="Walls"[^\n]*\ntile_map_data = PackedByteArray\("([^"]+)"', tx).group(1))
sol = set()
for i in range(2, len(raw), 12):
    x, y, src, ax, ay, _ = ST.unpack('<hhHHHH', raw[i:i+12])
    if (ax, ay) in wall_at: sol.add((x, y))
atlas = Image.new('RGBA', (6*480, 5*272), (10,10,14,255))
for room, (rx, ry) in ROOMS.items():
    rows = []
    for y in range(17):
        r = ''
        for x in range(30):
            edge = x in (0,29) or y in (0,16)
            r += '#' if edge and (rx*30+x, ry*17+y) in sol else '.'
        rows.append(r)
    g = grid(rows); L = layers()
    key, zone = ZONES[room]
    FLOORS[key][1](L, g)
    doors = dict(w=g[8][0] != '#', e=g[8][29] != '#', n=g[0][15] != '#', s=g[16][15] != '#')
    if zone != 'servico':
        cells = mitre(L, 14, 7, 3, 3)
        if doors['w']: cells += mitre(L, 0, 7, 14, 3)
        if doors['e']: cells += mitre(L, 17, 7, 13, 3)
        if doors['n']: cells += mitre(L, 14, 0, 3, 7)
        if doors['s']: cells += mitre(L, 14, 10, 3, 7)
        runner(L, cells)
    else:
        hz = []
        if doors['w']: hz += [(0,y) for y in (7,8,9)]
        if doors['e']: hz += [(29,y) for y in (7,8,9)]
        hazard(L, hz)
    draw_walls(L, g, 1)
    atlas.paste(compose(L), (rx*480, ry*272))
ov = atlas.crop((0,0,6*480,5*272)).resize((1440,680), Image.BOX)
d = ImageDraw.Draw(ov); d.fontmode='1'; fnt = ImageFont.load_default(size=13)
for room, (rx, ry) in ROOMS.items():
    x, y = rx*240+10, ry*136+22
    tw = d.textlength(room, font=fnt)
    d.rectangle((x-3, y-1, x+tw+3, y+15), fill=ZONE_COL[ZONES[room][1]])
    d.text((x, y-1), room, fill=(20,18,24), font=fnt)
ov.save(OUT/'pisos_mapa.png')

# ---------- leitura das personagens em cada piso ----------
def lum(c):
    f = lambda v: (v/255/12.92) if v/255 <= .03928 else ((v/255+.055)/1.055)**2.4
    return .2126*f(c[0]) + .7152*f(c[1]) + .0722*f(c[2])
def avg(im, box):
    px_ = [p for p in im.crop(box).getdata() if p[3] > 200]
    return tuple(sum(p[i] for p in px_)//len(px_) for i in range(3))
thief_c = avg(THIEF, (4,3,12,13)); guard_c = avg(GUARD, (4,3,12,13))
for key, (name, fn) in FLOORS.items():
    L = layers(); fn(L, PERIM); fc = avg(L['Chao'], (64,64,256,128))
    r = lambda a: (max(lum(a),lum(fc))+.05)/(min(lum(a),lum(fc))+.05)
    print(f'{key:10} piso {fc} ladrão {r(thief_c):.1f}:1 guarda {r(guard_c):.1f}:1')

# ---------- noite esverdeada, uniforme ----------
print('noite')
NIGHT = {'leve': (.62,.74,.64), 'media': (.46,.58,.50), 'forte': (.34,.44,.38)}
def night(im, m, scan=.93):
    out = im.convert('RGBA').copy(); p = out.load()
    for y in range(out.height):
        k = scan if y % 2 == 0 else 1
        for x in range(out.width):
            a = p[x,y]; p[x,y] = (int(a[0]*m[0]*k), int(a[1]*m[1]*k), int(a[2]*m[2]*k), a[3])
    return out
def rimmed(spr, col=(205,220,195,255)):
    """Contorno claro de 1 px à volta da silhueta, ignorando a sombra translúcida."""
    out = Image.new('RGBA', (18,18)); out.alpha_composite(spr, (1,1)); p = out.load()
    src = out.copy().load()
    for y in range(18):
        for x in range(18):
            if src[x,y][3] < 200:
                if any(0<=x+a<18 and 0<=y+b<18 and src[x+a,y+b][3] >= 200 for a,b in ((1,0),(-1,0),(0,1),(0,-1))):
                    p[x,y] = col
    return out
for level, m in NIGHT.items():
    for key, room in (('xadrez','Lobby'),('cofre','Jewel Vault'),('lajeado','Armory')):
        L, g, e = scene_mix(FLOORS[key][1])
        f = night(compose(L).crop((0,1,480,271)), m); hud(f, room)
        f.save(OUT/f'noite_{level}_{key}.png')
for level, m in NIGHT.items():
    print(level, end=': ')
    for key, (name, fn) in FLOORS.items():
        L = layers(); fn(L, PERIM); fc = avg(L['Chao'], (64,64,256,128))
        dim = lambda c: (c[0]*m[0], c[1]*m[1], c[2]*m[2])
        print(f"{key} {(max(lum(dim(thief_c)),lum(dim(fc)))+.05)/(min(lum(dim(thief_c)),lum(dim(fc)))+.05):.1f}", end='  ')
    print()
# ladrão fora da passadeira, nos pisos escuros: sem e com contorno
RIM_T, RIM_G = rimmed(THIEF), rimmed(GUARD)
m = NIGHT['media']
for key, room in (('cofre','Jewel Vault'),('lajeado','Armory')):
    for rim in (False, True):
        L = layers(); FLOORS[key][1](L, PERIM); draw_walls(L, PERIM, 1)
        a = L['Personagens']
        if rim:
            a.alpha_composite(RIM_T, (6*T-1, 12*T-1)); a.alpha_composite(RIM_G, (10*T-1, 12*T-1))
        else:
            a.alpha_composite(THIEF, (6*T, 12*T)); a.alpha_composite(GUARD, (10*T, 12*T))
        f = night(compose(L).crop((64,160,240,240)), m)
        f.save(OUT/f'contorno_{key}_{int(rim)}.png')

# ---------- lanterna: mesma forma da deteção (96 px, 70 graus, cortada por sólidos) ----------
print('lanterna')
BAYER = ((0,2),(3,1))
def beam(g, blockers, gx, gy, ang, R=96, fov=70, past=5):
    half = math.radians(fov/2); n = 280; dist = []
    for k in range(n+1):
        a = ang - half + 2*half*k/n; d = 0.0
        while d < R:
            d += 1
            cx, cy = int((gx+math.cos(a)*d)//T), int((gy+math.sin(a)*d)//T)
            if is_solid(g, cx, cy) or (cx, cy) in blockers: break
        dist.append(min(R, d) if d >= R else d)
    return half, n, dist
def lit(src, g, blockers, gx, gy, ang, m, kind='suave', R=96, past=5):
    half, n, dist = beam(g, blockers, gx, gy, ang, R)
    out = night(src, m); p = out.load(); s_ = src.convert('RGBA').load()
    warm = (1.14,1.06,.84)
    if kind == 'antes': warm = None
    for y in range(max(0,int(gy-R-past)), min(270,int(gy+R+past))):
        for x in range(max(0,int(gx-R-past)), min(480,int(gx+R+past))):
            dx, dy = x-gx, (y+1)-gy; d = math.hypot(dx,dy)
            if d > R+past or d < .01: continue
            da = (math.atan2(dy,dx)-ang+math.pi) % (2*math.pi) - math.pi
            if abs(da) > half: continue
            k = int((da+half)/(2*half)*n)
            lim = dist[k] + (past if dist[k] < R else 0)
            if d > lim: continue
            c = s_[x,y]
            if kind == 'antes':
                q = p[x,y]; p[x,y] = (int(q[0]*.75+255*m[0]*.25), int(q[1]*.75+242*m[1]*.25), int(q[2]*.75+153*m[2]*.25), 255)
                continue
            t, a = d/R, abs(da)/half
            if kind == 'suave':
                v = 1 - (t**1.5*.62 + a**2.2*.5)
                v += (BAYER[y%2][x%2]/3-.5)*.14
                lv = 1.0 if v > .72 else .78 if v > .5 else .56 if v > .28 else .38
            else:
                v = 1 - (t**1.2*.55 + a**1.6*.75)
                v += (BAYER[y%2][x%2]/3-.5)*.14
                lv = 1.0 if v > .62 else .72 if v > .36 else .45
            k2 = .93 if y % 2 == 0 else 1
            p[x,y] = tuple(min(255,int(c[i]*(m[i]+(warm[i]-m[i])*lv)*(1-(1-k2)*(1-lv)))) for i in range(3)) + (255,)
    return out
def nosee(extra):
    # peças e cordões não cortam a luz (no jogo as peças já estão noutra camada de física)
    return set(extra) - {(12,6),(18,10)} - {(x,4) for x in range(4,27)}
m = NIGHT['media']
SHOTS = [('xadrez','Lobby',(8,8),(15,12),-90),('xadrez','Lobby',(13,9),(5,8),0),('cofre','Jewel Vault',(14,6),(15,11),-90),('lajeado','Armory',(23,6),(18,6),30)]
for i,(key,room,th,gd,deg) in enumerate(SHOTS):
    L,g,e = scene_mix(FLOORS[key][1], thief=th, guard=gd, cone=False)
    src = compose(L).crop((0,1,480,271)); b = nosee(e)
    gx, gy = gd[0]*T+8, gd[1]*T+6
    for kind in ('antes','suave','nucleo'):
        f = lit(src, g, b, gx, gy, math.radians(deg), m, kind); hud(f, room)
        f.save(OUT/f'lanterna_{i}_{kind}.png')

# ---------- contorno afinado ----------
def rim_top(spr, col=(150,176,156,255)):
    """Só por fora, em cima e nos ombros; nunca nos pés nem na sombra."""
    out = Image.new('RGBA',(18,18)); out.alpha_composite(spr,(1,1)); p = out.load(); src = out.copy().load()
    for y in range(18):
        for x in range(18):
            if src[x,y][3] >= 200: continue
            below = y+1<18 and src[x,y+1][3] >= 200
            side = y < 11 and ((x+1<18 and src[x+1,y][3] >= 200) or (x-1>=0 and src[x-1,y][3] >= 200))
            if below or side: p[x,y] = col
    return out
def rim_in(spr, col=(128,150,138,255)):
    """Por dentro: troca o contorno escuro de cima por um tom claro; o sprite não cresce."""
    out = spr.copy(); p = out.load(); src = spr.copy().load()
    for y in range(16):
        for x in range(16):
            r,g_,b_,a = src[x,y]
            if a < 200 or r+g_+b_ > 90: continue
            up = y == 0 or src[x,y-1][3] < 200
            side = y < 10 and ((x+1<16 and src[x+1,y][3] < 200) or (x-1>=0 and src[x-1,y][3] < 200))
            if up or side: p[x,y] = col
    return out
variants = {'sem': (THIEF, GUARD, 0), 'fora': (rim_top(THIEF), rim_top(GUARD), 1), 'dentro': (rim_in(THIEF), rim_in(GUARD), 0)}
for key in ('cofre','lajeado','terracota','xadrez'):
    for name,(t_,g_,off) in variants.items():
        L = layers(); FLOORS[key][1](L, PERIM); a = L['Personagens']
        a.alpha_composite(t_, (6*T-off, 8*T-off)); a.alpha_composite(g_, (9*T-off, 8*T-off))
        f = night(compose(L).crop((88,120,176,160)), m)
        f.resize((f.width*4,f.height*4),Image.NEAREST).save(OUT/f'rim_{key}_{name}.png')

# ---------- pisos escuros mais claros, sem contorno ----------
print('claros')
m = NIGHT['media']
def ratio(a, b):
    a, b = [(c[0]*m[0], c[1]*m[1], c[2]*m[2]) for c in (a, b)]
    return (max(lum(a),lum(b))+.05)/(min(lum(a),lum(b))+.05)
def scaled(keys, f):
    return {k: tuple(min(255,int(BASE[k][i]*f)) for i in range(3))+(255,) for k in keys}
GROUPS = {'cofre': ('vault','vault2','vaultline'), 'lajeado': ('fl','fl2','flline')}
for key, keys in GROUPS.items():
    f = 1.0
    while True:
        C.update(scaled(keys, f))
        L = layers(); FLOORS[key][1](L, PERIM); fc = avg(L['Chao'], (64,64,256,128))
        if ratio(thief_c, fc) >= 2.0 or f > 4: break
        f += .05
    print(key, f'fator {f:.2f}', 'piso', fc, 'ladrao', round(ratio(thief_c, fc),2), 'guarda', round(ratio(guard_c, fc),2), {k: '%02x%02x%02x' % C[k][:3] for k in keys})
    room = {'cofre':'Jewel Vault','lajeado':'Armory'}[key]
    L,g,e = scene_mix(FLOORS[key][1], thief=(6,12), guard=(19,12), cone=False)
    src = compose(L).crop((0,1,480,271))
    a = lit(src, g, nosee(e), 19*T+8, 12*T+6, math.radians(-90), m, 'suave'); hud(a, room); a.save(OUT/f'claro_{key}_depois.png')
    C.update({k: BASE[k] for k in keys})
    L,g,e = scene_mix(FLOORS[key][1], thief=(6,12), guard=(19,12), cone=False)
    src = compose(L).crop((0,1,480,271))
    b = lit(src, g, nosee(e), 19*T+8, 12*T+6, math.radians(-90), m, 'suave'); hud(b, room); b.save(OUT/f'claro_{key}_antes.png')

# ---------- cofre: negro e ouro como moldura, tapete grande no centro ----------
print('cofre tapete')
big = [(x,y) for y in range(5,14) for x in range(3,27)] + [(x,y) for x in (0,1,2,27,28,29) for y in (7,8,9)] + [(x,y) for x in (14,15,16) for y in (14,15,16)]
print('ladrao no tapete', round(ratio(thief_c, C['red'][:3]),2), 'guarda', round(ratio(guard_c, C['red'][:3]),2))
L,g,e = scene_mix(f_vault, thief=(6,12), guard=(19,12), cone=False, carpet_cells=big)
src = compose(L).crop((0,1,480,271))
a = lit(src, g, nosee(e), 19*T+8, 12*T+6, math.radians(-90), m, 'suave'); hud(a, 'Jewel Vault'); a.save(OUT/'claro_cofre_tapete.png')
