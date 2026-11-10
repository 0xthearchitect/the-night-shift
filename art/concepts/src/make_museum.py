"""Gera art/museum_room.pxo: sala clássica, 1 bloco do jogo (30x17 tiles de 16 px)."""
import io, json, random, sys, zipfile
from PIL import Image

W, H = 480, 272
FLOOR_TOP, FLOOR_BOT = 64, 256
rng = random.Random(7)

def hx(s, a=255): return (int(s[0:2],16), int(s[2:4],16), int(s[4:6],16), a)
C = {k: hx(v) for k, v in dict(
    cream='dcd2b8', cream2='c9bea3', taupe='a3987f', taupe2='8f8570', grout='7d7360',
    red='8e2430', red2='6d1a28', red3='b0383c', gold='d9ab3e', gold2='f4dc80', gold3='9a6f22', gold4='5f4216',
    paper='28504f', paper2='325e5c', paper3='1e3c3d',
    wood='6a4129', wood2='84563a', wood3='4a2c1e', wood4='2f1c15',
    stone='4a4144', stone2='5f5558', stone3='332c31', stone4='221d24',
    white='f5f1e6', marble='d8d4ca', marble2='a9a8ad', marble3='76798a', ink='2c2a38',
    bronze='b98a4c', bronze2='8a6237', bronze3='5a3f2b', bronze4='ddb777', bronzek='2a1d18',
    terra='c96a35', terra2='97461f', terra3='e39150', black='1a1820',
    leaf='3f8a50', leaf2='2a6240', leaf3='6db560', leaf4='1b3f30',
    glass='bfe3e6', glass2='eefaf8', velvet='3a2a5e', velvet2='2a1f48',
    sky='7fb2cf', sky2='b4d3d6', sky3='ecdcae', hill='5f8f55', hill2='3f6c4a', mount='7b7f96', mount2='a2a6b8',
    sea='23506e', sea2='3a7a94', sea3='9fd0d2', dark='2a2420', skin='e0ae85', skin2='b67f5d', dress='3c2740', lace='ece4d0',
    fruit='c9402f', fruit2='e0963a', jar='5d7f9e', jar2='89a9bf',
).items()}
TRANS = (0,0,0,0)

def new(): return Image.new('RGBA', (W, H), TRANS)
def rect(im, x, y, w, h, c):
    for j in range(max(0,y), min(H,y+h)):
        for i in range(max(0,x), min(W,x+w)):
            im.putpixel((i,j), c)
def px(im, x, y, c):
    if 0 <= x < W and 0 <= y < H: im.putpixel((x,y), c)
def sprite(im, grid, x, y, pal):
    for j, row in enumerate(grid.split()):
        for i, ch in enumerate(row):
            if ch != '.': px(im, x+i, y+j, C[pal[ch]])
def lathe(im, cx, top, widths, ramp, outline):
    """Sólido de revolução: widths[y] = meia-largura; sombreado por bandas, luz à esquerda."""
    n = len(ramp)
    for j, hw in enumerate(widths):
        y = top + j
        for i in range(-hw, hw + 1):
            t = (i + hw) / max(1, 2 * hw)
            k = min(n - 1, int(t * n))
            px(im, cx + i, y, C[ramp[k]])
        px(im, cx - hw - 1, y, C[outline]); px(im, cx + hw + 1, y, C[outline])
    # topo e base do contorno
    for i in range(-widths[0], widths[0] + 1): px(im, cx + i, top - 1, C[outline])
    for i in range(-widths[-1]-1, widths[-1] + 2): px(im, cx + i, top + len(widths), C[outline])

# ---------- CHÃO ----------
floor = new()
for ty in range(17):
    for tx in range(30):
        light = (tx + ty) % 2 == 0
        base, vein = (C['cream'], C['cream2']) if light else (C['taupe'], C['taupe2'])
        rect(floor, tx*16, ty*16, 16, 16, base)
        rect(floor, tx*16, ty*16+15, 16, 1, C['grout'])
        rect(floor, tx*16+15, ty*16, 1, 16, C['grout'])
        # veio: 1 diagonal quebrada por tile, nunca dois iguais em sequência
        x, y = tx*16 + rng.randint(3,11), ty*16 + rng.randint(1,8)
        step = rng.choice((-1, 1))
        for _ in range(rng.randint(3,6)):
            px(floor, x, y, vein)
            x += step; y += rng.choice((0,1,1))
            if x % 16 == 15 or y % 16 == 15: break

