# itch.io cover, 630x500: the intro's museum at night under the title-screen logo, one line from the
# intro under it. Built at 315x250 and doubled at the very end, so it's one pixel size like the game.
# Usage: python3 tools/itch_cover.py  ->  build/itch/cover.png
import random
from pathlib import Path
from PIL import Image
from logo_dots import lit, span

ROOT = Path(__file__).resolve().parent.parent
G = ROOT / 'art/gallery_test'
OUT = ROOT / 'build/itch'
W, H = 315, 250
SKY = (12, 16, 24)  # the museum's sky at the very top, before its dither starts
GROUND = (27, 23, 31)  # the cutscene's band under the picture
STARS = [(170, 164, 138), (143, 138, 114), (111, 106, 88)]  # the museum's own stars
CREAM = (176, 171, 140)  # "a game by" on the splash
MUSEUM_Y = 74
LINE = 'Two thieves. One of them is you.'


def main():
    im = Image.new('RGB', (W, H), SKY)
    museum = Image.open(G / 'cutscenes/intro_museum.png').convert('RGB').crop((2, 0, 2 + W, 140))
    im.paste(museum, (0, MUSEUM_Y))
    im.paste(GROUND, (0, MUSEUM_Y + 140, W, H))

    logo = Image.open(G / 'logo_dots.png')
    lx, ly = (W - logo.width) // 2, 20
    rnd = random.Random(7)  # same sky every run
    for _ in range(30):
        x, y = rnd.randrange(W), rnd.randrange(2, MUSEUM_Y)
        if lx - 6 <= x < lx + logo.width + 6 and ly - 6 <= y < ly + logo.height + 6:
            continue
        im.putpixel((x, y), rnd.choice(STARS))
    im.paste(logo, (lx, ly), logo)

    xs, w = span(LINE, 1)
    tx, ty = (W - w) // 2, MUSEUM_Y + 140 + 13
    for c, x in zip(LINE, xs):
        if c != ' ':
            for gx, gy in lit(c):
                im.putpixel((tx + x + gx, ty + gy), CREAM)

    OUT.mkdir(parents=True, exist_ok=True)
    im.resize((W * 2, H * 2), Image.NEAREST).save(OUT / 'cover.png')
    print('build/itch/cover.png', (W * 2, H * 2))


if __name__ == '__main__':
    main()
