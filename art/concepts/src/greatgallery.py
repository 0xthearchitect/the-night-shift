"""The Great Gallery (CAM 04) as a room of its own, so room_into_test.py can bring it in like the others.
It's the gallery.py drawing (which isn't run again) copied as is; only the ropes move down.
Usage: python3 greatgallery.py art/concepts/src art/concepts/teste ."""
import sys
from pathlib import Path
exec((Path(sys.argv[1])/'room_common.py').read_text())
RX, RY = 2, 1
wall = '#'+'.'*28+'#'
N = '####....####......####....####'
door = '#'*14+'...'+'#'*13
rows = [door]*4 + [wall]*3 + ['.'*30]*3 + [wall]*3 + ['##'+'.'*26+'##', N, N, '#'*30]
g = grid(rows); L = layers()
floor_checker(L, g)
runner(L, mitre(L, 0, 7, 30, 3) + mitre(L, 14, 0, 3, 7))
for j in range(-18,19):
    for i in range(-18,19):
        d = abs(i)+abs(j)
        if d <= 18:
            k = 'gold3' if d >= 17 else 'red2' if d >= 14 else 'gold' if d >= 12 else 'red3' if d >= 7 else 'gold2' if d >= 5 else 'red2'
            px(L['Tapete'], 248+i, 136+j, C[k])
draw_walls(L, g, 3)
f, la, se, po, st, st2 = (ns[k] for k in ('frame','landscape','sea','portrait','still','still2'))
for args, fn in (((26,25,32,23),po),((72,24,68,24),la),((152,25,32,23),st),((304,25,32,23),st2),((348,24,68,24),se),((428,25,32,23),lambda *a: po(*a, dress='red2', hair='gold3'))):
    fn(*f(*args))
    x,y,w,h = args
    rect(L['Quadros'], x+w//2-3, y+h+1, 6, 1, C['gold2'])
for x in (63, 145, 340, 420):
    rect(L['Quadros'], x, 33, 3, 6, C['gold']); rect(L['Quadros'], x-1, 30, 5, 3, C['gold2']); rect(L['Quadros'], x, 28, 3, 2, C['white'])
S, A, B, M, BR = ns['statue'], ns['amphora'], ns['bust'], ns['MARBLE'], ns['BRONZE']
ns['rope'](72, 144, 80); ns['rope'](352, 408, 80)
bl = [(2,5),(26,5),(4,11),(25,11),(14,14)]
for b_ in bl: dais(b_[0], b_[1], 2, 2)
S(3*T, 7*T-6, BR); S(27*T, 7*T-6, M)
ns['column'](9*T+8, 6*T+15); ns['column'](21*T+8, 6*T+15)
A(5*T, 13*T-6); S(26*T, 13*T-6, BR)
ns['column'](9*T+8, 11*T+15); ns['column'](21*T+8, 11*T+15)
S(15*T, 16*T-6, M)
vitrine(5*T-6, 15*T+12, 44, ns['coins'], 26); vitrine(23*T-6, 15*T+12, 44, ns['crown'], 26)
ns['plant'](12*T+8, 15*T+14); ns['plant'](17*T+8, 15*T+14)
TOPDOWN = True  # top-down logic: tall objects only block at the base and you can walk behind them; platforms block entirely
extra = cells2(bl) + [(9,6),(21,6),(9,11),(21,11),(12,15),(17,15)]
extra += [(x,15) for x0 in (4,22) for x in range(x0,x0+4)]  # display cases: base only
extra += [(x,4) for x in range(4,9)] + [(x,4) for x in range(22,26)]  # rope barriers
PIECE_CELLS = [(7, 5), (23, 11)]  # Sad Clown No. 4 and Portrait of a Sneeze

extra = sorted(set(extra))
finish('greatgallery', 'CAM 04 · Great Gallery', L, g, extra, PIECE_CELLS, [(0, 8), (29, 8), (15, 0)])
