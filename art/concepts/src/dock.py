"""Maqueta da Loading Dock (CAM 11) no estilo aprovado da Great Gallery. Nada aqui toca no jogo.
Uso: python3 dock.py art/concepts/src art/concepts/teste .
Forma do jogo: porta a oeste (linhas 7-9); a saída de serviço do ladrão fica junto à parede este, em (28,8), e aqui
passa a ser o portão de carga aberto para a noite. Os blocos do jogo: bancada de embalar encostada à parede (4x1),
palete embrulhada (3x3), empilhador com um caixote nos garfos (4x3) e caixote de grade com um busto lá dentro (3x3);
paletes vazias com porta-paletes (3x2) e carrinho-gaiola com caixas (2x2), para o chão não ficar vazio.
Zona de serviço, como a Storage aprovada: as mesmas paredes, o mesmo betão, as mesmas caixas. Não tem peças."""
import ast, sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

# o tema e as peças de armazém vêm da Storage aprovada, sem copiar: só as funções e as cores, não a sala
_st = ast.parse((SP/'storage.py').read_text())
_keep = [n for n in _st.body if isinstance(n, ast.FunctionDef) or
         (isinstance(n, ast.Expr) and isinstance(n.value, ast.Call) and ast.unparse(n.value.func) in ('theme', 'C.update'))]
exec(compile(ast.Module(_keep, []), 'storage.py', 'exec'))
C.update(fk=hx('e8b420'), fk2=hx('b8860e'), fk3=hx('f8d870'), tire=hx('2a2a2e'), hub=hx('8a8e94'),
         night=hx('141a2a'), night2=hx('1e2840'), exitg=hx('3ac060'), exitg2=hx('1e7a3a'))

wall = '#'+'.'*28+'#'
rows = ['#'*30]*4 + [wall]*3 + ['.'*29 + '.']*3 + [wall]*6 + ['#'*30]  # a coluna 29 das linhas 7-9 é o portão: desenha-se aberto
g = grid(rows); L = layers()
f_concrete(L, g)
hazard(L, [(0, y) for y in (7, 8, 9)] + [(29, y) for y in (7, 8, 9)])
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']


def line(im, x0, y0, x1, y1, c, w=1):
    n = max(abs(x1-x0), abs(y1-y0), 1)
    for k in range(n+1):
        rect(im, round(x0 + (x1-x0)*k/n), round(y0 + (y1-y0)*k/n), w, w, c)

def text(im, x, y, s, c):
    """Letras a stencil 3x5, as mesmas da Storage com as que faltavam."""
    F = {'B': '110101110101110', 'S': '011100010001110', 'T': '111010010010010', 'O': '010101101101010', 'R': '110101110101101',
         'A': '010101111101101', 'G': '011100101101011', 'E': '111100110100111', '-': '000000111000000', '1': '010110010010111',
         '2': '110001010100111', 'L': '100100100100111', 'D': '110101101101110', 'I': '111010010010111', 'N': '110101101101101', 'Y': '101101010010010',
         'C': '011100100100011', 'K': '101101110101101', 'X': '101101010101101', ' ': '000000000000000', '>': '100010001010100'}
    for k, ch in enumerate(s):
        for j in range(5):
            for i in range(3):
                if F[ch][j*3 + i] == '1': px(im, x + k*4 + i, y + j, C[c])


