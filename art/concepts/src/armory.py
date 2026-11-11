"""Maqueta da Armory (CAM 06) no estilo aprovado da Great Gallery. Nada aqui toca no jogo.
Uso: python3 armory.py art/concepts/src art/concepts/teste .
Forma do jogo: uma só porta, a oeste (linhas 7-9); duas bancadas compridas (linha 5 colunas 18-25, linha 11 colunas 4-11)
e oito pilares junto à parede sul, que aqui são armaduras. Chão aprovado: lajeado de ardósia aclarado."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

# Parede de pedra azul-acinzentada do tema aprovado; estandartes e troféus em vez de quadros.
theme(THEMES['armory'][0])
C.update(steel=hx('8a8f9c'), steel2=hx('c8ccd6'), steel3=hx('5c606c'), steel4=hx('3a3d47'), steelk=hx('22232c'),
         blk=hx('4a4c58'), blk2=hx('6c6f7c'), blk3=hx('33343e'), horse=hx('6a4630'), horse2=hx('3e2618'),
         straw=hx('d8b860'), straw2=hx('b0903c'), straw3=hx('7a6226'), flame=hx('e07a2a'), flame2=hx('f4c84a'),
         navy=hx('2e3c6e'), navy2=hx('3e5090'), plaster=hx('e8b48a'), plaster2=hx('c48a62'),
         rock=hx('a49c90'), rock2=hx('847c72'), rock3=hx('5e5850'), rock4=hx('d0c8ba'))
lighten(('fl', 'fl2', 'flline'), f_flag)
STEEL = dict(k='steelk', H='steel2', M='steel', S='steel3', D='steel4')
BLACK = dict(k='steelk', H='blk2', M='blk', S='blk3', D='steel4')
GILT = dict(k='gold4', H='gold2', M='gold', S='gold3', D='gold4')

wall = '#'+'.'*28+'#'
rows = ['#'*30]*4 + [wall]*3 + ['.'*29+'#']*3 + [wall]*6 + ['#'*30]
g = grid(rows); L = layers()
f_flag(L, g)
runner(L, mitre(L, 0, 7, 17, 3))  # da porta até ao centro, por onde os guardas entram
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']


# ---------- parede norte: troféu de escudo e espadas ao centro, estandartes e archotes ----------
def line(im, x0, y0, x1, y1, c, w=1):
    n = max(abs(x1-x0), abs(y1-y0))
    for k in range(n+1):
        x, y = round(x0 + (x1-x0)*k/n), round(y0 + (y1-y0)*k/n)
        rect(im, x, y, w, w, c)

def trophy(cx, cy):
    """Escudo redondo com duas lanças e duas espadas cruzadas por trás."""
    for s in (-1, 1):
        line(art, cx - s*22, cy + 16, cx + s*22, cy - 18, C['wood3'], 2)  # lanças
        sprite(art, """
.k.
kHk
kSk
.k.""", cx + s*22 - 1, cy - 21, STEEL)
        line(art, cx - s*15, cy + 14, cx + s*15, cy - 15, C['steel2'], 2)  # espadas
        line(art, cx - s*15 + 1, cy + 14, cx + s*15 + 1, cy - 15, C['steel3'])
        rect(art, cx - s*15 - 3, cy + 11, 6, 2, C['gold3'])
    for y in range(cy-12, cy+13):
        for x in range(cx-12, cx+13):
            d = ((x-cx)**2 + (y-cy)**2) ** .5
            if d <= 12.5:
                c = 'steelk' if d > 11.5 else 'steel2' if d > 10 and x+y < cx+cy else 'steel3' if d > 10 else \
                    'red3' if x+y < cx+cy-6 else 'red' if x+y < cx+cy+8 else 'red2'
                px(art, x, y, C[c])
    for k in range(8):  # rebites
        a = k * math.pi / 4
        px(art, cx + round(math.cos(a)*10.7), cy + round(math.sin(a)*10.7), C['white'])
    sprite(art, """
