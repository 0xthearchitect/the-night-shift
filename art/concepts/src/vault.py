"""Jewel Vault (CAM 01) mock-up in the Great Gallery style. Doesn't touch the game.
Usage: python3 vault.py art/concepts/src art/concepts/teste .
Game layout: a single door on the south (columns 14-16). Floor: black and gold checkerboard, lightened, framing
a big red carpet in the middle."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

# Wine-red velvet wall, dark steel dado; white marble plinths so they pop off the black floor.
theme(dict(paper='4a1e2e', paper2='5a2638', paper3='33121f', wood='2a2832', wood2='3a3846', wood4='16151c'))
C.update(steel=hx('8a8f9c'), steel2=hx('b8bcc6'), steel3=hx('5c606c'), steel4=hx('3a3d47'),
         ruby=hx('b0283c'), ruby2=hx('e8607a'), ruby3=hx('6e1424'), emerald=hx('3fae6a'), emerald2=hx('9ae6b0'))

# black checkerboard lightened until the thief has 2:1 contrast at night
def _lum(c):
    f = lambda v: (v/255/12.92) if v/255 <= .03928 else ((v/255+.055)/1.055)**2.4
    return .2126*f(c[0]) + .7152*f(c[1]) + .0722*f(c[2])
def _avg(im, box):
    px_ = [p for p in im.crop(box).get_flattened_data() if p[3] > 200]
    return tuple(sum(p[i] for p in px_)//len(px_) for i in range(3))
def _ratio(a, b):
    a, b = [(c[0]*NIGHT_M[0], c[1]*NIGHT_M[1], c[2]*NIGHT_M[2]) for c in (a, b)]
    return (max(_lum(a), _lum(b))+.05)/(min(_lum(a), _lum(b))+.05)
thief_c = _avg(THIEF, (4, 3, 12, 13))
base_v = {k: C[k] for k in ('vault', 'vault2', 'vaultline')}
f = 1.0
while True:
    C.update({k: tuple(min(255, int(v[i]*f)) for i in range(3)) + (255,) for k, v in base_v.items()})
    L0 = layers(); f_vault(L0, PERIM)
    if _ratio(thief_c, _avg(L0['Chao'], (64, 64, 256, 128))) >= 2.0 or f > 4: break
    f += .05
print('vault checkerboard lightened', round(f, 2))

wall = '#'+'.'*28+'#'
rows = ['#'*30]*4 + [wall]*12 + ['#'*14+'...'+'#'*13]
g = grid(rows); L = layers()
f_vault(L, g)
runner(L, mitre(L, 3, 5, 24, 9) + mitre(L, 14, 14, 3, 3))
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']


# North wall: vault door in the middle, royal portraits and lamps.
def vault_door(cx, cy, r=21):
    for y in range(cy-r-2, cy+r+3):
        for x in range(cx-r-2, cx+r+3):
            d = ((x-cx)**2 + (y-cy)**2) ** .5
            if d <= r+2:
                c = 'steel4' if d > r+1 else 'steel3' if d > r-2 else ('steel2' if x+y < cx+cy-8 else 'steel' if x+y < cx+cy+10 else 'steel3')
                px(art, x, y, C[c])
    for k in range(12):  # bolts around it
        a = k * math.pi / 6
        px(art, cx + round(math.cos(a)*(r-1)), cy + round(math.sin(a)*(r-1)), C['gold2'])
    for y in range(cy-11, cy+12):  # handle wheel
        for x in range(cx-11, cx+12):
            d = ((x-cx)**2 + (y-cy)**2) ** .5
            if 9 <= d <= 10.5: px(art, x, y, C['gold'] if y < cy else C['gold3'])
    for k in range(6):
        a = k * math.pi / 3 + .3
        for t in range(3, 10):
            px(art, cx + round(math.cos(a)*t), cy + round(math.sin(a)*t), C['gold3'] if k > 2 else C['gold'])
    rect(art, cx-2, cy-2, 5, 5, C['gold4']); rect(art, cx-1, cy-1, 3, 3, C['gold2'])
    for dy in (-12, 9):  # hinges on the right
        rect(art, cx+r, cy+dy, 5, 4, C['steel4']); rect(art, cx+r+1, cy+dy+1, 3, 2, C['steel'])

vault_door(240, 40)
fr, po = ns['frame'], ns['portrait']
for x, dress, hair in ((120, 'red2', 'gold3'), (328, 'velvet', 'wood3')):  # queen and king, in the Great Gallery frame
    po(*fr(x, 25, 32, 23), dress=dress, hair=hair)
    rect(art, x+13, 49, 6, 1, C['gold2'])
for x in (80, 186, 290, 396):  # wall lamps, same as the Great Gallery
    rect(art, x, 33, 3, 6, C['gold']); rect(art, x-1, 30, 5, 3, C['gold2']); rect(art, x, 28, 3, 2, C['white'])


# Furniture.
def scepter(cx, cy):
    rect(objs, cx-12, cy, 22, 2, C['gold']); rect(objs, cx-12, cy, 22, 1, C['gold2'])
    for dx, c in ((-14, 'ruby'), (10, 'gold2')): rect(objs, cx+dx, cy-1, 4, 4, C[c])
    px(objs, cx-13, cy-1, C['ruby2'])

def necklace(cx, cy):
    for i in range(-12, 13):
        y = cy - 3 + (i*i) // 24
        px(objs, cx+i, y, C['gold2'] if i % 3 else C['white'])
    rect(objs, cx-2, cy+3, 5, 5, C['emerald']); px(objs, cx-1, cy+4, C['emerald2'])

def cloche(cx, base, gem):
    """Marble plinth with a glass dome and a gemstone inside."""
    top = ns['pedestal'](cx, base, 7, 16)
    def dome(im):
        for j in range(16):
            hw = round((64 - (15 - j) ** 2 / 4) ** .5) if j < 15 else 8
            hw = max(2, min(8, hw))
            for i in range(-hw, hw+1):
                px(im, cx+i, top-16+j, C['glass'] if (i + j) % 5 else C['glass2'])
    outlined(dome, 'steel3')
    gem(cx, top - 5)
    rect(objs, cx-8, top-1, 17, 2, C['gold3'])
    for j in range(3, 12): px(objs, cx - 5 + j // 3, top - 16 + j, C['white'])

def diamond(cx, cy):
    sprite(objs, """
