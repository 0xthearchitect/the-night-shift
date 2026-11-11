"""Maqueta da Modern Art (CAM 10) no estilo aprovado da Great Gallery. Nada aqui toca no jogo.
Uso: python3 modern.py art/concepts/src art/concepts/teste .
Forma do jogo: portas a oeste e a este (linhas 7-9). Os blocos do jogo passam a ser obras: composição de formas primárias
(3x2), torre de televisões (1x2), cama por fazer (4x2), cone de trânsito num plinto (2x2), banco de galeria (6x1)
e cão de balão gigante num estrado (3x4). Chão aprovado: terrazzo. Parede branca de galeria."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

theme(THEMES['modern'][0])  # cubo branco: parede clara, passadeira de borracha escura
C.update(pr=hx('d8402e'), pr2=hx('a82a1e'), pr3=hx('f07a5a'), py=hx('f0c830'), py2=hx('c89a18'), py3=hx('f8e48a'),
         pb=hx('2e5aa8'), pb2=hx('1e3e7a'), pb3=hx('5a86d0'), cone=hx('f07020'), cone2=hx('c04e10'), cone3=hx('ffa060'),
         tv=hx('3a3a40'), tv2=hx('55555c'), tank=hx('9ad4d0'), tank2=hx('6ab0b0'), tank3=hx('c8ece8'),
         shark=hx('7a8a98'), shark2=hx('a8b6c2'), shark3=hx('56626e'), sheet=hx('f4f2ec'), sheet2=hx('d8d4ca'), sheet3=hx('b0aca2'),
         pink=hx('e87aa8'), pink2=hx('c0507e'), pink3=hx('f8b0cc'), blue=hx('2a4c9a'), blue2=hx('3a62bc'))
C.update(red=hx('6a6a70'), red2=hx('56565c'), red3=hx('7a7a80'))  # passadeira de borracha cinzenta, não um buraco preto
PR, PY, PB = ('pr3', 'pr', 'pr2'), ('py3', 'py', 'py2'), ('pb3', 'pb', 'pb2')

wall = '#'+'.'*28+'#'
rows = ['#'*30]*4 + [wall]*3 + ['.'*30]*3 + [wall]*6 + ['#'*30]
g = grid(rows); L = layers()
f_terrazzo(L, g)
runner(L, mitre(L, 0, 7, 30, 3))  # passadeira escura de porta a porta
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


# ---------- parede: quadros abstratos e focos de luz no teto ----------
def canvas(x, y, w, h):
    rect(art, x-1, y-1, w+2, h+2, C['stone4']); rect(art, x-1, y+h+1, w+2, 1, C['paper3'])
    return x, y, w, h

def grid_painting(x, y, w, h):  # quadrículas a preto com blocos de cor primária
    rect(art, x, y, w, h, C['white'])
    for gx in (x+9, x+w-8): rect(art, gx, y, 1, h, C['black'])
    for gy in (y+7, y+h-6): rect(art, x, gy, w, 1, C['black'])
    rect(art, x, y, 9, 7, C['pr']); rect(art, x+w-7, y+h-5, 7, 5, C['pb']); rect(art, x+10, y+h-5, 6, 5, C['py'])

def fields(x, y, w, h):  # dois campos de cor que se desfazem um no outro
    rect(art, x, y, w, h, C['pr2'])
    rect(art, x+3, y+3, w-6, h//2-4, C['cone']); rect(art, x+3, y+h//2+1, w-6, h//2-4, C['pr'])

def slash(x, y, w, h):  # tela branca com um corte
    rect(art, x, y, w, h, C['white']); line(art, x+w//2+2, y+3, x+w//2-2, y+h-4, C['black'])

def dot(x, y, w, h):
    rect(art, x, y, w, h, C['white'])
    for yy in range(-4, 5):
        for xx in range(-4, 5):
            if xx*xx + yy*yy <= 18: px(art, x + w//2 + xx, y + h//2 + yy, C['pr'])

grid_painting(*canvas(120, 26, 34, 24)); fields(*canvas(176, 24, 26, 28)); slash(*canvas(226, 28, 18, 22)); dot(*canvas(262, 30, 20, 18))
for x in (60, 137, 189, 235, 272, 392):  # focos do calhas de luz, no topo da parede
    rect(art, x-2, 17, 5, 2, C['black']); rect(art, x-1, 19, 3, 2, C['tv2'])


# ---------- obras nos blocos do jogo, de trás para a frente ----------
def composition(x0, y0, w, h):
    """Cubo vermelho, esfera amarela e cone azul num plinto branco: a composição primária."""
    _, base = on_dais(x0, y0, w, h)
    def build(cx):
        s_ = Sculpt()
        for j in range(14):  # cubo
            for i in range(14):
                s_.dot(cx - 18 + i, base - 14 + j, 'pr3' if j < 3 else 'pr' if i < 10 else 'pr2')
        s_.ell(cx + 1, base - 7, 7, 7, PY)  # esfera
        for j in range(20):  # cone
            hw = j * 7 // 19
            for i in range(-hw, hw + 1):
                s_.dot(cx + 15 + i, base - 20 + j, 'pb3' if i < -hw//3 else 'pb' if i < hw//2 else 'pb2')
        return s_
    cx, s_ = centred(build, x0, w)
    contact(x0*T + w*T//2, base, w*8 - 6, 2)
    outlined(s_.draw, 'ink')

def tv_tower(x0, y0):
    """Torre de televisões antigas, cada uma com a sua cor: videoarte."""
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
    """Cama por fazer, lençóis amarrotados e almofada torta, exposta como obra."""
    X, Y = x0*T + 4, y0*T
    WW, HH = w*T - 8, h*T
    cast(X + WW//2, Y + HH - 2, WW//2, 3)
    def d(im):
        rect(im, X, Y - 10, 6, HH + 8, C['wood'])  # cabeceira
        rect(im, X, Y - 10, 6, 2, C['wood2'])
        rect(im, X + 4, Y + 4, WW - 4, HH - 8, C['sheet2'])  # colchão
        rect(im, X + WW - 4, Y + 10, 4, HH - 12, C['wood'])  # pés da cama
        r_ = _r.Random(4)
        for j in range(HH - 10):  # lençol amarrotado
            for i in range(WW - 16):
                if r_.random() < .93: px(im, X + 14 + i, Y + 2 + j, C['sheet'] if (i + j//2) % 9 > 1 else C['sheet3'])
        rect(im, X + 6, Y + 4, 10, 8, C['sheet']); rect(im, X + 6, Y + 11, 10, 1, C['sheet3'])  # almofada torta
        rect(im, X + 6, Y + 16, 8, 6, C['pink3'])  # outra almofada
    outlined(d)
    for (dx, dy, c) in ((30, HH + 2, 'pr'), (44, HH + 3, 'pb3'), (20, HH + 4, 'py')):  # tralha no chão ao pé da cama
        rect(objs, X + dx, Y + dy - 4, 4, 3, C[c])

def traffic_cone(x0, y0, w, h):
    """Um cone de trânsito qualquer, num plinto branco."""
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
    """Banco de galeria: tampo de couro preto em cima de dois pés de aço."""
    x, base, ww = x0*T + 4, (y0+1)*T - 2, w*T - 8
    cast(x + ww//2, base, ww//2, 2)
    def d(im):
        rect(im, x, base - 10, ww, 5, C['black']); rect(im, x, base - 10, ww, 1, C['tv2'])
        for lx in (x + 6, x + ww - 9): rect(im, lx, base - 5, 3, 5, C['stone2'])
    outlined(d)

def balloon_dog(x0, y0, w, h):
    """Cão de balão gigante, de aço espelhado cor-de-rosa: lê-se logo como arte moderna. Olha para a esquerda.
    O corpo e as quatro patas ficam ao meio do estrado (é o que o olho lê como centro); cabeça e cauda chegam à mesma distância das bordas."""
    _, base = on_dais(x0, y0, w, h)  # pés a 65% do tampo, como as outras estátuas: a cabeça pode passar a aresta de trás
    NEAR, FAR = ('pink3', 'pink', 'pink2'), ('pink', 'pink2', 'pink2')
    def build(cx):
        s_ = Sculpt()
        dot = lambda x, y, c: s_.dot(round(x), y, c)
        s_.ell(cx + 5, base - 10, 3.2, 8, FAR)  # perna de trás de lá
        s_.ell(cx - 11, base - 10, 3.2, 8, FAR)  # perna da frente de lá
        s_.bone([(cx + 11, base - 22), (cx + 18, base - 32)], 3, 2.6, NEAR)  # cauda, em pé
        s_.ell(cx, base - 21, 12, 5, NEAR)  # corpo: um balão comprido
        s_.ell(cx + 11, base - 9, 3.4, 9, NEAR)  # perna de trás de cá
        s_.ell(cx - 6, base - 9, 3.4, 9, NEAR)  # perna da frente de cá
        s_.bone([(cx - 9, base - 24), (cx - 10, base - 32)], 3.6, 3.4, NEAR)  # pescoço
        s_.ell(cx - 9.5, base - 43, 2.8, 5, FAR)  # orelha de lá
        s_.ell(cx - 12, base - 36, 4.5, 4, NEAR)  # cabeça
        s_.ell(cx - 17.5, base - 35, 3.5, 3, NEAR)  # focinho
        s_.ell(cx - 12.5, base - 43, 2.8, 5, NEAR)  # orelha de cá
        for x, y in ((cx - 10, base - 22), (cx + 10, base - 22), (cx - 10, base - 32)):  # nós entre balões
            dot(x, y, 'pink2'); dot(x + 1, y, 'pink2')
        for x, y, n in ((cx - 6, base - 24, 7), (cx - 20, base - 37, 2), (cx - 14, base - 39, 2)):  # brilho do aço
            for k in range(n): dot(x + k, y, 'white')
        for y in range(base - 15, base - 10): dot(cx - 8, y, 'white'); dot(cx + 9, y, 'white')
        return s_
    s_ = build(x0*T + (w*T - 1) / 2)  # centro em meio pixel: o corpo fica igual dos dois lados
    contact(x0*T + w*T//2, base, 18, 2)
    outlined(s_.draw, 'ink')

dais(3, 4, 3, 2); composition(3, 4, 3, 2)
tv_tower(20, 4)
bed(23, 4, 4, 2)
dais(19, 10, 2, 2); traffic_cone(19, 10, 2, 2)
gallery_bench(4, 11, 6)
dais(24, 11, 3, 4); balloon_dog(24, 11, 3, 4)

TOPDOWN = True  # lógica top-down: objetos altos só bloqueiam na base e passa-se por trás deles; estrados bloqueiam inteiros
extra = mitre(L, 3, 4, 3, 2) + [(20, 5)] + mitre(L, 23, 4, 4, 2) + mitre(L, 19, 10, 2, 2)
extra += mitre(L, 4, 11, 6, 1) + mitre(L, 24, 11, 3, 4)
pieces = [(12, 6), (17, 11)]  # Blue Square on Blue e Untitled (Again), onde estão no jogo
finish('modern', 'CAM 10 · Modern Art', L, g, extra, pieces, [(0, 8), (29, 8)])

# ---------- peças roubáveis ----------
# Quadrado azul em fundo azul, numa tela pequena de pé no plinto.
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
# Sem título (outra vez): uma garatuja de arame cor-de-rosa num cubo.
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
