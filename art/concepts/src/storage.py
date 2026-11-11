"""Maqueta da Storage (CAM 02) no estilo aprovado da Great Gallery. Nada aqui toca no jogo.
Uso: python3 storage.py art/concepts/src art/concepts/teste .
Forma do jogo: uma só porta, a este (linhas 7-9). Zona de serviço: betão, sem passadeira, faixa de perigo na soleira.
Não tem peças roubáveis: é o armazém, com as obras embaladas."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

# Parede de blocos pintados, cornija de betão simples, linha de segurança amarela em vez do friso dourado.
theme(dict(paper='6d7470', paper2='777e7a', paper3='545a57', wood='3d4744', wood2='4c5753', wood4='262d2b',
           white='b8bcb4', marble='9ea39b', marble2='868b84', marble3='6c706a', gold2='e0b23a', gold3='9a7a22'))
C.update(card=hx('c4975a'), card2=hx('a87a44'), card3=hx('7a5630'), crate=hx('b08654'), crate2=hx('8e6a3e'), crate3=hx('5e4426'),
         sheet=hx('e8e4da'), sheet2=hx('c8c2b6'), sheet3=hx('9a948a'), fire=hx('c8382c'), fire2=hx('8e2018'),
         rack=hx('5a6a8a'), rack2=hx('7a8aaa'), rack3=hx('3a4660'))

wall = '#'+'.'*28+'#'
rows = ['#'*30]*4 + [wall]*3 + ['#'+'.'*29]*3 + [wall]*6 + ['#'*30]
g = grid(rows); L = layers()
f_concrete(L, g)
hazard(L, [(29, y) for y in (7, 8, 9)])
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']


# ---------- parede: quadro elétrico, extintor, quadro de avisos, letreiro pintado ----------
def fuse_box(x, y):
    rect(art, x, y, 14, 18, C['ink']); rect(art, x+1, y+1, 12, 16, C['marble2']); rect(art, x+1, y+1, 12, 1, C['white'])
    rect(art, x+3, y+4, 8, 1, C['ink']); rect(art, x+10, y+8, 2, 3, C['ink'])
    for k in range(3): px(art, x+3 + k*3, y+12, C['gold2'])
def extinguisher(x, y):
    rect(art, x+1, y, 3, 2, C['ink']); rect(art, x, y+2, 6, 13, C['fire']); rect(art, x+4, y+2, 2, 13, C['fire2'])
    rect(art, x, y+6, 6, 2, C['white']); rect(art, x-1, y+2, 1, 13, C['ink']); rect(art, x+6, y+2, 1, 13, C['ink'])
def pinboard(x, y):
    rect(art, x, y, 30, 18, C['crate3']); rect(art, x+1, y+1, 28, 16, C['card2'])
    for dx, dy, c in ((3, 3, 'white'), (12, 2, 'sheet2'), (21, 4, 'white'), (6, 10, 'sheet2'), (16, 9, 'gold2')):
        rect(art, x+dx, y+dy, 7, 6, C[c]); px(art, x+dx+3, y+dy, C['fire'])
        rect(art, x+dx+1, y+dy+2, 5, 1, C['sheet3'])
def stencil(x, y, text):
    """Letras pintadas a stencil, 3x5."""
    F = {'B': '110101110101110', 'S': '011100010001110', 'T': '111010010010010', 'O': '010101101101010', 'R': '110101110101101',
         'A': '010101111101101', 'G': '011100101101011', 'E': '111100110100111', '-': '000000111000000', '1': '010110010010111',
         '2': '110001010100111'}
    for k, ch in enumerate(text):
        for j in range(5):
            for i in range(3):
                if F[ch][j*3 + i] == '1': px(art, x + k*4 + i, y + j, C['gold2'])

stencil(198, 30, 'STORAGE'); stencil(204, 38, 'B-12')
fuse_box(64, 28); fuse_box(82, 28)
pinboard(300, 28)
extinguisher(420, 31)


# ---------- mobília ----------
def rack(x0, y0, w):
    """Estante metálica de armazém, com caixas e embrulhos nas prateleiras."""
    X, base, WW = x0*T + 2, (y0+2)*T - 4, w*T - 4
    cast(X + WW//2, base, WW//2, 3)
    def d(im):
        for xx in (X, X+WW-3):
            rect(im, xx, base-46, 3, 46, C['rack']); rect(im, xx, base-46, 1, 46, C['rack2'])
        for sy in (base-3, base-17, base-31, base-45):
            rect(im, X, sy, WW, 2, C['rack2']); rect(im, X, sy+2, WW, 1, C['rack3'])
    outlined(d)
    r = _r.Random(x0 * 7 + y0)
    for sy in (base-3, base-17, base-31):  # caixas de cartão e embrulhos, nunca dois iguais lado a lado
        xx = X + 4
        while xx < X + WW - 12:
            kind = r.choice(('box', 'box', 'wrap', 'tube'))
            if kind == 'box':
                w_, h_ = r.choice(((10, 9), (12, 11), (8, 7)))
                rect(objs, xx, sy-h_, w_, h_, C['card3']); rect(objs, xx+1, sy-h_+1, w_-2, h_-1, C['card'])
                rect(objs, xx+w_-3, sy-h_+1, 2, h_-1, C['card2']); rect(objs, xx+1, sy-h_+3, w_-2, 1, C['card2'])
            elif kind == 'wrap':  # obra embrulhada em plástico de bolhas
                w_, h_ = 9, 12
                rect(objs, xx, sy-h_, w_, h_, C['sheet3']); rect(objs, xx+1, sy-h_+1, w_-2, h_-1, C['sheet'])
                for k in range(3): px(objs, xx+2 + k*2, sy-h_+3 + (k % 2)*4, C['sheet2'])
            else:  # tela enrolada deitada
                w_, h_ = 14, 5
                rect(objs, xx, sy-h_, w_, h_, C['crate3']); rect(objs, xx+1, sy-h_+1, w_-2, 3, C['sheet2'])
                rect(objs, xx+1, sy-h_+1, 2, 3, C['sheet'])
            xx += w_ + r.choice((1, 2, 3))

def crate(x, base, w=16, h=14):
    def d(im):
        rect(im, x, base-h, w, h, C['crate'])
        rect(im, x, base-h, w, 2, C['crate2']); rect(im, x, base-2, w, 2, C['crate2'])
        rect(im, x, base-h, 2, h, C['crate2']); rect(im, x+w-2, base-h, 2, h, C['crate2'])
        for k in range(h-4): px(im, x+2 + k*(w-4)//(h-4), base-3-k, C['crate2'])
    outlined(d)
    rect(objs, x+4, base-h+4, 5, 1, C['fire'])  # "FRÁGIL" a stencil, só uma risca
    rect(objs, x+2, base-h+h//2, w-4, 1, C['crate3'])

def crate_stack(x0, y0, cols, rows_):
    X, base = x0*T, (y0+rows_)*T - 2
    cast(X + cols*8, base, cols*8, 3)
    for j in range(rows_ + 1):  # empilhadas a subir pela vista, como os outros objetos altos
        for i in range(cols):
            if j == rows_ and i > 0: continue
            crate(X + i*16, base - j*14)

def covered_statue(x0, y0):
    """Estátua tapada com um lençol, em cima de uma palete."""
    X, base = x0*T, (y0+2)*T - 3
    cast(X + 24, base, 22, 3)
    def d(im):
        rect(im, X+2, base-5, 44, 5, C['crate2'])
        for k in range(4): rect(im, X+4 + k*12, base-2, 6, 2, C['crate3'])
        prof = [3, 5, 6, 6, 5, 6, 8, 10, 11, 11, 12, 12, 12, 13, 13, 13, 14, 14, 14, 15, 15, 15, 16, 16, 16, 17, 17, 17, 18, 18, 18, 19, 19, 20, 20, 20, 21]
        top = base - 5 - len(prof)
        for j, hw in enumerate(prof):
            for i in range(-hw, hw+1):
                c = 'sheet' if i < -hw//3 else 'sheet2' if i < hw//2 else 'sheet3'
                if j > 8 and (i + j//3) % 7 == 0: c = 'sheet3' if i < 0 else 'sheet2'  # pregas
                px(im, X+24+i, top + j, C[c])
    outlined(d)

def frame_rack(x0, y0, w):
    """Prateleira de quadros: um à frente, de cara para nós, e as molduras de trás a espreitar por cima."""
    X, base = x0*T + 2, (y0+2)*T - 4
    WW = w*T - 4
    cast(X + WW//2, base, WW//2, 3)
    def d(im):
        for k, (dx, hh) in enumerate(((2, 34), (14, 30), (27, 36), (40, 31), (51, 28))):  # costas das molduras de trás
            rect(im, X+dx, base-hh, 10, hh, C['crate3'] if k % 2 else C['gold3'])
            rect(im, X+dx, base-hh, 10, 1, C['crate2'] if k % 2 else C['gold'])
        rect(im, X, base-5, WW, 5, C['crate2'])  # base da prateleira
        rect(im, X, base-5, WW, 1, C['crate'])
    outlined(d)
    old = ns['art']; ns['art'] = objs  # o quadro da frente, encostado, é objeto e não parede
    ns['landscape'](*ns['frame'](X+6, base-27, 34, 22))
    ns['art'] = old

def long_crate(x0, y0, w):
    """Caixote comprido de transporte de quadro, deitado no chão."""
    X, base = x0*T + 1, (y0+1)*T - 2
    cast(X + w*8, base, w*8, 2)
    def d(im):
        rect(im, X, base-10, w*T-2, 10, C['crate'])
        rect(im, X, base-10, w*T-2, 2, C['crate2']); rect(im, X, base-2, w*T-2, 2, C['crate2'])
        for xx in range(X, X + w*T - 2, 12): rect(im, xx, base-10, 2, 10, C['crate2'])
    outlined(d)
    for k, ch in enumerate((5, 8, 11)): rect(objs, X + 20 + k*6, base-6, 3, 1, C['fire'])

def pallet(x0, y0):
    """Palete com caixas de cartão atadas."""
    X, base = x0*T + 1, (y0+2)*T - 3
    cast(X + 15, base, 15, 3)
    def d(im):
        rect(im, X, base-4, 30, 4, C['crate2'])
        for (dx, dy, w_, h_) in ((1, 4, 14, 12), (15, 4, 14, 12), (3, 16, 12, 10), (15, 16, 12, 10)):
            rect(im, X+dx, base-dy-h_, w_, h_, C['card'])
            rect(im, X+dx+w_-3, base-dy-h_, 3, h_, C['card2'])
    outlined(d)
    for k in range(2): rect(objs, X+1, base-10-k*12, 28, 1, C['card3'])  # cinta
    for k in range(3): rect(objs, X+3 + k*10, base-3, 5, 2, C['crate3'])

# linhas amarelas pintadas no chão a marcar o corredor da porta (tinta: não bloqueia nada)
for x in range(1*T, 29*T):
    if (x // 8) % 4 != 3:  # tinta gasta aos bocados
        rect(L['Tapete'], x, 7*T - 2, 1, 2, C['haz']); rect(L['Tapete'], x, 10*T, 1, 2, C['haz'])

rack(2, 4, 4); rack(8, 4, 3); rack(20, 4, 6)
crate_stack(6, 11, 2, 3)
covered_statue(19, 11)
frame_rack(24, 12, 4)
pallet(15, 4)
long_crate(11, 14, 4)

# Lógica top-down: cada objeto só bloqueia na base, onde assenta no chão; por trás da parte de cima passa-se,
# e o objeto desenha-se por cima de quem lá está (o over_fade.gd trata disso). As linhas de cima ficam livres.
TOPDOWN = True
extra = mitre(L, 2, 5, 4, 1) + mitre(L, 8, 5, 3, 1) + mitre(L, 20, 5, 6, 1)  # estantes: a base é a linha de baixo
extra += mitre(L, 6, 13, 2, 1) + mitre(L, 19, 12, 3, 1) + mitre(L, 24, 13, 4, 1) + mitre(L, 15, 5, 2, 1) + mitre(L, 11, 14, 4, 1)
finish('storage', 'CAM 02 · Storage', L, g, extra, [], [(29, 8)])
PIECES = {}
