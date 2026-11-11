"""Maqueta da Greek (CAM 13) no estilo aprovado da Great Gallery. Nada aqui toca no jogo.
Uso: python3 greek.py art/concepts/src art/concepts/teste .
Forma do jogo: portas a norte e a sul (colunas 14-16) e a oeste (linhas 7-9). Os blocos do jogo passam a ser:
uma prateleira baixa de vasos de figuras negras (6x1), um modelo de trirreme numa base comprida (6x1) e seis colunas
partidas (1x1) em fila junto à parede sul, a fazer eco das pilastras da parede norte, nas mesmas colunas.
Chão aprovado para a ala clara: mármore claro com meandro junto às paredes (o mesmo da Sculpture)."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

# Parede azul do Egeu, para o mármore e o barro saltarem; sem passadeira, um mosaico embutido ao centro.
theme(dict(paper='2e4c78', paper2='365a8c', paper3='1e3456'))
C.update(terr=hx('d07a3a'), terr2=hx('a85a26'), terr3=hx('e8a060'), blk=hx('2a201c'), blk2=hx('4a3a30'),
         hull=hx('4a3426'), hull2=hx('2e2018'), hull3=hx('6a4c34'), sail=hx('f0e8d4'), sail2=hx('d0c4a8'),
         fres=hx('e8dcc0'), fres2=hx('c8b896'), sea=hx('4a8ac0'), sea2=hx('2e6a9a'))
TERR = ('terr3', 'terr', 'terr2')

door_ns = '#'*14 + '...' + '#'*13
wall = '#'+'.'*28+'#'
rows = [door_ns]*4 + [wall]*3 + ['.'*29 + '#']*3 + [wall]*6 + [door_ns]
g = grid(rows); L = layers()
f_pale(L, g)
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']
COLS = (3, 7, 11, 19, 23, 27)  # as colunas do jogo: tocos na fila de baixo, pilastras na parede


def line(im, x0, y0, x1, y1, c, w=1):
    n = max(abs(x1-x0), abs(y1-y0), 1)
    for k in range(n+1):
        rect(im, round(x0 + (x1-x0)*k/n), round(y0 + (y1-y0)*k/n), w, w, c)


# ---------- mosaico embutido ao centro: meandro à volta, estrela ao meio ----------
def mosaic(cx, cy, w, h):
    im = L['Tapete']
    X, Y = cx - w//2, cy - h//2
    rect(im, X, Y, w, h, C['marble3']); rect(im, X+1, Y+1, w-2, h-2, C['white'])
    for x in range(X+3, X+w-3):  # meandro azul em cima e em baixo
        for y0 in (Y+3, Y+h-7):
            k = (x - X - 3) % 8
            for j in range(4):
                if j in (0,) and k < 6 or j == 3 and k in (0, 6, 7) or k == 0 or (k == 5 and j < 3) or (j == 2 and 2 <= k <= 5):
                    px(im, x, y0 + j, C['paper'])
    for y in range(Y+9, Y+h-9):
        for x in range(X+4, X+w-4):
            px(im, x, y, C['terr3'] if (x + y) % 2 else C['terr'])
    for a in range(16):  # estrela de Vergina, simplificada: dezasseis raios
        t = math.pi * 2 * a / 16
        r = 13 if a % 2 == 0 else 8
        line(im, cx, cy, round(cx + r * math.cos(t)), round(cy + r * .6 * math.sin(t)), C['blk'])
    rect(im, cx-2, cy-1, 5, 3, C['blk'])

mosaic(240, 136, 72, 40)


# ---------- parede norte: pilastras nas colunas do jogo, frescos entre elas ----------
def pilaster(cx):
    x = cx - 5
    rect(art, x-1, 17, 12, 38, C['marble3'])
    rect(art, x, 21, 10, 33, C['marble'])
    for i in (1, 4, 7): rect(art, x+i, 23, 1, 30, C['marble2'])  # caneluras
    rect(art, x, 21, 1, 33, C['white'])
    rect(art, x-2, 16, 14, 4, C['white']); rect(art, x-2, 19, 14, 1, C['marble2'])  # capitel
    px(art, x-1, 18, C['marble3']); px(art, x+10, 18, C['marble3'])  # volutas

def fresco(x, y, w, h, kind):
    rect(art, x-1, y-1, w+2, h+2, C['marble3']); rect(art, x, y, w, h, C['fres'])
    for k in range(0, w, 7): px(art, x + k, y + (k*3) % h, C['fres2'])  # estuque gasto
    if kind == 'dolphins':
        rect(art, x+1, y+h-5, w-2, 4, C['sea'])
        for dx, up in ((6, 0), (22, 1)):
            s_ = Sculpt(); s_.ell(x + dx + 6, y + 9 + up*3, 6, 2.5, ('sea', 'sea2', 'sea2'))
            s_.bone([(x + dx + 11, y + 8 + up*3), (x + dx + 14, y + 5 + up*3)], 1.2, .8, ('sea2', 'sea2', 'sea2'))
            s_.ell(x + dx + 5, y + 7 + up*3, 1.5, 1.5, ('sea', 'sea', 'sea'))
            s_.dot(x + dx + 1, y + 9 + up*3, 'sea2'); s_.dot(x + dx + 2, y + 10 + up*3, 'white')
            s_.draw(art)
    elif kind == 'owl':  # coruja num medalhão, como nas moedas
        for yy in range(-8, 9):
            for xx in range(-8, 9):
                if xx*xx + yy*yy <= 64: px(art, x + w//2 + xx, y + h//2 + yy, C['marble2'] if xx*xx + yy*yy > 49 else C['terr'])
        s_ = Sculpt(); cx, cy = x + w//2, y + h//2
        s_.ell(cx, cy + 2, 4, 5, ('blk2', 'blk', 'blk')); s_.ell(cx, cy - 3, 4, 3, ('blk2', 'blk', 'blk')); s_.draw(art)
        for ex in (-2, 2): px(art, cx + ex, cy - 3, C['terr3'])
        px(art, cx, cy - 1, C['terr3'])
    else:  # coroa de louros dourada
        cx, cy = x + w//2, y + h//2
        for t in range(18):
            a = math.pi * (.15 + .7 * t / 17)
            for side in (-1, 1):
                lx, ly = round(cx + side * 9 * math.cos(a)), round(cy + 6 - 8 * math.sin(a))
                px(art, lx, ly, C['gold']); px(art, lx + side, ly - 1, C['gold2'] if t % 2 else C['gold3'])
        rect(art, cx - 1, cy + 6, 3, 2, C['red'])

for c in COLS: pilaster(c*T + 8)
fresco(76, 26, 40, 22, 'dolphins'); fresco(140, 26, 24, 22, 'owl')
fresco(332, 26, 24, 22, 'laurel'); fresco(388, 26, 40, 22, 'dolphins')


# ---------- vasos: perfis torneados, barro laranja com faixas negras ----------
def lathe(cx, base, prof, bands=(), handles=None, ground='terr'):
    """Vaso de perfil: prof é a meia largura de cima para baixo; bands são as linhas de verniz negro."""
    def d(im):
        n = len(prof)
        for j, hw in enumerate(prof):
            y = base - n + j
            for i in range(-hw, hw + 1):
                if j in bands: c = 'blk2' if i < -hw//3 else 'blk'
                else: c = TERR[0] if i < -hw//3 else TERR[1] if i < hw//2 else TERR[2]
                px(im, cx + i, y, C[c])
        if handles:  # asas: dois arcos de barro dos lados
            j0, j1, out = handles
            for side in (-1, 1):
                for j in range(j0, j1 + 1):
                    hw = prof[j]
                    px(im, cx + side * (max(prof[j0:j1+1]) + out), base - n + j, C['terr2'])
                px(im, cx + side * (prof[j0] + 1), base - n + j0, C['terr2'])
                for k in range(prof[j0] + 1, max(prof[j0:j1+1]) + out): px(im, cx + side * k, base - n + j0, C['terr2'])
    outlined(d)

def figures(cx, y, hw):  # silhuetas negras num friso: guerreiros mínimos, cabeça e escudo
    for k in range(-hw + 2, hw - 1, 4):
        px(objs, cx + k, y, C['blk']); px(objs, cx + k, y + 1, C['blk']); px(objs, cx + k + 1, y + 1, C['blk'])

AMPHORA = [3, 3, 2, 2, 3, 5, 6, 7, 7, 7, 7, 7, 6, 6, 5, 4, 3, 2, 2, 3, 4]
KRATER = [8, 8, 7, 7, 7, 7, 7, 6, 6, 5, 4, 3, 2, 2, 3, 5]
HYDRIA = [2, 2, 2, 3, 5, 6, 7, 7, 7, 6, 6, 5, 4, 3, 3, 4]
LEKYTHOS = [1, 1, 2, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 3, 2, 2, 3]
KYLIX = [8, 8, 7, 5, 2, 1, 1, 1, 4]

def vase_shelf(x0, y0, w):
    X, base, WW = x0*T + 2, (y0+1)*T - 2, w*T - 4
    cast(X + WW//2, base, WW//2, 2)
    def d(im):  # prateleira baixa de mármore, com a moldura de meandro na frente
        rect(im, X, base - 7, WW, 7, C['marble']); rect(im, X, base - 7, WW, 1, C['white'])
        rect(im, X, base - 2, WW, 2, C['marble2'])
    outlined(d)
    for k in range(4, WW - 4, 6): rect(objs, X + k, base - 5, 3, 1, C['paper'])
    top = base - 6
    specs = ((AMPHORA, (0, 1, 2, 8, 9, 10, 19, 20), (4, 9, 1)), (KRATER, (0, 1, 6, 7, 14, 15), (2, 5, 2)),
             (LEKYTHOS, (0, 1, 2, 9, 10, 17), None), (HYDRIA, (0, 1, 2, 8, 9, 15), (5, 8, 1)), (KYLIX, (0, 1, 8), None))
    step = WW / len(specs)
    for k, (prof, bands, handles) in enumerate(specs):
        cx = round(X + step * (k + .5))
        lathe(cx, top, prof, bands, handles)
    figures(round(X + step * .5), top - 13, 6)
    figures(round(X + step * 1.5), top - 9, 6)

vase_shelf(5, 5, 6)


# ---------- modelo de trirreme numa base comprida ----------
def trireme(x0, y0, w):
    X, base, WW = x0*T + 2, (y0+1)*T - 2, w*T - 4
    cast(X + WW//2, base, WW//2, 2)
    def plinth(im):
        rect(im, X, base - 7, WW, 7, C['marble']); rect(im, X, base - 7, WW, 1, C['white']); rect(im, X, base - 2, WW, 2, C['marble2'])
        for sx in (X + 24, X + WW - 26): rect(im, sx, base - 12, 3, 5, C['hull3'])  # berço
    outlined(plinth)
    deck = base - 18
    def ship(im):
        L0, L1 = X + 6, X + WW - 6
        for x in range(L0, L1):  # casco: fundo curvo, popa a enrolar para cima à direita, esporão à esquerda
            t = (x - L0) / (L1 - L0)
            bot = deck + 3 + round(7 * math.sin(math.pi * min(1, t * 1.1)))  # quilha funda ao meio
            top = deck - round(12 * (t - .85) / .15) if t > .85 else deck - round(3 * (.12 - t) / .12) if t < .12 else deck  # popa alta, proa um pouco erguida
            for y in range(top, bot + 1):
                px(im, x, y, C['hull3'] if y <= top + 1 else C['hull2'] if y >= bot - 1 else C['hull'])
        rect(im, L0 - 5, deck + 4, 6, 2, C['bronze2'])  # esporão de bronze
        for x in range(X + 18, X + WW - 18, 4):  # remos, todos à mesma inclinação
            line(im, x, deck + 5, x - 4, deck + 13, C['hull3'])
        rect(im, X + WW//2, deck - 26, 2, 26, C['hull2'])  # mastro
        for j in range(15):  # vela quadrada e plana, com riscas verticais e a sombra em baixo
            for i in range(26):
                c_ = 'red' if i in (8, 17) else 'sail2' if j > 10 or i > 21 else 'sail'
                px(im, X + WW//2 - 12 + i, deck - 25 + j + (1 if 4 < i < 21 and j == 14 else 0), C[c_])
        rect(im, X + WW//2 - 14, deck - 26, 30, 1, C['hull2'])  # verga
    outlined(ship)
    px(objs, X + 11, deck + 1, C['white']); px(objs, X + 12, deck + 1, C['ink'])  # o olho na proa

trireme(19, 11, 6)


# ---------- colunas partidas em fila, junto à parede sul ----------
def broken_column(c, h, capital=False, vase=None):
    cx, base = c*T + 8, 15*T - 3
    cast(cx, base, 8, 2)
    def d(im):
        rect(im, cx - 7, base - 3, 15, 3, C['marble2']); rect(im, cx - 7, base - 3, 15, 1, C['white'])  # plinto
        x = cx - 5
        for i in range(11):  # fuste canelado: claro à esquerda, escuro à direita
            c_ = 'white' if i < 3 else 'marble' if i < 7 else 'marble2'
            if i in (2, 5, 8): c_ = 'marble3' if i == 8 else 'marble2'
            top = base - 3 - h + (0 if capital else (i * 7) % 4)  # a quebra é irregular
            rect(im, x + i, top, 1, base - 3 - top, C[c_])
        if capital:  # capitel jónico com volutas
            rect(im, cx - 7, base - 3 - h - 3, 15, 3, C['white']); rect(im, cx - 7, base - 3 - h - 1, 15, 1, C['marble2'])
            for vx in (cx - 7, cx + 5):
                rect(im, vx, base - 3 - h - 2, 3, 3, C['marble']); px(im, vx + 1, base - 3 - h - 1, C['marble3'])
    outlined(d)
    if vase: lathe(cx, base - 3 - h - (3 if capital else 0), *vase)

broken_column(3, 28, vase=(LEKYTHOS, (0, 1, 2, 9, 10, 17), None))
broken_column(11, 38, capital=True)
broken_column(19, 38, capital=True)
broken_column(23, 18)
broken_column(27, 28, vase=(KYLIX, (0, 1, 8), None))

TOPDOWN = True  # lógica top-down: objetos altos só bloqueiam na base e passa-se por trás deles; estrados bloqueiam inteiros
extra = mitre(L, 5, 5, 6, 1) + mitre(L, 19, 11, 6, 1) + [(c, 14) for c in COLS if c != 7]
pieces = [(7, 14)]  # Amphora of Regret: a pedido, no lugar do toco da coluna 7 (no jogo estava em (13,10))
finish('greek', 'CAM 13 · Greek', L, g, extra, pieces, [(0, 8), (15, 0), (15, 16)])

# ---------- peça roubável ----------
# Ânfora de figuras negras com uma cara arrependida no friso.
AMPHORA_REGRET = """
....kkkkkk....
.....oook.....
.k...oook...k.
.kk.ooooook.k.
..kooooooooo..
..kkkkkkkkkk..
..kkokkkkokk..
..kkkkoookkk..
..kkkokkkokk..
...oooooooo...
....oooooo....
.....kkkk.....
....kkkkkk...."""
PIECES = {'Amphora': 'piece_amphora_regret'}
piece_pngs({'piece_amphora_regret': (AMPHORA_REGRET, dict(o='terr', k='blk'), 'ink')})
