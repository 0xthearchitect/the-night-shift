#!/usr/bin/env python3
"""Builds art/guard_anim_48.pxo: the guard at 48x48, 12 fps, on the same skeleton as the partner.

Side view faces right; left is mirrored. Overwrites the .pxo, so don't run it after touching it up by hand.
"""
import math
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from characters import REPO, hx, write_pxo
from thief_anim48 import (ANKLE, ARM_SEG, BANG, BOB, CX, DARK_SHOE, FIST, FOOT, FPS, HIP, LEG_SEG, LIFT, PAL, PALM, REACH, SHOE_FRONT,
                          SHOE_SIDE, SHOULDER, SIZE, SWAY, SWING, blit, body, inside, joint, limb, ramp, shadow, tween)

LAYERS = ('Sombra', 'Braco atras', 'Pernas', 'Corpo', 'Cabeca', 'Lanterna', 'Bracos', 'Efeitos')
SCX = CX - 2  # side-on the flashlight weighs it to the right, so centre the silhouette
# The partner's letters keep their colour; these are guard only.
PAL.update({k: hx(v) for k, v in {
    'Z': '41548f', 't': '2f4075', '0': '1f2b55', '9': '0f1430',  # cap and tie
    '1': 'c3d6f5', '2': '93aee0', '3': '6683c2',  # shirt
    '4': '3c4778', '5': '2a3260', '6': '1c2248', '7': '141936',  # trousers
    '8': '6f4a2c'}.items()})  # moustache

