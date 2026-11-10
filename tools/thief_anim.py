#!/usr/bin/env python3
"""Gera art/thief_anim.pxo: todas as animações do cúmplice, a 8 fps.

idle e walk nas 3 direções (lado virado à direita; o esquerdo é espelhar), steal de lado,
busted e victory de frente. A 8 fps o steal dura 1,75 s, tal como STEAL_TIME no accomplice.gd.
"""
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from characters import BAG, BACK_BAG, FRAME_CORNER, LEG_ROWS, REPO, SIZE, T_BODY, T_HEAD, THIEF, write_pxo

LAYERS = ('Sombra', 'Bolsa atras', 'Braco atras', 'Pernas', 'Corpo', 'Cabeca', 'Bracos', 'Bolsa frente', 'Objeto', 'Efeitos')
X0 = 9
K = THIEF['k']
PAL = dict(THIEF, B=(150, 205, 235, 255), Y=(255, 226, 90, 255))
PICTURE = "kkkkkkkk kiyyyyik kyuuUUyk kyuaaUyk kyuuUUyk kiyyyyik kkkkkkkk"
BANG = "kkk kYk kYk kYk kYk kkk kYk kkk"
DROP = ".B. BBB .B."


def put(im, grid, x, y):
    """Como o de characters, mas o que sai do quadro corta-se: os saltos chegam ao topo."""
    for j, row in enumerate(grid.split()):
        for i, ch in enumerate(row):
            if ch != '.' and 0 <= x + i < SIZE and 0 <= y + j < SIZE:
                im.putpixel((x + i, y + j), PAL[ch])


def line(a, b):
    n = max(abs(b[0] - a[0]), abs(b[1] - a[1]), 1)
    return [(round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n)) for i in range(n + 1)]


def stroke(im, cells):
    """cells: {(x, y): cor}. Pinta o membro com contorno, por cima do que lá estiver."""
    for (x, y) in cells:
        for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if n not in cells and 0 <= n[0] < SIZE and 0 <= n[1] < SIZE:
                im.putpixel(n, K)
    for (x, y), c in cells.items():
        if 0 <= x < SIZE and 0 <= y < SIZE:
            im.putpixel((x, y), c)


