#!/usr/bin/env python3
"""Gera art/thief_anim_48.pxo: o cúmplice a 48x48, a 12 fps, em oito direções (as diagonais vão no fim da folha). Não mexe no art/thief_anim.pxo.

Braços e pernas são membros de duas peças com comprimento fixo (o cotovelo e o joelho
calculam-se a partir do ombro e da mão), por isso não mudam de tamanho de pose para pose.
Cada animação é uma lista de poses-chave interpoladas. Lado virado à direita; o esquerdo é espelhar.
"""
import math
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from characters import REPO, hx, write_pxo

SIZE, CX, FPS = 48, 24, 12
STEAL_TIME = 1.75  # accomplice.gd
LAYERS = ('Sombra', 'Bolsa atras', 'Braco atras', 'Pernas', 'Corpo', 'Cabeca', 'Objeto', 'Bracos', 'Bolsa frente', 'Efeitos')
PAL = {k: hx(v) for k, v in {
    'k': '15131e', 'q': '2b2736',
    'R': 'ffa24a', 'r': 'e67a24', 'o': 'c4611c', 'Q': '8f4516', 'f': 'ffc27a', 'F': 'e89a50',
    'm': '1d1a26', 'M': '45425e', 'w': 'f5f1e6', 'e': '15131e', 'a': '4a2030',
    'z': 'f7d3ad', 's': 'e8b48a', 'S': 'c98f6a', 'T': 'a8714f', 'h': '3e2815',
    'c': 'efe7d0', 'C': 'c9c0aa', 'E': '9c9484', 'N': '5364a0', 'n': '3a4675', 'V': '28315a',
    'O': '5a6794', 'p': '3d4769', 'P': '2a3150', 'X': '20263f',
    'L': '1f1e30', 'y': 'd9ab3e', 'i': 'f4dc80', 'Y': 'a67c28',
    'x': 'b07a42', 'g': '8a5a30', 'G': '6a4424', 'd': '573820', 'D': '3e2815',
    'j': 'e9e2cf', 'J': 'b8b09c', 'W': '5b4030', 'I': '8f8878', 'K': '4a3c30',
    'H': '7f7d9c', 'A': '4f4d66', 'u': 'b0383c', 'U': '6d1a28', 'v': '8fb0c0', 'l': '3f6b58',
    'B': '96cdeb', 'b': '5c9ac4', '!': 'ffe25a'}.items()}

HEAD = {
    'down': """
.....kkkkkk.....
...kkRRRrrrkk...
..kRRRRrrrrrok..
.kRRRrrrrrrrook.
.kRRrrrrrrrroQk.
.kfFfFfFfFfFFQk.
.kfFfFfFfFfFFQk.
.kQQQQQQQQQQQQk.
.kmmmmmmmmmmmmk.
kmmmmmmmmmmmmmmk
kmmmmmmmmmmmmmmk
.kzmmmmssmmmmSk.
.kzzsssssssssSk.
.kzssssSSssssSk.
..kssssssssSSk..
...kSSSSSSTTk...
....kkkkkkkk....""",
    'up': """
.....kkkkkk.....
...kkRRRrrrkk...
..kRRRRrrrrrok..
.kRRRrrrrrrrook.
.kRRrrrrrrrrrQk.
.kRrrrrrrrrrooQk
.kfFfFfFfFfFFQk.
.kfFfFfFfFfFFQk.
.kQQQQQQQQQQQQk.
.kmmmmmmmmmmmmk.
.kmmmmmMMmmmmmk.
.khhhhmMMmhhhDk.
.khhhhhhhhhDDDk.
..khhhhhhhDDDk..
...kSSsssSSTk...
....kkkkkkkk....""",
    'side': """
.....kkkkkkk.....
...kkRRRRrrrkk...
..kRRRRrrrrrrok..
.kRRRrrrrrrrrrok.
.kRRrrrrrrrrrrQk.
.kfFfFfFfFfFfFQk.
.kfFfFfFfFfFfFQk.
.kQQQQQQQQQQQQQk.
.khhmmmmmmmmmmmk.
.khmmmmmmmmmmmmk.
.khhmMmmmmmmmmmk.
.khhSSszzmmmmszk.
.kDSTSszzzssszzzk
..kSSszzzsssszzk.
...kSszzsssssSk..
....kSSSSSSTTk...
.....kkkkkkkk...."""}
# Três quartos, virado para baixo-direita e para cima-direita; a esquerda é espelhar.
# A máscara dá a volta à cabeça: as pontas do nó ficam atrás, à esquerda, como de lado.
HEAD['ddown'] = """
.....kkkkkkk.....
...kkRRRRrrrkk...
..kRRRRrrrrrrok..
.kRRRrrrrrrrrrok.
.kRRrrrrrrrrrroQk
.kfFfFfFfFfFfFQk.
.kfFfFfFfFfFfFQk.
.kQQQQQQQQQQQQQk.
.khhmmmmmmmmmmmk.
.khmmmmmmmmmmmmmk
.khmmmmmmmmmmmmmk
.khSmmmmmmmmssmmk
.kTSzzssssssssszk
..kSzsssssssssSk.
...kSzssssssSSk..
....kSSSSSSTTk...
.....kkkkkkkk...."""
HEAD['dup'] = """
.....kkkkkkk.....
...kkRRRRrrrkk...
..kRRRRrrrrrrok..
.kRRRrrrrrrrrrok.
.kRRrrrrrrrrrrQk.
.kRrrrrrrrrrrooQk
.kfFfFfFfFfFfFQk.
.kfFfFfFfFfFfFQk.
.kQQQQQQQQQQQQQk.
.kmmmmmmmmmmmmmk.
.kmmMMmmmmmmmmmk.
.khhMMmhhhhhmmSk.
.khhhhhhhhhDDzsk.
..khhhhhhhDDDSk..
...kSSsssSSTk....
....kkkkkkkk....."""
EYES = {  # coluna, fila e desenho de cada olho, por vista
    'fwd': ("wew wew",), 'left': ("eww eww",), 'right': ("wwe wwe",), 'shut': ("mmm qqq",),
    'wide': ("www wew wew",), 'happy': ("mwm wmw",)}