.wWWw.
wWwwWw
.wWWw.
..ww..""", cx-3, cy-2, dict(w='glass2', W='white'))

def emerald(cx, cy):
    sprite(objs, """
.eEe.
eEeEe
eeEee
.eee.""", cx-2, cy-2, dict(e='emerald', E='emerald2'))

def chest(x0, y0):
    """Closed treasure chest with gold bands and coins around it."""
    X, Y = x0*T, y0*T
    cast(X+16, Y+14, 15, 2)
    def d(im):
        rect(im, X+2, Y-3, 28, 16, C['wood'])
        rect(im, X+2, Y-3, 28, 6, C['wood2'])
    ns_wood = dict(wood=C['wood'], wood2=C['wood2'])
    C['wood'], C['wood2'] = hx('6a4129'), hx('84563a')
    outlined(d)
    C.update(ns_wood)
    rect(objs, X+2, Y+3, 28, 1, C['ink'])
    for xx in (X+6, X+24): rect(objs, xx, Y-3, 2, 16, C['gold3']); px(objs, xx, Y-3, C['gold2'])
    rect(objs, X+14, Y+2, 4, 4, C['gold']); px(objs, X+15, Y+4, C['ink'])
    for dx, dy in ((-3, 12), (31, 11), (33, 13), (-5, 13)):
        rect(objs, X+dx, Y+dy, 2, 2, C['gold']); px(objs, X+dx, Y+dy, C['gold2'])

for x0 in (4, 23):  # big display cases on the back row
    dais(x0, 4, 3, 2)
vitrine(4*T+2, 6*T-6, 44, ns['crown'], 26); vitrine(23*T+2, 6*T-6, 44, scepter, 26)
cloche(10*T+8, 5*T+14, diamond); cloche(19*T+8, 5*T+14, emerald)
for x0 in (4, 23):  # and on the front one
    dais(x0, 11, 3, 2)
vitrine(4*T+2, 13*T-6, 44, ns['coins'], 26); vitrine(23*T+2, 13*T-6, 44, necklace, 26)
chest(2, 15); chest(26, 15)

TOPDOWN = True  # top-down logic: tall objects only block at the base and you can walk behind them; platforms block entirely
extra = mitre(L, 4, 4, 3, 2) + mitre(L, 23, 4, 3, 2) + mitre(L, 4, 11, 3, 2) + mitre(L, 23, 11, 3, 2)
extra += [(10, 5), (19, 5), (2, 15), (3, 15), (26, 15), (27, 15)]
pieces = [(13, 6), (17, 10)]  # Ruby Scarab and The Duchess's Tiara, where they are in the game
finish('vault', 'CAM 01 · Jewel Vault', L, g, extra, pieces, [(15, 16)])

# Stealable pieces.
RUBY_SCARAB = """
....gggg....
...gGGGGg...
..g.gGGg.g..
.gRRRRDRRRg.
gRrRRRDRRRRg
gRRrRRDRRRRg
gRRRRRDRRRRg
.gRRRRDRRRg.
g.gRRRDRRg.g
...gggggg..."""
TIARA = """
.......w.......
......gwg......
..w..gGBGg..w..
.gwg.gGGGg.gwg.
.gGGgGGGGGgGGg.
gGwGGGwGwGGGwGg
ggggggggggggggg
.vVVVVVVVVVVVv.
vVVVVVVVVVVVVVv
.vvvvvvvvvvvvv."""
PIECES = {'Scarab': 'piece_ruby_scarab', 'Tiara': 'piece_tiara'}
piece_pngs({'piece_ruby_scarab': (RUBY_SCARAB, dict(g='gold', G='gold2', R='ruby', r='ruby2', D='ruby3'), 'gold4'),
            'piece_tiara': (TIARA, dict(g='steel3', G='steel2', w='glass2', B='sky', v='velvet2', V='velvet'), 'steel4')})