# ---------- TAPETE ----------
carpet = new()
def runner(x, y, w, h):
    rect(carpet, x, y, w, h, C['red'])
    rect(carpet, x+1, y+1, w-2, h-2, C['gold3']); rect(carpet, x+2, y+2, w-4, h-4, C['red2'])
    rect(carpet, x+4, y+4, w-8, h-8, C['red'])
runner(208, FLOOR_TOP, 64, FLOOR_BOT - FLOOR_TOP + 16)
runner(0, 112, 480, 48)
rect(carpet, 212, 112, 56, 48, C['red'])  # junta as duas passadeiras no cruzamento
# losangos dourados ao longo das passadeiras
for x in list(range(12, 200, 16)) + list(range(284, 472, 16)):
    for dx, dy in ((0,-2),(-2,0),(2,0),(0,2),(0,0)): px(carpet, x+dx, 136+dy, C['gold3'] if (dx,dy)!=(0,0) else C['gold'])
for y in list(range(76, 106, 15)) + list(range(172, 256, 15)):
    for dx, dy in ((0,-2),(-2,0),(2,0),(0,2),(0,0)): px(carpet, 240+dx, y+dy, C['gold3'] if (dx,dy)!=(0,0) else C['gold'])
# rosácea central
cx, cy = 240, 136
for j in range(-18, 19):
    for i in range(-18, 19):
        d = abs(i) + abs(j)
        if d <= 18:
            c = C['gold3'] if d >= 17 else C['red2'] if d >= 14 else C['gold'] if d >= 12 else C['red3'] if d >= 7 else C['gold2'] if d >= 5 else C['red2']
            px(carpet, cx+i, cy+j, c)