# ---------- parede: letreiro, painel de ferramentas, relógio de ponto, botoneira do portão ----------
text(art, 240 - 47//2, 30, 'LOADING DOCK', 'gold2'); text(art, 240 - 19//2, 38, 'BAY 2', 'gold2')

def pegboard(x, y, w, h):  # painel furado por cima da bancada, com ferramentas penduradas
    rect(art, x, y, w, h, C['crate3']); rect(art, x+1, y+1, w-2, h-2, C['card2'])
    for yy in range(y+3, y+h-2, 4):
        for xx in range(x+3, x+w-2, 4): px(art, xx, yy, C['crate3'])
    rect(art, x+5, y+4, 2, 10, C['hub']); rect(art, x+3, y+4, 6, 3, C['ink'])  # martelo
    rect(art, x+13, y+5, 1, 9, C['hub']); rect(art, x+12, y+12, 3, 4, C['fire'])  # chave de fendas
    for k in range(3): rect(art, x+20 + k*4, y+5, 2, 7 + k*2, C['hub'])  # chaves
    rect(art, x+35, y+5, 8, 8, C['tire']); rect(art, x+37, y+7, 4, 4, C['card2'])  # rolo de fita
    rect(art, x+47, y+4, 3, 12, C['fire']); rect(art, x+47, y+4, 3, 2, C['ink'])  # x-ato

def time_clock(x, y):  # relógio de ponto, com o porta-cartões ao lado
    rect(art, x, y, 14, 18, C['ink']); rect(art, x+1, y+1, 12, 16, C['marble'])
    rect(art, x+3, y+3, 8, 5, C['night']); rect(art, x+4, y+5, 6, 1, C['exitg'])
    rect(art, x+5, y+11, 4, 2, C['ink'])
    rect(art, x+17, y, 10, 20, C['ink']); rect(art, x+18, y+1, 8, 18, C['marble2'])
    for k in range(4): rect(art, x+19, y+2 + k*4, 6, 3, C['sheet'] if k != 2 else C['sheet2'])

def door_controls(x, y):  # botoneira do portão: subir, descer, parar
    rect(art, x, y, 10, 18, C['ink']); rect(art, x+1, y+1, 8, 16, C['fk'])
    for k, c in enumerate(('exitg', 'tire', 'fire')): rect(art, x+3, y+3 + k*5, 4, 3, C[c])

def exit_sign(x, y):  # caixa de luz verde a apontar para o portão
    rect(art, x, y, 25, 9, C['ink']); rect(art, x+1, y+1, 23, 7, C['exitg2'])
    text(art, x+3, y+2, 'EXIT', 'white'); text(art, x+19, y+2, '>', 'white')

pegboard(52, 24, 56, 20)
fuse_box(140, 28); extinguisher(160, 31)
time_clock(312, 28)
door_controls(404, 30)
exit_sign(424, 28)


# ---------- chão: linhas pintadas do corredor e a caixa do cais junto ao portão ----------
for x in range(1*T, 29*T):
    if (x // 8) % 4 != 3:
        rect(L['Tapete'], x, 7*T - 2, 1, 2, C['haz']); rect(L['Tapete'], x, 10*T, 1, 2, C['haz'])
for k in range(3):  # setas pintadas a mandar para o portão
    ax, ay = 22*T + k*24, 8*T + 8
    for j in range(5): rect(L['Tapete'], ax + j, ay - 4 + j, 1, 9 - 2*j, C['haz'])

# a noite lá fora, pelo portão aberto: escuro, com a traseira da carrinha à espera
for y in range(7*T, 10*T):
    for x in range(29*T + 4, 30*T):
        px(objs, x, y, C['night'] if (x + y) % 5 else C['night2'])
rect(objs, 29*T + 4, 7*T, 12, 2, C['hub'])  # o rolo do portão enrolado lá em cima
rect(objs, 29*T + 3, 7*T, 1, 3*T, C['ink'])
rect(objs, 29*T + 9, 7*T + 14, 7, 20, C['tire']); rect(objs, 29*T + 10, 7*T + 16, 2, 3, C['fire']); rect(objs, 29*T + 10, 7*T + 29, 2, 3, C['fire'])  # porta de trás da carrinha, com farolins


# ---------- os blocos do jogo ----------
def packing_bench(x0, y0, w):
    """Bancada de embalar: tampo de madeira, rolo de plástico de bolhas, fita-cola e uma caixa por fechar."""
    X, base, WW = x0*T + 2, (y0+1)*T - 2, w*T - 4
    cast(X + WW//2, base, WW//2, 2)
    def d(im):
        for lx in (X + 2, X + WW - 5): rect(im, lx, base - 9, 3, 9, C['crate2'])
        rect(im, X, base - 13, WW, 4, C['crate']); rect(im, X, base - 13, WW, 1, C['card'])
        rect(im, X + 4, base - 21, 22, 8, C['sheet']); rect(im, X + 4, base - 21, 22, 2, C['white'])  # rolo de bolhas deitado
        for k in range(5): px(im, X + 7 + k*4, base - 17, C['sheet2'])
        rect(im, X + 4, base - 21, 2, 8, C['sheet3']); rect(im, X + 24, base - 21, 2, 8, C['sheet3'])
        rect(im, X + 32, base - 22, 16, 9, C['card']); rect(im, X + 32, base - 22, 16, 2, C['card2'])  # caixa aberta
        rect(im, X + 30, base - 24, 4, 3, C['card2']); rect(im, X + 46, base - 24, 4, 3, C['card2'])  # abas
        rect(im, X + 52, base - 17, 5, 4, C['tire']); px(im, X + 54, base - 16, C['card'])  # fita-cola
    outlined(d)

def wrapped_pallet(x0, y0, w, h):
    """Palete de caixas embrulhadas em película, com cinta: à espera do camião."""
    X, base, WW = x0*T + 3, (y0+h)*T - 3, w*T - 6
    cast(X + WW//2, base, WW//2, 3)
    def d(im):
        rect(im, X, base - 5, WW, 5, C['crate2'])
        for k in range(4): rect(im, X + 2 + k*11, base - 2, 6, 2, C['crate3'])
        for tier in range(3):  # três camadas de caixas, desencontradas
            yb = base - 5 - tier*13
            for i, (dx, bw) in enumerate(((1, 14), (15, 13), (28, 13)) if tier % 2 == 0 else ((1, 20), (21, 20))):
                rect(im, X + dx, yb - 13, bw, 13, C['card']); rect(im, X + dx + bw - 3, yb - 13, 3, 13, C['card2'])
                rect(im, X + dx, yb - 13, bw, 1, C['card3'])
    outlined(d)
    for y in range(base - 44, base - 5):  # película: brilhos na diagonal
        for x in range(X + 1, X + WW - 1):
            if (x - y) % 13 == 0 or (x - y) % 13 == 1 and (x + y) % 3: px(objs, x, y, C['sheet'])
    rect(objs, X + 1, base - 26, WW - 2, 2, C['fire'])  # cinta

def forklift(x0, y0, w, h):
    """Empilhador amarelo virado para a esquerda, com uma caixa de transporte erguida nos garfos."""
    X, base = x0*T, (y0+h)*T - 3
    cast(X + 32, base, 30, 3)
    def d(im):
        rect(im, X + 19, base - 50, 2, 46, C['tire']); rect(im, X + 23, base - 50, 2, 46, C['tire'])  # mastro
        for yy in range(base - 46, base - 6, 8): rect(im, X + 19, yy, 6, 1, C['hub'])
        rect(im, X + 3, base - 22, 18, 2, C['hub'])  # garfos, um pouco erguidos
        rect(im, X + 2, base - 26, 18, 4, C['crate2'])  # palete
        rect(im, X + 3, base - 44, 16, 18, C['crate']); rect(im, X + 3, base - 44, 16, 2, C['crate2'])  # caixote
        rect(im, X + 3, base - 44, 2, 18, C['crate2']); rect(im, X + 17, base - 44, 2, 18, C['crate2'])
        rect(im, X + 30, base - 52, 2, 34, C['tire']); rect(im, X + 52, base - 52, 2, 30, C['tire'])  # pórtico de proteção
        rect(im, X + 28, base - 53, 28, 3, C['tire'])
        rect(im, X + 26, base - 22, 34, 14, C['fk']); rect(im, X + 26, base - 22, 34, 2, C['fk3'])  # corpo
        rect(im, X + 26, base - 12, 34, 4, C['fk2'])
        rect(im, X + 50, base - 30, 12, 22, C['fk2']); rect(im, X + 50, base - 30, 12, 2, C['fk'])  # contrapeso
        rect(im, X + 41, base - 32, 8, 10, C['tire']); rect(im, X + 39, base - 24, 12, 2, C['tire'])  # banco
        line(im, X + 34, base - 22, X + 31, base - 31, C['tire'], 2); rect(im, X + 28, base - 33, 7, 2, C['tire'])  # volante
        for wx, r in ((X + 32, 7), (X + 54, 6)):  # rodas
            for yy in range(-r, r + 1):
                for xx in range(-r, r + 1):
                    if xx*xx + yy*yy <= r*r: px(im, wx + xx, base - r + yy, C['tire'] if xx*xx + yy*yy > 6 else C['hub'])
    outlined(d)
    rect(objs, X + 6, base - 38, 10, 1, C['fire'])  # "FRÁGIL" a stencil
    text(objs, X + 28, base - 18, 'B-2', 'tire')

def bust_crate(x0, y0, w, h):
    """Caixote de grade aberto: entre as ripas vê-se o busto de mármore que vai partir esta noite."""
    X, base, WW = x0*T + 4, (y0+h)*T - 3, w*T - 8
    cast(X + WW//2, base, WW//2, 3)
    s_ = Sculpt()  # o busto, atrás das ripas
    cx = X + WW//2
    M = ('white', 'marble', 'marble2')
    s_.ell(cx, base - 11, 14, 6, M)  # ombros
    s_.ell(cx, base - 17, 9, 6, M)  # peito
    s_.ell(cx, base - 25, 3.5, 4, M)  # pescoço
    s_.ell(cx, base - 34, 6, 7.5, M)  # cabeça
    s_.ell(cx - 1, base - 40, 6.5, 3.5, ('marble', 'marble2', 'marble3'))  # cabelo
    for x, y, c in ((cx - 2, base - 35, 'marble3'), (cx + 2, base - 35, 'marble3'), (cx, base - 33, 'marble2'), (cx, base - 32, 'marble2'),
                    (cx - 1, base - 29, 'marble2'), (cx + 1, base - 29, 'marble2')):  # olhos, nariz, boca
        s_.dot(x, y, c)
    for (x, y) in list(s_.p):  # contorno do busto em mármore escuro: lê-se contra o fundo do caixote
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (x + dx, y + dy) not in s_.p: s_.p.setdefault((x + dx, y + dy), 'marble3')
    def d(im):
        rect(im, X, base - 52, WW, 52, C['crate3'])  # fundo do caixote, escuro
        s_.draw(im)
        for yy in range(base - 52, base, 12): rect(im, X, yy, WW, 3, C['crate']); rect(im, X, yy, WW, 1, C['card'])  # ripas, com frestas largas
        for xx in (X, X + WW - 3): rect(im, xx, base - 52, 3, 52, C['crate2'])
    outlined(d)
    rect(objs, X + 6, base - 49, 8, 1, C['fire']); rect(objs, X + WW - 14, base - 49, 8, 1, C['fire'])

def pallet_stack(x0, y0, w, h):
    """Paletes vazias empilhadas e, ao lado, o porta-paletes com os garfos rentes ao chão e a pega amarela no ar."""
    X, base, WW = x0*T + 3, (y0+h)*T - 3, w*T - 6
    PW = 28  # as paletes, à esquerda
    cast(X + WW//2, base, WW//2, 3)
    def d(im):
        for k in range(5):  # cinco paletes, cada uma com tábua de cima, tacos e frestas
            yb = base - k*6
            rect(im, X, yb - 6, PW, 2, C['crate']); rect(im, X, yb - 6, PW, 1, C['card'])
            for bx in (X + 1, X + PW//2 - 2, X + PW - 5): rect(im, bx, yb - 4, 4, 3, C['crate2'])
            rect(im, X, yb - 1, PW, 1, C['crate3'])
        J = X + PW + 3  # porta-paletes: garfos para a esquerda, corpo à direita, pega inclinada
        rect(im, J, base - 3, 9, 2, C['fk2']); rect(im, J, base - 3, 9, 1, C['fk'])
        rect(im, J + 7, base - 9, 6, 7, C['fk']); rect(im, J + 7, base - 9, 6, 1, C['fk3'])
        line(im, J + 10, base - 9, J + 10, base - 26, C['tire'], 2)
        rect(im, J + 7, base - 28, 8, 2, C['tire'])
        rect(im, J + 8, base - 2, 3, 2, C['tire'])
    outlined(d)

def roll_cage(x0, y0, w, h):
    """Carrinho-gaiola de rodas, com caixas lá dentro: grades de metal à frente e dos lados."""
    X, base, WW = x0*T + 3, (y0+h)*T - 3, w*T - 6
    cast(X + WW//2, base, WW//2, 2)
    def d(im):
        rect(im, X, base - 4, WW, 2, C['hub'])  # base com rodas
        for wx in (X + 1, X + WW - 4): rect(im, wx, base - 2, 3, 2, C['tire'])
        top = base - 40
        for (dx, dy, bw, bh) in ((2, 13, 12, 10), (14, 13, 10, 10), (4, 25, 16, 11)):  # caixas atrás das grades
            rect(im, X + dx, top + dy, bw, bh, C['card']); rect(im, X + dx + bw - 2, top + dy, 2, bh, C['card2'])
            rect(im, X + dx, top + dy, bw, 1, C['card3'])
        for xx in range(X, X + WW, 5): rect(im, xx, top, 1, base - 4 - top, C['hub'])  # grade
        for yy in (top, top + 12, top + 24): rect(im, X, yy, WW, 1, C['hub'])
        rect(im, X, top, 2, base - 4 - top, C['marble2']); rect(im, X + WW - 2, top, 2, base - 4 - top, C['marble2'])
    outlined(d)

packing_bench(3, 4, 4)
pallet_stack(10, 13, 3, 2)
roll_cage(23, 4, 2, 2)
wrapped_pallet(3, 12, 3, 3)
forklift(19, 12, 4, 3)
bust_crate(25, 12, 3, 3)

TOPDOWN = True  # lógica top-down: objetos altos só bloqueiam na base e passa-se por trás deles; estrados bloqueiam inteiros
extra = mitre(L, 3, 4, 4, 1) + mitre(L, 3, 14, 3, 1) + mitre(L, 19, 14, 4, 1) + mitre(L, 25, 14, 3, 1)
extra += mitre(L, 10, 14, 3, 1) + mitre(L, 23, 5, 2, 1)
extra += [(29, 7), (29, 8), (29, 9)]  # o portão desenha-se aberto, mas continua a ser parede: sai-se em (28,8)
finish('dock', 'CAM 11 · Loading Dock', L, g, extra, [(28, 8)], [(0, 8)])
