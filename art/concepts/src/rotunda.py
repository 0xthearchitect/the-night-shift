"""Maqueta da Rotunda (CAM 08) no estilo aprovado da Great Gallery. Nada aqui toca no jogo.
Uso: python3 rotunda.py art/concepts/src art/concepts/teste .
Forma do jogo: portas a oeste e a este (linhas 7-9) e a sul (colunas 14-16); quatro pilares 2x2 à volta do centro,
que aqui são colunas grandes, e duas bancadas 4x1 junto à parede sul, que são bancos de veludo.
Chão aprovado: xadrez em diamante. Ao centro, entre as colunas, um medalhão de estrela embutido."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

# Parede azul-noite com estrelinhas douradas: a sala da Crying Moon.
theme(dict(paper='1e2a4e', paper2='26345e', paper3='141c36'))
C.update(moon=hx('eef0f6'), moon2=hx('c4cce0'), moon3=hx('8e98b8'), tear=hx('6ab0e8'), navy=hx('22306a'), navy2=hx('34468a'))

wall = '#'+'.'*28+'#'
rows = ['#'*30]*4 + [wall]*3 + ['.'*30]*3 + [wall]*6 + ['#'*14+'...'+'#'*13]
g = grid(rows); L = layers()
f_diamond(L, g)
runner(L, mitre(L, 0, 7, 30, 3))  # de porta a porta, simétrica em relação ao centro da sala
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']
def line(im, x0, y0, x1, y1, c, w=1):
    n = max(abs(x1-x0), abs(y1-y0), 1)
    for k in range(n+1):
        rect(im, round(x0 + (x1-x0)*k/n), round(y0 + (y1-y0)*k/n), w, w, c)

CX, CY = 240, 136  # centro da sala: as colunas são simétricas em relação a este ponto


def medallion(cx, cy, r=30):
    """Estrela de oito pontas embutida, num anel azul e ouro."""
    im = L['Tapete']
    for y in range(-r, r+1):
        for x in range(-r, r+1):
            d = (x*x + y*y) ** .5
            if d > r + .3: continue
            a = math.atan2(y, x)
            star = r * .78 * (.42 + .58 * abs(math.cos(4 * a)) ** 6)  # pontas da estrela
            if d > r - 1.3: c = 'gold3'
            elif d > r - 4.3: c = 'navy'
            elif d > r - 5.3: c = 'gold3'
            elif d <= star: c = 'gold2' if (math.cos(4 * a) > 0) == (x + y < 0) else 'gold'
            else: c = 'cream'
            if d < 3: c = 'gold3'
            px(im, cx + x, cy + y, C[c])

medallion(CX, CY)


# ---------- parede norte: quadro redondo da lua ao centro, nichos com bustos, estrelas pintadas ----------
r_ = _r.Random(8)
for _ in range(70):  # estrelinhas douradas na parede
    x, y = r_.randrange(18, 462), r_.randrange(20, 50)
    px(art, x, y, C['gold'] if r_.random() < .6 else C['gold2'])

def moon_painting(cx, cy, r=19):
    for y in range(-r-2, r+3):
        for x in range(-r-2, r+3):
            d = (x*x + y*y) ** .5
            if d <= r + 1.5:
                c = 'gold3' if d > r + .8 else 'gold' if d > r - .5 and x + y < 0 else 'gold3' if d > r - .5 else 'navy' if y < 6 else 'navy2'
                if d <= r - .5 and (x * 7 + y * 13) % 41 == 0: c = 'white'
                px(art, cx + x, cy + y, C[c])
    for y in range(-9, 10):  # lua em quarto crescente
        for x in range(-9, 10):
            if x*x + y*y <= 81 and (x-4)**2 + (y-2)**2 > 56: px(art, cx - 2 + x, cy - 2 + y, C['moon'] if x + y < -2 else C['moon2'])
    rect(art, cx-r-1, cy+r+3, 2*r+3, 1, C['paper3'])

def niche(cx, y):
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
kkkkkkkk""", cx-4, y+11, ns['MARBLE'])

moon_painting(CX, 36)
niche(120, 25); niche(360, 25)
for x in (176, 304):  # candeeiros de parede, iguais aos da Great Gallery (os de fora dariam com os relógios)
    rect(art, x, 33, 3, 6, C['gold']); rect(art, x-1, 30, 5, 3, C['gold2']); rect(art, x, 28, 3, 2, C['white'])


