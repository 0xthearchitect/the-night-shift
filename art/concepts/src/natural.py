"""Maqueta da Natural History (CAM 07) no estilo aprovado da Great Gallery. Nada aqui toca no jogo.
Uso: python3 natural.py art/concepts/src art/concepts/teste .
Forma do jogo: portas a norte (colunas 14-16) e a este (linhas 7-9). Os blocos do jogo passam a ser: o estrado comprido
de cima, um esqueleto de dinossauro; o de baixo, um mamute; a coluna, um mocho numa redoma; a peça estreita, uma girafa.
Chão aprovado: parquet."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())

# Parede verde-musgo do tema aprovado, passadeira verde; osso, pelo e penas como materiais da sala.
theme(THEMES['natural'][0])
C.update(black=hx('2a2c3a'), dress=hx('44485c'), bone=hx('ece0c4'), bone2=hx('c8b894'), bone3=hx('8e7c5a'), bonek=hx('4a3e2a'),
         fur=hx('8a5430'), fur2=hx('a86c3e'), fur3=hx('5e361e'), furk=hx('2e1a10'), ivory=hx('f4ecd4'), ivory2=hx('c8bc9c'),
         gir=hx('e8b860'), gir2=hx('9a5a2a'), gir3=hx('c08a40'), owl=hx('a08060'), owl2=hx('d4c098'), owl3=hx('6a5038'),
         amm=hx('c8a878'), amm2=hx('9a7a4e'), amm3=hx('e8d4a8'), egg=hx('eae2cc'), egg2=hx('c4b898'), egg3=hx('7a8a6a'),
         met=hx('7a7074'), met2=hx('a89ea0'), met3=hx('2a2628'), glow=hx('f0a040'), cush=hx('b03040'), cush2=hx('7a2030'))

rows = ['#'*14+'...'+'#'*13]*4 + ['#'+'.'*28+'#']*3 + ['#'+'.'*29]*3 + ['#'+'.'*28+'#']*6 + ['#'*30]
g = grid(rows); L = layers()
f_parquet(L, g)
runner(L, mitre(L, 14, 0, 3, 7) + mitre(L, 14, 7, 16, 3))  # da porta norte ao centro e daí à porta este
draw_walls(L, g, 3)
objs, art = L['Objetos'], L['Quadros']


def line(im, x0, y0, x1, y1, c, w=1):
    n = max(abs(x1-x0), abs(y1-y0), 1)
    for k in range(n+1):
        rect(im, round(x0 + (x1-x0)*k/n), round(y0 + (y1-y0)*k/n), w, w, c)


# ---------- parede norte: caixas de borboletas, troféu de veado, candeeiros ----------
def butterflies(x, y, w=26, h=20):
    rect(art, x, y, w, h, C['wood4']); rect(art, x+1, y+1, w-2, h-2, C['wood2']); rect(art, x+3, y+3, w-6, h-6, C['lace'])
    for k, (dx, dy, c) in enumerate(((6, 6, 'sky'), (15, 5, 'fruit2'), (8, 12, 'gold'), (18, 12, 'leaf3'))):
        if dx > w-8: continue
        X, Y = x+dx, y+dy
        rect(art, X-2, Y-1, 2, 2, C[c]); rect(art, X+1, Y-1, 2, 2, C[c])
        px(art, X-2, Y+1, C[c]); px(art, X+2, Y+1, C[c]); rect(art, X, Y-2, 1, 4, C['ink'])
    for j in range(h-6): px(art, x+w-5-j*0, y+3+j, C['glass2']) if j % 3 == 0 else None

def antlers(cx, y):
    """Cabeça de veado numa placa de madeira."""
    for j in range(16):
        hw = 8 if j < 12 else 8 - (j - 11) * 2
        rect(art, cx-hw, y+j, hw*2, 1, C['wood2'] if j < 2 else C['wood'])
    rect(art, cx-3, y+2, 6, 12, C['fur2']); rect(art, cx+1, y+2, 2, 12, C['fur'])
    rect(art, cx-2, y+12, 4, 3, C['fur3']); px(art, cx-1, y+13, C['ink'])
    px(art, cx-2, y+5, C['ink']); px(art, cx+1, y+5, C['ink'])
    for s in (-1, 1):
        line(art, cx + s*3, y+2, cx + s*12, y-8, C['ivory2'])
        for t in (4, 8): line(art, cx + s*(3 + t), y+2 - t*10//9, cx + s*(3 + t), y-6 - t//2, C['ivory2'])
        rect(art, cx + s*4 - (1 if s < 0 else 0), y+1, 2, 2, C['fur'])

butterflies(186, 26); butterflies(424, 26)
antlers(312, 34)
for x in (280, 392):  # candeeiros de parede, iguais aos da Great Gallery
    rect(art, x, 33, 3, 6, C['gold']); rect(art, x-1, 30, 5, 3, C['gold2']); rect(art, x, 28, 3, 2, C['white'])


# ---------- rampas dos materiais (a Sculpt está no room_common) ----------
BONE, BONE_FAR = ('ivory', 'bone', 'bone2'), ('bone', 'bone2', 'bone3')
FUR, FUR_FAR, IVORY = ('fur2', 'fur', 'fur3'), ('fur', 'fur3', 'furk'), ('ivory', 'ivory', 'ivory2')


# ---------- esqueleto de T-rex, montado em varões, no estrado comprido ----------
def trex(x0, y0, w, h):
    cx, base = on_dais(x0, y0, w, h)
    X = cx - 62  # o esqueleto vai de X a X+124: centrado no estrado
    contact(X+76, base, 16, 3); contact(X+56, base, 4, 1); contact(X+104, base, 4, 1)
    s_ = Sculpt()
    s_.bone([(X+82, base-44), (X+80, base-26), (X+87, base-10), (X+84, base-2), (X+79, base-1)], 3.2, 1.6, BONE_FAR)  # perna de lá
    for i, x in enumerate(range(X+40, X+72, 4)):  # costelas a curvar para trás, e as gastrálias
        top = base - 44 - (2 if 48 < x - X < 64 else 0)
        s_.bone([(x, top), (x - 3, top + 9), (x - 1, base - 28 + abs(i - 4))], 1.1, .8, BONE_FAR if i % 2 else BONE)
    s_.bone([(X+40, base-30), (X+70, base-27)], .9, .9, BONE_FAR)
    s_.bone([(X+124, base-30), (X+112, base-38), (X+96, base-45), (X+78, base-47), (X+58, base-48), (X+44, base-45),
             (X+36, base-47), (X+30, base-52)], .9, 2.6, BONE)  # cauda, dorso e pescoço em S
    for x in range(X+40, X+110, 4):  # espinhas das vértebras
        t = min(1, max(0, (x - X - 78) / 46))
        y = base - 49 + int(2 * (1 - abs(x - X - 60) / 30)) if x < X+78 else base - 47 + int(17 * t * t)
        s_.dot(x, y - 3, 'ivory'); s_.dot(x, y - 4, 'bone')
    s_.bone([(X+40, base-34), (X+37, base-29), (X+34, base-28)], 1.2, .8, BONE)  # bracinhos
    s_.ell(X+79, base-46, 9, 5, BONE)  # bacia
    s_.bone([(X+76, base-42), (X+70, base-28)], 2, 1.6, BONE); s_.ell(X+70, base-27, 4, 2, BONE)
    s_.bone([(X+76, base-44), (X+72, base-26), (X+79, base-10), (X+75, base-2), (X+67, base-1)], 4, 1.6, BONE)  # perna de cá
    s_.ell(X+72, base-26, 3.5, 3, BONE)  # joelho
    s_.ell(X+16, base-53, 13, 6, BONE); s_.ell(X+25, base-55, 7, 7, BONE)  # crânio
    s_.bone([(X+4, base-45), (X+16, base-44), (X+28, base-47)], 2.2, 2.8, BONE)  # mandíbula
    for x in range(X+3, X+28):  # boca entreaberta
        for y in range(base-49, base-47): s_.p.pop((x, y), None)
    s_.hole(X+24, base-56, 2.2, 2.4); s_.hole(X+14, base-53, 4, 2); s_.hole(X+21, base-45, 2.5, 1)
    for x in range(X+4, X+24, 3):  # dentes
        s_.dot(x, base-49, 'ivory'); s_.dot(x, base-48, 'ivory'); s_.dot(x+1, base-46, 'ivory')
    def d(im):
        for xx, top in ((X+56, base-40), (X+104, base-38)):  # varões de aço da montagem
            rect(im, xx, top, 1, base - top, C['stone2']); rect(im, xx-2, base-2, 5, 2, C['stone3'])
        s_.draw(im)
    outlined(d, 'bonek')

def dino_sign(x, y):
    rect(objs, x, y, 14, 5, C['gold3']); rect(objs, x+1, y+1, 12, 3, C['lace'])
    for k in range(4): px(objs, x+2 + k*3, y+2, C['ink'])

dais(3, 4, 8, 2)
trex(3, 4, 8, 2)
dino_sign(5*T, 6*T - 5)


# ---------- coluna a nordeste: mocho embalsamado numa redoma; urso a andar ao canto ----------
def owl_jar(x0, y0):
    cx, base = x0*T + 8, (y0+1)*T - 1
    top = ns['pedestal'](cx, base, 7, 12)
    def dome(im):
        for j in range(20):
            hw = max(2, min(8, round(max(0, 64 - (19 - j) ** 2 / 5) ** .5))) if j < 19 else 8
            for i in range(-hw, hw+1):
                px(im, cx+i, top-20+j, C['glass'] if (i + j) % 5 else C['glass2'])
    outlined(dome, 'stone3')
    sprite(objs, """