def arm(im, shoulder, elbow, hand, dark=False):
    """Manga às riscas e luva, 2 px de largura; as riscas seguem o braço."""
    path = line(shoulder, elbow) + line(elbow, hand)[1:]
    cells = {}
    for i, (x, y) in enumerate(path):
        glove = i >= len(path) - 2
        stripe = (i // 2) % 2
        if glove:
            c1, c2 = PAL['H'], PAL['A']
        elif dark:
            c1, c2 = (PAL['n'], PAL['n']) if stripe == 0 else (PAL['C'], PAL['C'])
        else:
            c1, c2 = (PAL['N'], PAL['n']) if stripe == 0 else (PAL['c'], PAL['C'])
        cells[(x, y)] = c1
        cells[(x + 1, y)] = c2
    stroke(im, cells)


def leg_side(im, hip, foot, lift, near):
    """Perna de lado, de 3 px, com o joelho a dobrar para a frente quando o pé sobe."""
    fx, fy = hip[0] + foot, 28 - lift
    knee = ((hip[0] + fx) // 2 + 1 + lift, (hip[1] + fy) // 2)
    hi, mid, lo = (PAL['O'], PAL['p'], PAL['P']) if near else (PAL['P'], PAL['P'], PAL['P'])
    cells = {}
    for (x, y) in line(hip, knee) + line(knee, (fx, fy)):
        cells[(x, y)], cells[(x + 1, y)], cells[(x + 2, y)] = hi, mid, lo
    toe = PAL['j'] if near else PAL['C']
    for i in range(5):
        for j in range(2):
            cells[(fx + i - 1, fy + j)] = toe if i < 3 else PAL['W']
    # o ténis aponta para a direita: a sola fica sempre em baixo
    stroke(im, cells)


def legs_front(im, lift_l, lift_r, jump=0):
    for xl, lift in ((X0 + 2, lift_l), (X0 + 7, lift_r)):
        for j, row in enumerate(LEG_ROWS):
            put(im, row, xl, 24 + j - lift - jump)
    put(im, 'k' + 'p' * 6 + 'P' * 3 + 'k', X0 + 2, 23 - jump)


def head(view, eyes='we', mouth=None, flip=False):
    rows = T_HEAD[view].split()
    rows = [r.replace('we', eyes) for r in rows]
    if view == 'down':
        if eyes == 'WIDE':
            rows = [r.replace('WIDE', 'we') for r in T_HEAD[view].split()]
            rows[6], rows[7] = '.kmwwmmmmwwmk.', '.kmwemmmmewmk.'
        if mouth == 'grin':
            rows[10] = '..kswwwwssSk..'
        elif mouth == 'open':
            rows[11] = '...kSSAASSk...'
    if view == 'side' and mouth == 'grin':
        rows[10] = '..kDsssswwwk..'
    if flip:
        rows = [r[::-1] for r in rows]
    return ' '.join(rows)


def blank():
    return {n: Image.new('RGBA', (SIZE, SIZE)) for n in LAYERS}


def shadow(im, half=9):
    for y, h in ((28, half - 2), (29, half), (30, half), (31, half - 3)):
        for x in range(16 - h, 16 + h):
            im.putpixel((x, y), (10, 10, 20, 90))


def bag_down(L, y, sway=0):
    put(L['Bolsa atras'], FRAME_CORNER, 22, y + 7)
    put(L['Bolsa atras'], BAG, 21 + sway, y + 12)


def bag_side(L, y, dy=0, stuffed=None):
    put(L['Bolsa atras'], FRAME_CORNER, 3, y + 6 + dy)
    if stuffed:  # entre a moldura e a frente da bolsa: parece que entra lá dentro
        put(L['Bolsa atras'], PICTURE, *stuffed)
    put(L['Bolsa atras'], BAG, 3, y + 11 + dy)


def bag_up(L, y):
    put(L['Bolsa frente'], FRAME_CORNER, X0, y + 6)
    put(L['Bolsa frente'], BACK_BAG, X0 - 1, y + 10)


def front(view, y=4, lifts=(0, 0), jump=0, arms=(0, 0), eyes='we', mouth=None, dx=0, sway=0, shade=9, bag_y=None):
    """Pose de frente ou de costas. arms: quanto cada mão sobe (-) ou desce (+)."""
    L = blank()
    shadow(L['Sombra'], shade)
    yy = y - jump
    put(L['Corpo'], T_BODY[view], X0, yy + 11)
    put(L['Cabeca'], head(view, eyes, mouth), X0 + dx, yy)
    legs_front(L['Pernas'], lifts[0], lifts[1], jump)
    arm(L['Bracos'], (X0, yy + 13), (X0, yy + 17), (X0, yy + 20 + arms[0]))
    arm(L['Bracos'], (X0 + 11, yy + 13), (X0 + 11, yy + 17), (X0 + 11, yy + 20 + arms[1]), dark=True)
    if view == 'down':
        bag_down(L, bag_y if bag_y is not None else yy, sway)
    else:
        bag_up(L, bag_y if bag_y is not None else yy)
    return L


def side(y=4, near=(2, 0), far=(-2, 0), hand=(0, 0), elbow=None, far_hand=(0, 0), eyes='we', mouth=None,
         flip=False, bag_dy=0, stuffed=None):
    """Pose de lado. near/far: (avanço do pé, altura do pé). hand: mão em relação à posição caída."""
    L = blank()
    shadow(L['Sombra'])
    put(L['Corpo'], T_BODY['side'], X0, y + 11)
    put(L['Cabeca'], head('side', eyes, mouth, flip), X0, y)
    leg_side(L['Pernas'], (X0 + 4, 23), far[0], far[1], False)
    leg_side(L['Pernas'], (X0 + 4, 23), near[0], near[1], True)
    sh = (X0 + 5, y + 13)
    h = (X0 + 5 + hand[0], y + 20 + hand[1])
    e = elbow or ((sh[0] + h[0]) // 2, (sh[1] + h[1]) // 2)
    arm(L['Bracos'], sh, e, h)
    fh = (X0 + 5 + far_hand[0], y + 20 + far_hand[1])
    arm(L['Braco atras'], sh, ((sh[0] + fh[0]) // 2, (sh[1] + fh[1]) // 2), fh, dark=True)
    bag_side(L, y, bag_dy, stuffed)
    return L


# ---------- andar: contacto, descida, passagem, subida, e o mesmo com a outra perna ----------
BOB = (0, 1, 0, -1, 0, 1, 0, -1)
LIFT_L = (0, 0, 0, 1, 2, 3, 2, 1)
LIFT_R = (2, 3, 2, 1, 0, 0, 0, 1)
SWING = (-1, -1, 0, 1, 1, 1, 0, -1)
# Pé da perna de perto ao longo do passo: apoia e recua, depois sobe e volta à frente.
FOOT = ((6, 0), (3, 0), (0, 0), (-3, 0), (-6, 0), (-3, 2), (1, 3), (4, 1))
HAND = (-4, -3, -1, 1, 4, 3, 1, -1)


def walk_front(view):
    # a bolsa vai um quadro atrasada em relação ao corpo: é o que lhe dá peso
    return [front(view, 4 + BOB[f], (LIFT_L[f], LIFT_R[f]), arms=(SWING[f], -SWING[f]),
                  sway=SWING[f] // 2 if view == 'down' else 0, bag_y=4 + BOB[f - 1]) for f in range(8)]


def walk_side():
    return [side(4 + BOB[f], FOOT[f], FOOT[(f + 4) % 8], (HAND[f], -abs(HAND[f]) // 3), None,
                 (-HAND[f], -abs(HAND[f]) // 3), bag_dy=BOB[f - 1] - BOB[f]) for f in range(8)]


# ---------- parado: respira, pisca e, de frente, olha por cima do ombro para cada lado ----------
def idle_down():
    out = []
    for f in range(16):
        breath = 1 if f % 8 >= 4 else 0
        eyes = 'mm' if f in (6, 15) else 'ew' if 8 <= f <= 10 else 'we'
        dx = -1 if 8 <= f <= 10 else 1 if 12 <= f <= 14 else 0
        out.append(front('down', 4 + breath, dx=dx, eyes=eyes, arms=(-breath, -breath)))
    return out


def idle_up():
    return [front('up', 4 + (1 if f >= 4 else 0), arms=(-(f >= 4), -(f >= 4))) for f in range(8)]


def idle_side():
    return [side(4 + (1 if f >= 4 else 0), hand=(0, -(f >= 4)), far_hand=(0, -(f >= 4)), eyes='mm' if f == 6 else 'we',
                 bag_dy=0) for f in range(8)]


# ---------- roubar: vigia, estica-se, tira o quadro e guarda-o na bolsa ----------
def steal():
    frames = []
    fwd = dict(hand=(11, -9), elbow=(X0 + 10, 4 + 15), far_hand=(10, -8))
    def add(item=None, **kw):
        L = side(**kw)
        if item:
            put(L['Objeto'], PICTURE, *item)
        frames.append(L)
    add(y=5)                                                # baixa-se
    add(y=5, flip=True)                                     # olha para trás
    add(y=5, flip=True)
    add(y=5, eyes='ew')                                     # e para a frente
    add(y=4, hand=(5, -4), far_hand=(4, -4))                # as mãos sobem
    add(y=4, hand=(9, -8), elbow=(X0 + 9, 19), far_hand=(8, -7))
    add(y=3, near=(2, 1), far=(-1, 1), hand=(11, -8), elbow=(X0 + 10, 18), far_hand=(10, -7))  # em bicos de pés
    add(y=3, near=(2, 1), far=(-1, 1), item=(23, 9), hand=(11, -8), elbow=(X0 + 10, 18), far_hand=(10, -7))
    add(y=4, item=(22, 13), hand=(10, -6), elbow=(X0 + 9, 19), far_hand=(9, -5))  # tira-o, abaixo da cara
    add(y=4, item=(15, 15), hand=(4, -4), elbow=(X0 + 8, 20), far_hand=(3, -3))  # puxa ao peito
    add(y=4, stuffed=(5, 8), hand=(-4, -6), elbow=(X0 + 3, 21), far_hand=(-2, -4))  # por trás do ombro
    add(y=5, stuffed=(5, 12), hand=(-5, -6), elbow=(X0 + 2, 22), far_hand=(-3, -3), bag_dy=1)  # entra na bolsa
    add(y=5, hand=(-4, -3), elbow=(X0 + 2, 22), bag_dy=1)   # dá-lhe uma palmada
    add(y=4, mouth='grin')                                  # missão cumprida
    return frames


# ---------- apanhado: salta de susto, mãos no ar, a tremer ----------
UP = {'l': ((X0, 0), (X0 - 3, -2), (X0 - 3, -9)), 'r': ((X0 + 11, 0), (X0 + 14, -2), (X0 + 14, -9))}


def hands_up(L, y, how=1.0, shake=0):
    for k, dark in (('l', False), ('r', True)):
        s, e, h = UP[k]
        hh = (round(h[0] + shake), y + 13 + round(h[1] * how + 7 * (1 - how)))
        arm(L['Bracos'], (s[0], y + 13), (e[0], y + 13 + e[1]), hh, dark=dark)


def caught_pose(y=4, jump=0, how=1.0, shake=0, bang=False, drop=None, shade=9, mouth='open'):
    L = blank()
    shadow(L['Sombra'], shade)
    yy = y - jump
    put(L['Corpo'], T_BODY['down'], X0, yy + 11)
    put(L['Cabeca'], head('down', 'WIDE', mouth), X0 + round(shake), yy)
    legs_front(L['Pernas'], 0, 0, jump)
    bag_down(L, yy)
    hands_up(L, yy, how, shake)
    if bang:
        put(L['Efeitos'], BANG, 1, max(0, yy - 2))
    if drop is not None:
        put(L['Efeitos'], DROP, 21, yy + drop)
    return L


def busted():
    intro = [front('down', 4), caught_pose(3, 2, .3, bang=True, shade=7), caught_pose(3, 4, .8, bang=True, shade=6),
             caught_pose(3, 2, 1, bang=True, shade=7), caught_pose(6, 0, 1, bang=True), caught_pose(4, 0, 1, bang=True)]
    loop = [caught_pose(4, 0, 1, s, drop=d) for s, d in ((0, 1), (1, 3), (0, 5), (-1, None))]
    return intro, loop


# ---------- vitória: agacha, salta de punhos no ar, aterra ----------
def jump_pose(y=4, jump=0, how=0.0, shade=9, eyes='we'):
    L = front('down', y, jump=jump, mouth='grin', eyes=eyes, shade=shade)
    L['Bracos'] = Image.new('RGBA', (SIZE, SIZE))
    hands_up(L, y - jump, how)
    return L


def victory():
    return [jump_pose(5), jump_pose(7), jump_pose(3, 2, .5, 7), jump_pose(3, 4, 1, 5, 'mm'), jump_pose(3, 3, 1, 6, 'mm'),
            jump_pose(3, 1, .9, 8), jump_pose(7, 0, .5), jump_pose(5, 0, .2)]


COLORS = dict(idle='6fa8dcff', walk='ff8c26ff', steal='d9ab3eff', busted='e0483aff', victory='6db560ff')
if __name__ == '__main__':
    intro, loop = busted()
    assert len(steal()) / 8 == 1.75, 'tem de durar o STEAL_TIME do accomplice.gd'
    anims = [('idle_down', idle_down()), ('idle_up', idle_up()), ('idle_side', idle_side()),
             ('walk_down', walk_front('down')), ('walk_up', walk_front('up')), ('walk_side', walk_side()),
             ('steal', steal()), ('busted', intro), ('busted_loop', loop), ('victory', victory())]
    frames, tags, at = [], [], 1
    for name, fr in anims:
        frames += fr
        tags.append((name, COLORS[name.split('_')[0]], at, at + len(fr) - 1))
        at += len(fr)
    flat = write_pxo(REPO / 'art/thief_anim.pxo', frames, tags)
    print(len(frames), 'frames:', ', '.join(f'{n} {len(f)}' for n, f in anims))
    if len(sys.argv) > 1:  # folhas e GIF de revisão, fora do repositório
        out, i = Path(sys.argv[1]), 0
        Z, gif_cols = 3, 5
        sheet = Image.new('RGBA', (SIZE * 16, SIZE * len(anims)), (128, 138, 128, 255))
        for r, (name, fr) in enumerate(anims):
            for c in range(len(fr)):
                sheet.alpha_composite(flat[i], (c * SIZE, r * SIZE))
                i += 1
        sheet.save(out / 'anim_sheet.png')
        gif_frames, starts, at = [], [], 0
        for _, fr in anims:
            starts.append((at, len(fr)))
            at += len(fr)
        for t in range(48):
            g = Image.new('RGBA', (SIZE * Z * gif_cols, SIZE * Z * 2), (128, 138, 128, 255))
            for k, (s, n) in enumerate(starts):
                g.alpha_composite(flat[s + t % n].resize((SIZE * Z, SIZE * Z), 0), ((k % gif_cols) * SIZE * Z, (k // gif_cols) * SIZE * Z))
            gif_frames.append(g.convert('RGB').quantize(128))
        gif_frames[0].save(out / 'anim.gif', save_all=True, append_images=gif_frames[1:], duration=125, loop=0)