# ---------- mobília: instrumentos do céu e do tempo, de trás para a frente ----------
BRASS, BRASS_FAR = ('gold2', 'gold', 'gold3'), ('gold', 'gold3', 'gold4')
WOOD = ('wood2', 'wood', 'wood3')

def centred(build, x0, w):
    """Desenha, mede os píxeis e volta a desenhar com o meio do objeto no meio do estrado."""
    xs = [x for x, _ in build(0).p]
    cx = round(x0*T + (w*T - 1) / 2 - (min(xs) + max(xs)) / 2)
    return cx, build(cx)

def orrery(x0, y0):
    """Planetário mecânico: tambor de madeira, coluna de latão, sol grande e três órbitas em perspetiva com os planetas."""
    _, base = on_dais(x0, y0, 2, 2)
    ORBITS = [(15, 7), (10.5, 5), (6.5, 3)]  # inclinadas o bastante para se verem as três, com chão entre elas
    PLANETS = [(0, 35, 2.6, ('fruit2', 'terra', 'terra2')),  # Júpiter, à frente à direita
               (0, 290, 2.2, ('sky3', 'gold', 'gold3')),     # Saturno, atrás à direita (o anel vem depois)
               (1, 150, 2, ('sky2', 'sea2', 'sea')),          # Terra, à frente à esquerda
               (2, 235, 1.5, ('fruit2', 'fruit', 'red2')),    # Marte, atrás
               (2, 60, 1.6, ('lace', 'sky3', 'gold3'))]       # Vénus, à frente
    def build(cx):
        s_ = Sculpt()
        cy = base - 24
        s_.ell(cx, base-3, 10, 3.2, WOOD); s_.ell(cx, base-6, 9, 2.6, ('wood2', 'wood2', 'wood'))
        for a in range(0, 360, 3):
            r = math.radians(a)
            s_.dot(round(cx + 9 * math.cos(r)), round(base - 6 + 2.6 * math.sin(r)), 'gold' if a > 180 else 'gold3')
        s_.bone([(cx, base-7), (cx, cy)], 1.3, 1.1, BRASS)
        def ring_half(back):
            for rx, ry in ORBITS:
                for a in range(0, 360, 2):
                    r = math.radians(a); y = ry * math.sin(r)
                    if (y < 0) == back: s_.dot(round(cx + rx * math.cos(r)), round(cy + y), 'gold3' if back else 'gold')
        def planets(back):
            for o, a, r, ramp in PLANETS:
                rx, ry = ORBITS[o]; t = math.radians(a)
                if (math.sin(t) < 0) == back: s_.ell(cx + rx * math.cos(t), cy + ry * math.sin(t) - r + 1, r, r, ramp)
        ring_half(True); planets(True)
        s_.ell(cx, cy, 4.5, 4.5, ('sky3', 'gold2', 'fruit2'))  # o sol, mais quente que o latão
        ring_half(False); planets(False)
        return s_
    cx, s_ = centred(build, x0, 2)
    contact(x0*T + 16, base, 10, 2)
    outlined(s_.draw, 'gold4')
    cy = base - 24
    t = math.radians(290); sx, sy = round(cx + 15 * math.cos(t)), round(cy + 7 * math.sin(t) - 1.2)
    for k in range(-4, 5): px(objs, sx + k, sy + (0 if abs(k) < 2 else 1 if k > 0 else -1) * 0, C['sky3'])  # anel de Saturno
    t = math.radians(150); ex, ey = round(cx + 10.5 * math.cos(t)), round(cy + 5 * math.sin(t) - 1)
    px(objs, ex - 3, ey - 2, C['white'])  # a Lua, ao lado da Terra
    rect(objs, cx - 2, cy - 3, 2, 2, C['white'])  # brilho do sol

