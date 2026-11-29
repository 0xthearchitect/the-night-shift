"""Sculpture (CAM 05) mock-up in the Great Gallery style. Doesn't touch the game.
Usage: python3 sculpture.py art/concepts/src art/concepts/teste .
Game layout: doors on the west and east (rows 7-9) and south (columns 14-16); eight 2x2 platforms.
Floor for the light wing: pale marble with a meander along the walls."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

# Pompeian red wall so the marble pops; no carpet, an inlaid rosette in the middle.
theme(dict(paper='7e3328', paper2='8a3a2e', paper3='5e241c'))

wall = '#'+'.'*28+'#'
rows = ['#'*30]*4 + [wall]*3 + ['.'*30]*3 + [wall]*6 + ['#'*14+'...'+'#'*13]
g = grid(rows); L = layers()
f_pale(L, g)
inlay(L, 240, 136)
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']
M, B = ns['MARBLE'], ns['BRONZE']


# North wall: relief frieze in the middle and two niches with busts.
def frieze(x, y, w, h):
    """Marble frieze with a procession in relief, like on Greek temples."""
    rect(art, x-1, y-1, w+2, h+2, C['marble3']); rect(art, x, y, w, h, C['marble'])
    rect(art, x, y, w, 1, C['white']); rect(art, x, y+h-2, w, 2, C['marble2'])
    for k in range(0, w - 10, 13):  # figures: head, body, legs; a horse every third one
        fx = x + 4 + k
        if (k // 13) % 3 == 2:
            rect(art, fx, y+h-9, 10, 4, C['marble2']); rect(art, fx+8, y+h-12, 3, 4, C['marble2'])
            for lx in (fx+1, fx+8): rect(art, lx, y+h-5, 1, 3, C['marble2'])
        else:
            rect(art, fx+2, y+3, 3, 3, C['marble2']); rect(art, fx+1, y+6, 5, 6, C['marble2'])
            rect(art, fx+1, y+12, 2, y+h-2-(y+12), C['marble2']); rect(art, fx+4, y+12, 2, y+h-2-(y+12), C['marble2'])
        px(art, fx+1, y+3, C['white'])

def niche(cx, y):
    """Arched niche with a small bust, painted on the wall."""
    for j in range(24):
        hw = 7 if j > 6 else round((49 - (7 - j) ** 2) ** .5)
        rect(art, cx-hw, y+j, hw*2, 1, C['paper3'])
    rect(art, cx-8, y+24, 16, 2, C['marble']); rect(art, cx-8, y+24, 16, 1, C['white'])
    sprite(art, """
