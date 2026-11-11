"""Maqueta da Egypt no estilo aprovado da Great Gallery. Nada aqui toca no jogo.
Uso: python3 egypt.py art/concepts/src art/concepts/teste .
A forma da sala segue a do jogo: portas a oeste e a este (linhas 7-9) e a sul (colunas 14-16)."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

# Arenito no chão (piso aprovado para a ala oeste), parede ocre pintada, lápis-lazúli no lugar do vermelho.
theme(dict(paper='b38c55', paper2='bf9862', paper3='8a6638', red='1f4f7e', red2='163a60', red3='2f6ba0',
           stone='5e4630', stone2='7a5c40', stone3='46321f', stone4='2e2013', wood='1f3f5e', wood2='2f5a80', wood4='12263a',
           marble='e6d4a0', white='f6e9c0', marble2='c4ad78', marble3='8e7648', ink='3a2716'))
C.update(linen=hx('d4ac74'), linen2=hx('a87a48'), linen3=hx('6e4c2c'), turq=hx('3f9a8e'), ochre=hx('a0562e'), ochre2=hx('7a3c1e'), kilt=hx('f0e6cc'), wig=hx('1c1a24'))

wall = '#'+'.'*28+'#'
rows = ['#'*30]*4 + [wall]*3 + ['.'*30]*3 + [wall]*6 + ['#'*14+'...'+'#'*13]
g = grid(rows); L = layers()
f_sand(L, g)
runner(L, mitre(L, 0, 7, 30, 3) + mitre(L, 14, 10, 3, 7))
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']



# ---------- parede norte: friso, sol alado, duas pinturas, colunas de hieróglifos ----------
FACE_TOP = 16  # a face da parede vai de y=16 a y=63; cornija até 21, campo pintado 22-48, dado em baixo
for x in range(16, 464, 6):  # friso kheker no alto do campo
    for i, c in enumerate(('red', 'turq', 'ochre')):
        rect(art, x + i*2, 23, 1, 4, C[c])
    rect(art, x, 27, 6, 1, C['paper3'])

def winged_sun(cx, y):
    for i in range(1, 26):  # asas: penas em degraus, mais finas para a ponta
        h = 4 - i // 8
        for s in (-1, 1):
            rect(art, cx + s*(4 + i) - (0 if s > 0 else 0), y + 1 + i // 9, 1, h, C['red'] if (i // 3) % 2 else C['turq'])
            px(art, cx + s*(4 + i), y + i // 9, C['gold'])
    rect(art, cx-4, y-1, 9, 7, C['ink']); rect(art, cx-3, y, 7, 5, C['ochre']); rect(art, cx-3, y, 3, 2, C['gold2'])
    for s in (-1, 1): rect(art, cx + s*5 - (1 if s < 0 else 0), y+4, 2, 3, C['gold'])  # serpentes

def glyphs(x, y, n, seed):
    """Coluna de hieróglifos pintados: pássaro, olho, ankh, água, junco, em ordem que não se repete."""
    G = {
        'bird': ("..kk.\n.kkk.\nkkkk.\n.kkk.\n.k.k.", 'ink'),
        'ankh': (".k.\nk.k\n.k.\nkkk\n.k.\n.k.", 'red'),
        'eye':  ("kkkk.\nk.kkk\nkkkk.\n.k...\n.kk..", 'ink'),
        'water': ("k.k.k\n.k.k.\nk.k.k", 'red'),
        'reed': (".k\nkk\n.k\n.k\n.k", 'ochre2'),
    }
    order = ['bird', 'ankh', 'water', 'eye', 'reed']
    for k in range(n):
        grid_, col = G[order[(k + seed) % len(order)]]
        for j, row in enumerate(grid_.split()):
            for i, ch in enumerate(row):
                if ch == 'k': px(art, x + i, y + j, C[col])
        y += len(grid_.split()) + 2

def figure(x, y, facing=1, carry='gold'):
    """Figura de perfil, ao jeito das pinturas de túmulo: peruca negra, pele ocre, saiote branco."""
    F = """