def telescope(x0, y0):
    """Telescópio de latão num tripé de madeira, apontado ao céu."""
    _, base = on_dais(x0, y0, 2, 2)
    def build(cx):
        s_ = Sculpt()
        s_.bone([(cx, base-16), (cx+1, base-1)], 1, 1, ('wood', 'wood3', 'wood4'))  # perna de trás
        s_.bone([(cx-9, base-19), (cx+10, base-33)], 2, 3.6, BRASS)  # tubo, mais grosso na objetiva, virada ao céu
        s_.bone([(cx-9, base-19), (cx-12, base-17)], 1.2, 1.2, BRASS_FAR)  # ocular, em baixo
        for t in (.35, .7): s_.ell(cx-9 + 19*t, base-19 - 14*t, 2.8 + t, 2.8 + t, BRASS_FAR)  # anéis
        s_.ell(cx+11, base-34, 3.6, 3.6, ('stone2', 'black', 'black'))  # boca da objetiva
        s_.ell(cx, base-18, 2.5, 2.5, BRASS)  # cabeça do tripé
        s_.bone([(cx, base-17), (cx-8, base-1)], 1.2, 1, WOOD); s_.bone([(cx, base-17), (cx+8, base-1)], 1.2, 1, WOOD)
        return s_
    cx, s_ = centred(build, x0, 2)
    contact(x0*T + 16, base, 10, 2)
    outlined(s_.draw, 'wood4')

def celestial_globe(x0, y0):
    """Globo celeste num pé de madeira, com o anel do horizonte e as constelações a ouro."""
    _, base = on_dais(x0, y0, 2, 2)
    def build(cx):
        s_ = Sculpt()
        s_.bone([(cx, base-2), (cx, base-9)], 2, 1.5, WOOD); s_.ell(cx, base-2, 7, 2, WOOD)
        s_.ell(cx, base-21, 11, 11, ('navy2', 'navy', 'velvet2'))
        for a in range(0, 360, 4):  # meridiano de latão à volta
            r = math.radians(a)
            s_.dot(round(cx + 12.5 * math.cos(r)), round(base - 21 + 12.5 * math.sin(r)), 'gold' if a < 180 else 'gold2')
        for i in range(-13, 14):  # anel do horizonte, de madeira
            s_.dot(cx + i, base - 21 + round(3 * (1 - (i/13)**2) ** .5), 'wood2')
        return s_
    cx, s_ = centred(build, x0, 2)
    contact(x0*T + 16, base, 9, 2)
    outlined(s_.draw, 'ink')
    for a_, b_ in (((-6, -26), (-2, -29)), ((-2, -29), (3, -25)), ((3, -25), (6, -28)), ((-5, -18), (0, -15)), ((0, -15), (5, -17))):
        line(objs, cx + a_[0], base + a_[1], cx + b_[0], base + b_[1], C['gold3'])  # constelações
        px(objs, cx + a_[0], base + a_[1], C['gold2']); px(objs, cx + b_[0], base + b_[1], C['gold2'])

def armillary(x0, y0):
    """Esfera armilar grande: anéis de latão à volta de uma Terra pequenina, num pé de latão."""
    _, base = on_dais(x0, y0, 2, 2)
    def build(cx):
        s_ = Sculpt()
        s_.ell(cx, base-2, 7, 2, BRASS_FAR); s_.bone([(cx, base-3), (cx, base-9)], 1.5, 1.2, BRASS)
        cy = base - 21
        for a in range(0, 360, 3):  # meridiano, equador e eclíptica
            r = math.radians(a)
            s_.dot(round(cx + 12 * math.cos(r)), round(cy + 12 * math.sin(r)), 'gold' if a < 180 else 'gold2')
            s_.dot(round(cx + 12 * math.cos(r)), round(cy + 3.5 * math.sin(r)), 'gold2' if a < 180 else 'gold3')
            s_.dot(round(cx + 11 * math.cos(r)), round(cy + 11 * math.sin(r) * .3 + 11 * math.cos(r) * .45), 'gold' if a < 180 else 'gold3')
        s_.ell(cx, cy, 3.5, 3.5, ('sky2', 'sea2', 'sea'))
        s_.bone([(cx - 10, cy + 10), (cx + 10, cy - 10)], .6, .6, BRASS_FAR)  # eixo
        return s_
    cx, s_ = centred(build, x0, 2)
    contact(x0*T + 16, base, 9, 2)
    outlined(s_.draw, 'gold4')