..kkkk..
.kHMMSk.
.kMMMSk.
..kMSk..
.kHMMSk.
kHMMMMSk
kkkkkkkk""", cx-4, y+11, M)

frieze(176, 27, 128, 20)
niche(88, 25); niche(392, 25)
for x in (48, 136, 336, 424):  # wall lamps, same as the Great Gallery
    rect(art, x, 33, 3, 6, C['gold']); rect(art, x-1, 30, 5, 3, C['gold2']); rect(art, x, 28, 3, 2, C['white'])


# Sculptures: the Great Gallery ones plus three new (colossal head, horse, giant hand).
HEAD = """
....kkkkkkkk....
...kHkHkHkHMk...
..kHkHkHkHkMSk..
..kHMMMMMMMMSk..
..kHMkkMMkkMSk..
..kHMHkMMHkMSk..
..kHMMMMMMMMSk..
..kHMMMSMMMMSk..
..kHMMMSSMMMSk..
...kHMMMMMMSk...
...kHMkkkkMSk...
....kHMMMMSk....
.....kkkkkk....."""
HORSE = """
.......kk.......
......kHk.......
.....kHMMk......
....kHMMMMk.....
...kHMkMMMSk....
..kHMMMMMMSSk...
.kHMMMMMMMMSSk..
kHMMMMMMMMMMSSk.
kHMMSkkHMMMMMSk.
.kkk...kHMMMMSSk
.......kHMMMMMSk
.......kHMMMMMSk
......kHMMMMMMSk
......kHMMMMMSSk
.....kHMMMMMSSDk
.....kkkkkkkkkkk"""
HAND = """
...kk.kk.kk.......
..kHMkHMkHMk.kk...
..kHMkHMkHMkkHMk..
..kHMkHMkHMkkHMk..
..kHMkHMkHMkkHMk..
..kHMkHMkHMkkHMk..
..kHMkHMkHMkkHMk..
..kHMMHMMHMMkHMk..
..kHMMMMMMMMMHMk.kk
..kHMMMMMMMMMMMkkHk
..kHMMMMMMMMMMMMHSk
..kHMMMMMMMMMMMMSk.
...kHMMMMMMMMMSSk..
...kHMMMMMMMMSSk...
....kHMMMMMMSSk....
....kHMMMMMMSSk....
....kDDDDDDDDDk....
....kkkkkkkkkkk...."""

def on_pedestal(cx, base, grid_, pal, hw=9, h=14):
    top = ns['pedestal'](cx, base, hw, h)
    rows_ = grid_.split()
    sprite(objs, grid_, cx - len(rows_[0])//2, top - len(rows_) + 1, pal)

BLOCKS = [(4, 4), (9, 4), (20, 4), (25, 4), (4, 12), (9, 12), (20, 12), (25, 12)]
for b_ in BLOCKS: dais(b_[0], b_[1], 2, 2)
spot = lambda b_: ((b_[0]+1)*T, (b_[1]+2)*T - 6)
ns['statue'](*spot(BLOCKS[0]), M)
on_pedestal(*spot(BLOCKS[1]), HEAD, M, 8, 12)
on_pedestal(*spot(BLOCKS[2]), HORSE, B)
ns['statue'](*spot(BLOCKS[3]), B)
ns['bust'](*spot(BLOCKS[4]), B)
on_pedestal(*spot(BLOCKS[5]), HAND, M, 9, 10)
ns['amphora'](*spot(BLOCKS[6]))
ns['statue'](*spot(BLOCKS[7]), M)
ns['plant'](12*T + 8, 15*T + 14); ns['plant'](18*T + 8, 15*T + 14)

TOPDOWN = True  # top-down logic: tall objects only block at the base and you can walk behind them; platforms block entirely
extra = cells2(BLOCKS) + [(12, 15), (18, 15)]
pieces = [(12, 6), (18, 10)]  # Bust of Nobody and The Tired Thinker, where they are in the game
finish('sculpture', 'CAM 05 · Sculpture', L, g, extra, pieces, [(0, 8), (29, 8), (15, 16)])

# Stealable pieces.
NOBODY = """
.....kkkkkk.....
....kHHHMMMk....
...kHHMMMMSSk...
...kHMMMMMSSk...
...kHMMMMMSSk...
...kHMMMMMSSk...
....kHMMMMSk....
.....kkMSkk.....
......kMSk......
..kkkkHMMSkkkk..
.kHHHMMMMMMMSSk.
kHHMMMMMMMMMMSSk
kHMMMMMMMMMMMSDk
.kkHMMMMMMMSSkk.
....kHMMMMSk....
....kHMMMMSk....
...kkkkkkkkkk..."""
# The Thinker, tired: in profile, hunched forward, elbow on knee, head drooping into the hand, eyes shut.
THINKER = """
..........kkk.....
.........kHMMk....
........kHMMMSk...
........kHMMMSk...
.......kHMkkMSk...
......kHMMMMSk....
.....kHMMMkHSk....
....kHMMMSkHSk....
....kHMMMSkHSk....
....kHMMMMkHSk....
....kHMMMMkHSk....
....kHMMMMSkHk....
...kHMMMMMMkHSk...
..kHMMMMMMMMMMSk..
..kHMMMMMMMMMMSSk.
.krrrrrrrrkHMMSk..
krrDrrrrDrkHMSk...
krrrrrDrrrkHMSk...
krDrrrrrrDkHMSk...
krrrrDrrrrkHMMSk..
krrrrrrrrrkHMMMSk.
kkkkkkkkkkkkkkkkk."""
PIECES = {'Bust': 'piece_nobody', 'TiredThinker': 'piece_tired_thinker'}
piece_pngs({'piece_nobody': (NOBODY, dict(k='ink', H='white', M='marble', S='marble2', D='marble3'), 'ink'),
            'piece_tired_thinker': (THINKER, dict(k='bronzek', H='bronze4', M='bronze', S='bronze2', D='bronze3', r='bronze2'), 'bronzek')})