MOUTH_DOWN = {None: ("..", 5, 14), 'smirk': ("aaaa", 6, 14), 'grin': ("kkkkkk kwwwwk .kkkk.", 5, 13), 'open': (".kkkk. kaaaak kaaaak .kkkk.", 5, 13)}
MOUTH_SIDE = {None: ("aaa", 11, 14), 'grin': ("kkkk wwwk kkk.", 11, 13), 'open': ("kkk aak kkk", 12, 13)}
SHOE_FRONT = """
.kkkkk.
kjjjjJk
kjjjjJk
kKWWWKk
.kkkkk."""
SHOE_SIDE = {
    'flat': """
..kkkkk...
.kjjjjJkk.
.kjjjjjjJk
.kKWWWWWKk
..kkkkkkk.""",
    'heel': """
.kkkk.....
kjjjJkk...
.kjjjjjJk.
..kKWWWWKk
...kkkkkk.""",
    'toe': """
.......kk.
..kkkkkjJk
.kjjjjjjJk
.kKWWWWKk.
..kkkkkk.."""}
SHOE_DIAG = """
.kkkkk..
kjjjjJk.
kjjjjjJk
kKWWWWKk
.kkkkkk."""
DARK_SHOE = str.maketrans('jJKW', 'JIWK')
BAG = """
.kkkkkkkkkk.
kxxxxxxxxxgk
kxggggggggGk
kgggggggggGk
kGGGGiyGGGGk
kdddddyYdddk
kddddddddDDk
kddddddddDDk
kdddddddDDDk
kDDDDDDDDDDk
.kkkkkkkkkk."""
FRAME_TOP = """
kkkkkkkkkkkk
kiiiyyyyyyYk
kiyYYYYYYyYk
kyYvvvvvvYYk
kyYvvluuvYYk"""
PICTURE = """
kkkkkkkkkkkkk
kiiiiyyyyyyYk
kiYYYYYYYYyYk
kyYvvvvvvvYYk
kyYvvvvsvvYYk
kyYvvlsssvYYk
kyYlllluulYYk
kyYlluuuuUYYk
kyYYYYYYYYYYk
kYYYYYYYYYYYk
kkkkkkkkkkkkk"""
FIST = """
.HH.
HHHA
HHAA
.AA."""
PALM = """
H.H.H
HHHHH
HHHHA
.HHA.
..A.."""
BANG = """
kkkk
k!!k
k!!k
k!!k
k!!k
kkkk
k!!k
kkkk"""
DROP = """
..B..
.kBk.
kBBbk
kBbbk
.kkk."""


def blank():
    return {n: Image.new('RGBA', (SIZE, SIZE)) for n in LAYERS}