# ---------- PAREDES ----------
walls = new()
# parede do fundo (face): cornija, papel de parede, lambril
rect(walls, 0, 0, W, 16, C['stone'])
rect(walls, 0, 16, W, 48, C['paper'])
for y in range(24, 50, 6):
    for x in range(16 + (y//6 % 2)*4, W-16, 8):
        px(walls, x, y, C['paper2']); px(walls, x, y+1, C['paper2'])
        px(walls, x-1, y, C['paper2']); px(walls, x+1, y+1, C['paper3'])
rect(walls, 0, 16, W, 1, C['white']); rect(walls, 0, 17, W, 2, C['marble']); rect(walls, 0, 19, W, 1, C['marble3'])
for x in range(0, W, 4): rect(walls, x, 20, 2, 2, C['marble2'])  # dentículos
rect(walls, 0, 22, W, 1, C['paper3'])
rect(walls, 0, 49, W, 1, C['gold2']); rect(walls, 0, 50, W, 1, C['gold3'])
rect(walls, 0, 51, W, 13, C['wood'])
rect(walls, 0, 51, W, 1, C['wood3'])
for x in range(16, W-16, 24):  # painéis do lambril
    rect(walls, x+2, 53, 20, 8, C['wood2']); rect(walls, x+3, 54, 18, 6, C['wood'])
rect(walls, 0, 62, W, 2, C['wood4'])
# topos: laterais e fundo
def top(x, y, w, h):
    rect(walls, x, y, w, h, C['stone'])
for x, y, w, h in ((0,0,16,272),(464,0,16,272),(0,256,480,16)): top(x,y,w,h)
rect(walls, 0, 0, W, 1, C['stone2'])
for x in range(0, W, 16):       # juntas de pedra
    rect(walls, x, 4, 1, 8, C['stone3'])
for y in range(16, 256, 16):
    rect(walls, 4, y, 8, 1, C['stone3']); rect(walls, 468, y, 8, 1, C['stone3'])
for x in range(16, 464, 16): rect(walls, x, 260, 1, 8, C['stone3'])
# arestas interiores
rect(walls, 15, 64, 1, 192, C['stone4']); rect(walls, 14, 64, 1, 192, C['stone2'])
rect(walls, 464, 64, 1, 192, C['stone4']); rect(walls, 465, 64, 1, 192, C['stone2'])
rect(walls, 16, 256, 448, 1, C['stone4']); rect(walls, 16, 257, 448, 1, C['stone2'])
rect(walls, 0, 14, W, 1, C['stone3']); rect(walls, 0, 15, W, 1, C['stone4'])

# portas: as aberturas ficam vazias nesta camada, vê-se o chão e o tapete
def clear(x, y, w, h): rect(walls, x, y, w, h, TRANS)
clear(0, 112, 16, 48); clear(464, 112, 16, 48); clear(208, 256, 64, 16)
for jx in (10, 464):            # ombreiras laterais
    for jy in (104, 160):
        rect(walls, jx, jy, 6, 8, C['marble']); rect(walls, jx, jy, 6, 1, C['white']); rect(walls, jx, jy+7, 6, 1, C['marble3'])
for jx in (204, 272):           # ombreiras do sul
    rect(walls, jx, 252, 4, 20, C['marble']); rect(walls, jx, 252, 1, 20, C['white']); rect(walls, jx+3, 252, 1, 20, C['marble3'])
# arco norte
ax0, ax1 = 224, 256
for y in range(0, 64):
    inset = max(0, 5 - y//2) if y < 12 else 0
    for x in range(ax0 + inset, ax1 - inset):
        if y >= 2:
            depth = min(5, (64 - y)//9)
            walls.putpixel((x, y), (18+3*(5-depth), 14+3*(5-depth), 24+3*(5-depth), 255))
for y in range(52, 64):                 # passadeira a entrar na sombra do arco
    rect(walls, ax0+4, y, 24, 1, hx('4a1620'))
for y in range(2, 64):                  # moldura de pedra
    rect(walls, ax0-8, y, 8, 1, C['marble']); rect(walls, ax1, y, 8, 1, C['marble'])
    px(walls, ax0-8, y, C['white']); px(walls, ax0-1, y, C['marble3']); px(walls, ax1, y, C['white']); px(walls, ax1+7, y, C['marble3'])
rect(walls, ax0-10, 1, 52, 3, C['marble']); rect(walls, ax0-10, 1, 52, 1, C['white']); rect(walls, ax0-10, 3, 52, 1, C['marble3'])
rect(walls, 236, 1, 8, 7, C['gold']); rect(walls, 236, 1, 8, 1, C['gold2']); rect(walls, 236, 7, 8, 1, C['gold3'])  # pedra-chave

# ---------- QUADROS ----------
art = new()
def frame(x, y, w, h):
    rect(art, x, y, w, h, C['gold3'])
    rect(art, x+1, y+1, w-2, h-2, C['gold'])
    rect(art, x+1, y+1, w-2, 1, C['gold2']); rect(art, x+1, y+1, 1, h-2, C['gold2'])
    rect(art, x+w-2, y+2, 1, h-3, C['gold3']); rect(art, x+2, y+h-2, w-3, 1, C['gold3'])
    rect(art, x+2, y+2, w-4, h-4, C['gold4'])
    rect(art, x-1, y+h, w+2, 1, C['paper3'])  # sombra do quadro na parede
    return x+3, y+3, w-6, h-6

def landscape(x, y, w, h):
    rect(art, x, y, w, h, C['sky']); rect(art, x, y+h//3, w, h//4, C['sky2']); rect(art, x, y+h//2, w, 3, C['sky3'])
    for i in range(w):                   # montanhas
        m = abs((i*2) % 28 - 14) // 2
        rect(art, x+i, y+h//2 - 3 + m, 1, h//2 + 3 - m, C['mount'])
        if m < 2: px(art, x+i, y+h//2-3+m, C['mount2'])
    for i in range(w):                   # colinas
        k = 3 + abs(i % 22 - 11) // 3
        rect(art, x+i, y+h-k-4, 1, k+4, C['hill'])
    rect(art, x, y+h-3, w, 3, C['hill2'])
    for i in range(w):                   # rio em S
        rx = w//2 + (3 if i % 12 < 6 else -3)
    for j in range(5): rect(art, x+w//2-2-j, y+h-5+j, 4+j, 1, C['sea3'])
def sea(x, y, w, h):
    rect(art, x, y, w, h//2, C['sky2']); rect(art, x, y, w, h//4, C['sky'])
    rect(art, x, y+h//2, w, h-h//2, C['sea'])
    for j in range(y+h//2+2, y+h, 3):
        for i in range(x + (j%2)*3, x+w, 7): rect(art, i, j, 3, 1, C['sea2'])
    rect(art, x+w//2-3, y+h//2-8, 1, 8, C['wood3'])       # veleiro
    for j in range(6): rect(art, x+w//2-2, y+h//2-8+j, j, 1, C['white'])
    rect(art, x+w//2-6, y+h//2, 10, 2, C['wood3'])
def portrait(x, y, w, h, dress='dress', hair='wood3'):
    rect(art, x, y, w, h, C['dark'])
    cx = x + w//2
    rect(art, cx-w//2+1, y+h-7, w-2, 7, C[dress])
    rect(art, cx-3, y+h-9, 6, 2, C['lace'])
    rect(art, cx-3, y+3, 6, 7, C['skin']); rect(art, cx+1, y+3, 2, 7, C['skin2'])
    rect(art, cx-4, y+1, 8, 3, C[hair]); rect(art, cx-4, y+1, 1, 6, C[hair])
    if hair != 'wood3': rect(art, cx+3, y+1, 1, 9, C[hair])
    px(art, cx-2, y+6, C['ink']); px(art, cx+1, y+6, C['ink'])
def still2(x, y, w, h):
    rect(art, x, y, w, h, hx('3a3140')); rect(art, x, y+h-4, w, 4, C['red2'])
    cx = x+w//2
    rect(art, cx-6, y+h-9, 12, 5, C['gold']); rect(art, cx-6, y+h-9, 12, 1, C['gold2'])
    for dx, c in ((-5,'fruit'),(-1,'fruit2'),(3,'hill')): rect(art, cx+dx, y+h-13, 4, 4, C[c])
def still(x, y, w, h):
    rect(art, x, y, w, h, C['dark']); rect(art, x, y+h-5, w, 5, C['wood'])
    cx = x+w//2
    rect(art, cx-3, y+4, 6, h-9, C['jar']); rect(art, cx-3, y+4, 2, h-9, C['jar2']); rect(art, cx-2, y+2, 4, 2, C['jar'])
    rect(art, cx+5, y+h-8, 4, 4, C['fruit']); rect(art, cx-9, y+h-8, 4, 4, C['fruit2'])

for args, fn in (((28,25,32,24),portrait),((72,24,68,25),landscape),((152,25,32,24),still),
                 ((296,25,32,24),still2),((340,24,68,25),sea),((420,25,32,24),lambda *a: portrait(*a, dress='red2', hair='gold3'))):
    fn(*frame(*args))
    x, y, w, h = args
    rect(art, x+w//2-3, y+h+2, 6, 2, C['gold2'])   # placa
    rect(art, x+w//2-2, y+h+2, 4, 1, C['white'])
# candeeiros de parede
for x in (64, 146, 334, 414):
    rect(art, x, 34, 3, 6, C['gold']); rect(art, x, 34, 1, 6, C['gold2'])
    rect(art, x-1, 30, 5, 4, C['gold2']); rect(art, x, 28, 3, 2, C['white'])
    rect(art, x, 40, 3, 1, C['gold3'])

# ---------- OBJETOS ----------
objs = new()
shadow = new()
SHADOW = (20,14,26,90)
def cast(cx, y, rw, rh):
    for j in range(-rh, rh+1):
        for i in range(-rw, rw+1):
            if (i/rw)**2 + (j/rh)**2 <= 1: px(shadow, cx+i+2, y+j, SHADOW)

def pedestal(cx, base, hw=9, h=12, top_hw=None):
    """Plinto de mármore com capa e base; devolve o y onde pousa o objeto."""
    top_hw = top_hw or hw
    cast(cx, base, hw+3, 3)
    ramp = ['white','marble','marble','marble2','marble3']
    y0 = base - h
    lathe(objs, cx, y0, [top_hw+1]*2 + [hw-1]*(h-5) + [hw]*1 + [hw+1]*2, ramp, 'ink')
    rect(objs, cx-top_hw-1, y0-1, 2*top_hw+3, 1, C['white'])
    return y0 - 2

def column(cx, base):
    cast(cx, base+1, 12, 3)
    y = base - 43
    # capitel, fuste com caneluras, base
    lathe(objs, cx, y, [9,9,8,7], ['white','marble','marble','marble2','marble3'], 'ink')
    ramp = ['white','marble','marble2','marble','marble','marble2','marble','marble2','marble3','marble3']
    lathe(objs, cx, y+4, [6]*33, ramp, 'ink')
    lathe(objs, cx, y+37, [7,8,9,9,10,10], ['white','marble','marble','marble2','marble3'], 'ink')
    rect(objs, cx-10, y, 20, 1, C['white'])

STATUE = """
........kkkk........
.......kHHHMk.......
......kHHMMMSk......
......kHMMMMSk......
......kHMMMSSk......
.......kMMSSk.......
........kMSk........
......kkHMMSkk......
.....kHHHMMMSSk.....
....kHMkHMMMSkSk....
....kHMkHMMSSkSSk...
....kMSkHMSMSkkSSk..
....kMSkHMMSMk.kSSk.
....kMkHHMSMMSk.kSk.
....kMkHMMSMMSk.kSk.
...kHHkHMSMMSSkkSSk.
...kkkkHMSMMSMSkkk..
......kHMSMMSMSk....
......kHMSMMSMSk....
.....kHMMSMMSMSSk...
.....kHMSMMSMMSSk...
.....kHMSMMSMMSDk...
....kHMMSMMSMMSSDk..
....kHMSMMSMMSMSDk..
....kHMSMMSMMSMSDk..
...kHMMSMMSMMSMSSDk.
...kHMSMMSMMSMMSSDk.
...kkkkkkkkkkkkkkkk.
"""
MARBLE = dict(k='ink', H='white', M='marble', S='marble2', D='marble3')
BRONZE = dict(k='bronzek', H='bronze4', M='bronze', S='bronze2', D='bronze3')
def statue(cx, base, pal):
    top = pedestal(cx, base, 9, 14)
    sprite(objs, STATUE, cx-10, top-26, pal)

BUST = """
.....kkkkkk.....
....kHHHMMMk....
...kHHMMMMSSk...
...kHMMMMMSSk...
...kHMkMMkSSk...
...kHMMMMMSSk...
....kHMSSMSk....
.....kkMSkk.....
......kMSk......
...kkkHMMSkkk...
..kHHHMMMMMSSk..
..kHMMMMMMSSSk..
..kHMMMMMMSSDk..
...kkHMMMSSkk...
.....kHMSk......
....kHMMMSk.....
....kkkkkkkk....
"""
def bust(cx, base, pal):
    top = pedestal(cx, base, 8, 18)
    sprite(objs, BUST, cx-8, top-15, pal)

def amphora(cx, base, figures=True):
    top = pedestal(cx, base, 8, 12)
    w = [3,3,2,2,3,5,6,7,7,7,7,6,6,5,4,3,2,2,3]
    y0 = top - len(w) + 1
    lathe(objs, cx, y0, w, ['terra3','terra','terra','terra','terra2'], 'black')
    rect(objs, cx-5, y0+7, 10, 4, C['black'])
    for i in range(cx-5, cx+5, 3): rect(objs, i, y0+8, 2, 2, C['terra3'])   # friso
    rect(objs, cx-7, y0+6, 15, 1, C['black']); rect(objs, cx-7, y0+11, 15, 1, C['black'])
    for side in (-1, 1):                                                    # asas
        for j in range(5): px(objs, cx+side*(5+min(j,2)), y0+1+j, C['black'])

def case(x, base, jewel):
    """Vitrine 44x28: tampo de vidro sobre veludo, móvel de madeira."""
    w, y = 44, base-28
    cast(x+w//2, base, w//2+2, 3)
    rect(objs, x, y, w, 28, C['wood4'])
    rect(objs, x+1, y+1, w-2, 17, C['wood2'])
    rect(objs, x+3, y+3, w-6, 13, C['velvet'])
    rect(objs, x+3, y+3, w-6, 2, C['velvet2'])
    jewel(x+w//2, y+9)
    for d in (0, 3, 25):                                 # reflexos no vidro
        for j in range(12):
            px(objs, x+3+d+11-j, y+3+j, C['glass2'] if j % 2 else C['glass'])
    rect(objs, x+1, y+18, w-2, 1, C['gold3'])
    rect(objs, x+1, y+19, w-2, 8, C['wood'])
    for i in (4, 16, 28):
        rect(objs, x+i, y+21, 10, 4, C['wood3']); rect(objs, x+i, y+21, 10, 1, C['wood2'])
def crown(cx, cy):
    sprite(objs, """
g.....g.....g
gg...ggg...gg
gGg.gGGGg.gGg
gGGgGGGGGgGGg
gGRGGGBGGGRGg
ggggggggggggg
""", cx-6, cy-3, dict(g='gold3', G='gold', R='red3', B='sky'))
def coins(cx, cy):
    for dx, dy in ((-9,-2),(-1,-3),(7,-2),(-5,2),(3,2),(10,3),(-11,3)):
        rect(objs, cx+dx, cy+dy, 3, 3, C['gold']); px(objs, cx+dx, cy+dy, C['gold2']); px(objs, cx+dx+2, cy+dy+2, C['gold3'])

def bench(x, base):
    w = 44
    cast(x+w//2, base, w//2+1, 2)
    rect(objs, x, base-12, w, 8, C['red']); rect(objs, x+1, base-12, w-2, 1, C['red3'])
    rect(objs, x, base-12, 1, 8, C['ink']); rect(objs, x+w-1, base-12, 1, 8, C['ink'])
    rect(objs, x, base-13, w, 1, C['ink'])
    for i in range(x+5, x+w-3, 8): px(objs, i, base-8, C['red2'])
    rect(objs, x, base-4, w, 2, C['wood2']); rect(objs, x, base-2, w, 1, C['wood4'])
    for lx in (x+2, x+w-5): rect(objs, lx, base-2, 3, 3, C['wood3'])

def plant(cx, base):
    cast(cx, base, 9, 3)
    lathe(objs, cx, base-11, [7,7,6,6,6,5,5,5,4,4,4], ['gold2','gold','gold','gold3','gold4'], 'gold4')
    rng_p = random.Random(cx)
    for _ in range(90):                  # folhagem em cacho, mais escura em baixo
        dx, dy = rng_p.randint(-11,11), rng_p.randint(-17,-1)
        if dx*dx/121 + (dy+9)**2/81 > 1: continue
        c = C['leaf4'] if dy > -4 else C['leaf2'] if dy > -8 else C['leaf'] if dy > -13 else C['leaf3']
        rect(objs, cx+dx, base-11+dy, 2, 2, c)

def rope(x0, x1, base):
    posts = list(range(x0, x1+1, (x1-x0)//2))
    for a, b in zip(posts, posts[1:]):
        for i in range(a, b):
            t = (i-a)/(b-a)
            dip = int(5*4*t*(1-t))
            px(objs, i, base-12+dip, C['red3']); px(objs, i, base-11+dip, C['red2'])
    for p in posts:
        cast(p, base+1, 3, 1)
        rect(objs, p-1, base-13, 2, 13, C['gold']); px(objs, p-1, base-13, C['gold2'])
        rect(objs, p-2, base-16, 4, 3, C['gold2']); rect(objs, p+1, base-16, 1, 3, C['gold3'])
        rect(objs, p-3, base-1, 6, 2, C['gold3']); rect(objs, p-3, base-1, 6, 1, C['gold'])

# desenha de cima para baixo para os da frente taparem os de trás
statue(40, 110, MARBLE); statue(440, 110, BRONZE)
rope(72, 144, 90); rope(336, 408, 90)
column(190, 110); column(290, 110)
case(62, 214, crown); amphora(136, 204)
amphora(344, 204); case(374, 214, coins)
bust(34, 200, BRONZE); bust(446, 200, MARBLE)
column(190, 204); column(290, 204)
plant(30, 250); plant(450, 250)
bench(84, 248); bench(352, 248)

# ---------- SOMBRAS E LUZ ----------
for y in range(64, 72):                  # sombra dura da parede do fundo, com orla pontilhada
    for x in range(16, 464):
        if y < 69 or (x + y) % 2 == 0: px(shadow, x, y, (20,14,26,80))
for y in range(64, 256):
    if 112 <= y < 160: continue  # porta oeste: sem parede, sem sombra
    for x in range(16, 20):
        if x < 18 or (x + y) % 2 == 0: px(shadow, x, y, (20,14,26,60))

light = new()
LIGHT = (255,240,190,30)
for ox in (150, 212, 274):
    for oy in (76, 140):
        rect(light, ox, oy, 56, 58, LIGHT)

LAYERS = [('Chao', floor), ('Tapete', carpet), ('Luz', light), ('Paredes', walls), ('Quadros', art),
          ('Sombras', shadow), ('Objetos', objs)]

def layer(n):
    return {"blend_mode":0,"clipping_mask":False,"effects":[],"locked":False,"metadata":{},"name":n,
            "new_cels_linked":False,"opacity":1.0,"parent":-1,"type":0,
            "ui_color":"(0.0, 0.0, 0.0, 0.0)","visible":True}
cel = {"metadata":{},"opacity":1.0,"ui_color":"(0.0, 0.0, 0.0, 0.0)","z_index":0}
cols = list(dict.fromkeys(v for v in C.values()))
palette = json.dumps({"colors":[{"color":"(%.4f, %.4f, %.4f, 1.0)"%(c[0]/255,c[1]/255,c[2]/255),"index":i} for i,c in enumerate(cols)],
                      "comment":"The Night Shift - museu","height":(len(cols)+7)//8,"width":8})
data = {"brushes":[],"color_mode":5,"current_frame":0,"current_layer":len(LAYERS)-1,"export_file_format":0,
        "export_file_name":"museum_room","fps":6.0,
        "frames":[{"cels":[cel]*len(LAYERS),"duration":1.0,"metadata":{}}],
        "guides":[],"layers":[layer(n) for n,_ in LAYERS],"metadata":{},"palettes":[{"Night Shift":palette}],
        "pixelorama_version":"v1.1.8-stable","project_current_palette_name":"Night Shift","pxo_version":5,
        "reference_images":[],"size_x":W,"size_y":H,"symmetry_points":[W-0.5,H-0.5],"tags":[],
        "tile_mode_x_basis_x":W,"tile_mode_x_basis_y":0,"tile_mode_y_basis_x":0,"tile_mode_y_basis_y":H,
        "tilesets":[],"user_data":"","vanishing_points":[]}
flat = new()
for _, im in LAYERS: flat.alpha_composite(im)
with zipfile.ZipFile(sys.argv[1], 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('data.json', json.dumps(data)); z.writestr('mimetype', 'image/pxo')
    b = io.BytesIO(); flat.save(b, 'PNG'); z.writestr('preview.png', b.getvalue())
    for li, (_, im) in enumerate(LAYERS, 1):
        z.writestr(f'image_data/frames/1/layer_{li}', im.tobytes())
        z.writestr(f'image_data/frames/1/indices_layer_{li}', b'\0')
flat.resize((W*3, H*3), Image.NEAREST).save(sys.argv[2])
print('cores opacas:', len({p for p in flat.getdata() if p[3]==255}))