.kkk.
kGgGk
kgGgk
kGgGk
.kkk.""", cx-2, cy-2, dict(k='gold4', G='gold2', g='gold'))

def banner(cx, y, field, field2, emblem):
    """Estandarte pendurado numa vara dourada, com cauda de andorinha."""
    rect(art, cx-12, y, 25, 2, C['gold']); rect(art, cx-12, y, 25, 1, C['gold2'])
    px(art, cx-13, y, C['gold3']); px(art, cx+13, y, C['gold3'])
    for j in range(2, 30):
        for i in range(-9, 10):
            if j > 24 and abs(i) < (j - 24) * 2: continue  # cauda
            edge = abs(i) == 9 or (j > 24 and abs(i) == (j - 24) * 2)
            c = 'gold3' if edge else field2 if i > 5 else field
            px(art, cx+i, y+j, C[c])
    emblem(cx, y + 13)

def cross(cx, cy):
    rect(art, cx-1, cy-7, 3, 15, C['gold2']); rect(art, cx-5, cy-3, 11, 3, C['gold2'])
    rect(art, cx+1, cy-7, 1, 15, C['gold']); rect(art, cx-5, cy-1, 11, 1, C['gold'])

def chevrons(cx, cy):
    for k in (-4, 2):
        for i in range(-7, 8):
            y = cy + k - (7 - abs(i)) // 2 + 3
            rect(art, cx+i, y, 1, 2, C['gold2'])

def torch(cx, y):
    rect(art, cx-1, y+8, 3, 10, C['wood3']); rect(art, cx-3, y+6, 7, 3, C['steel3']); rect(art, cx-3, y+6, 7, 1, C['steel'])
    sprite(art, """
..f..
.fFf.
fFYFf
fFYFf
.fFf.""", cx-2, y+1, dict(f='flame', F='flame2', Y='white'))

trophy(240, 38)
banner(136, 18, 'red', 'red2', cross); banner(344, 18, 'navy', 'velvet', chevrons)
for x in (72, 192, 288, 408): torch(x, 24)


# ---------- armaduras: oito junto à parede sul, onde o jogo tinha os pilares ----------
# Metade esquerda de uma armadura de corpo inteiro; a direita é o espelho, com a luz a vir da esquerda.
ARMOUR_L = """
........kk
.......kHH
......kHHM
......kHMM
......kkkk
......kHMM
......kHMk
.......kHM
......kkGG
..kkkkkHHM
.kHHHHkHMM
kHHMMMkHMM
kHMMMSkHMM
kHMMSSkHMM
.kkkkkkHHM
..kHSkkHMM
..kHSk.kHM
..kHSk.kHM
.kHHMSkkHM
..kHSkkGGG
..kHSkHMMM
..kHSkHHMM
.kHMSkkHMM
.kHMMkkHMk
..kkk.kHMk
......kHMk
......kHMk
.....kHHMk
.....kHGMk
......kHMk
......kHMk
......kHMk
......kHMk
.....kHMMk
....kHMMMk
....kkkkkk"""
SHADE = {'H': 'S', 'S': 'D'}
ARMOUR = '\n'.join(r + ''.join(SHADE.get(c, c) for c in reversed(r)) for r in ARMOUR_L.split())
HALBERD = """
....k..
...kHk.
...kHk.
kkkkHk.
kHHMHkk
kHMMHSk
kHMSHkk
.kkkHk.
...kHk."""
def armour(x0, y0, pal, extra_=None, side=1):
    cx, base = x0*T + 8, y0*T + 15
    cast(cx, base, 10, 3)
    rect(objs, cx-10, base-4, 20, 4, C['wood4']); rect(objs, cx-9, base-3, 18, 2, C['wood']); rect(objs, cx-9, base-3, 18, 1, C['wood2'])
    top = base - 4 - len(ARMOUR.split())
    sprite(objs, ARMOUR, cx-10, top, dict(pal, G='gold'))
    if extra_ == 'tabard':  # sobreveste vermelha com cruz dourada
        rect(objs, cx-3, top+15, 6, 4, C['red']); rect(objs, cx-3, top+20, 6, 4, C['red'])
        rect(objs, cx-3, top+15, 1, 9, C['red3']); rect(objs, cx+2, top+15, 1, 9, C['red2'])
        rect(objs, cx-1, top+16, 2, 7, C['gold2']); rect(objs, cx-2, top+17, 4, 1, C['gold2'])
    if extra_ == 'halberd':  # alabarda segura na manopla de fora, lâmina virada para fora
        X = cx + (7 if side > 0 else -8)
        rect(objs, X, top-6, 1, base - 4 - (top-6), C['wood3'])
        g_ = HALBERD if side < 0 else '\n'.join(''.join(SHADE.get(c, c) for c in reversed(r)) for r in HALBERD.split())
        sprite(objs, g_, X - (4 if side < 0 else 2), top-14, STEEL)
        rect(objs, X-1, top+22, 3, 2, C['steel2' if side < 0 else 'steel3'])  # dedos por cima da haste
    if extra_ == 'plume':
        sprite(objs, """