def clock(x0, y0):
    """Relógio de pé, de madeira escura, com mostrador e pêndulo de latão."""
    cx, base = x0*T + 8, y0*T + 15
    cast(cx, base, 8, 2)
    def d(im):
        rect(im, cx-6, base-44, 13, 44, C['wood3']); rect(im, cx-6, base-44, 2, 44, C['wood'])
        rect(im, cx-7, base-46, 15, 3, C['wood']); rect(im, cx-5, base-49, 11, 3, C['wood3'])
        rect(im, cx-7, base-3, 15, 3, C['wood'])
        for y in range(-5, 6):
            for x in range(-5, 6):
                if x*x + y*y <= 25: px(im, cx + x, base - 37 + y, C['lace'] if x*x + y*y < 17 else C['gold'])
        rect(im, cx-3, base-29, 7, 22, C['wood4']); rect(im, cx, base-29, 1, 15, C['gold3'])
        for y in range(-2, 3):
            for x in range(-2, 3):
                if x*x + y*y <= 5: px(im, cx + x, base - 13 + y, C['gold2'] if x + y < 0 else C['gold'])
    outlined(d)
    px(objs, cx, base-38, C['ink']); px(objs, cx, base-39, C['ink']); px(objs, cx+1, base-37, C['ink']); px(objs, cx+2, base-37, C['ink'])

def long_bench(x0, y0, w):
    """Banco de museu: almofada de veludo capitonado em cima de uma base de madeira com pés torneados."""
    x, base, ww = x0*T + 2, (y0+1)*T - 2, w*T - 4
    cast(x + ww//2, base, ww//2 + 1, 2)
    def d(im):
        rect(im, x, base-15, ww, 8, C['red']); rect(im, x+1, base-15, ww-2, 2, C['red3'])
        rect(im, x, base-8, ww, 1, C['red2'])
        rect(im, x+1, base-7, ww-2, 3, C['wood2']); rect(im, x+1, base-5, ww-2, 1, C['wood'])
        for lx in (x+2, x+ww//2 - 1, x+ww-5):
            rect(im, lx, base-4, 3, 4, C['wood']); px(im, lx+1, base-3, C['wood2'])
    outlined(d)
    for i in range(x+5, x+ww-3, 7):  # botões do capitonê
        px(objs, i, base-12, C['red2']); px(objs, i+3, base-10, C['red2'])

clock(3, 4); clock(26, 4)
for p in ((11, 5), (17, 5), (11, 10), (17, 10)): dais(*p, 2, 2)
orrery(11, 5); telescope(17, 5)
ns['plant'](4*T + 8, 11*T + 14); ns['plant'](25*T + 8, 11*T + 14)
celestial_globe(11, 10); armillary(17, 10)
long_bench(2, 14, 4); long_bench(24, 14, 4)

TOPDOWN = True  # lógica top-down: objetos altos só bloqueiam na base e passa-se por trás deles; estrados bloqueiam inteiros
extra = mitre(L, 11, 5, 2, 2) + mitre(L, 17, 5, 2, 2) + mitre(L, 11, 10, 2, 2) + mitre(L, 17, 10, 2, 2)
extra += mitre(L, 2, 14, 4, 1) + mitre(L, 24, 14, 4, 1) + [(3, 4), (26, 4), (4, 11), (25, 11)]
pieces = [(7, 5)]  # The Crying Moon, no espaço livre entre o relógio e o planetário (no jogo original estava em (13,6), colada ao estrado)
finish('rotunda', 'CAM 08 · Rotunda', L, g, extra, pieces, [(0, 8), (29, 8), (15, 16)])

# ---------- peça roubável ----------
# A Lua que chora: quarto crescente de prata com cara de perfil, olho fechado e duas lágrimas a cair.
MOON = """
.....HHMM....
...HHMMS.....
..HHMS.......
.HHMS........
.HMMk........
HHMMS........
HMMMMS.......
HMMMS..t.....
HMMMS..t.....
HMMMMS..t....
.HMMS........
.HHMMS.......
..HHMMS......
...HHMMSS....
.....HHMMS..."""
rows_ = MOON.split()
cols = [i for i in range(max(map(len, rows_))) if any(i < len(r) and r[i] != '.' for r in rows_)]
w_ = cols[-1] - cols[0] + 1
MOON = '\n'.join(('.' + r.ljust(cols[-1]+1, '.')[cols[0]:cols[-1]+1] + '.') for r in rows_)  # recortada e centrada
PIECES = {'CryingMoon': 'piece_crying_moon'}
piece_pngs({'piece_crying_moon': (MOON, dict(H='moon', M='moon2', S='moon3', k='ink', t='tear'), 'ink')})