..k....k..
.kOk..kOk.
.kOOOOOOk.
kOWkOOkWOk
kOWWOOWWOk
kOOOyyOOOk
.kOoOOoOk.
.kOOoOOOk.
.kOOOoOOk.
..kOOOOk..
..ykkkky..""", cx-5, top-11, dict(k='owl3', O='owl', W='owl2', o='owl3', y='gold'))
    rect(objs, cx-9, top-1, 19, 2, C['wood'])
    for j in range(3, 12): px(objs, cx - 5 + j // 3, top - 18 + j, C['white'])

def bear(x0, y0, w, h):
    """Urso-pardo a andar, de lado, com a bossa dos ombros. Centrado no estrado pela largura medida do desenho."""
    mid, base = on_dais(x0, y0, w, h)
    def build(cx):
        s_ = Sculpt()
        s_.bone([(cx-10, base-12), (cx-11, base-2)], 3.6, 3.2, FUR_FAR); s_.bone([(cx+10, base-12), (cx+11, base-2)], 3.6, 3.2, FUR_FAR)
        s_.ell(cx+1, base-15, 14, 8.5, FUR); s_.ell(cx+9, base-15, 7.5, 8, FUR); s_.ell(cx-6, base-18, 9, 8.5, FUR)
        s_.bone([(cx-7, base-12), (cx-8, base-2)], 4.2, 3.6, FUR); s_.bone([(cx+7, base-11), (cx+8, base-2)], 4.2, 3.6, FUR)
        s_.ell(cx-17, base-17, 6.5, 5.5, FUR); s_.ell(cx-23, base-14, 4.5, 3, ('gir3', 'fur2', 'fur'))
        s_.ell(cx-14, base-22, 2.2, 2.2, FUR_FAR); s_.ell(cx-19, base-22, 2.2, 2.2, FUR)
        return s_
    xs = [x for x, _ in build(0).p]
    cx = round(x0*T + (w*T - 1) / 2 - (min(xs) + max(xs)) / 2)  # o meio do urso, de focinho a rabo, no meio do estrado
    s_ = build(cx)
    xs = [x for x, _ in s_.p]
    print('urso', min(xs) - 1, max(xs) + 1, 'estrado', x0*T, x0*T + w*T - 1)
    contact(mid, base, 17, 3)
    outlined(s_.draw, 'furk')
    px(objs, cx-27, base-15, C['furk']); px(objs, cx-26, base-15, C['furk'])  # focinho
    px(objs, cx-19, base-19, C['furk'])  # olho
    for lx in (cx-11, cx+5):  # garras
        for k in range(3): px(objs, lx + k*2, base-1, C['ivory'])

dais(25, 4, 3, 2, 'wood')
bear(25, 4, 3, 2)
owl_jar(22, 4)


# ---------- sudoeste: pinguins na peça estreita, amonite num plinto ----------
EMPEROR = """
....kkkk....
...kbBBBk...
..kbBBBBBk..
..kBeBBeBk..
.kYBBooBBYk.
.kYYBooBYYk.
.kBYWWWWYBk.
kbBWWWWWWBBk
kbWWWWWWWWBk
kbWWWWWWWwBk
kbWWWWWWWwBk
kbWWWWWWwwBk
.kBWWWWWwwBk
.kBWWWWwwBk.
..kBWWwwBk..
..kookkook.."""
CHICK = """
..kkkk..
.kBBBBk.
kBWWWWBk
kWkWWkWk
kWWooWWk
.kGggGk.
kGggggGk
kGgggggk
kgggggGk
.kggggk.
.kokkok."""
def penguins(x0, y0, h):
    """Família de pinguins-imperadores num bloco de gelo, em fila: dois adultos e uma cria."""
    X, Y = x0*T, y0*T
    HH = h*T
    cast(X+8, Y+HH-1, 10, 3)
    rect(objs, X, Y, T, HH, C['ink'])  # bloco de gelo baixo, com tampo e face da frente, como um estrado
    rect(objs, X+1, Y+1, T-2, HH-7, C['glass2']); rect(objs, X+1, Y+1, T-2, 1, C['white']); rect(objs, X+1, Y+1, 1, HH-7, C['white'])
    rect(objs, X+1, Y+HH-6, T-2, 3, C['glass']); rect(objs, X+1, Y+HH-3, T-2, 2, C['sky2'])
    for j in range(4, HH-10, 9): px(objs, X+4 + (j % 5), Y+j, C['glass'])
    pal = dict(k='ink', B='black', b='dress', W='white', w='lace', Y='gold2', o='fruit2', e='glass2', G='marble2', g='marble')
    for dx, base, grid_ in ((0, Y+12, EMPEROR), (0, Y+26, EMPEROR), (0, Y+38, CHICK)):  # pés no tampo, de trás para a frente
        rows_ = grid_.split()
        sprite(objs, grid_, X + 8 + dx - len(rows_[0])//2, base - len(rows_), pal)

def ammonite(x0, y0):
    """Amonite fóssil enorme, ao alto num suporte: concha clara, espiral escura e costelas."""
    cx, base = (x0+1)*T, (y0+2)*T - 6
    cast(cx, base, 12, 3)
    rect(objs, cx-12, base-5, 24, 5, C['stone']); rect(objs, cx-12, base-5, 24, 1, C['stone2'])
    cy, R, turns = base - 20, 14, 3
    spiral = lambda th: R * th / (2*math.pi*turns)
    def d(im):
        for y in range(-R, R+1):
            for x in range(-R, R+1):
                if x*x + y*y <= R*R: px(im, cx+x, cy+y, C['amm3'] if x + y < -9 else C['amm2'] if x + y > 11 else C['amm'])
        th = .6
        while th < 2*math.pi*turns:  # costelas entre voltas
            r0, r1 = spiral(th), spiral(th) + R/turns
            if int(th / .45) % 2 == 0 and r1 <= R:
                for k in range(int(r0)+1, int(r1)):
                    px(im, cx + round(k*math.cos(th)), cy + round(k*math.sin(th)), C['amm2'])
            th += .45
        th = 0
        while th < 2*math.pi*turns:  # a espiral
            r = spiral(th)
            px(im, cx + round(r*math.cos(th)), cy + round(r*math.sin(th)), C['bonek'])
            th += .02
        rect(im, cx-2, base-6, 4, 2, C['stone2'])
    outlined(d, 'bonek')

ammonite(9, 12)
penguins(5, 12, 3)
ns['plant'](1*T + 10, 15*T + 14); ns['plant'](12*T + 8, 15*T + 14)


# ---------- sudeste: mamute no estrado grande, de presas ao alto ----------
def mammoth(x0, y0, w, h):
    """Mamute-lanoso de lado: cúpula da cabeça, bossa nos ombros, dorso a descer, franja de pelo comprido."""
    X = x0*T
    cx, base = on_dais(x0, y0, w, h)
    cx += 12  # o mamute vai da presa (cx-63) à cauda (cx+38): centrado no estrado
    contact(cx-2, base, 34, 4)
    cast(cx, base, 40, 4)
    s_ = Sculpt()
    s_.bone([(cx-14, base-24), (cx-12, base-3)], 5.5, 5, FUR_FAR); s_.bone([(cx+20, base-22), (cx+22, base-3)], 5.5, 5, FUR_FAR)
    s_.bone([(cx-33, base-27), (cx-45, base-20), (cx-55, base-22), (cx-58, base-30)], 2.4, 1.4, ('ivory2', 'ivory2', 'bone3'))  # presa de lá
    s_.ell(cx+6, base-30, 30, 16, FUR); s_.ell(cx+22, base-29, 13, 13, FUR); s_.ell(cx-12, base-37, 17, 14, FUR)
    s_.ell(cx-29, base-41, 11.5, 14, FUR)  # cabeça em cúpula
    s_.ell(cx-21, base-41, 4, 6, FUR_FAR)  # orelha pequena
    s_.bone([(cx-37, base-36), (cx-42, base-24), (cx-42, base-12), (cx-38, base-6), (cx-34, base-8)], 5, 2, FUR)  # tromba
    s_.bone([(cx-20, base-24), (cx-21, base-3)], 6.5, 6, FUR); s_.bone([(cx+14, base-22), (cx+15, base-3)], 6.5, 6, FUR)
    s_.bone([(cx-35, base-28), (cx-46, base-19), (cx-58, base-20), (cx-63, base-29)], 3, 1.6, IVORY)  # presa de cá
    s_.bone([(cx+33, base-36), (cx+37, base-24)], 1.6, 1.2, FUR_FAR)  # cauda
    for x in range(cx-26, cx+34):  # franja de pelo comprido a cair da barriga
        ys = [y for (xx, y) in s_.p if xx == x]
        if not ys: continue
        bottom = max(y for y in ys if y < base - 10) if any(y < base - 10 for y in ys) else None
        if bottom is None: continue
        for k in range(1, 3 + (x * 7) % 5):
            if (x, bottom + k) not in s_.p: s_.dot(x, bottom + k, 'fur' if k < 3 else 'fur3')
    for (x, y), c in list(s_.p.items()):  # madeixas: riscos verticais no pelo
        if c == 'fur' and x % 4 == 0 and (y // 3) % 2 == 0 and y > base - 46: s_.p[(x, y)] = 'fur3'
    def d(im):
        s_.draw(im)
    outlined(d, 'furk')
    px(objs, cx-35, base-45, C['furk']); px(objs, cx-34, base-45, C['ivory'])  # olho
    for lx in (cx-26, cx+9):  # unhas
        for k in range(3): px(objs, lx + k*4, base-1, C['ivory'])

dais(19, 11, 8, 3)
mammoth(19, 11, 8, 3)

TOPDOWN = True  # lógica top-down: objetos altos só bloqueiam na base e passa-se por trás deles; estrados bloqueiam inteiros
extra = mitre(L, 3, 4, 8, 2) + mitre(L, 19, 11, 8, 3) + [(22, 4)] + mitre(L, 25, 4, 3, 2) + [(5, 12), (5, 13), (5, 14)]
extra += mitre(L, 9, 13, 2, 1) + [(1, 15), (12, 15)]
pieces = [(13, 6), (17, 10)]  # Dodo Egg e Meteorite (Small), onde estão no jogo
finish('natural', 'CAM 07 · Natural History', L, g, extra, pieces, [(15, 0), (29, 8)])

# ---------- peças roubáveis ----------
# O último ovo de dodó: grande, sarapintado, num ninho de palha.
DODO_EGG = """
.....WWEE.....
....WWEEEE....
...WEEsEEEe...
...WEEEEsEe...
..WEsEEEEEEe..
..WEEEEEsEEe..
..WEEsEEEEee..
..EEEEEEEsee..
...EEEEEEee...
.nNnNNNNNNnNn.
nNNnNnNNnNnNNn
.nnNnnNnnNnnn."""
# Meteorito (pequeno): uma pedrinha minúscula, ainda a brilhar, numa almofada enorme.
METEORITE = """
......MM......
.....MmMd.....
.....mgmd.....
......dd......
..VVVVVVVVVV..
.VvVVVVVVVVVV.
GVVVVVVVVVVVVG
.vvvvvvvvvvvv."""
PIECES = {'DodoEgg': 'piece_dodo_egg', 'Meteorite': 'piece_meteorite'}
piece_pngs({'piece_dodo_egg': (DODO_EGG, dict(k='bonek', W='ivory', E='egg', e='egg2', s='egg3', n='gold3', N='gold'), 'bonek'),
            'piece_meteorite': (METEORITE, dict(k='met3', M='met2', m='met', d='met3', g='glow', V='cush', v='cush2', G='gold2'), 'ink')})
