"""Shared bits for the room mock-ups (egypt.py, vault.py, ...). Each room execs it at the top.
Brings in the concepts.py tools, the object outline, the night filter and the reachability check."""
import sys
from pathlib import Path
SP = Path(sys.argv[1])
exec((SP/'concepts.py').read_text().split('# Run. gallery.py')[0])
OUT.mkdir(parents=True, exist_ok=True)
cast = ns['cast']
NIGHT_M = (0.46, 0.58, 0.50)  # the level's CanvasModulate colour


def outlined(draw, line='ink'):
    """Draws on a separate layer and outlines the silhouette at 1 px, like the other objects."""
    target = ns['objs']
    tmp = new()
    ns['objs'] = tmp
    draw(tmp)
    ns['objs'] = target
    p = tmp.load()
    edge = []
    for y in range(H):
        for x in range(W):
            if p[x, y][3] == 0 and any(0 <= x+dx < W and 0 <= y+dy < H and p[x+dx, y+dy][3] for dx, dy in ((1,0),(-1,0),(0,1),(0,-1))):
                edge.append((x, y))
    for q in edge: tmp.putpixel(q, C[line])
    target.alpha_composite(tmp)


def night(im, m=NIGHT_M, scan=.93):
    out = im.convert('RGBA').copy(); p = out.load()
    for y in range(out.height):
        for x in range(out.width):
            a = p[x, y]; k = scan if y % 2 == 0 else 1
            p[x, y] = (int(a[0]*m[0]*k), int(a[1]*m[1]*k), int(a[2]*m[2]*k), a[3])
    return out


def finish(name, label, L, g, extra, pieces, doors):
    """Checks every free floor tile can be reached from the doors, marks the pieces and saves the review images."""
    free = {(x, y) for y in range(17) for x in range(30) if g[y][x] != '#'} - set(extra)
    seen, st = {doors[0]}, [doors[0]]
    while st:
        x, y = st.pop()
        for n in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if n in free and n not in seen: seen.add(n); st.append(n)
    print('free floor', len(free), 'reachable', len(seen), 'doors', all(d in seen for d in doors),
          'pieces', [p in seen for p in pieces], 'unreachable', sorted(free - seen))
    for p in pieces:  # review images only: where the stealable pieces are
        rect(L['Personagens'], p[0]*T + 4, p[1]*T + 4, 8, 8, C['gold'])
    save(name, L, g, extra, label)
    night(compose(L).crop((0, 1, 480, 271))).resize((1440, 810), Image.NEAREST).save(OUT/f'{name}_noite_3x.png')
    compose(L).crop((0, 1, 480, 271)).resize((1440, 810), Image.NEAREST).save(OUT/f'{name}_3x.png')


def piece_pngs(specs):
    """Art for the stealable pieces, on the same plinth as the Great Gallery ones: {file: (grid, palette, outline)}."""
    for file, (grid_, pal, line) in specs.items():
        L2 = layers()
        top = ns['pedestal'](16, 46, 8, 18)
        rows_ = grid_.split()
        outlined(lambda im: sprite(im, grid_, 16 - len(rows_[0])//2, top - len(rows_), pal), line)
        im = L2['Objetos'].crop((0, 0, 32, 48)); im = im.crop((0, im.getbbox()[1], 32, 48))
        im.save(REPO/f'art/gallery_test/{file}.png')
        im.resize((im.width*6, im.height*6), Image.NEAREST).save(OUT/f'{file}_6x.png')


def lighten(keys, floor):
    """Lightens the floor colours until the thief has 2:1 contrast at night, like the vault checkerboard and the slate."""
    def lum_(c):
        f = lambda v: (v/255/12.92) if v/255 <= .03928 else ((v/255+.055)/1.055)**2.4
        return .2126*f(c[0]) + .7152*f(c[1]) + .0722*f(c[2])
    def avg_(im, box):
        p = [q for q in im.crop(box).get_flattened_data() if q[3] > 200]
        return tuple(sum(q[i] for q in p)//len(p) for i in range(3))
    dim = lambda c: [c[i]*NIGHT_M[i] for i in range(3)]
    thief = dim(avg_(THIEF, (4, 3, 12, 13)))
    base, f = {k: C[k] for k in keys}, 1.0
    while True:
        C.update({k: tuple(min(255, int(v[i]*f)) for i in range(3)) + (255,) for k, v in base.items()})
        L0 = layers(); floor(L0, PERIM); fl = dim(avg_(L0['Chao'], (64, 64, 256, 128)))
        a, b = lum_(thief), lum_(fl)
        if (max(a, b)+.05)/(min(a, b)+.05) >= 2.0 or f > 4: break
        f += .05
    print('piso aclarado', round(f, 2))


# Sculpture and platforms, shared since the Natural History room.
import math
class Sculpt:
    """Merges organic shapes into one animal; each shape brings its own ramp (light, mid, shadow)."""
    def __init__(self): self.p = {}
    def ell(self, cx, cy, rx, ry, ramp, light=.45):
        for y in range(int(cy-ry)-1, int(cy+ry)+2):
            for x in range(int(cx-rx)-1, int(cx+rx)+2):
                u, v = (x-cx)/rx, (y-cy)/ry
                if u*u + v*v <= 1:
                    l = u*.55 + v*.85
                    self.p[(x, y)] = ramp[0] if l < -light else ramp[2] if l > light else ramp[1]
    def bone(self, pts, r0, r1, ramp):
        """Thick stroke along a polyline, radius r0 to r1: bones, legs, trunks."""
        seg = list(zip(pts, pts[1:])); total = sum(math.dist(a, b) for a, b in seg) or 1; done = 0
        for a, b in seg:
            n = max(1, int(math.dist(a, b) * 2))
            for k in range(n + 1):
                t = (done + math.dist(a, b) * k / n) / total
                r = r0 + (r1 - r0) * t
                self.ell(a[0] + (b[0]-a[0])*k/n, a[1] + (b[1]-a[1])*k/n, max(r, .6), max(r, .6), ramp)
            done += math.dist(a, b)
    def hole(self, cx, cy, rx, ry):
        for y in range(int(cy-ry)-1, int(cy+ry)+2):
            for x in range(int(cx-rx)-1, int(cx+rx)+2):
                if ((x-cx)/rx)**2 + ((y-cy)/ry)**2 <= 1: self.p.pop((x, y), None)
    def dot(self, x, y, c): self.p[(x, y)] = c
    def draw(self, im):
        for (x, y), c in self.p.items(): px(im, x, y, C[c])


def on_dais(x0, y0, w, h):
    """Platform centre and the feet line: halfway across the top, never on the front edge."""
    return x0*T + w*T//2, y0*T + round((h*T - 6) * .65)

def contact(cx, y, rw, rh):
    """Shadow on the platform top (the normal shadow goes under it): darkens what's there in a checker pattern."""
    o = ns['objs']
    for j in range(-rh, rh+1):
        for i in range(-rw, rw+1):
            q = (cx+i, y+j)
            if (i/rw)**2 + (j/rh)**2 <= 1 and 0 <= q[0] < W and 0 <= q[1] < H and (i+j) % 2 == 0:
                c = o.getpixel(q)
                if c[3]: o.putpixel(q, (int(c[0]*.82), int(c[1]*.82), int(c[2]*.84), c[3]))
