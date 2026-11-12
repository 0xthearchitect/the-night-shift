"""Maqueta do Lobby (CAM 14) no estilo aprovado da Great Gallery. Nada aqui toca no jogo.
Uso: python3 lobby.py art/concepts/src art/concepts/teste .
Forma do jogo: uma só porta, a norte (colunas 14-16). Na parede sul ficam a entrada principal (15,15), por onde chegam
os reforços, e a porta da sala de segurança (24,15). Os blocos do jogo passam a ser: balcão de bilhetes (6x1) e loja
(6x1) encostados à parede norte, um ficus num vaso de latão (2x2), uma caixa de donativos (2x2) e o mapa do museu (2x2).
Chão aprovado: xadrez clássico, com a passadeira vermelha da porta norte até à entrada."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

# Parede de pedra clara, a sala de receção: nobre mas sem o vermelho do Grand Hall.
theme(dict(paper='b8a888', paper2='c4b494', paper3='8c7c60'))
C.update(leaf=hx('4e7a2e'), leaf2=hx('6e9a3e'), leaf3=hx('35561e'), acr=hx('c8dce0'), acr2=hx('a0bcc4'),
         note=hx('7aa86a'), coin=hx('e0b23a'), mapbg=hx('efe6d0'), dkw=hx('4a2e22'), dkw2=hx('2e1c14'),
         blue=hx('2e4a8a'), blue2=hx('4a6aaa'), mat=hx('6a2a24'), mat2=hx('4e1c18'), steel=hx('8a8e94'))

door_n = '#'*14 + '...' + '#'*13
wall = '#'+'.'*28+'#'
rows = [door_n]*4 + [wall]*12 + ['#'*30]
g = grid(rows); L = layers()
floor_checker(L, g)
runner(L, mitre(L, 14, 0, 3, 16))  # da porta norte até à entrada principal
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']


def text(im, x, y, s, c):
    """Letras 3x5 pintadas."""
    F = {'A': '010101111101101', 'B': '110101110101110', 'C': '011100100100011', 'D': '110101101101110', 'E': '111100110100111',
         'F': '111100110100100', 'G': '011100101101011', 'H': '101101111101101', 'I': '111010010010111', 'K': '101101110101101',
         'L': '100100100100111', 'M': '101111111101101', 'N': '110101101101101', 'O': '010101101101010', 'P': '110101110100100',
         'R': '110101110101101', 'S': '011100010001110', 'T': '111010010010010', 'U': '101101101101111', 'W': '101101111111101',
         'Y': '101101010010010', ' ': '000000000000000'}
    for k, ch in enumerate(s):
        for j in range(5):
            for i in range(3):
                if F[ch][j*3 + i] == '1': px(im, x + k*4 + i, y + j, C[c])

def sign(cx, y, s):  # placa de latão com letras escuras, centrada
    w = len(s) * 4 + 5
    x = cx - w//2
    rect(art, x, y, w, 9, C['ink']); rect(art, x+1, y+1, w-2, 7, C['gold']); rect(art, x+1, y+1, w-2, 1, C['gold2'])
    text(art, x+3, y+2, s, 'dkw2')


# ---------- parede: placas por cima do balcão e da loja, estandartes das exposições, relógio ----------
def banner(cx, y, c, c2, emblem):
    rect(art, cx-7, y-2, 15, 2, C['gold3'])
    for j in range(26):
        rect(art, cx-6, y+j, 13, 1, C[c] if j < 22 else C[c2])
    for j in range(4): rect(art, cx-6 + j, y+26+j, 13 - 2*j, 1, C[c2])
    emblem(cx, y + 9)

def em_urn(cx, y):  # ânfora: a ala clara
    for j, hw in enumerate((1, 1, 3, 4, 4, 3, 2, 1, 2)): rect(art, cx-hw, y+j, 2*hw+1, 1, C['gold2'])
def em_eye(cx, y):  # olho: o Egito
    rect(art, cx-4, y+3, 9, 1, C['gold2']); rect(art, cx-3, y+2, 7, 1, C['gold2']); rect(art, cx-3, y+4, 7, 1, C['gold2'])
    px(art, cx, y+3, C['ink']); rect(art, cx-1, y+5, 1, 3, C['gold2'])
def em_star(cx, y):  # estrela: a rotunda
    for k in range(5):
        a = -math.pi/2 + k * 2*math.pi/5
        for r in range(5): px(art, round(cx + r*math.cos(a)), round(y + 4 + r*math.sin(a)), C['gold2'])
def em_square(cx, y):  # quadrado: a arte moderna
    rect(art, cx-3, y+1, 7, 7, C['gold2']); rect(art, cx-1, y+3, 3, 3, C['blue'])

def clock(cx, cy):
    for y in range(-9, 10):
        for x in range(-9, 10):
            d = x*x + y*y
            if d <= 81: px(art, cx+x, cy+y, C['gold3'] if d > 64 else C['gold'] if d > 49 else C['mapbg'])
    for k in range(12):
        a = k * math.pi / 6
        px(art, round(cx + 6*math.cos(a)), round(cy + 6*math.sin(a)), C['dkw'])
    for k in range(5): px(art, cx, cy - k, C['dkw2'])  # ponteiros: quase meia-noite
    for k in range(4): px(art, cx - k//2, cy - k, C['dkw2'])

sign(6*T, 28, 'TICKETS')
sign(24*T, 28, 'GIFT SHOP')
banner(170, 22, 'red', 'red2', em_eye); banner(196, 22, 'blue', 'blue2', em_urn)
banner(284, 22, 'blue', 'blue2', em_star); banner(310, 22, 'red', 'red2', em_square)
clock(132, 36); clock(348, 36)


# ---------- balcão de bilhetes e loja, encostados à parede ----------
def ticket_desk(x0, y0, w):
    X, base, WW = x0*T + 2, (y0+1)*T - 2, w*T - 4
    cast(X + WW//2, base, WW//2, 2)
    def d(im):
        rect(im, X, base - 16, WW, 16, C['dkw']); rect(im, X, base - 16, WW, 3, C['white'])  # tampo de mármore
        rect(im, X, base - 13, WW, 1, C['marble2'])
        for px_ in range(X + 4, X + WW - 10, 16):  # almofadas da frente, com friso dourado
            rect(im, px_, base - 10, 12, 7, C['dkw2']); rect(im, px_ + 1, base - 9, 10, 5, C['dkw'])
        rect(im, X, base - 2, WW, 2, C['dkw2'])
        rect(im, X + 8, base - 25, 14, 9, C['steel']); rect(im, X + 10, base - 23, 10, 4, C['ink'])  # máquina de bilhetes
        rect(im, X + 11, base - 22, 6, 1, C['note'])
        rect(im, X + 40, base - 26, 12, 10, C['gold3'])  # expositor de folhetos
        for k in range(3): rect(im, X + 41 + k*4, base - 25 + k, 3, 8 - k, C[('red', 'blue2', 'mapbg')[k]])
        rect(im, X + 70, base - 19, 5, 3, C['gold']); px(im, X + 72, base - 20, C['gold2'])  # campainha
    outlined(d)

def gift_shop(x0, y0, w):
    X, base, WW = x0*T + 2, (y0+1)*T - 2, w*T - 4
    cast(X + WW//2, base, WW//2, 2)
    def d(im):
        rect(im, X, base - 14, WW, 14, C['dkw']); rect(im, X, base - 14, WW, 2, C['dkw2'])
        rect(im, X + 2, base - 12, WW - 4, 9, C['acr'])  # montra de vidro
        for k in range(5): px(im, X + WW - 12 - k, base - 11 + k, C['white'])
        for i, c in enumerate(('red', 'blue2', 'gold', 'note', 'mat')):  # livros ao alto, por trás do vidro
            rect(im, X + 5 + i*3, base - 11, 2, 8, C[c])
        for k in range(3):  # canecas
            rect(im, X + 26 + k*7, base - 8, 4, 5, C['white']); px(im, X + 30 + k*7, base - 7, C['white'])
        # em cima do balcão: um busto pequeno, postais num expositor, um peluche de múmia
        rect(im, X + 4, base - 24, 3, 10, C['steel']); rect(im, X + 2, base - 24, 7, 1, C['steel'])
        for k in range(4): rect(im, X + 1 + (k % 2) * 5, base - 23 + (k // 2) * 4, 4, 3, C[('mapbg', 'blue2', 'red', 'note')[k]])
        s_ = Sculpt(); s_.ell(X + 30, base - 17, 5, 3, ('white', 'marble', 'marble2')); s_.ell(X + 30, base - 23, 3, 4, ('white', 'marble', 'marble2')); s_.draw(im)
        s_ = Sculpt(); s_.ell(X + 52, base - 18, 4, 4, ('mapbg', 'marble', 'marble2')); s_.ell(X + 52, base - 24, 3.5, 3, ('mapbg', 'marble', 'marble2')); s_.draw(im)
        for k in range(3): rect(im, X + 49, base - 25 + k*3, 7, 1, C['marble2'])  # ligaduras da múmia
        px(im, X + 51, base - 24, C['ink']); px(im, X + 53, base - 24, C['ink'])
        rect(im, X + 66, base - 21, 18, 7, C['gold3']); rect(im, X + 67, base - 20, 16, 5, C['mapbg'])  # livro de visitas aberto
        rect(im, X + 74, base - 20, 1, 5, C['marble2'])
    outlined(d)

ticket_desk(3, 4, 6)
gift_shop(21, 4, 6)


# ---------- os blocos 2x2: ficus, caixa de donativos, mapa do museu ----------
def ficus(x0, y0):
    cx, base = x0*T + 16, (y0+2)*T - 3
    cast(cx, base, 11, 3)
    s_ = Sculpt()
    s_.ell(cx, base - 6, 10, 7, ('gold2', 'gold', 'gold3'))  # vaso de latão
    s_.bone([(cx, base - 12), (cx - 2, base - 22), (cx + 1, base - 30)], 1.8, 1.2, ('wood2', 'wood', 'wood4'))
    for (fx, fy, rx, ry) in ((cx - 7, base - 26, 6, 5), (cx + 7, base - 28, 6, 5), (cx, base - 36, 7, 6),
                             (cx - 9, base - 34, 5, 4), (cx + 9, base - 37, 5, 4), (cx + 1, base - 44, 5, 4)):
        s_.ell(fx, fy, rx, ry, ('leaf2', 'leaf', 'leaf3'))
    outlined(s_.draw, 'ink')
    rect(objs, cx - 9, base - 12, 19, 1, C['gold3'])  # aro do vaso

def donation_box(x0, y0):
    cx, base = x0*T + 16, (y0+2)*T - 3
    cast(cx, base, 10, 3)
    def d(im):
        rect(im, cx - 6, base - 14, 13, 14, C['dkw']); rect(im, cx - 6, base - 14, 13, 2, C['dkw2'])  # pedestal
        rect(im, cx - 9, base - 34, 19, 20, C['acr'])  # caixa de acrílico
        rect(im, cx - 9, base - 34, 19, 2, C['acr2'])
        rect(im, cx - 3, base - 33, 7, 1, C['ink'])  # ranhura
        for k, (dx, dy, c) in enumerate(((-6, -16, 'note'), (-1, -17, 'coin'), (3, -16, 'note'), (-4, -19, 'coin'), (5, -18, 'coin'), (0, -21, 'note'))):
            rect(im, cx + dx, base + dy, 4 if c == 'note' else 2, 2, C[c])
        for k in range(6): px(im, cx + 6 - k, base - 32 + k, C['white'])
    outlined(d)
    rect(objs, cx - 5, base - 10, 11, 5, C['gold'])  # plaquinha de latão
    for k in range(3): px(objs, cx - 3 + k*3, base - 8, C['dkw2'])

ROOMS = {'Storage': (0, 1), 'Egypt': (1, 1), 'Natural History': (1, 2), 'Jewel Vault': (2, 0), 'Great Gallery': (2, 1), 'Rotunda': (2, 2),
         'Asian Art': (2, 3), 'Sculpture': (3, 1), 'Grand Hall': (3, 2), 'Greek': (3, 3), 'Lobby': (3, 4), 'Armory': (4, 1),
         'Modern Art': (4, 2), 'Loading Dock': (5, 2)}

def museum_map(x0, y0):
    """O mapa do museu num cavalete: as catorze salas, com um 'você está aqui' vermelho no Lobby."""
    cx, base = x0*T + 16, (y0+2)*T - 3
    cast(cx, base, 12, 3)
    def d(im):
        for lx in (cx - 9, cx + 8): rect(im, lx, base - 18, 2, 18, C['dkw2'])
        rect(im, cx - 14, base - 44, 29, 28, C['dkw']); rect(im, cx - 13, base - 43, 27, 26, C['mapbg'])
        for name, (rx, ry) in ROOMS.items():
            x, y = cx - 12 + rx*4, base - 41 + ry*4
            rect(im, x, y, 4, 4, C['paper3']); rect(im, x, y, 3, 3, C['blue2'] if name != 'Lobby' else C['gold'])
        px(im, cx - 12 + 3*4 + 1, base - 41 + 4*4 + 1, C['red'])
    outlined(d)

ficus(3, 12)
donation_box(10, 12)
museum_map(19, 11)


# ---------- parede sul: entrada principal e porta da segurança ----------
for x in range(14*T + 2, 17*T - 2):  # tapete de entrada, à frente das portas de vidro
    for y in range(15*T + 2, 16*T):
        px(L['Tapete'], x, y, C['mat'] if (x // 3 + y // 3) % 2 else C['mat2'])
for x0 in (14*T, 15*T + 8):  # duas portas de vidro, vistas de cima, com puxadores de latão
    rect(objs, x0 + 1, 16*T, 22, 3, C['ink']); rect(objs, x0 + 2, 16*T, 20, 2, C['acr'])
    px(objs, x0 + (20 if x0 == 14*T else 3), 16*T + 2, C['gold'])
rect(objs, 24*T + 1, 16*T, 14, 3, C['ink']); rect(objs, 24*T + 2, 16*T, 12, 2, C['dkw'])  # porta da segurança, de madeira
px(objs, 24*T + 12, 16*T + 2, C['gold'])
for x in range(24*T + 2, 25*T - 2):  # tapete cinzento de serviço
    for y in range(15*T + 4, 16*T):
        px(L['Tapete'], x, y, C['steel'] if (x + y) % 3 else C['stone3'])
# A sala de segurança tem a luz acesa: sai por baixo da porta e abre-se em leque no chão. É assim que se
# sabe qual é a porta dela (antes era um letreiro provisório desenhado por código).
BAYER = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)
for y in range(13*T + 8, 16*T):
    d = 16*T - y  # distância à porta
    half = 7 + d // 2
    for x in range(24*T + 8 - half, 24*T + 8 + half):
        v = 1.0 - d / 40 - abs(x - 24*T - 8) / (half + 6) * 0.6 + (BAYER[(y % 4) * 4 + x % 4] / 16 - 0.5) * 0.25
        a = 0 if v < 0.2 else 110 if v < 0.55 else 190
        if a:
            L['Tapete'].alpha_composite(Image.new('RGBA', (1, 1), (255, 214, 120, a)), (x, y))

TOPDOWN = True  # lógica top-down: objetos altos só bloqueiam na base e passa-se por trás deles; estrados bloqueiam inteiros
extra = mitre(L, 3, 4, 6, 1) + mitre(L, 21, 4, 6, 1) + mitre(L, 3, 13, 2, 1) + mitre(L, 10, 13, 2, 1) + mitre(L, 19, 12, 2, 1)
finish('lobby', 'CAM 14 · Lobby', L, g, extra, [(15, 15), (24, 15)], [(15, 0)])