def inside(x, y):
    return 0 <= x < SIZE and 0 <= y < SIZE


def blit(im, grid, x, y, outline=False):
    rows = grid.split()
    if outline:
        cells = {(x + i, y + j) for j, r in enumerate(rows) for i, c in enumerate(r) if c != '.'}
        for cx, cy in cells:
            for n in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if n not in cells and inside(*n):
                    im.putpixel(n, PAL['k'])
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch != '.' and inside(x + i, y + j):
                im.putpixel((x + i, y + j), PAL[ch])


def joint(a, b, length, toward):
    """Cotovelo ou joelho: um membro de duas peças iguais dobra para o lado de `toward`."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or 1
    h = math.sqrt(max(0, length * length - d * d / 4))
    px, py = -dy / d, dx / d
    if px * toward[0] + py * toward[1] < 0:
        px, py = -px, -py
    return round((a[0] + b[0]) / 2 + px * h), round((a[1] + b[1]) / 2 + py * h)


def limb(im, pts, widths, paint):
    """Tubo com contorno ao longo de pts. paint(comprimento, luz) devolve a letra da cor."""
    segs, total = [], 0
    for a, b in zip(pts, pts[1:]):
        n = math.hypot(b[0] - a[0], b[1] - a[1])
        segs.append((a, b, n, total))
        total += n
    cells = {}
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    R = max(widths) / 2 + 1
    for y in range(int(min(ys) - R), int(max(ys) + R) + 1):
        for x in range(int(min(xs) - R), int(max(xs) + R) + 1):
            best = None
            for a, b, n, t0 in segs:
                t = 0 if n == 0 else max(0, min(1, ((x - a[0]) * (b[0] - a[0]) + (y - a[1]) * (b[1] - a[1])) / (n * n)))
                qx, qy = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
                d = math.hypot(x - qx, y - qy)
                along = t0 + t * n
                r = widths[0] + (widths[1] - widths[0]) * (along / (total or 1))
                r /= 2
                if d <= r and (best is None or d < best[0]):
                    best = (d, along, ((x - qx) * -.7 + (y - qy) * -.7) / r)
            if best:
                cells[(x, y)] = paint(best[1], best[2])
    for (x, y) in cells:
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in cells and inside(*n):
                im.putpixel(n, PAL['k'])
    for (x, y), c in cells.items():
        if inside(x, y):
            im.putpixel((x, y), PAL[c])


def ramp(hi, mid, lo):
    return lambda l: hi if l > .3 else lo if l < -.3 else mid


NAVY, CREAM = ramp('N', 'n', 'V'), ramp('c', 'C', 'E')
NAVY_FAR, CREAM_FAR = ramp('n', 'V', 'V'), ramp('C', 'E', 'E')
PANTS, PANTS_FAR = ramp('O', 'p', 'P'), ramp('p', 'P', 'X')


def arm(im, shoulder, hand, toward, far=False, grip=FIST):
    elbow = joint(shoulder, hand, ARM_SEG, toward)
    navy, cream = (NAVY_FAR, CREAM_FAR) if far else (NAVY, CREAM)
    limb(im, [shoulder, elbow, hand], (3.4, 3), lambda t, l: (navy if int(t / 2) % 2 else cream)(l))
    blit(im, grip, round(hand[0]) - 2, round(hand[1]) - 2, outline=True)


def leg(im, hip, ankle, toward, far=False):
    knee = joint(hip, ankle, LEG_SEG, toward) if toward else ankle  # de frente o joelho vem para nós: não dobra para o lado
    limb(im, [hip, knee, ankle], (5.2, 3.6), lambda t, l: (PANTS_FAR if far else PANTS)(l))


def torso_rows(widths, top, cx, stripes_from=2):
    """Devolve (x, y, letra) de uma camisola às riscas, com luz da esquerda."""
    for j, w in enumerate(widths):
        x0 = cx - w // 2
        for i in range(w):
            navy = j >= stripes_from and ((j - stripes_from) // 2) % 2 == 1
            u = (i + .5) / w
            c = (NAVY if navy else CREAM)(.6 if u < .22 else -.6 if u > .72 else 0)
            yield x0 + i, top + j, c


def body(im, cells, belt_row, buckle=None):
    pts = {(x, y) for x, y, _ in cells}
    bottom = max(y for _, y in pts)
    for x, y in pts:
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in pts and n[1] <= bottom and inside(*n):  # em baixo encosta às calças
                im.putpixel(n, PAL['k'])
    for x, y, c in cells:
        c = 'L' if y >= belt_row else c
        if buckle and y >= belt_row and buckle <= x < buckle + 3:
            c = 'y'
        if inside(x, y):
            im.putpixel((x, y), PAL[c])


def shadow(im, half, cx=CX):
    for y, h in ((44, half - 3), (45, half), (46, half - 1), (47, half - 5)):
        for x in range(cx - h, cx + h):
            if inside(x, y):
                im.putpixel((x, y), (10, 10, 20, 90))


def head(view, eyes='fwd', mouth=None, flip=False):
    im = Image.new('RGBA', (17, 17))
    blit(im, HEAD[view], 0, 0)
    eye = EYES[eyes][0].split()
    if view == 'down':
        for col in (3, 10):
            for j, row in enumerate(eye):
                blit(im, row, col, 9 + j - (len(eye) - 2))
        m = MOUTH_DOWN[mouth]
        blit(im, m[0], m[1], m[2])
    elif view == 'ddown':  # o olho de cá inteiro; o de lá, já a fugir para o perfil, só com duas colunas
        for col, cut in ((7, 3), (12, 2)):
            for j, row in enumerate(eye):
                blit(im, row[:cut], col, 9 + j - (len(eye) - 2))
    elif view == 'side':
        for j, row in enumerate(eye):
            blit(im, row, 10, 9 + j - (len(eye) - 2))
        m = MOUTH_SIDE[mouth]
        blit(im, m[0], m[1], m[2])
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im


ARM_SEG, LEG_SEG = 5.3, 5.3
ANKLE, HIP, SHOULDER = 41, 31, 24
SCX = CX + 2  # de lado a bolsa pesa à esquerda: centra-se a silhueta


def lerp(a, b, t):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a + (b - a) * t
    if isinstance(a, tuple) and isinstance(b, tuple) and len(a) == len(b) and not isinstance(a[0], str):
        return tuple(lerp(p, q, t) for p, q in zip(a, b))
    return b if t >= .5 else a


def ri(p):
    return round(p[0]), round(p[1])


def tween(start, keys):
    """keys: [(quadros, mudanças)]. Cada troço chega à pose-alvo em `quadros`, com suavização."""
    out, cur = [], dict(start)
    for n, change in keys:
        target = {**cur, **change}
        for i in range(1, n + 1):
            t = i / n
            t = t * t * (3 - 2 * t)
            out.append({k: lerp(cur[k], target[k], t) for k in target})
        cur = target
    return out


# ---------- de frente e de costas ----------
FRONT = dict(y=0, jump=0, hd=0, hy=0, l=(-8, 10), r=(8, 10), lf=(-3, 0), rf=(3, 0), eyes='fwd', mouth=None, grip='fist', bag=0, bagx=0,
             fx=None, drop=None)


def front(view, p):
    L = blank()
    y = round(p['y'] - p['jump'])
    jump = round(p['jump'])
    bob = round(p['y'])
    dx = round(p['hd'])
    shadow(L['Sombra'], max(6, 11 - jump))
    # pernas e ténis
    for f, side in ((p['lf'], -1), (p['rf'], 1)):
        ax, ay = round(CX + f[0]), round(ANKLE + f[1] - jump)
        leg(L['Pernas'], (CX + side * 3, HIP + y), (ax, ay), None)
        blit(L['Pernas'], SHOE_FRONT, ax - 3, ay)
    # bacia e tronco
    body(L['Pernas'], [(x, yy, 'p') for yy in range(HIP - 1 + y, HIP + 2 + y) for x in range(CX - 5, CX + 6)], 99)
    W = [9, 12, 13, 13, 13, 12, 12, 12, 12]
    cells = list(torso_rows(W, 22 + y, CX))
    if view == 'down':
        body(L['Corpo'], cells, 29 + y, buckle=CX - 1)
        for i in range(9):  # correia a tiracolo
            for k in (0, 1):
                L['Corpo'].putpixel((CX - 6 + i + k, 23 + y + i * 6 // 9), PAL['g' if k == 0 else 'G'])
    else:
        body(L['Corpo'], cells, 29 + y)
    # bolsa
    bag_y = 24 + y + round(p['bag'])
    bx = CX + 6 + round(p['bagx'])
    target = L['Bolsa atras'] if view == 'down' else L['Bolsa frente']
    if view == 'up':
        bx = CX - 6
    blit(target, FRAME_TOP, bx, bag_y - 4)
    blit(target, BAG, bx, bag_y)
    # cabeça
    L['Cabeca'].alpha_composite(head(view, p['eyes'], p['mouth']), (CX - 8 + dx, 7 + y + round(p['hy'])))
    # braços
    grip = PALM if p['grip'] == 'palm' else FIST
    for hand, side in ((p['l'], -1), (p['r'], 1)):
        sh = (CX + side * 7, SHOULDER + y)
        arm(L['Bracos'], sh, (CX + round(hand[0]), SHOULDER + y + round(hand[1])), (side, .2), grip=grip)
    if p['fx']:
        blit(L['Efeitos'], BANG, 5 + dx, max(0, 2 + y))
    if p['drop'] is not None:
        blit(L['Efeitos'], DROP, 30, 9 + y + round(p['drop']))
    return L


# ---------- de lado, virado à direita ----------
SIDE = dict(y=0, hd=0, hy=0, near=(1, 10), far=(0, 10), nf=(1, 0, 'flat'), ff=(-1, 0, 'flat'), eyes='fwd', mouth=None, flip=False, bag=0,
            item=None, stuffed=None, tail=0, nb=(-1, .3), fb=(-1, .3))


def side(p):
    L = blank()
    y = round(p['y'])
    cx = SCX
    shadow(L['Sombra'], 11, cx)
    # bolsa às costas
    bag_y = 24 + y + round(p['bag'])
    blit(L['Bolsa atras'], FRAME_TOP, cx - 16, bag_y - 4)
    if p['stuffed']:
        blit(L['Bolsa atras'], PICTURE, round(p['stuffed'][0]), round(p['stuffed'][1]))
    blit(L['Bolsa atras'], BAG, cx - 16, bag_y)
    # braço de longe
    sh = (cx - 1, SHOULDER + y)
    arm(L['Braco atras'], sh, (cx + round(p['far'][0]), SHOULDER + y + round(p['far'][1])), p['fb'], far=True)
    # pernas: a de longe primeiro
    for f, far in ((p['ff'], True), (p['nf'], False)):
        ax, ay = round(cx + f[0]), round(ANKLE + f[1])
        leg(L['Pernas'], (cx, HIP + y), (ax, ay), (1, 0), far)
        blit(L['Pernas'], SHOE_SIDE[f[2]].translate(DARK_SHOE) if far else SHOE_SIDE[f[2]], ax - 3, ay)
    # tronco
    W = [7, 9, 10, 10, 10, 10, 9, 9, 9]
    body(L['Corpo'], list(torso_rows(W, 22 + y, cx)), 29 + y, buckle=cx + 2)
    for i in range(6):  # correia
        L['Corpo'].putpixel((cx + 3 - i, 23 + y + i), PAL['g'])
    # cabeça, com as pontas da máscara
    hx0 = cx - 8 + round(p['hd'])
    hy0 = 7 + y + round(p['hy'])
    t = round(p['tail'])
    tails = ((0, 0), (-1, 1), (-2, 1 + t))
    if not p['flip']:
        for dx, dy in tails:
            L['Cabeca'].putpixel((hx0 + dx, hy0 + 9 + dy), PAL['m'])
    L['Cabeca'].alpha_composite(head('side', p['eyes'], p['mouth'], p['flip']), (hx0, hy0))
    # objeto na mão e braço de perto por cima dele
    if p['item']:
        blit(L['Objeto'], PICTURE, round(p['item'][0]), round(p['item'][1]))
    arm(L['Bracos'], sh, (cx + round(p['near'][0]), SHOULDER + y + round(p['near'][1])), p['nb'])
    return L


# ---------- três quartos, virado à direita ----------
def diag(view, p):
    """'ddown' de frente, 'dup' de costas. Usa os parâmetros de FRONT; l é a mão de trás, r a da frente."""
    L = blank()
    back = view == 'dup'
    y = round(p['y'])
    cx = CX
    shadow(L['Sombra'], 10, cx)
    for f, side_, far_leg in ((p['lf'], -1, False), (p['rf'], 1, True)):  # o pé da direita é o de lá
        ax, ay = round(cx + f[0]), round(ANKLE + f[1] - (1 if far_leg else 0))
        leg(L['Pernas'], (cx + side_ * 2, HIP + y), (ax, ay), None, far_leg)
        shoe = SHOE_FRONT if back else SHOE_DIAG
        blit(L['Pernas'], shoe.translate(DARK_SHOE) if far_leg else shoe, ax - 3, ay)
    body(L['Pernas'], [(x, yy, 'p') for yy in range(HIP - 1 + y, HIP + 2 + y) for x in range(cx - 5, cx + 5)], 99)
    W = [8, 11, 12, 12, 12, 11, 11, 11, 11]  # entre a frente e o lado
    cells = list(torso_rows(W, 22 + y, cx))
    # a bolsa às costas: de frente espreita à esquerda, atrás do corpo; de costas fica à frente dele
    bag_y = 24 + y + round(p['bag'])
    bx = cx - 15 if not back else cx - 11
    target = L['Bolsa frente'] if back else L['Bolsa atras']
    blit(target, FRAME_TOP, bx, bag_y - 4)
    blit(target, BAG, bx, bag_y)
    body(L['Corpo'], cells, 29 + y, buckle=None if back else cx + 1)
    if not back:
        for i in range(8):  # correia a tiracolo, do ombro da frente para a bolsa
            L['Corpo'].putpixel((cx + 3 - i, 23 + y + i * 6 // 8), PAL['g'])
    hx0 = cx - 8 + round(p['hd'])
    hy0 = 7 + y + round(p['hy'])
    if not back:  # as pontas do nó, atrás da cabeça
        for dx, dy in ((0, 0), (-1, 1)):
            L['Cabeca'].putpixel((hx0 + dx, hy0 + 9 + dy), PAL['m'])
    L['Cabeca'].alpha_composite(head(view, p['eyes'], None), (hx0, hy0))
    grip = PALM if p['grip'] == 'palm' else FIST
    for hand, side_ in ((p['l'], -1), (p['r'], 1)):
        sh = (cx + side_ * 6, SHOULDER + y)
        far = side_ == (-1 if back else 1)  # o braço do lado de lá, um tom abaixo
        arm(L['Braco atras'] if far else L['Bracos'], sh, (cx + round(hand[0]), SHOULDER + y + round(hand[1])), (side_, .2), far=far, grip=grip)
    return L


# ---------- andar ----------
BOB = (0, 1, 0, -1, 0, 1, 0, -1)
#        contacto  desce      passa      sobe      contacto  desce       passa      sobe
FOOT = ((6, 0, 'toe'), (3, 0, 'flat'), (0, 0, 'flat'), (-3, 0, 'flat'), (-6, -1, 'heel'), (-4, -3, 'heel'), (0, -4, 'flat'), (4, -2, 'flat'))
SWING = (-5, -3, 0, 3, 5, 3, 0, -3)
TAIL = (0, 1, 0, -1, 0, 1, 0, -1)


def walk_side():
    return [side({**SIDE, 'y': BOB[f], 'hy': BOB[f - 1] - BOB[f], 'nf': FOOT[f], 'ff': FOOT[(f + 4) % 8],
                  'near': (SWING[f], 10 - abs(SWING[f]) // 3), 'far': (-SWING[f] + 1, 10 - abs(SWING[f]) // 3),
                  'bag': BOB[f - 1] - BOB[f], 'tail': TAIL[f]}) for f in range(8)]


LIFT = (0, 0, 0, 1, 3, 4, 3, 1)         # a perna que anda sobe
REACH = (2, 1, 0, -1, -2, -2, 0, 1)     # para a frente (ecrã abaixo) e para trás
SWAY = (0, 1, 1, 0, 0, -1, -1, 0)


def walk_front(view):
    out = []
    for f in range(8):
        g = (f + 4) % 8
        s = 1 if view == 'down' else -1
        out.append(front(view, {**FRONT, 'y': BOB[f], 'hy': BOB[f - 1] - BOB[f], 'hd': 0,
                                'lf': (-3 + SWAY[f], s * REACH[f] - LIFT[f]), 'rf': (3 + SWAY[f], s * REACH[g] - LIFT[g]),
                                'l': (-8, 10 + s * REACH[g] // 2), 'r': (8, 10 + s * REACH[f] // 2), 'bag': BOB[f - 1] - BOB[f]}))
    return out


def walk_diag(view):
    out = []
    s = 1 if view == 'ddown' else -1
    for f in range(8):
        g = (f + 4) % 8
        out.append(diag(view, {**FRONT, 'y': BOB[f], 'hy': BOB[f - 1] - BOB[f],
                               'lf': (-3 + REACH[f], s * REACH[f] * 2 // 3 - LIFT[f]), 'rf': (3 + REACH[g], s * REACH[g] * 2 // 3 - LIFT[g]),
                               'l': (-7 + REACH[g], 10 + s * REACH[g] // 2), 'r': (7 + REACH[f], 10 + s * REACH[f] // 2), 'bag': BOB[f - 1] - BOB[f]}))
    return out


# ---------- parado ----------
def idle_diag(view):
    out = []
    for f in range(18):
        b = int(f % 18 >= 9)
        eyes = 'shut' if f in (13, 14) and view == 'ddown' else 'fwd'
        out.append(diag(view, {**FRONT, 'y': b, 'eyes': eyes, 'l': (-7, 10 - b), 'r': (7, 10 - b)}))
    return out


def idle_down():
    out = []
    for f in range(36):
        breath = 1 if f % 18 >= 9 else 0
        eyes = 'shut' if f in (7, 8, 34) else 'left' if 14 <= f <= 19 else 'right' if 24 <= f <= 29 else 'fwd'
        hd = -1 if 14 <= f <= 19 else 1 if 24 <= f <= 29 else 0
        out.append(front('down', {**FRONT, 'y': breath, 'hy': -1 if f % 18 == 9 else 0, 'hd': hd, 'eyes': eyes, 'l': (-8, 10 - breath), 'r': (8, 10 - breath)}))
    return out


def idle_up():
    return [front('up', {**FRONT, 'y': int(f % 18 >= 9), 'l': (-8, 10 - int(f % 18 >= 9)), 'r': (8, 10 - int(f % 18 >= 9))}) for f in range(18)]


def idle_side():
    return [side({**SIDE, 'y': int(f % 18 >= 9), 'near': (1, 10 - int(f % 18 >= 9)), 'far': (0, 10 - int(f % 18 >= 9)),
                  'eyes': 'shut' if f in (13, 14) else 'fwd'}) for f in range(18)]


# ---------- roubar ----------
def steal():
    reach = dict(near=(13, -8), far=(14, -7), nb=(0, 1), fb=(0, 1))
    crouch = dict(y=2, nf=(3, 0, 'flat'), ff=(-3, 0, 'flat'))
    keys = [
        (2, crouch),                                                       # baixa-se
        (1, dict(flip=True, eyes='fwd')), (2, {}),                         # espreita para trás
        (1, dict(flip=False, eyes='right')), (1, {}),                      # e para a frente
        (3, dict(y=-1, eyes='fwd', nf=(4, -1, 'heel'), ff=(-2, -1, 'heel'), **reach)),  # estica-se
        (1, dict(item=(35, 8))),                                           # agarra
        (2, dict(y=0, item=(33, 16), near=(10, -2), far=(11, -2), nf=(3, 0, 'flat'), ff=(-2, 0, 'flat'))),  # tira
        (2, dict(item=(22, 24), near=(2, 5), far=(4, 5), nb=(-1, .4), fb=(-1, .4))),   # ao peito
        (2, dict(item=None, stuffed=(7, 10), near=(-8, -3), far=(-6, -2), nb=(0, -1), fb=(0, -1))),   # por cima do ombro
        (1, dict(y=1, stuffed=(7, 16), bag=1, near=(-9, 2), far=(-7, 2))),                  # entra na bolsa
        (1, dict(stuffed=None, near=(-8, 4), far=(-6, 5))),              # palmada
        (2, dict(y=0, bag=0, near=(1, 10), far=(0, 10), nb=(-1, .3), fb=(-1, .3), mouth='grin', nf=(1, 0, 'flat'), ff=(-1, 0, 'flat'))),  # sorri
    ]
    return [side(p) for p in tween(SIDE, keys)]


# ---------- apanhado ----------
UP_L, UP_R = (-13, -8), (13, -8)


def busted():
    base = {**FRONT, 'eyes': 'fwd'}
    keys = [(1, dict(y=-1, jump=2, eyes='wide', mouth='open', grip='palm', fx=True, l=(-12, 2), r=(12, 2))),
            (1, dict(y=-1, jump=5, l=UP_L, r=UP_R, hy=1)),
            (1, dict(jump=3, hy=0)),
            (1, dict(y=0, jump=0, hy=-1)),
            (1, dict(y=2, hy=-1, lf=(-5, 0), rf=(5, 0))),
            (2, dict(y=1, hy=0, lf=(-4, 0), rf=(4, 0)))]
    intro = tween(base, keys)
    end = intro[-1]
    loop = []
    for f, (s, d) in enumerate(((0, 0), (1, 2), (0, 4), (-1, 6), (0, 8), (1, None))):
        loop.append({**end, 'fx': None, 'hd': s, 'l': (UP_L[0] + s, UP_L[1]), 'r': (UP_R[0] + s, UP_R[1]), 'drop': d})
    return [front('down', p) for p in intro], [front('down', p) for p in loop]


# ---------- vitória ----------
def victory():
    fists = dict(l=(-12, -13), r=(12, -13))
    keys = [(2, dict(y=2, mouth='grin', eyes='fwd', lf=(-4, 0), rf=(4, 0), l=(-10, 7), r=(10, 7))),   # agacha
            (1, dict(y=3, hy=-1)),
            (1, dict(y=-1, jump=3, hy=1, l=(-12, -6), r=(12, -6), eyes='happy', lf=(-3, 0), rf=(3, 0))),  # salta
            (1, dict(jump=5, hy=0, **fists)),
            (2, dict(jump=6)),
            (2, dict(jump=3)),
            (1, dict(y=0, jump=0, hy=-1)),
            (1, dict(y=2, hy=-1, lf=(-4, 0), rf=(4, 0))),
            (2, dict(y=0, hy=0, lf=(-3, 0), rf=(3, 0), l=(-12, -11), r=(12, -11)))]
    return [front('down', p) for p in tween(FRONT, keys)]


COLORS = dict(idle='6fa8dcff', walk='ff8c26ff', steal='d9ab3eff', busted='e0483aff', victory='6db560ff')
if __name__ == '__main__':
    intro, loop = busted()
    anims = [('idle_down', idle_down()), ('idle_up', idle_up()), ('idle_side', idle_side()),
             ('walk_down', walk_front('down')), ('walk_up', walk_front('up')), ('walk_side', walk_side()),
             ('steal', steal()), ('busted', intro), ('busted_loop', loop), ('victory', victory()),
             ('idle_ddown', idle_diag('ddown')), ('idle_dup', idle_diag('dup')), ('walk_ddown', walk_diag('ddown')), ('walk_dup', walk_diag('dup'))]
    assert len(anims[6][1]) / FPS == STEAL_TIME, f'steal: {len(anims[6][1])} quadros'
    frames, tags, at = [], [], 1
    for name, fr in anims:
        frames += fr
        tags.append((name, COLORS[name.split('_')[0]], at, at + len(fr) - 1))
        at += len(fr)
    flat = write_pxo(REPO / 'art/thief_anim_48.pxo', frames, tags, FPS)
    edge = [(x, y) for x in range(SIZE) for y in (0, SIZE - 1)] + [(x, y) for y in range(SIZE) for x in (0, SIZE - 1)]
    for i, im in enumerate(flat, 1):  # na borda só pode haver contorno ou sombra; outra cor seria desenho cortado
        cut = [q for q in edge if im.getpixel(q)[3] == 255 and im.getpixel(q) != PAL['k']]
        assert not cut, f'frame {i} cortado pelo quadro: {cut}'
    print(len(frames), 'frames:', ', '.join(f'{n} {len(f)}' for n, f in anims))
    if len(sys.argv) > 1:  # folhas e GIF de revisão, fora do repositório
        out, i = Path(sys.argv[1]), 0
        for name, fr in anims:
            n = min(len(fr), 21)
            sheet = Image.new('RGBA', (SIZE * 7, SIZE * (1 + (n - 1) // 7)), (128, 138, 128, 255))
            for c in range(n):
                sheet.alpha_composite(flat[i + c], ((c % 7) * SIZE, (c // 7) * SIZE))
            sheet.resize((sheet.width * 4, sheet.height * 4), 0).save(out / f'a48_{name}.png')
            i += len(fr)
        gif_frames, starts, at = [], [], 0
        for _, fr in anims:
            starts.append((at, len(fr)))
            at += len(fr)
        Z, cols = 3, 5
        for t in range(72):
            g = Image.new('RGBA', (SIZE * Z * cols, SIZE * Z * 2), (128, 138, 128, 255))
            for k, (s, n) in enumerate(starts):
                g.alpha_composite(flat[s + t % n].resize((SIZE * Z, SIZE * Z), 0), ((k % cols) * SIZE * Z, (k // cols) * SIZE * Z))
            gif_frames.append(g.convert('RGB').quantize(128))
        gif_frames[0].save(out / 'a48.gif', save_all=True, append_images=gif_frames[1:], duration=83, loop=0)