.www.
wwwws
wwwss
.wsss
..ss.
.KKK.
.KKKa
.KKKa
.KKK.
.SSS.
.SSS.
.S.S.
.S.S.
SS.SS"""
    pal = dict(w='wig', s='ochre', a='ochre', K='ochre', S='kilt')
    for j, row in enumerate(F.split()):
        for i, ch in enumerate(row if facing > 0 else row[::-1]):
            if ch != '.': px(art, x + i, y + j, C[pal[ch]])
    rect(art, x + (5 if facing > 0 else -2), y + 6, 2, 3, C[carry])  # oferenda

def mural(x, y, w, h, seed):
    rect(art, x-1, y-1, w+2, h+2, C['red2']); rect(art, x, y, w, h, C['kilt'])
    rect(art, x, y, w, 1, C['red']); rect(art, x, y+h-1, w, 1, C['red'])
    rect(art, x, y+h-3, w, 1, C['ochre2'])  # linha do chão da cena
    for k in range(3):
        figure(x + 6 + k*14, y + h - 17, 1, ('gold', 'turq', 'red')[(k + seed) % 3])
    rect(art, x + w - 20, y + 3, 1, h - 6, C['paper3'])
    glyphs(x + w - 16, y + 3, 3, seed)
    glyphs(x + w - 9, y + 3, 3, seed + 2)
    rect(art, x-1, y+h+1, w+2, 1, C['paper3'])

winged_sun(240, 30)
mural(92, 31, 62, 21, 0)
mural(326, 31, 62, 21, 1)
glyphs(20, 31, 3, 3); glyphs(456, 31, 3, 1)


# ---------- mobília ----------
def obelisk(cx, base):
    cast(cx, base+1, 6, 2)
    def d(im):
        for j in range(40):  # fuste afunila de 7 para 4 de meia-largura
            hw = 5 - (j * 3) // 40
            y = base - 2 - j
            for i in range(-hw, hw):
                px(im, cx + i, y, C['white'] if i == -hw else C['marble'] if i < 0 else C['marble2'])
        for j in range(5):  # pirâmide dourada no topo
            for i in range(-3 + j * 3 // 5, 3 - j * 3 // 5):
                px(im, cx + i, base - 42 - j, C['gold2'] if i < 0 else C['gold'])
        rect(im, cx-5, base-2, 10, 2, C['marble2'])
    outlined(d)
    for k in range(5):  # cartela gravada
        rect(objs, cx-1, base - 34 + k*5, 2, 3, C['marble3'])

def papyrus_column(cx, base):
    cast(cx, base+1, 12, 3)
    y = base - 43
    def d(im):
        lathe(im, cx, y, [10, 10, 9, 8, 7, 6], ['white', 'marble', 'marble', 'marble2', 'marble3'], 'ink')
        lathe(im, cx, y+6, [5]*31, ['white', 'marble', 'marble', 'marble', 'marble2', 'marble3'], 'ink')
        lathe(im, cx, y+37, [6, 7, 8, 8, 8, 8], ['white', 'marble', 'marble', 'marble2', 'marble3'], 'ink')
    d(objs)
    for i in range(-9, 10, 3):  # capitel de papiro aberto pintado: folhas verdes e azuis
        for j in range(1, 5):
            if abs(i) <= 10 - j: px(objs, cx + i, y + j, C['turq'] if (i // 3) % 2 else C['red'])
    rect(objs, cx-11, y-1, 22, 1, C['white'])
    for k in range(4):  # amarrações no alto do fuste
        rect(objs, cx-5, y + 7 + k*2, 11, 1, C['red'] if k % 2 else C['gold'])

def standing_sarcophagus(cx, base):
    W_ = [4, 6, 7] + [8]*11 + [9]*4 + [9, 9, 9, 8, 8, 8, 8, 8, 8, 8, 7, 7, 7, 7, 7, 7, 7, 7, 6, 6, 6, 6, 6, 7, 7]
    top = base - 4 - len(W_)
    cast(cx, base+1, 10, 3)
    def d(im):
        for j, hw in enumerate(W_):
            y = top + j
            for i in range(-hw, hw):
                shade = i >= hw - 3
                if j < 14:  # peruca às riscas e cara dourada
                    face = -3 <= i <= 2 and 3 <= j <= 11
                    c = ('gold3' if i > 0 else 'gold') if face else ('red2' if shade else 'red') if (j + (i < 0)) % 2 else ('gold3' if shade else 'gold')
                elif j < 18:  # colar largo
                    c = ('gold', 'turq', 'gold2', 'red')[j - 14]
                elif j < 23:  # braços cruzados
                    c = 'gold3' if shade else 'gold' if abs(i - (j - 20)) <= 1 or abs(i + (j - 20)) <= 1 else 'red2' if shade else 'red'
                elif j >= len(W_) - 6:  # pés
                    c = 'gold3' if shade else 'gold'
                else:  # corpo azul com faixas de texto douradas
                    c = 'gold3' if shade and (i in (-1, 0) or (j - 23) % 6 == 0) else 'gold' if i in (-1, 0) or (j - 23) % 6 == 0 else 'red2' if shade else 'red'
                px(im, cx + i, y, C[c])
        lathe(im, cx, base-4, [8, 9, 9, 9], ['white', 'marble', 'marble', 'marble2', 'marble3'], 'ink')
    outlined(d)
    for x_ in (cx-2, cx+1): px(objs, x_, top + 6, C['ink'])  # olhos
    rect(objs, cx-1, top + 11, 2, 3, C['red2'])  # barba
    rect(objs, cx-3, top+1, 1, 3, C['gold2'])  # luz

def colossus(cx, base):
    """Faraó sentado no trono, pintado: pele ocre, saiote branco, lenço nemes às riscas, trono de pedra escura."""
    cast(cx, base+1, 20, 3)
    t = base - 56
    def d(im):
        rect(im, cx-15, base-34, 30, 34, C['stone2']); rect(im, cx+8, base-34, 7, 34, C['stone'])  # trono
        rect(im, cx-15, base-34, 30, 1, C['marble3'])
        for s_ in (-1, 1):  # pernas e pés
            x0 = cx - 8 if s_ < 0 else cx + 1
            rect(im, x0, base-16, 7, 12, C['ochre']); rect(im, x0+5, base-16, 2, 12, C['ochre2']); rect(im, x0, base-16, 1, 12, C['terra3'])
            rect(im, x0-1, base-4, 9, 4, C['ochre']); rect(im, x0-1, base-1, 9, 1, C['ochre2'])
        rect(im, cx-10, base-23, 20, 7, C['kilt']); rect(im, cx+5, base-23, 5, 7, C['marble2'])  # saiote no colo
        rect(im, cx-10, base-23, 20, 1, C['gold'])
        rect(im, cx-7, base-37, 14, 14, C['ochre']); rect(im, cx-7, base-37, 2, 14, C['terra3']); rect(im, cx+4, base-37, 3, 14, C['ochre2'])  # tronco
        for s_ in (-1, 1):  # braços, mãos nos joelhos
            x0 = cx - 11 if s_ < 0 else cx + 8
            rect(im, x0, base-36, 3, 17, C['ochre'] if s_ < 0 else C['ochre2'])
            rect(im, x0, base-19, 4 if s_ < 0 else 3, 3, C['ochre'])
        for j, c in enumerate(('gold', 'red', 'turq', 'gold', 'red')):  # colar largo
            rect(im, cx-8 + (j > 2), base-38 + j, 16 - 2*(j > 2), 1, C[c])
        rect(im, cx-4, base-47, 8, 10, C['ochre']); rect(im, cx-4, base-47, 1, 10, C['terra3']); rect(im, cx+2, base-47, 2, 10, C['ochre2'])  # cara
        for j in range(11):  # lenço nemes: cúpula às riscas
            hw = min(8, 4 + j)
            rect(im, cx-hw, t + j, hw*2, 1, C['red'] if j % 2 else C['gold'])
        for s_ in (-1, 1):  # abas a cair nos ombros
            x0 = cx - 8 if s_ < 0 else cx + 4
            for j in range(11, 21):
                rect(im, x0, t + j, 4, 1, C['red'] if j % 2 else C['gold'])
        rect(im, cx-1, base-38, 2, 5, C['wig'])  # barba postiça
    outlined(d)
    rect(objs, cx-4, t+10, 8, 1, C['gold2'])  # testa
    for x_ in (cx-3, cx+1):  # olhos pintados
        rect(objs, x_, t+13, 2, 1, C['ink']); px(objs, x_ + (1 if x_ < cx else 0), t+12, C['wig'])
    rect(objs, cx-1, t+16, 2, 1, C['ochre2'])
    px(objs, cx, t+8, C['gold2']); px(objs, cx, t+9, C['gold']); px(objs, cx-1, t+9, C['gold3'])  # serpente
    rect(objs, cx, base-16, 1, 16, C['ink'])  # entre as pernas
    for k in range(5):  # hieróglifos dorados dos lados do trono
        rect(objs, cx-14, base-31 + k*6, 2, 3, C['gold3']); rect(objs, cx+12, base-31 + k*6, 2, 3, C['gold3'])

def stone_sarcophagus(x0, y0, w, h):
    """Caixa de pedra deitada: tampa com a figura em relevo, frente com os olhos pintados."""
    X, Y, WW, HH = x0*T, y0*T, w*T, h*T
    cast(X + WW//2, Y+HH-1, WW//2, 3)
    lid = Y - 4
    def d(im):
        rect(im, X+1, lid, WW-2, 18, C['marble'])
        rect(im, X+1, lid, WW-2, 1, C['white'])
        rect(im, X+1, lid+18, WW-2, HH-15, C['marble2'])
        rect(im, X+1, Y+HH-3, WW-2, 2, C['marble3'])
    outlined(d)
    rect(objs, X+1, lid+17, WW-2, 1, C['ink'])
    # figura na tampa: cabeça com lenço à esquerda, braços cruzados, corpo a afilar para os pés
    cy = lid + 8
    for j in range(-6, 7):
        hw = int((36 - j*j) ** .5)
        rect(objs, X+12-hw, cy+j, hw*2+1, 1, C['marble2'] if abs(j) > 3 or hw > 4 else C['white'])
    rect(objs, X+10, cy-2, 5, 5, C['white']); px(objs, X+11, cy-1, C['marble3']); px(objs, X+13, cy-1, C['marble3'])
    for i in range(X+19, X+WW-7):
        hw = 6 - (i - X - 19) * 3 // (WW - 26)
        rect(objs, i, cy - hw, 1, hw*2 + 1, C['white'] if i < X+21 else C['marble'])
        px(objs, i, cy - hw - 1, C['marble3']); px(objs, i, cy + hw + 1, C['marble3'])
    for k in range(6):  # braços cruzados no peito
        px(objs, X+22+k, cy-3+k, C['marble3']); px(objs, X+22+k, cy+3-k, C['marble3'])
    for i in range(X+34, X+WW-12, 8):  # faixas do sudário
        rect(objs, i, cy-3, 1, 7, C['marble2'])
    # frente: olhos udjat à esquerda, registos de texto
    for k, ex in enumerate((X+8, X+20)):
        rect(objs, ex, Y+HH-12, 8, 3, C['ink']); rect(objs, ex+1, Y+HH-11, 6, 1, C['white']); rect(objs, ex+3, Y+HH-11, 2, 1, C['ink'])
        px(objs, ex+2, Y+HH-9, C['ink']); px(objs, ex+2, Y+HH-8, C['ink'])
    for i in range(X+34, X+WW-6, 5):
        rect(objs, i, Y+HH-12, 3, 1, C['marble3']); rect(objs, i+1, Y+HH-9, 2, 1, C['marble3'])

def papyrus(cx, cy):
    rect(objs, cx-56, cy-3, 112, 7, C['kilt'])
    rect(objs, cx-57, cy-3, 1, 7, C['marble3']); rect(objs, cx+56, cy-3, 1, 7, C['marble3'])
    for i in range(cx-52, cx+52, 4):
        px(objs, i, cy-1, C['ink']); px(objs, i+1, cy+1, C['ink'] if i % 8 else C['red'])
    for k in range(3):  # vinhetas a cores
        rect(objs, cx-40 + k*36, cy-2, 4, 5, C[('ochre', 'turq', 'red')[k]])

# de trás para a frente
dais(3, 4, 2, 2); dais(25, 4, 2, 2)
standing_sarcophagus(4*T, 6*T - 7)
standing_sarcophagus(26*T, 6*T - 7)
dais(13, 4, 4, 2)
colossus(15*T, 6*T - 7)
obelisk(10*T + 8, 6*T - 2); obelisk(19*T + 8, 6*T - 2)  # longe da múmia de gato (12, 6)
for cx, row in ((8, 6), (21, 6), (8, 10), (21, 10)):
    papyrus_column(cx*T + 8, row*T + 15)
vitrine(2*T + 2, 13*T + 12, 124, papyrus, 28)
stone_sarcophagus(18, 12, 6, 2)
dais(25, 12, 2, 2)
for k, (dx, lid) in enumerate(((-11, 'wig'), (-4, 'ochre'), (3, 'gold'), (10, 'turq'))):
    def jar(im, x=26*T + dx, lid=lid):
        lathe(im, x, 12*T + 8, [2, 3, 3, 3, 3, 3, 2], ['white', 'marble', 'marble', 'marble2'], 'ink')
        lathe(im, x, 12*T + 4, [1, 2, 2], [lid, lid], 'ink')
    outlined(jar)
ns['plant'](12*T + 8, 15*T + 14); ns['plant'](18*T + 8, 15*T + 14)

TOPDOWN = True  # lógica top-down: objetos altos só bloqueiam na base e passa-se por trás deles; estrados bloqueiam inteiros
extra = cells2([(3, 4), (25, 4)]) + mitre(L, 13, 4, 4, 2) + [(10, 5), (19, 5), (8, 6), (21, 6), (8, 10), (21, 10), (12, 15), (18, 15)]
extra += mitre(L, 2, 13, 8, 1) + mitre(L, 18, 12, 6, 2) + mitre(L, 25, 12, 2, 2)
pieces = [(12, 6), (17, 10)]  # Grumpy Cat Mummy e The Golden Duck, onde estão no jogo

finish('egypt', 'CAM 03 · Egypt', L, g, extra, pieces, [(0, 8), (29, 8), (15, 16)])

# ---------- peças roubáveis: arte sobre o mesmo plinto das da Great Gallery ----------
CAT_MUMMY = """
.B........B.
.BB......BB.
.BcB....BcB.
.BccBBBBccB.
.BFFFFFFFFB.
.BkkFFFFkkB.
.BFFkFFkFFB.
.BFwkFFwkFB.
.BFFFFFFFFB.
.BFFFkkFFFB.
.BFFkFFkFFB.
..BFFFFFFB..
.aaaaaaaaaa.
.cbbbcbbbcd.
.bBbcbBbcbB.
.bbcbbbcbbd.
.bcbBbcbBbc.
.cbbbcbbbcd.
.bBbcbBbcbB.
.bbcbbbcbbd.
.BbbbbbbbdB.
..BBBBBBBB.."""
GOLDEN_DUCK = """
..ggg.........
.gGGGg........
.GkGGG........
OOGGGGg.......
ooGGGGg.......
..GGGg........
..gGGGgggggg.g
.gGGGGGGGGGGgg
gGGGGGGGGGGGGg
gGGGGGGGGGGGd.
.gGGGGGGGGGdd.
..ddGGGGGddd..
....dddddd...."""
PIECES = {'CatMummy': 'piece_cat_mummy', 'GoldenDuck': 'piece_golden_duck'}
piece_pngs({'piece_cat_mummy': (CAT_MUMMY, dict(B='linen3', b='linen2', c='linen', d='linen3', F='linen', k='ink', w='kilt', a='gold'), 'ink'),
            'piece_golden_duck': (GOLDEN_DUCK, dict(g='gold2', G='gold', d='gold3', O='terra3', o='terra', k='ink'), 'gold4')})
