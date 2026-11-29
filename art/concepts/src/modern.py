"""Modern Art (CAM 10) mock-up in the Great Gallery style. Doesn't touch the game.
Usage: python3 modern.py art/concepts/src art/concepts/teste .
Game layout: doors on the west and east (rows 7-9). The game's blocks become artworks: primary shapes
(3x2), a TV tower (1x2), an unmade bed (4x2), a traffic cone on a plinth (2x2), a gallery bench (6x1)
and a giant balloon dog on a platform (3x4). Floor: terrazzo. White gallery walls."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

theme(THEMES['modern'][0])  # white cube: light wall, dark rubber runner
C.update(pr=hx('d8402e'), pr2=hx('a82a1e'), pr3=hx('f07a5a'), py=hx('f0c830'), py2=hx('c89a18'), py3=hx('f8e48a'),
         pb=hx('2e5aa8'), pb2=hx('1e3e7a'), pb3=hx('5a86d0'), cone=hx('f07020'), cone2=hx('c04e10'), cone3=hx('ffa060'),
         tv=hx('3a3a40'), tv2=hx('55555c'), tank=hx('9ad4d0'), tank2=hx('6ab0b0'), tank3=hx('c8ece8'),
         shark=hx('7a8a98'), shark2=hx('a8b6c2'), shark3=hx('56626e'), sheet=hx('f4f2ec'), sheet2=hx('d8d4ca'), sheet3=hx('b0aca2'),
         pink=hx('e87aa8'), pink2=hx('c0507e'), pink3=hx('f8b0cc'), blue=hx('2a4c9a'), blue2=hx('3a62bc'))
C.update(red=hx('6a6a70'), red2=hx('56565c'), red3=hx('7a7a80'))  # grey rubber runner, not a black hole
PR, PY, PB = ('pr3', 'pr', 'pr2'), ('py3', 'py', 'py2'), ('pb3', 'pb', 'pb2')

wall = '#'+'.'*28+'#'
rows = ['#'*30]*4 + [wall]*3 + ['.'*30]*3 + [wall]*6 + ['#'*30]
g = grid(rows); L = layers()
f_terrazzo(L, g)
runner(L, mitre(L, 0, 7, 30, 3))  # dark runner door to door
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']


def line(im, x0, y0, x1, y1, c, w=1):
    n = max(abs(x1-x0), abs(y1-y0), 1)
    for k in range(n+1):
        rect(im, round(x0 + (x1-x0)*k/n), round(y0 + (y1-y0)*k/n), w, w, c)

def centred(build, x0, w):
    xs = [x for x, _ in build(0).p]
    cx = round(x0*T + (w*T - 1) / 2 - (min(xs) + max(xs)) / 2)
    return cx, build(cx)


# Wall: abstract paintings and ceiling spotlights.
def canvas(x, y, w, h):
    rect(art, x-1, y-1, w+2, h+2, C['stone4']); rect(art, x-1, y+h+1, w+2, 1, C['paper3'])
    return x, y, w, h

def grid_painting(x, y, w, h):  # black grid with primary colour blocks
    rect(art, x, y, w, h, C['white'])
    for gx in (x+9, x+w-8): rect(art, gx, y, 1, h, C['black'])
    for gy in (y+7, y+h-6): rect(art, x, gy, w, 1, C['black'])
    rect(art, x, y, 9, 7, C['pr']); rect(art, x+w-7, y+h-5, 7, 5, C['pb']); rect(art, x+10, y+h-5, 6, 5, C['py'])

def fields(x, y, w, h):  # two colour fields melting into each other
    rect(art, x, y, w, h, C['pr2'])
    rect(art, x+3, y+3, w-6, h//2-4, C['cone']); rect(art, x+3, y+h//2+1, w-6, h//2-4, C['pr'])

def slash(x, y, w, h):  # white canvas with a slash
    rect(art, x, y, w, h, C['white']); line(art, x+w//2+2, y+3, x+w//2-2, y+h-4, C['black'])

def dot(x, y, w, h):
    rect(art, x, y, w, h, C['white'])
    for yy in range(-4, 5):
        for xx in range(-4, 5):
            if xx*xx + yy*yy <= 18: px(art, x + w//2 + xx, y + h//2 + yy, C['pr'])

grid_painting(*canvas(120, 26, 34, 24)); fields(*canvas(176, 24, 26, 28)); slash(*canvas(226, 28, 18, 22)); dot(*canvas(262, 30, 20, 18))
for x in (60, 137, 189, 235, 272, 392):  # track spotlights at the top of the wall
    rect(art, x-2, 17, 5, 2, C['black']); rect(art, x-1, 19, 3, 2, C['tv2'])


# Works on the game's blocks, back to front.
def composition(x0, y0, w, h):
    """Red cube, yellow sphere and blue cone on a white plinth: the primary composition."""
    _, base = on_dais(x0, y0, w, h)
    def build(cx):
        s_ = Sculpt()
        for j in range(14):  # cube
            for i in range(14):
                s_.dot(cx - 18 + i, base - 14 + j, 'pr3' if j < 3 else 'pr' if i < 10 else 'pr2')
        s_.ell(cx + 1, base - 7, 7, 7, PY)  # sphere
        for j in range(20):  # cone
            hw = j * 7 // 19
            for i in range(-hw, hw + 1):
                s_.dot(cx + 15 + i, base - 20 + j, 'pb3' if i < -hw//3 else 'pb' if i < hw//2 else 'pb2')
        return s_
    cx, s_ = centred(build, x0, w)
    contact(x0*T + w*T//2, base, w*8 - 6, 2)
    outlined(s_.draw, 'ink')

def tv_tower(x0, y0):
    """A tower of old TVs, each its own colour: video art."""
    cx, base = x0*T + 8, (y0+2)*T - 2
    cast(cx, base, 9, 2)
    def d(im):
        for k, (scr, scr2) in enumerate((('pb3', 'pb'), ('pr3', 'pr'), ('py3', 'py'), ('tank3', 'tank2'))):
            y = base - 12 - k*11
            rect(im, cx-7, y, 15, 12, C['tv']); rect(im, cx-7, y, 15, 1, C['tv2'])
            rect(im, cx-5, y+2, 9, 7, C[scr]); rect(im, cx-5, y+6, 9, 3, C[scr2])
            px(im, cx+6, y+3, C['pr']); px(im, cx+6, y+6, C['tv2'])
    outlined(d)

def bed(x0, y0, w, h):
    """Unmade bed, crumpled sheets and a crooked pillow, shown as a work of art."""
    X, Y = x0*T + 4, y0*T
    WW, HH = w*T - 8, h*T
    cast(X + WW//2, Y + HH - 2, WW//2, 3)
    def d(im):
        rect(im, X, Y - 10, 6, HH + 8, C['wood'])  # headboard
        rect(im, X, Y - 10, 6, 2, C['wood2'])
        rect(im, X + 4, Y + 4, WW - 4, HH - 8, C['sheet2'])  # mattress
        rect(im, X + WW - 4, Y + 10, 4, HH - 12, C['wood'])  # bed legs
        r_ = _r.Random(4)
        for j in range(HH - 10):  # crumpled sheet
            for i in range(WW - 16):
                if r_.random() < .93: px(im, X + 14 + i, Y + 2 + j, C['sheet'] if (i + j//2) % 9 > 1 else C['sheet3'])
        rect(im, X + 6, Y + 4, 10, 8, C['sheet']); rect(im, X + 6, Y + 11, 10, 1, C['sheet3'])  # crooked pillow
        rect(im, X + 6, Y + 16, 8, 6, C['pink3'])  # other pillow
    outlined(d)
    for (dx, dy, c) in ((30, HH + 2, 'pr'), (44, HH + 3, 'pb3'), (20, HH + 4, 'py')):  # junk on the floor by the bed
        rect(objs, X + dx, Y + dy - 4, 4, 3, C[c])

def traffic_cone(x0, y0, w, h):
    """Just a traffic cone, on a white plinth."""
    _, base = on_dais(x0, y0, w, h)
    def build(cx):
        s_ = Sculpt()
        for i in range(-8, 9):
            for j in range(3): s_.dot(cx + i, base - 3 + j, 'cone2' if j else 'cone')
        for j in range(22):
            hw = 1 + j * 6 // 21
            for i in range(-hw, hw + 1):
                band = 7 <= j <= 10 or 15 <= j <= 17
                s_.dot(cx + i, base - 25 + j, 'white' if band else 'cone3' if i < -hw//3 else 'cone' if i < hw//2 else 'cone2')
        return s_
    cx, s_ = centred(build, x0, w)
    contact(x0*T + w*T//2, base, 10, 2)
    outlined(s_.draw, 'ink')

def gallery_bench(x0, y0, w):
    """Gallery bench: black leather top on two steel legs."""
    x, base, ww = x0*T + 4, (y0+1)*T - 2, w*T - 8
    cast(x + ww//2, base, ww//2, 2)
    def d(im):
        rect(im, x, base - 10, ww, 5, C['black']); rect(im, x, base - 10, ww, 1, C['tv2'])
        for lx in (x + 6, x + ww - 9): rect(im, lx, base - 5, 3, 5, C['stone2'])
    outlined(d)

def balloon_dog(x0, y0, w, h):
    """Giant balloon dog in mirrored pink steel: reads as modern art straight away. Looks left.
    Body and four legs sit in the middle of the platform (that's what the eye reads as centre); head and tail end the same distance from the edges."""
    _, base = on_dais(x0, y0, w, h)  # feet at 65% of the top, like the other statues: the head can go past the back edge
    NEAR, FAR = ('pink3', 'pink', 'pink2'), ('pink', 'pink2', 'pink2')
    def build(cx):
        s_ = Sculpt()
        dot = lambda x, y, c: s_.dot(round(x), y, c)
        s_.ell(cx + 5, base - 10, 3.2, 8, FAR)  # far back leg
        s_.ell(cx - 11, base - 10, 3.2, 8, FAR)  # far front leg
        s_.bone([(cx + 11, base - 22), (cx + 18, base - 32)], 3, 2.6, NEAR)  # tail, standing up
        s_.ell(cx, base - 21, 12, 5, NEAR)  # body: a long balloon
        s_.ell(cx + 11, base - 9, 3.4, 9, NEAR)  # near back leg
        s_.ell(cx - 6, base - 9, 3.4, 9, NEAR)  # near front leg
        s_.bone([(cx - 9, base - 24), (cx - 10, base - 32)], 3.6, 3.4, NEAR)  # neck
        s_.ell(cx - 9.5, base - 43, 2.8, 5, FAR)  # far ear
        s_.ell(cx - 12, base - 36, 4.5, 4, NEAR)  # head
        s_.ell(cx - 17.5, base - 35, 3.5, 3, NEAR)  # snout
        s_.ell(cx - 12.5, base - 43, 2.8, 5, NEAR)  # near ear
        for x, y in ((cx - 10, base - 22), (cx + 10, base - 22), (cx - 10, base - 32)):  # knots between balloons
            dot(x, y, 'pink2'); dot(x + 1, y, 'pink2')
        for x, y, n in ((cx - 6, base - 24, 7), (cx - 20, base - 37, 2), (cx - 14, base - 39, 2)):  # steel shine
            for k in range(n): dot(x + k, y, 'white')
        for y in range(base - 15, base - 10): dot(cx - 8, y, 'white'); dot(cx + 9, y, 'white')
        return s_
    s_ = build(x0*T + (w*T - 1) / 2)  # centre on a half pixel so the body is the same on both sides
    contact(x0*T + w*T//2, base, 18, 2)
    outlined(s_.draw, 'ink')

dais(3, 4, 3, 2); composition(3, 4, 3, 2)
tv_tower(20, 4)
bed(23, 4, 4, 2)
dais(19, 10, 2, 2); traffic_cone(19, 10, 2, 2)
gallery_bench(4, 11, 6)
dais(24, 11, 3, 4); balloon_dog(24, 11, 3, 4)

TOPDOWN = True  # top-down logic: tall objects only block at the base and you can walk behind them; platforms block entirely
extra = mitre(L, 3, 4, 3, 2) + [(20, 5)] + mitre(L, 23, 4, 4, 2) + mitre(L, 19, 10, 2, 2)
extra += mitre(L, 4, 11, 6, 1) + mitre(L, 24, 11, 3, 4)
pieces = [(12, 6), (17, 11)]  # Blue Square on Blue and Untitled (Again), where they are in the game
finish('modern', 'CAM 10 · Modern Art', L, g, extra, pieces, [(0, 8), (29, 8)])

# Stealable pieces.
# Blue square on blue, a small canvas standing on the plinth.
BLUE_SQ = """
wwwwwwwwwwwwww
wbbbbbbbbbbbbw
wbbbbbbbbbbbbw
wbbBBBBBBBBbbw
wbbBBBBBBBBbbw
wbbBBBBBBBBbbw
wbbBBBBBBBBbbw
wbbBBBBBBBBbbw
wbbBBBBBBBBbbw
wbbbbbbbbbbbbw
wbbbbbbbbbbbbw
wwwwwwwwwwwwww
...ww....ww..."""
# Untitled (again): a pink wire scribble on a cube.
SQUIGGLE = """
.....pPP......
....pp..P.....
...Pp...pP....
...P..PP.p....
....pP..PP....
.PP..P..P..pP.
P..pPp.pP.P..P
P....PPp..p..P
.pP......PP.p.
...PPppPP..p..
.........pP...
...cccccccc...
...cCCCCCCc...
...cCCCCCCc...
...cccccccc..."""
PIECES = {'BlueSquare': 'piece_blue_square', 'Untitled': 'piece_untitled'}
piece_pngs({'piece_blue_square': (BLUE_SQ, dict(w='wood2', b='blue', B='blue2'), 'ink'),
            'piece_untitled': (SQUIGGLE, dict(p='pink2', P='pink', c='sheet3', C='white'), 'ink')})