...kk...
..kRRk..
.kRrRRk.
kRRRRrRk
.kkkkkk.""", cx-4, top-4, dict(k='red2', R='red3', r='fruit'))




# ---------- bancadas: estante de armas ao fundo, escudos pintados à frente ----------
SPEAR = """
..kk..
.kHSk.
.kHSk.
kHMMSk
kHMMSk
.kHSk.
..kk.."""
AXE = """
kkkk...
kHMSk..
kHMMSk.
kHMMSk.
kHMSk..
kkkk..."""
def weapon_rack(x0, y0, w):
    """Estante baixa, para não tapar os estandartes: lanças e machados a alternar."""
    X, base, WW = x0*T + 2, (y0+1)*T - 2, w*T - 4
    cast(X + WW//2, base, WW//2, 3)
    def d(im):
        for xx in (X, X+WW-4):
            rect(im, xx, base-30, 4, 30, C['wood']); rect(im, xx, base-30, 1, 30, C['wood2'])
        for yy in (base-26, base-4):
            rect(im, X, yy, WW, 3, C['wood']); rect(im, X, yy, WW, 1, C['wood2'])
        for k, xx in enumerate(range(X+10, X+WW-8, 11)):
            t = base - 36 + (k % 2)*3
            rect(im, xx, t, 2, base - 2 - t, C['wood3'])
            if k % 2: sprite(im, AXE, xx-5, t, STEEL)
            else: sprite(im, SPEAR, xx-2, t-7, STEEL)
    outlined(d)

def shield(cx, base, kind):
    """Escudo de armas encostado à barra, com o brasão pintado."""
    top = base - 18
    def d(im):
        for j in range(18):
            hw = 7 if j < 9 else max(0, round(7 * (17 - j) / 8.5))
            for i in range(-hw, hw+1):
                if kind == 'cross': c = 'gold2' if abs(i) <= 1 or j in (6, 7) else 'red'
                elif kind == 'chevron': c = 'gold2' if 0 <= j - (11 - abs(i)) <= 2 else 'navy'
                elif kind == 'pale': c = 'white' if (i + 7) // 3 % 2 else 'red'
                elif kind == 'quarter': c = 'gold2' if (i < 0) != (j < 7) else 'leaf2'
                elif kind == 'bend': c = 'white' if abs(i + 7 - j) <= 2 else 'navy2'
                else: c = 'gold2' if j < 5 else 'red2'  # chefe
                if abs(i) == hw: c = 'steel2' if i < 0 else 'steel3'
                if j == 0: c = 'steel2'
                px(im, cx+i, top+j, C[c])
    outlined(d, 'steelk')

def shield_rail(x0, y0, w):
    X, base, WW = x0*T, (y0+1)*T - 2, w*T
    cast(X + WW//2, base, WW//2, 3)
    def d(im):
        for xx in (X+1, X+WW-4):
            rect(im, xx, base-22, 3, 22, C['wood']); rect(im, xx, base-22, 1, 22, C['wood2'])
        rect(im, X+1, base-20, WW-2, 3, C['wood']); rect(im, X+1, base-20, WW-2, 1, C['wood2'])
        rect(im, X+1, base-3, WW-2, 3, C['wood3'])
    outlined(d)
    for k, kind in enumerate(('cross', 'chevron', 'pale', 'quarter', 'bend', 'chief')):
        shield(X + WW//2 + int((k - 2.5) * 21), base - 1, kind)

weapon_rack(18, 5, 8)
shield_rail(4, 11, 8)


# ---------- canhão virado à porta, pirâmide de balas, alvo de tiro ----------
def cannon(x0, y0):
    X, base = x0*T, (y0+1)*T - 2
    cast(X + 16, base, 15, 3)
    def d(im):
        rect(im, X+10, base-10, 18, 6, C['wood']); rect(im, X+10, base-10, 18, 1, C['wood2'])
        for x in range(X+3, X+28):  # cano de bronze, mais grosso na culatra
            hh = 3 + (x - X - 3) * 3 // 25
            for y in range(-hh, hh+1):
                c = 'bronze4' if y < -hh//2 else 'bronze' if y < hh//2 else 'bronze2'
                px(im, x, base-15+y, C[c])
        rect(im, X+2, base-19, 2, 9, C['bronze2']); rect(im, X+2, base-19, 1, 9, C['bronze4'])  # boca
        rect(im, X+28, base-17, 3, 4, C['bronze2'])  # botão da culatra
        for y in range(-6, 7):
            for x in range(-6, 7):
                dd = (x*x + y*y) ** .5
                if dd <= 6.3: px(im, X+14+x, base-6+y, C['wood3'] if dd > 4.8 or x == 0 or y == 0 or x == y or x == -y else C['wood'])
        rect(im, X+13, base-7, 3, 3, C['steel'])
    outlined(d)
    rect(objs, X+2, base-16, 1, 3, C['black'])  # boca escura

def balls(cx, base):
    cast(cx, base, 9, 2)
    def d(im):
        for bx, by in ((-6, -4), (0, -4), (6, -4), (-3, -9), (3, -9), (0, -14)):
            for y in range(-3, 4):
                for x in range(-3, 4):
                    if x*x + y*y <= 10: px(im, cx+bx+x, base+by+y, C['steel4'] if x+y > 0 else C['blk'])
            px(im, cx+bx-1, base+by-1, C['blk2'])
    outlined(d, 'steelk')

def target(x0, y0):
    """Alvo de palha num cavalete, com uma seta no centro e outra perdida na madeira."""
    cx, base = x0*T + 8, y0*T + 15
    cast(cx, base, 10, 3)
    cy = base - 20
    def d(im):
        line(im, cx-7, base, cx-2, cy, C['wood']); line(im, cx+7, base, cx+2, cy, C['wood'])
        for y in range(-11, 12):
            for x in range(-11, 12):
                dd = (x*x + y*y) ** .5
                if dd <= 11.3:
                    c = 'straw3' if dd > 10.3 else 'gold2' if dd < 2.5 else 'red' if dd < 5 else 'white' if dd < 7.5 else 'navy2'
                    px(im, cx+x, cy+y, C[c])
    outlined(d)
    line(objs, cx+1, cy-1, cx+7, cy-7, C['wood2']); rect(objs, cx+6, cy-9, 3, 2, C['white'])
    line(objs, cx-6, base-4, cx-11, base-9, C['wood2']); rect(objs, cx-13, base-11, 3, 2, C['white'])

cannon(4, 5)
balls(7*T + 8, 6*T - 3)
target(27, 8)


# ---------- ao centro do lado este: cavaleiro a cavalo, com a montada de manto vermelho ----------
# cabeça de perfil, virada à porta, com a testeira de aço; o pescoço vai coberto pelo manto
HORSE_HEAD = """
......kk.kk...............
.....kHk.kHk..............
....kHMMkMMSk.............
...kHMMMMMMMSk............
..kHMMkkMMMMSkk...........
..kHMMkkMMMMRRRk..........
.kHMMMMMMMMSRRRRk.........
.kHMMMMMMMSkrRRRRk........
kHMMMMMMSSkrRRRRRRk.......
kHMMMMMSkkrRRRRRRRRk......
kbbMMSSk.krRRRRRRRRRk.....
kbbbkkk..krRRRRRRRRRRk....
.kkk.....krRRRRRRRRRRRk...
.........krRRRRRRRRRRRRk..
.........krRRRRRRRRRRRRRk.
.........krRRRRRRRRRRRRRRk"""
# cavaleiro de perfil, sentado, virado à porta; a perna de cá desce por cima do manto do cavalo
RIDER = """
.....kkk.......
....kRRrk......
...kRRRrrk.....
....kkRrk......
...kkkkkkkk....
..kHHMMMMSSk...
..kkkkkkMMSk...
..kHMMMMMMSk...
..kHkMkMMMSk...
...kHMMMMSk....
....kkkkkkk....
...kHHkTTTTk...
..kHHMkTTCTTk..
kHHHMkkTCCCTk..
kkkkkk.TTCTTk..
.....kTTTTTTk..
.....kTTTTTTk..
.....kGGGGGGk..
....kHMMMMMMSk.
...kHMMMMMMMMSk
...kkkkkkkHMMSk
.........kHMSk.
.........kHMSk.
.........kHMSk.
.........kHMSk.
........kkHMSk.
......kHHMMMSk.
......kkkkkkkk."""
def knight(cx, base):
    X = cx - 26
    def d(im):
        for lx, c in ((16, 'horse2'), (44, 'horse2'), (10, 'horse'), (38, 'horse')):  # pernas: as de lá mais escuras
            rect(im, X+lx, base-12, 5, 6, C[c]); rect(im, X+lx+1, base-6, 4, 4, C[c])
            rect(im, X+lx, base-2, 5, 2, C['black']); rect(im, X+lx, base-12, 1, 6, C['wood2'] if c == 'horse' else C[c])
        line(im, X+50, base-32, X+55, base-24, C['horse2'], 3); line(im, X+55, base-24, X+53, base-13, C['horse2'], 3)  # cauda
        for j in range(22):  # manto do cavalo, com pregas e barra dourada
            for i in range(6, 51):
                if j < 3 and (i < 6 + (3 - j) * 2 or i > 50 - (3 - j)): continue
                if j == 21 and i % 4 == 0: continue
                c = 'red3' if i < 11 else 'red2' if i > 45 or (j > 5 and (i - 6) % 8 == 0) else 'red'
                if j >= 18: c = 'gold' if (i // 3) % 2 else 'gold3'
                px(im, X+i, base-34+j, C[c])
        sprite(im, HORSE_HEAD, X-8, base-49, dict(k='steelk', H='steel2', M='steel', S='steel3', b='horse', R='red', r='red3'))
        rect(im, X+36, base-41, 3, 8, C['wood']); rect(im, X+36, base-41, 1, 8, C['wood2'])  # arção da sela
        sprite(im, RIDER, X+22, base-52, dict(STEEL, R='fruit', r='red3', G='gold', T='white', C='red'))
        line(im, X+30, base-35, X-22, base-62, C['wood2'], 2)  # lança em riste, presa debaixo do braço
        rect(im, X-25, base-65, 4, 4, C['steel2'])
        for j in range(5): rect(im, X-16, base-58+j, 7 - j, 1, C['gold2'] if j < 2 else C['red3'])  # flâmula
        rect(im, X+21, base-41, 3, 3, C['steel2'])  # mão por cima da lança
        rect(im, X+30, base-30, 2, 4, C['steel3']); rect(im, X+29, base-26, 4, 1, C['steel3'])  # estribo
    outlined(d)
    for dx in (14, 44):  # brasões no manto
        sprite(objs, """