HEAD = {
    'down': """
....kkkkkkkk....
..kkZZZZZtttkk..
.kZZZZiiZZttt0k.
.kZZZZyyZttt00k.
.kZZZZZZttt000k.
.kyyyyyyyyyyYYk.
k99999999999999k
.k999999999999k.
.kShhhSSSShhhTk.
.kzssssssssssSk.
.kzssssssssssSk.
.kzssssSSssssSk.
.kz8888888888Sk.
..ks88ssss88Sk..
...kSSSSSSSSk...
....kkkkkkkk....""",
    'up': """
....kkkkkkkk....
..kkZZZZZtttkk..
.kZZZZZZZttt0k..
.kZZZZZZttt000k.
.kZZZZZttt0000k.
.kYYYYYYYYYYYYk.
.k000000000000k.
.khhhhhhhhhDDDk.
SkhhhhhhhhDDDDkS
SkhhhhhhhDDDDDkT
.khhhhhhDDDDDDk.
..khhhhDDDDDDk..
..kSsssssssSTk..
...kSSSSSSSTk...
....kkkkkkkk....""",
    'side': """
....kkkkkkkk.....
..kkZZZZZiittkk..
.kZZZZZZZyyttt0k.
.kZZZZZZZttt000k.
.kZZZZZZttt0000k.
.kYyyyyyyyyyyYYk.
.k9999999999999kk
.khh999999999999k
.khhSSSSSShhhSk..
.khhSszzzzzzzzk..
.khTSszzzzzzzzsk.
.khTSszzzzzzzsssk
..kSszz88888888k.
..kSszzz888888k..
...kSsszzzzsSk...
....kkkkkkkkk...."""}
# Diagonals (three quarters): turning down-right and up-right; left is mirrored.
HEAD['ddown'] = """
....kkkkkkkk.....
..kkZZZZZiittkk..
.kZZZZZZZyyttt0k.
.kZZZZZZZttt000k.
.kZZZZZZttt0000k.
.kyyyyyyyyyyyyYk.
.k99999999999999k
.kh9999999999999k
.khSSShhhSSShhSk.
.khzssssssssssSk.
.kTzsssssssssssSk
.kTzsssssssssSSSk
..kzss88888888k..
..kss88ssss88k...
...kSSSSSSSSk....
....kkkkkkkk....."""
HEAD['dup'] = """
....kkkkkkkk.....
..kkZZZZZtttkk...
.kZZZZZZZttt00k..
.kZZZZZZttt000k..
.kZZZZZttt0000k..
.kYYYYYYYYYYYYk..
.k0000000000099kk
.khhhhhhhhhhD999k
SkhhhhhhhhhDDSk..
SkhhhhhhhhDDDSSk.
.khhhhhhhDDDDSk..
..khhhhhDDDDSk...
..kSsssssssSTk...
...kSSSSSSSTk....
....kkkkkkkk....."""
EYES = {'fwd': "wew wew", 'left': "eww eww", 'right': "wwe wwe", 'shut': "sss SSS", 'wide': "www wew wew"}
SHOE = str.maketrans('jJKW', 'AqkL')
SKIN = str.maketrans('HA', 'sS')
TORCH_SIDE = """
.kkkkkkk.
kHHHAAqik
kAAAqqq!k
.kkkkkkk."""
TORCH_FRONT = """
.kkkk.
kHAAqk
kAAqqk
kkkkkk
k!!iik
.kkkk."""
TORCH_DIAG = """
.kk.....
kHHk....
kHAAk...
.kAqqk..
..kqqik.
...ki!!k
....k!!k
.....kk."""
SHOE_DIAG = """
.kkkkk..
kjjjjJk.
kjjjjjJk
kKWWWWKk
.kkkkkk."""
SHIRT, SHIRT_FAR = ramp('1', '2', '3'), ramp('2', '3', '3')
PANTS, PANTS_FAR = ramp('4', '5', '6'), ramp('5', '6', '7')
BARE = ramp('z', 's', 'S')
# Details over the torso, centred; `top` is row 0. Front, back and side.
DECO_DOWN = """
......00......
000...00...000
.......0......
..yi..00..333.
..Yy..00......
......00......"""
DECO_UP = """
..............
000........000
33333333333333"""
DECO_DDOWN = """
........00...
000.....00.00
.........0...
..yi....00...
..Yy....00...
........00..."""
DECO_DUP = """
.............
000.......00.
3333333333333"""
DECO_SIDE = """
..........
...0000...
..........
........yi
........Yy
..........
..........
AA........
AA........"""
# What makes each guard different. These values are Frank's; tools/guards48.py swaps them one by one.
FRANK = dict(head=HEAD, eyes=EYES, pal={}, W=[9, 12, 14, 14, 15, 15, 15, 14, 14], WS=[7, 9, 11, 12, 13, 13, 13, 12, 11],
             deco=dict(down=DECO_DOWN, up=DECO_UP, side=DECO_SIDE, ddown=DECO_DDOWN, dup=DECO_DUP), sh=7, hip=3, feet=3, rise=0, lean=0,
             arm=(3.8, 3), leg=(5.2, 3.6), far=(1, 10), free=(-9, 10), stride=1, jump=1, breath=24, shoe=SHOE,
             bare=False, shorts=False, prop=None, idle={}, pelvis=False, up_sym=False, up_swap=False, hips=None, leg_side=None, seal=False, raised=None, swing=1)
G = dict(FRANK)


def blank():
    return {n: Image.new('RGBA', (SIZE, SIZE)) for n in LAYERS}


def arm(im, shoulder, hand, toward, far=False, grip=FIST):
    elbow = joint(shoulder, hand, ARM_SEG, toward)
    paint = SHIRT_FAR if far else SHIRT
    # short sleeves: skin from the elbow down
    limb(im, [shoulder, elbow, hand], G['arm'], lambda t, l: BARE(l) if G['bare'] and t > ARM_SEG * .7 else '3' if t > 2 * ARM_SEG - 3 else paint(l))
    blit(im, grip.translate(SKIN), round(hand[0]) - 2, round(hand[1]) - 2, outline=True)


def leg(im, hip, ankle, toward, far=False, width=None):
    seg = LEG_SEG + G['rise'] / 2
    knee = joint(hip, ankle, seg, toward) if toward else ankle
    n = math.hypot(hip[0] - knee[0], hip[1] - knee[1]) + math.hypot(knee[0] - ankle[0], knee[1] - ankle[1])
    cloth = PANTS_FAR if far else PANTS

    def paint(t, l):  # shorts and long socks leave the knee showing
        if G['shorts'] and t > n * .8:
            return 'c'
        return BARE(l) if G['shorts'] and t > n * .4 else cloth(l)
    limb(im, [hip, knee, ankle], width or G['leg'], paint)


