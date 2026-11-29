"""Grand Hall (CAM 09) mock-up in the Great Gallery style. Doesn't touch the game.
Usage: python3 grandhall.py art/concepts/src art/concepts/teste .
Game layout: doors on all four sides (north and south at columns 14-16, west and east at rows 7-9). The two 8x2 blocks
against the north wall are roped-off staircases; the two 3x3 ones below are marble lions lying down.
Floor: diamond checkerboard, with the runner in a cross from door to door."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

# Red wall with gold damask: the grand hall.
theme(dict(paper='5e1a22', paper2='6e2430', paper3='42121a'))

door_ns = '#'*14 + '...' + '#'*13
wall = '#'+'.'*28+'#'
rows = [door_ns]*4 + [wall]*3 + ['.'*30]*3 + [wall]*6 + [door_ns]
g = grid(rows); L = layers()
f_diamond(L, g)
runner(L, mitre(L, 0, 7, 30, 3) + mitre(L, 14, 0, 3, 17))  # cross: connects the four doors
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']
BRONZE_R, BRONZE_FAR = ('bronze', 'bronze2', 'bronze3'), ('bronze2', 'bronze3', 'bronzek')  # dark statue bronze
MANE, FACE = ('bronze2', 'bronze3', 'bronzek'), ('bronze4', 'bronze', 'bronze2')


def line(im, x0, y0, x1, y1, c, w=1):
    n = max(abs(x1-x0), abs(y1-y0), 1)
    for k in range(n+1):
        rect(im, round(x0 + (x1-x0)*k/n), round(y0 + (y1-y0)*k/n), w, w, c)


# Wall: gold damask, small portraits at the ends.
for y in range(22, 52, 8):  # damask: gold diamonds in a quincunx, only on the wall face (not in the doorway)
    for x in range(24 + (y // 8 % 2) * 8, 460, 16):
        if g[y // T][x // T] != '#' or not (T <= x < W - T): continue
        for dx, dy in ((0, -2), (-1, -1), (1, -1), (-2, 0), (2, 0), (-1, 1), (1, 1), (0, 2)):
            px(art, x + dx, y + dy, C['gold3'])
fr, po = ns['frame'], ns['portrait']
po(*fr(22, 26, 30, 24), dress='red2', hair='wood3'); po(*fr(428, 26, 30, 24), dress='velvet', hair='gold3')


# Closed staircases.
def staircase(x0, y0, w):
    """Marble staircase going up into an arch in the wall, with a runner and a rope across it."""
    X0, X1, bot = x0*T, (x0+w)*T, (y0+2)*T - 1
    top = 26
    im = objs
    # marble arch in the wall, with the dark opening
    cxa, ra = (X0 + X1) // 2, (X1 - X0) // 2 - 10
    for y in range(top - 4, 64):
        for x in range(X0 + 6, X1 - 6):
            dy = max(0, (top + ra * .45) - y)
            inside = ((x - cxa) / ra) ** 2 + (dy / (ra * .45)) ** 2 <= 1
            frame_ = ((x - cxa) / (ra + 4)) ** 2 + (dy / (ra * .45 + 4)) ** 2 <= 1
            if inside: px(im, x, y, C['black'])
            elif frame_: px(im, x, y, C['white'] if x < cxa else C['marble'])
    n = (bot - top) // 4
    for k in range(n):  # steps: the top ones fading into the dark of the opening
        yb = bot - k*4
        f = 1 - k / n * .8
        dim = lambda c: tuple(int(v * f) for v in C[c][:3]) + (255,)
        rect(im, X0 + 10, yb - 3, X1 - X0 - 20, 2, dim('white')); rect(im, X0 + 10, yb - 1, X1 - X0 - 20, 2, dim('marble2'))
        cw = 40  # runner down the middle, with a brass rod on every step
        rect(im, cxa - cw//2, yb - 3, cw, 2, dim('red3')); rect(im, cxa - cw//2, yb - 1, cw, 2, dim('red'))
        rect(im, cxa - cw//2, yb - 1, cw, 1, dim('gold3'))
    for side in (X0, X1 - 10):  # balustrades at the sides, with balusters
        rect(im, side, top + 20, 10, bot - top - 20, C['ink'])
        rect(im, side + 1, top + 21, 8, bot - top - 22, C['marble'])
        rect(im, side + 1, top + 21, 8, 2, C['white'])
        for y in range(top + 26, bot - 4, 5):
            rect(im, side + 3, y, 4, 3, C['marble2']); rect(im, side + 4, y, 2, 3, C['marble3'])
        rect(im, side - 1, bot - 18, 12, 18, C['ink'])  # newel post at the back, with a ball
        rect(im, side, bot - 17, 10, 16, C['marble']); rect(im, side, bot - 17, 3, 16, C['white']); rect(im, side + 7, bot - 17, 3, 16, C['marble2'])
        for j in range(6):
            hw = round((9 - (j - 2.5) ** 2) ** .5) if abs(j - 2.5) < 3 else 1
            rect(im, side + 5 - hw, bot - 24 + j, hw*2, 1, C['white'] if j < 3 else C['marble'])
    for i in range(X0 + 10, X1 - 10):  # red rope between the posts: the stairs are closed
        t = (i - X0 - 10) / (X1 - X0 - 20)
        y = bot - 12 + int(6 * 4 * t * (1 - t))
        px(im, i, y, C['red3']); px(im, i, y + 1, C['red2'])

staircase(4, 4, 8); staircase(18, 4, 8)


# Standing candelabras either side of the north door.
def candelabra(x0, y0):
    cx, base = x0*T + 8, y0*T + 15
    cast(cx, base, 6, 2)
    def d(im):
        rect(im, cx-4, base-2, 9, 2, C['gold3']); rect(im, cx-2, base-4, 5, 2, C['gold'])
        rect(im, cx, base-34, 1, 30, C['gold']); px(im, cx-1, base-20, C['gold2']); px(im, cx+1, base-20, C['gold3'])
        for dx in (-6, 0, 6):
            if dx: line(im, cx, base-30, cx + dx, base-34, C['gold'])
            rect(im, cx + dx - 1, base-36, 3, 2, C['gold2'])
            rect(im, cx + dx, base-41, 1, 5, C['lace'])
    outlined(d)
    for dx in (-6, 0, 6):  # flames
        px(objs, cx + dx, base-43, C['gold2']); px(objs, cx + dx, base-42, C['fruit2'])

candelabra(12, 4); candelabra(17, 4)


# Marble lions lying down, facing each other.
STONE, STONE_FAR, MANE_S = ('white', 'marble', 'marble2'), ('marble', 'marble2', 'marble3'), ('marble', 'marble2', 'marble3')

def lion(x0, y0, face):
    """Marble lion lying on a long plinth, like library lions: face=+1 looks right.
    Long body, maned head held up, front paws out, tail hanging off the end of the plinth."""
    _, base = on_dais(x0, y0, 3, 3)
    mid = round(x0*T + (3*T - 1) / 2)
    pt = base - 11  # plinth top
    for k in range(-21, 22):  # long dark stone plinth, moulding on top
        for j in range(11):
            c = 'ink' if abs(k) == 21 or j == 10 else 'stone2' if j == 0 else 'stone' if j < 3 else 'stone3' if j < 4 else 'stone' if j < 8 else 'stone3'  # dark stone so the marble pops
            px(objs, mid + k, pt + j, C[c])
    contact(mid, base, 22, 2)
    def build(cx):
        s_ = Sculpt()
        f = lambda dx: cx + dx * face
        s_.bone([(f(-17), pt - 5), (f(-22), pt - 3), (f(-23), pt + 3)], 1.2, 1.2, STONE_FAR)  # tail hanging off the plinth
        s_.ell(f(-23), pt + 4, 1.8, 2, STONE_FAR)
        s_.bone([(f(5), pt - 4), (f(17), pt - 4)], 2.2, 2, STONE_FAR)  # far front paw
        s_.ell(f(-12), pt - 7, 7, 7, STONE)  # haunch
        s_.ell(f(-3), pt - 6, 12, 6, STONE)  # body
        s_.ell(f(-8), pt - 1, 4.5, 1.8, STONE)  # back paw
        s_.ell(f(5), pt - 9, 6, 6, STONE)  # chest
        s_.ell(f(8), pt - 15, 7.5, 8, MANE_S)  # mane
        for k in range(9):
            a = math.radians(-170 + k * 30)
            s_.ell(f(8) + 7.5 * math.cos(a) * face, pt - 15 + 8 * math.sin(a), 2.4, 2.4, MANE_S)
        s_.bone([(f(6), pt - 3), (f(18), pt - 2)], 2.5, 2.3, STONE)  # near front paw, stretched out
        s_.ell(f(19), pt - 2, 3, 2, STONE)
        s_.ell(f(11), pt - 15, 4.5, 5, STONE)  # face
        s_.ell(f(15), pt - 13, 3, 2.5, STONE)  # muzzle
        return s_
    xs = [x for x, _ in build(0).p]
    cx = round(mid - (min(xs) + max(xs)) / 2)
    s_ = build(cx)
    outlined(s_.draw, 'ink')
    px(objs, cx + 12 * face, pt - 17, C['ink'])  # eye
    px(objs, cx + 17 * face, pt - 13, C['marble3']); px(objs, cx + 18 * face, pt - 13, C['ink'])  # nose
    for k in range(3): px(objs, cx + (16 - k) * face, pt - 11, C['marble3'])  # mouth
    for k in range(3): px(objs, cx + (19 + k) * face, pt - 1, C['marble3'])  # toes

for x0 in (4, 23): dais(x0, 11, 3, 3)
lion(4, 11, 1); lion(23, 11, -1)
for x0 in (1, 28): ns['plant'](x0*T + 8, 15*T + 14)

TOPDOWN = True  # top-down logic: tall objects only block at the base and you can walk behind them; platforms block entirely
extra = mitre(L, 4, 4, 8, 2) + mitre(L, 18, 4, 8, 2) + mitre(L, 4, 11, 3, 3) + mitre(L, 23, 11, 3, 3)
extra += [(12, 4), (17, 4), (1, 15), (28, 15)]
pieces = [(13, 10)]  # Chandelier Crystal, where it is in the game
finish('grandhall', 'CAM 09 · Grand Hall', L, g, extra, pieces, [(0, 8), (29, 8), (15, 0), (15, 16)])

# Stealable piece.
# A teardrop chandelier crystal hanging in the middle of a small gold frame.
CRYSTAL = """
.gggggggggggg.
.g....gg....g.
.g....kk....g.
.g...wWWw...g.
.g..wWWcWw..g.
.g.wWWccWWw.g.
.g.wWccWWcw.g.
.g.wWcWWWcw.g.
.g..wWcWcw..g.
.g...wWcw...g.
.g....wc....g.
.g....cc....g.
gggg......gggg"""
PIECES = {'Chandelier': 'piece_chandelier_crystal'}
piece_pngs({'piece_chandelier_crystal': (CRYSTAL, dict(g='gold', w='glass', W='glass2', c='sky2', k='gold3'), 'ink')})