.g.
gGg
.g.""", X+dx-1, base-25, dict(g='gold', G='gold2'))

dais(21, 11, 4, 2)
knight(23*T, 13*T - 6)
for x, pal, ex in ((3, STEEL, 'halberd'), (6, BLACK, None), (9, STEEL, 'plume'), (12, STEEL, 'tabard')):
    armour(x, 14, pal, ex, -1)
    armour(29 - x, 14, pal, ex, 1)  # simétricas em relação ao centro da sala  # depois do estrado: estão à frente dele

TOPDOWN = True  # lógica top-down: objetos altos só bloqueiam na base e passa-se por trás deles; estrados bloqueiam inteiros
extra = mitre(L, 18, 5, 8, 1) + mitre(L, 4, 11, 8, 1) + [(x, 14) for x in (3, 6, 9, 12, 18, 21, 24, 27)]
extra += [(4, 5), (5, 5), (7, 5), (27, 8)] + mitre(L, 21, 11, 4, 2)
pieces = [(13, 10), (17, 6)]  # Sword of Mild Damage e Helmet of Sir Lancelittle, onde estão no jogo
finish('armory', 'CAM 06 · Armory', L, g, extra, pieces, [(0, 8)])

# ---------- peças roubáveis ----------
# A espada na pedra, com um penso rápido na lâmina: dano ligeiro.
SWORD = """
......Gg......
.....GGgg.....
......Gg......
......Rr......
......Rr......
......Rr......
.GGGGGGgggggg.
.oooooooooooo.
.....HMMS.....
.....HMMS.....
....PPPPPP....
....pPPPPp....
.....HMMS.....
.....HMMS.....
.....HMMS.....
...aabbbbcc...
..aabbbbbbcc..
.aabbbbbbbccc.
aabbbcbbbbcccd
abbbbbbbbccddd"""
# Elmo de Sir Lancelittle: pequenino, numa almofada, com uma pluma maior do que ele.
HELMET = """
......RRRr....
.....RRRrrr...
.....RRrrrrr..
......RRr.rrr.
......RRr...r.
......Gg......
....HHMMSS....
...HHMMMMSS...
..HHMMMMMMSS..
..HMMMMMMMMS..
..kkkkkkkkkk..
..HMMMGGMMMS..
..HMMMGGMMMS..
..HMMMGGMMMS..
...SSSSSSSS...
.VVVVVVVVVVVV.
GVVVVVVVVVVVVG
.vvvvvvvvvvvv."""
PIECES = {'Sword': 'piece_mild_sword', 'Helmet': 'piece_lancelittle'}
piece_pngs({'piece_mild_sword': (SWORD, dict(k='steelk', G='gold2', g='gold', o='gold3', R='red3', r='red2', H='steel2', M='steel', S='steel3',
                                             P='plaster', p='plaster2', a='rock4', b='rock', c='rock2', d='rock3'), 'steelk'),
            'piece_lancelittle': (HELMET, dict(k='steelk', R='fruit', r='red3', H='steel2', M='steel', S='steel3', G='gold2', g='gold',
                                               V='red', v='red2'), 'steelk')})