def shirt(widths, top, cx):
    for j, w in enumerate(widths):
        for i in range(w):
            u = (i + .5) / w
            yield cx - w // 2 + i, top + j, ramp('1', '2', '3')(.6 if u < .22 else -.6 if u > .72 else 0)


def torso(im, W, top, cx, view, buckle):
    long = len(W) > 9  # dress or long coat: no belt, the hem closes at the bottom
    body(im, list(shirt(W, top, cx)), 99 if long else top + 7, buckle=None if long else buckle)
    if long:
        w = W[-1]
        for x in range(cx - w // 2, cx - w // 2 + w):
            if inside(x, top + len(W)):
                im.putpixel((x, top + len(W)), PAL['k'])
    rows = G['deco'][view]
    blit(im, rows, cx - len(rows.split()[0]) // 2, top)


def head(view, eyes='fwd', mouth=False):
    rows = G['head'][view].split()
    extra = len(G['head']['down'].split()) - 16  # hats and hairdos grow upwards
    ox = (len(rows[0]) - (16 if view in ('down', 'up') else 17)) // 2
    im = Image.new('RGBA', (max(map(len, rows)), max(len(rows), 16)))
    blit(im, G['head'][view], 0, 0)
    eye = G['eyes'][eyes].split()
    if view == 'down':
        for col in (3, 10):
            for j, row in enumerate(eye):
                blit(im, row, col + ox, extra + 9 + j - (len(eye) - 2))
        if mouth:
            blit(im, "aaaa aaaa", 6 + ox, extra + 13)
    elif view == 'ddown':  # the near eye whole; the far one, already in profile, only two columns
        for col, cut in ((6, 3), (11, 2)):
            for j, row in enumerate(eye):
                blit(im, row[:cut], col + ox, extra + 9 + j - (len(eye) - 2))
        if mouth:
            blit(im, "aaaa", 8 + ox, extra + 14)
    elif view == 'side':
        for j, row in enumerate(eye):
            blit(im, row, 10 + ox, extra + 9 + j - (len(eye) - 2))
        if mouth:
            blit(im, "aaa", 12 + ox, extra + 14)
    return im, ox, extra


FRONT = dict(y=0, jump=0, hy=0, hd=0, free=(-9, 10), torch=(9, 8), lf=(-3, 0), rf=(3, 0), eyes='fwd', mouth=False, grip='fist', bang=False, behind=False)
SIDE = dict(y=0, hy=0, near=(9, 7), far=(1, 10), nf=(1, 0, 'flat'), ff=(-1, 0, 'flat'), eyes='fwd', mouth=False, grip='fist', bang=False)


def carry(im, hand, mirror=False, up=False):
    """Object in the free hand, on the same layer as the arm holding it: if the arm goes behind the body, so does the object."""
    if G['prop']:
        grid, dx, dy = G['raised'] if up and G['raised'] else G['prop']  # whatever hangs from the hand points up when the hand is raised
        if mirror:
            rows = grid.split()
            dx = -(dx + len(rows[0]) - 1)
            grid = '\n'.join(r[::-1] for r in rows)
        blit(im, grid, round(hand[0]) + dx, round(hand[1]) + dy, outline=True)


def sealed(L):
    """Closes the outline where a drawing ends without one. Only writes into empty pixels, so the layer below is safe."""
    if not G['seal']:
        return L
    solid = Image.new('RGBA', (SIZE, SIZE))
    for n, im in L.items():
        if n not in ('Sombra', 'Efeitos'):
            solid.alpha_composite(im)
    px = solid.load()
    for y in range(SIZE):
        for x in range(SIZE):
            if px[x, y][3] and px[x, y] != PAL['k']:
                for q in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                    if inside(*q) and not px[q][3]:
                        L['Braco atras'].putpixel(q, PAL['k'])
    return L


def front(view, p):
    L = blank()
    jump = round(p['jump'] * G['jump'])
    y = round(p['y'] - p['jump'] * G['jump'])
    up = y - G['rise']  # long legs push everything else up
    out = G['sh'] - 7
    shadow(L['Sombra'], max(6, 12 + out - jump))
    for f, side in ((p['lf'], -1), (p['rf'], 1)):
        ax, ay = round(CX + f[0] + side * (G['feet'] - 3)), round(ANKLE + f[1] - jump)
        leg(L['Pernas'], (CX + side * G['hip'], HIP + up), (ax, ay), None)
        blit(L['Pernas'], SHOE_FRONT.translate(G['shoe']), ax - 3, ay)
    hips = G['hips'] or G['hip'] + 3
    body(L['Pernas'], [(x, yy, '5') for yy in range(HIP - 1 + up, HIP + 2 + up) for x in range(CX - hips, CX + hips)], 99)
    top = 22 + up
    torso(L['Corpo'], G['W'], top, CX, view, CX - 1 if view == 'down' else None)
    im, ox, extra = head(view, p['eyes'], p['mouth'])
    L['Cabeca'].alpha_composite(im, (CX - 8 - ox + round(p['hd']), 8 - extra + up + round(p['hy'])))
    grip = PALM if p['grip'] == 'palm' and not G['prop'] else FIST
    # turned around, the hand on the right of the screen moves to the left
    swap = view == 'up' and G['up_swap']
    s = -1 if swap else 1
    sh_free, sh_torch = (CX - s * G['sh'], SHOULDER + up), (CX + s * G['sh'], SHOULDER + up)
    free = (CX + s * (round(p['free'][0]) - out), SHOULDER + up + round(p['free'][1]))
    torch = (CX + s * (round(p['torch'][0]) + out), SHOULDER + up + round(p['torch'][1]))
    hold = L['Braco atras'] if p['behind'] else L['Bracos']  # hand raised in front of the face, can't be seen from behind
    carry(hold, free, swap, p['free'][1] < 4)
    arm(hold, sh_free, free, (-s, .2), grip=grip)
    if view == 'down':
        blit(L['Lanterna'], TORCH_FRONT, torch[0] - 3, torch[1] + 1)
        arm(L['Bracos'], sh_torch, torch, (s, .2))
    else:  # from behind the flashlight is in front of them, only the arm shows
        arm(L['Bracos' if G['up_sym'] else 'Braco atras'], sh_torch, torch, (s, .2))
    if p['bang']:
        blit(L['Efeitos'], BANG, CX + s * (10 + out) - (3 if swap else 0), max(0, 2 + up))
    return sealed(L)


def side(p):
    L = blank()
    y = round(p['y'])
    up = y - G['rise']
    cx = SCX
    shadow(L['Sombra'], 12 + G['sh'] - 7, cx)
    sh = (cx - 1, SHOULDER + up)
    grip = PALM if p['grip'] == 'palm' and not G['prop'] else FIST
    far = (cx + round(p['far'][0]), SHOULDER + up + round(p['far'][1]))
    carry(L['Braco atras'], far, up=p['far'][1] < 4)
    arm(L['Braco atras'], sh, far, (-1, .3), far=True, grip=grip)
    for f, far_leg in ((p['ff'], True), (p['nf'], False)):
        ax, ay = round(cx + f[0]), round(ANKLE + f[1])
        leg(L['Pernas'], (cx, HIP + up), (ax, ay), (1, 0), far_leg, G['leg_side'])
        g = SHOE_SIDE[f[2]].translate(G['shoe'])
        blit(L['Pernas'], g.translate(DARK_SHOE) if far_leg else g, ax - 3, ay)
    top = 22 + up
    if G['pelvis'] and len(G['WS']) == 9:  # the hip slopes down from the waist to the leg's width, no step
        a, b = G['WS'][-1] - 1, round((G['leg_side'] or G['leg'])[0]) + 1
        rows = [max(b, a - (a - b) * j // 2) for j in range(3)]
        tone = ramp('4', '5', '6')
        body(L['Pernas'], [(cx - w // 2 + i, HIP + up + j, tone(.6 if i < w * .25 else -.6 if i > w * .7 else 0)) for j, w in enumerate(rows) for i in range(w)], 99)
    torso(L['Corpo'], G['WS'], top, cx, 'side', cx + 3)
    im, ox, extra = head('side', p['eyes'], p['mouth'])
    L['Cabeca'].alpha_composite(im, (cx - 8 - ox + G['lean'], 8 - extra + up + round(p['hy'])))
    hand = (cx + round(p['near'][0]), SHOULDER + up + round(p['near'][1]))
    blit(L['Lanterna'], TORCH_SIDE, hand[0] - 2, hand[1] - 2)
    arm(L['Bracos'], sh, hand, (-.3, 1))
    if p['bang']:
        blit(L['Efeitos'], BANG, cx - 14 if G['prop'] else cx + 10 + G['sh'] - 7, max(0, 2 + up))
    return sealed(L)


def diag(view, p):
    """Three quarters, facing right: 'ddown' from the front, 'dup' from behind. Uses the FRONT parameters."""
    L = blank()
    back = view == 'dup'
    jump = round(p['jump'] * G['jump'])
    y = round(p['y'] - p['jump'] * G['jump'])
    up = y - G['rise']
    out = G['sh'] - 7
    cx = CX - 1
    shadow(L['Sombra'], max(6, 12 + out - jump), cx)
    for f, side_, far_leg in ((p['lf'], -1, False), (p['rf'], 1, True)):  # the right foot is the far one
        ax, ay = round(cx + f[0] + side_ * (G['feet'] - 3)), round(ANKLE + f[1] - jump - (1 if far_leg else 0))
        leg(L['Pernas'], (cx + side_ * G['hip'], HIP + up), (ax, ay), None, far_leg)
        shoe = (SHOE_FRONT if back else SHOE_DIAG).translate(G['shoe'])
        blit(L['Pernas'], shoe.translate(DARK_SHOE) if far_leg else shoe, ax - 3, ay)
    hips = G['hips'] or G['hip'] + 3
    body(L['Pernas'], [(x, yy, '5') for yy in range(HIP - 1 + up, HIP + 2 + up) for x in range(cx - hips, cx + hips)], 99)
    top = 22 + up
    W = [(a + b + 1) // 2 for a, b in zip(G['W'], G['WS'])]
    torso(L['Corpo'], W, top, cx, view, None if back else cx + 1)
    im, ox, extra = head(view, p['eyes'], p['mouth'])
    L['Cabeca'].alpha_composite(im, (cx - 8 - ox + round(p['hd']), 8 - extra + up + round(p['hy'])))
    grip = PALM if p['grip'] == 'palm' and not G['prop'] else FIST
    # from behind, the flashlight hand (their left) is on the far side, screen left, like the back view
    k = -1 if back else 1
    sh_free, sh_torch = (cx - k * (G['sh'] - 1), SHOULDER + up), (cx + k * (G['sh'] - 2), SHOULDER + up)
    free = (cx + k * (round(p['free'][0]) - out + 1), SHOULDER + up + round(p['free'][1]))
    torch = (cx + k * (round(p['torch'][0]) + out + (-2 if back else 4)), SHOULDER + up + round(p['torch'][1]))
    # from behind, a hand going to the face (drinking, necklace, magnifier) goes behind the head; the alert one, open and out, shows
    hold = L['Braco atras'] if back and p['free'][0] > -6 else L['Bracos']
    carry(hold, free, back, p['free'][1] < 4)
    arm(hold, sh_free, free, (-k, .2), grip=grip)
    if not back:  # arm stretched down-right like side-on; from behind the flashlight is in front and only the arm shows
        blit(L['Lanterna'], TORCH_DIAG, torch[0] - 2, torch[1] - 2)
    arm(L['Bracos'], sh_torch, torch, (k, .2))
    if p['bang']:
        blit(L['Efeitos'], BANG, cx + 10 + out, max(0, 2 + up))
    return sealed(L)


def walk_diag(view):
    out = []
    s = 1 if view == 'ddown' else -1
    for f in range(8):
        g = (f + 4) % 8
        out.append(diag(view, {**FRONT, 'y': BOB[f], 'hy': BOB[f - 1] - BOB[f],
                               'lf': (-3 + REACH[f] * 2 // 3, s * REACH[f] * 2 // 3 - LIFT[f]),
                               'rf': (3 + REACH[g] * 2 // 3, s * REACH[g] * 2 // 3 - LIFT[g]),
                               'free': (G['free'][0], G['free'][1] + s * REACH[g] // 2), 'torch': (9, 8 + BOB[f - 1] - BOB[f])}))
    return out


def idle_diag(view):
    out = []
    keys = G['idle'].get('back' if view == 'dup' else 'front') or G['idle'].get('front', [(24, {})])
    for f, k in enumerate(tween({**FRONT, 'free': G['free']}, keys)):
        b, hy = breathing(f)
        out.append(diag(view, {**k, 'y': b, 'hy': hy + k['hy'], 'free': (k['free'][0], k['free'][1] - b), 'torch': (9, 8 - b), 'eyes': blink(f, k)}))
    return out


def alert_diag(view):
    keys = [(1, dict(y=1)),
            (1, dict(y=-1, jump=2, hy=1, bang=True, eyes='wide', mouth=True, grip='palm', free=(-12, -2), torch=(11, 4))),
            (1, dict(jump=4, hy=0, free=(-13, -7), torch=(12, 2))),
            (1, dict(jump=2)),
            (1, dict(y=0, jump=0, hy=-1)),
            (1, dict(y=2, lf=(-5, 0), rf=(5, 0))),
            (2, dict(y=1, hy=0, lf=(-4, 0), rf=(4, 0))),
            (1, {})]
    return [diag(view, p) for p in tween({**FRONT, 'free': G['free']}, keys)]


# Walking: the flashlight hand doesn't swing, it just moves with the body.
def walk_side():
    n = G['stride']
    step = lambda q: (q[0] * n, q[1], q[2])
    return [side({**SIDE, 'y': BOB[f], 'hy': BOB[f - 1] - BOB[f], 'nf': step(FOOT[f]), 'ff': step(FOOT[(f + 4) % 8]),
                  'near': (9, 7 + BOB[f - 1] - BOB[f]), 'far': (G['far'][0] - SWING[f] * n * G['swing'], G['far'][1] - abs(SWING[f]) // 3)}) for f in range(8)]


def walk_front(view):
    out = []
    s = 1 if view == 'down' else -1
    for f in range(8):
        g = (f + 4) % 8
        out.append(front(view, {**FRONT, 'y': BOB[f], 'hy': BOB[f - 1] - BOB[f], 'lf': (-3 + SWAY[f], s * REACH[f] - LIFT[f]),
                                'rf': (3 + SWAY[f], s * REACH[g] - LIFT[g]), 'free': (G['free'][0], G['free'][1] + s * REACH[g] // 2),
                                'torch': (9, 8 + BOB[f - 1] - BOB[f])}))
    return out


# Idle: breathes and blinks, each with their own habit; the flashlight sweep is done by the game.
def breathing(f):
    P = G['breath']
    return int(f % P >= P // 2), -1 if f % P == P // 2 else 0


def blink(f, k):
    return 'shut' if f in (7, 8) and k['eyes'] == 'fwd' else k['eyes']


def idle_front(view):
    out = []
    keys = G['idle'].get('back' if view == 'up' else 'front') or G['idle'].get('front', [(24, {})])
    for f, k in enumerate(tween({**FRONT, 'free': G['free']}, keys)):
        b, hy = breathing(f)
        out.append(front(view, {**k, 'y': b, 'hy': hy + k['hy'], 'free': (k['free'][0], k['free'][1] - b), 'torch': (9, 8 - b), 'eyes': blink(f, k)}))
    return out


def idle_side():
    out = []
    for f, k in enumerate(tween({**SIDE, 'far': G['far']}, G['idle'].get('side', [(24, {})]))):
        b = breathing(f)[0]
        out.append(side({**k, 'y': b, 'near': (9, 7 - b), 'far': (k['far'][0], k['far'][1] - b), 'eyes': blink(f, k)}))
    return out


# Caught someone: jumps, "!", flashlight forward and a hand saying stop.
def alert_front(view):
    keys = [(1, dict(y=1)),
            (1, dict(y=-1, jump=2, hy=1, bang=True, eyes='wide', mouth=True, grip='palm', free=(-12, -2), torch=(11, 4))),
            (1, dict(jump=4, hy=0, free=(-13, -7), torch=(12, 2))),
            (1, dict(jump=2)),
            (1, dict(y=0, jump=0, hy=-1)),
            (1, dict(y=2, lf=(-5, 0), rf=(5, 0))),
            (2, dict(y=1, hy=0, lf=(-4, 0), rf=(4, 0))),
            (1, {})]
    return [front(view, p) for p in tween({**FRONT, 'free': G['free']}, keys)]


def alert_side():
    keys = [(1, dict(y=1)),
            (1, dict(y=-2, hy=1, bang=True, eyes='wide', mouth=True, grip='palm', near=(11, 3), far=(9, -3), nf=(2, -2, 'flat'), ff=(-2, -2, 'flat'))),
            (1, dict(y=-3, hy=0, near=(12, 1), far=(12, -7), nf=(3, -3, 'flat'), ff=(-3, -3, 'flat'))),
            (1, dict(y=-1, nf=(3, -1, 'flat'), ff=(-3, -1, 'flat'))),
            (1, dict(y=0, hy=-1, nf=(4, 0, 'flat'), ff=(-3, 0, 'flat'))),
            (1, dict(y=2)),
            (2, dict(y=1, hy=0)),
            (1, {})]
    return [side(p) for p in tween({**SIDE, 'far': G['far']}, keys)]


COLORS = dict(idle='6fa8dcff', walk='ff8c26ff', alert='e0483aff')
def all_anims():
    return [('idle_down', idle_front('down')), ('idle_up', idle_front('up')), ('idle_side', idle_side()),
            ('walk_down', walk_front('down')), ('walk_up', walk_front('up')), ('walk_side', walk_side()),
            ('alert_down', alert_front('down')), ('alert_up', alert_front('up')), ('alert_side', alert_side())] + (
        [('idle_ddown', idle_diag('ddown')), ('idle_dup', idle_diag('dup')), ('walk_ddown', walk_diag('ddown')),
         ('walk_dup', walk_diag('dup')), ('alert_ddown', alert_diag('ddown')), ('alert_dup', alert_diag('dup'))]
        if 'ddown' in G['head'] else [])  # only guards who already have diagonal heads drawn


def write_guard(path):
    anims = all_anims()
    frames, tags, at = [], [], 1
    for name, fr in anims:
        frames += fr
        tags.append((name, COLORS[name.split('_')[0]], at, at + len(fr) - 1))
        at += len(fr)
    flat = write_pxo(path, frames, tags, FPS)
    edge = [(x, y) for x in range(SIZE) for y in (0, SIZE - 1)] + [(x, y) for y in range(SIZE) for x in (0, SIZE - 1)]
    for i, im in enumerate(flat, 1):  # the edge can only hold outline or shadow; any other colour would be a cut-off drawing
        cut = [q for q in edge if im.getpixel(q)[3] == 255 and im.getpixel(q) != PAL['k']]
        assert not cut, f'{path.stem}: frame {i} cut off by the frame: {cut}'
    return anims, flat


if __name__ == '__main__':
    anims, flat = write_guard(REPO / 'art/guard_anim_48.pxo')
    frames = [f for _, fr in anims for f in fr]
    print(len(frames), 'frames:', ', '.join(f'{n} {len(f)}' for n, f in anims))
    if len(sys.argv) > 1:  # review sheets and GIF, outside the repo
        out = Path(sys.argv[1])
        sheet = Image.new('RGBA', (SIZE * 24, SIZE * len(anims)), (128, 138, 128, 255))
        i = 0
        for r, (name, fr) in enumerate(anims):
            for c in range(len(fr)):
                sheet.alpha_composite(flat[i], (c * SIZE, r * SIZE))
                i += 1
        sheet.save(out / 'guard48_sheet.png')
        gif, starts, at = [], [], 0
        for _, fr in anims:
            starts.append((at, len(fr)))
            at += len(fr)
        Z, cols = 3, 5
        for t in range(48):
            g = Image.new('RGBA', (SIZE * Z * cols, SIZE * Z * 2), (128, 138, 128, 255))
            for k, (s, n) in enumerate(starts):
                g.alpha_composite(flat[s + t % n].resize((SIZE * Z, SIZE * Z), 0), ((k % cols) * SIZE * Z, (k // cols) * SIZE * Z))
            gif.append(g.convert('RGB').quantize(128))
        gif[0].save(out / 'guard48.gif', save_all=True, append_images=gif[1:], duration=83, loop=0)
