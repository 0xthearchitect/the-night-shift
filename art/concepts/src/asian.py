"""Maqueta da Asian Art no estilo aprovado da Great Gallery. Nada aqui toca no jogo.
Uso: python3 asian.py art/concepts/src art/concepts/teste .
Forma do jogo: portas a norte (colunas 14-16) e a este (linhas 7-9). Os blocos do jogo passam a ser: dois estrados
estreitos de madeira com cerâmicas e bronzes (1x3), duas floreiras compridas de bambu (1x5) com um jardim de gravilha
entre elas, e uma vitrine baixa com um rolo de pintura aberto (6x1). Chão aprovado: terracota."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

# Parede cor de papel de arroz, passadeira índigo: calma, depois do vermelho do Grand Hall.
theme(dict(paper='cbb88e', paper2='d6c59e', paper3='a08a62', red='2c3c5e', red2='1f2b46', red3='3c5080'))
C.update(cel=hx('a8c8a0'), cel2=hx('80a880'), cel3=hx('c8e0c0'), bz=hx('8a6a3a'), bz2=hx('5e4628'), bz3=hx('b08c50'),
         glaze=hx('3a2a2a'), glaze2=hx('5a4038'), lac=hx('a82a22'), lac2=hx('7a1c16'), lacw=hx('4a2e22'), lacw2=hx('2e1c14'),
         jade=hx('5aa878'), jade2=hx('3a7a54'), jade3=hx('9ad4a8'), porc=hx('f2f0ea'), blu=hx('2e4a9a'), blu2=hx('7a96d0'),
         bam=hx('7aa04a'), bam2=hx('56782e'), bam3=hx('a8c870'), leaf=hx('4e7a2e'), leaf2=hx('6e9a3e'),
         grav=hx('cfc6b4'), grav2=hx('b8ae9a'), stn=hx('8a8a86'), stn2=hx('a6a6a0'), stn3=hx('6a6a66'),
         rice=hx('efe6d0'), silk=hx('5a6a7a'), inkw=hx('3a3a3e'), inkg=hx('8a8a8a'), pinkb=hx('e898a8'), chop=hx('c89a5a'))

door_n = '#'*14 + '...' + '#'*13
wall = '#'+'.'*28+'#'
rows = [door_n]*4 + [wall]*3 + ['#'+'.'*29]*3 + [wall]*6 + ['#'*30]
g = grid(rows); L = layers()
f_terra(L, g)
runner(L, mitre(L, 14, 0, 3, 10) + mitre(L, 17, 7, 13, 3))  # da porta norte desce e vira para a porta este
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']


def line(im, x0, y0, x1, y1, c, w=1):
    n = max(abs(x1-x0), abs(y1-y0), 1)
    for k in range(n+1):
        rect(im, round(x0 + (x1-x0)*k/n), round(y0 + (y1-y0)*k/n), w, w, c)


# ---------- parede: rolos pendurados, janela-lua, painel dourado com ondas, lanternas de papel ----------
def scroll(x, y, kind, w=14, h=34):
    rect(art, x-2, y-1, w+4, 2, C['lacw2'])  # vara de cima
    rect(art, x, y+1, w, h, C['silk']); rect(art, x+2, y+4, w-4, h-8, C['rice'])
    rect(art, x-2, y+h+1, w+4, 2, C['lacw2']); px(art, x-3, y+h+1, C['gold']); px(art, x+w+2, y+h+1, C['gold'])
    ix, iy, iw, ih = x+2, y+4, w-4, h-8
    if kind == 'mtn':  # montanhas a tinta, a sumir na névoa
        for (mx, my, mh, c) in ((ix+3, iy+12, 7, 'inkg'), (ix+7, iy+18, 9, 'inkw'), (ix+2, iy+22, 4, 'inkg')):
            for j in range(mh):
                for i in range(-j//2 - 1, j//2 + 1):
                    if ix <= mx+i < ix+iw: px(art, mx+i, my-mh+j, C[c])
        rect(art, ix+1, iy+ih-3, iw-2, 1, C['inkg'])
    elif kind == 'bamboo':
        for bx, top in ((ix+3, iy+2), (ix+7, iy+6)):
            rect(art, bx, top, 1, ih-3, C['inkw'])
            for yy in range(top+4, iy+ih-2, 6): px(art, bx-1, yy, C['inkw']); px(art, bx+1, yy, C['inkw'])
            line(art, bx+1, top+5, bx+4, top+3, C['inkg']); line(art, bx, top+10, bx-2, top+8, C['inkg'])
    else:  # ramo de ameixeira em flor
        line(art, ix, iy+ih-4, ix+5, iy+12, C['inkw']); line(art, ix+5, iy+12, ix+iw-1, iy+4, C['inkw'])
        for (fx, fy) in ((ix+3, iy+17), (ix+6, iy+10), (ix+8, iy+7), (ix+5, iy+14), (ix+9, iy+5)):
            px(art, fx, fy, C['pinkb']); px(art, fx+1, fy, C['pinkb'])
    rect(art, ix+iw-3, iy+ih-6, 2, 2, C['lac'])  # selo vermelho

def moon_window(cx, cy, r):
    for y in range(cy-r-2, cy+r+3):
        for x in range(cx-r-2, cx+r+3):
            d = ((x-cx)**2 + (y-cy)**2) ** .5
            if d <= r: px(art, x, y, C['rice'] if y < cy + r*.4 else C['cel3'])
            elif d <= r + 2: px(art, x, y, C['lacw2'] if d > r + 1 else C['lacw'])
    line(art, cx-r+2, cy+3, cx+3, cy-5, C['inkw']); line(art, cx+3, cy-5, cx+r-3, cy-2, C['inkw'])  # ramo
    for (fx, fy) in ((cx-4, cy), (cx, cy-3), (cx+5, cy-5), (cx+8, cy-3), (cx-8, cy+2)):
        px(art, fx, fy, C['pinkb']); px(art, fx, fy-1, C['pinkb'])

def gold_screen(x, y, w, h):  # painel de folha de ouro com ondas azuis e um sol
    rect(art, x-2, y-2, w+4, h+4, C['lacw2']); rect(art, x-1, y-1, w+2, h+2, C['lacw'])
    for j in range(h):
        for i in range(w):
            px(art, x+i, y+j, C['gold2'] if ((i // 8) + (j // 8)) % 2 else C['gold'])
    for k in range(1, 4): rect(art, x + k*w//4, y, 1, h, C['gold3'])  # dobras do biombo
    for row, (yb, off) in enumerate(((y + h - 6, 0), (y + h - 2, 4))):  # ondas: duas filas de escamas, como num padrão de seigaiha
        for wx in range(x + off, x + w + 4, 8):
            for yy in range(-4, 1):
                for xx in range(-4, 5):
                    if xx*xx + yy*yy <= 16 and x <= wx + xx < x + w and y <= yb + yy < y + h:
                        r2 = xx*xx + yy*yy
                        px(art, wx + xx, yb + yy, C['blu2'] if 9 <= r2 <= 16 and yy < 0 else C['blu'])
    for yy in range(-4, 5):
        for xx in range(-4, 5):
            if xx*xx + yy*yy <= 17: px(art, x + w - 14 + xx, y + 8 + yy, C['lac'])

def lantern(cx, y):  # lanterna de papel vermelha pendurada
    rect(art, cx, y-4, 1, 4, C['inkw'])
    rect(art, cx-3, y, 7, 2, C['inkw'])
    for j in range(10):
        hw = round(5 * math.sin(math.pi * (j + .5) / 10)) + 1
        rect(art, cx-hw, y+2+j, hw*2+1, 1, C['lac'] if j not in (3, 7) else C['lac2'])
    rect(art, cx-3, y+12, 7, 2, C['inkw']); rect(art, cx, y+14, 1, 3, C['gold'])
    px(art, cx-2, y+5, C['pinkb'])

scroll(30, 24, 'mtn'); scroll(54, 24, 'bamboo')
moon_window(118, 37, 12)
scroll(166, 24, 'plum')
lantern(204, 24); lantern(292, 24)
gold_screen(318, 26, 96, 24)
scroll(440, 24, 'mtn')


# ---------- estrados estreitos com três objetos cada, de trás para a frente ----------
def stand_objects(x0, y0, items):
    """Estrado de madeira 1x3 com dois objetos, centrados na largura."""
    dais(x0, y0, 1, 3, 'wood')
    cx = x0*T + 8
    for k, it in enumerate(items):
        base = y0*T + (13, 34)[k]  # dois objetos: um atrás, outro à frente, sem se taparem
        contact(cx, base, 5, 1)
        it(cx, base)

def celadon_jar(cx, b):
    s_ = Sculpt(); CEL = ('cel3', 'cel', 'cel2')
    s_.ell(cx, b - 7, 5, 6.5, CEL); s_.ell(cx, b - 14, 2.5, 1.5, CEL); s_.ell(cx, b - 16, 3, 1, CEL)
    outlined(s_.draw, 'ink')

def incense_burner(cx, b):
    def d(im):
        for lx in (cx - 4, cx, cx + 4): rect(im, lx, b - 3, 1, 3, C['bz2'])
        s_ = Sculpt(); s_.ell(cx, b - 6, 5, 3, ('bz3', 'bz', 'bz2')); s_.draw(im)
        rect(im, cx - 3, b - 10, 7, 2, C['bz']); rect(im, cx - 1, b - 12, 3, 2, C['bz3'])
        rect(im, cx - 6, b - 8, 1, 2, C['bz2']); rect(im, cx + 6, b - 8, 1, 2, C['bz2'])  # asas
    outlined(d)

def bonsai(cx, b):
    def d(im):
        rect(im, cx - 5, b - 4, 11, 4, C['blu']); rect(im, cx - 5, b - 4, 11, 1, C['blu2'])
        s_ = Sculpt()
        s_.bone([(cx, b - 4), (cx - 2, b - 9), (cx + 2, b - 13)], 1.4, 1, ('bz3', 'bz2', 'bz2'))
        for (fx, fy, rx) in ((cx - 4, b - 11, 3.5), (cx + 3, b - 15, 4), (cx - 1, b - 18, 3)):
            s_.ell(fx, fy, rx, 2, ('leaf2', 'leaf', 'bam2'))
        s_.draw(im)
    outlined(d)

def jade_disc(cx, b):
    def d(im):
        rect(im, cx - 4, b - 2, 9, 2, C['lacw']); rect(im, cx - 1, b - 4, 3, 2, C['lacw'])
        s_ = Sculpt(); s_.ell(cx, b - 10, 5.5, 5.5, ('jade3', 'jade', 'jade2')); s_.hole(cx, b - 10, 1.8, 1.8); s_.draw(im)
    outlined(d)

stand_objects(4, 4, (celadon_jar, incense_burner))
stand_objects(9, 4, (bonsai, jade_disc))


# ---------- floreiras de bambu e o jardim de gravilha entre elas ----------
def bamboo_planter(x0, y0, h):
    X, Y, B = x0*T, y0*T, (y0+h)*T - 1
    cast(X + 8, B, 8, 2)
    stalks = [(X + 4 + (k*5) % 8, Y + 8 + k*9, 30 + (k*7) % 16) for k in range((B - Y - 12) // 9)]
    def d(im):
        rect(im, X, Y + 2, T, B - Y - 2, C['lacw2']); rect(im, X + 1, Y + 3, T - 2, B - Y - 9, C['grav2'])
        rect(im, X, B - 6, T, 6, C['lacw']); rect(im, X, B - 6, T, 1, C['bz'])
        for sx, sb, sh in stalks:  # de trás para a frente: canas de 3 px com nós, tufos de folhas cheios
            rect(im, sx, sb - sh, 3, sh, C['bam']); rect(im, sx, sb - sh, 1, sh, C['bam3']); rect(im, sx + 2, sb - sh, 1, sh, C['bam2'])
            for yy in range(sb - sh + 6, sb, 7): rect(im, sx - 1, yy, 5, 1, C['bam2'])
            s_ = Sculpt()
            for (dx, dy, rx) in ((-3, 0, 4), (4, 4, 4), (-2, 9, 3.5), (3, -3, 3)):
                s_.ell(sx + 1 + dx, sb - sh + dy, rx, 1.8, ('leaf2', 'leaf', 'bam2'))
            s_.draw(im)
    outlined(d)

for y in range(10*T, 15*T):  # gravilha penteada, com pedras de passar: é chão, pisa-se
    for x in range(21*T, 25*T):
        px(L['Tapete'], x, y, C['grav2'] if (y + round(2*math.sin(x / 6))) % 5 == 0 else C['grav'])
for (sx, sy) in ((22*T + 12, 10*T + 9), (23*T + 4, 11*T + 13), (22*T + 10, 13*T + 1), (23*T + 2, 14*T + 4)):
    s_ = Sculpt(); s_.ell(sx, sy, 6, 3.5, ('stn2', 'stn', 'stn3'))
    for (x, y), c in s_.p.items(): px(L['Tapete'], x, y, C[c])
    for x in range(sx - 6, sx + 7): px(L['Tapete'], x, sy + 4, C['grav2'])
bamboo_planter(20, 10, 5); bamboo_planter(25, 10, 5)


# ---------- vitrine baixa com um rolo de pintura aberto ----------
def handscroll_case(x0, y0, w):
    X, base, WW = x0*T + 2, (y0+1)*T - 2, w*T - 4
    cast(X + WW//2, base, WW//2, 2)
    def d(im):
        for lx in (X + 3, X + WW - 6): rect(im, lx, base - 6, 3, 6, C['lacw2'])
        rect(im, X, base - 20, WW, 14, C['lacw']); rect(im, X + 2, base - 19, WW - 4, 10, C['glass'])
        rect(im, X + 6, base - 17, WW - 12, 6, C['rice'])  # o rolo aberto
        rect(im, X + 4, base - 18, 3, 8, C['lacw2']); rect(im, X + WW - 7, base - 18, 3, 8, C['lacw2'])  # varetas
        for k in range(6):  # paisagem corrida: montes e um barco
            mx = X + 12 + k*13
            for j in range(4):
                rect(im, mx - j, base - 15 + j, 2*j + 1, 1, C['inkg' if k % 2 else 'inkw'])
        rect(im, X + 50, base - 12, 5, 1, C['inkw'])
        rect(im, X, base - 9, WW, 3, C['lacw2']); rect(im, X, base - 9, WW, 1, C['bz'])
        for j in range(6): px(im, X + WW - 18 - j, base - 19 + j, C['glass2'])  # reflexo no vidro
    outlined(d)

handscroll_case(4, 13, 6)


# ---------- biombo de pé no meio da ala: quatro painéis em ziguezague, primo do da parede ----------
def standing_screen(x0, y0, w):
    X, base, WW = x0*T + 4, (y0+1)*T - 3, w*T - 8
    PW = WW // 4
    cast(X + WW//2, base, WW//2, 2)
    def d(im):
        for k in range(4):
            px0 = X + k*PW
            fold = 2 if k % 2 else 0  # os painéis que fogem para trás ficam 2 px mais baixos no topo e mais escuros
            top = base - 36 + fold
            rect(im, px0, top, PW, base - top, C['lacw2'])
            rect(im, px0 + 1, top + 1, PW - 2, base - top - 4, C['lacw'])
            for j in range(top + 2, base - 4):
                for i in range(px0 + 2, px0 + PW - 2):
                    gold = C['gold2'] if ((i - X) // 6 + (j - top) // 6) % 2 else C['gold']
                    px(im, i, j, C['gold3'] if fold and (i + j) % 2 else gold)
            yb = base - 7  # ondas azuis a correr pelos quatro painéis
            for wx in range(px0 + 2, px0 + PW - 1, 6):
                for yy in range(-3, 1):
                    for xx in range(-3, 4):
                        if xx*xx + yy*yy <= 9 and px0 + 2 <= wx + xx < px0 + PW - 2:
                            px(im, wx + xx, yb + yy, C['blu2'] if xx*xx + yy*yy >= 5 and yy < 0 else C['blu'])
            for fx in (px0 + 2, px0 + PW - 4): rect(im, fx, base - 3, 2, 3, C['lacw2'])  # pés
        for yy in range(-3, 4):  # o sol, só no segundo painel
            for xx in range(-3, 4):
                if xx*xx + yy*yy <= 10: px(im, X + PW + PW//2 + xx, base - 26 + yy, C['lac'])
    outlined(d)

standing_screen(4, 9, 5)

TOPDOWN = True  # lógica top-down: objetos altos só bloqueiam na base e passa-se por trás deles; estrados bloqueiam inteiros
extra = mitre(L, 4, 4, 1, 3) + mitre(L, 9, 4, 1, 3) + mitre(L, 20, 10, 1, 5) + mitre(L, 25, 10, 1, 5) + mitre(L, 4, 13, 6, 1)
extra += mitre(L, 4, 9, 5, 1)  # o biombo, só na base
pieces = [(13, 6), (17, 10)]  # Jade Noodle e Ming-ish Vase, onde estão no jogo
finish('asian', 'CAM 12 · Asian Art', L, g, extra, pieces, [(15, 0), (29, 8)])

# ---------- peças roubáveis ----------
# Um esparguete de jade a sair da tigela, preso nos pauzinhos.
JADE_NOODLE = """
.........c.c..
........c.c...
.......c.c....
......cnc.....
.....c.nn.....
....n..n.n....
....n.n..n....
.....n...n....
..JJJJJJJJJJ..
.jJJjJJJJjJJj.
..jJJJJJJJJj..
...jjjjjjjj...
.....jjjj....."""
# Jarra azul e branca, quase Ming.
VASE = """
....wwwwww....
.....wBBw.....
.....wbbw.....
....wwwwww....
...wbBwwBbw...
..wwBbBBbBww..
..wbwwBBwwbw..
..wBbwwwwbBw..
..wwBBBBBBww..
...wbwbwbww...
....wwwwww....
.....wBBw.....
....wwwwww...."""
PIECES = {'JadeNoodle': 'piece_jade_noodle', 'Vase': 'piece_ming_vase'}
piece_pngs({'piece_jade_noodle': (JADE_NOODLE, dict(c='chop', n='jade3', J='jade', j='jade2'), 'ink'),
            'piece_ming_vase': (VASE, dict(w='porc', B='blu', b='blu2'), 'ink')})
