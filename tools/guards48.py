#!/usr/bin/env python3
"""Builds art/guards/<name>.pxo: a different guard per name, on the guard_anim48.py skeleton.

The uniform colour says the role (blue balanced, yellow runner, purple inspector, green doorman;
orange is only for the thief); the silhouette, face, prop and habit say who it is.
Overwrites the .pxo files, so don't run it after touching them up by hand.

Then: for f in art/guards/*.pxo; do python3 tools/pxo_sheet.py $f art/gallery_test/guards/$(basename $f .pxo).png; done
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).parent))
import guard_anim48 as rig
from characters import REPO, hx
from thief_anim48 import PAL, SIZE

BASE_PAL = dict(PAL)
NATURAL_SHOE = str.maketrans('', '')  # sneakers keep the drawing's colours
BLUE, PURPLE, GREEN, YELLOW = ('c3d6f5', '93aee0', '6683c2'), ('b79be0', '8d6fc2', '654a9a'), ('4fa58c', '2f7f6b', '1f5c50'), ('fff07a', 'f0cc2e', 'c0961a')
SKINS = dict(pale=('f7dfca', 'ecc6aa', 'c9a083', 'a87d62'), tan=('e8bb90', 'd19e72', 'aa7a54', '875b3c'),
             olive=('dcae82', 'c29060', 'a06f48', '7f5435'), brown=('c98a5e', 'a86d45', '86502f', '673a20'),
             dark=('946042', '74492d', '5a341f', '432514'))


def colors(shirt=None, skin=None, **rest):
    out = dict(rest)
    if shirt:
        out.update(zip('123', shirt))
    if skin:
        out.update(zip('zsST', SKINS[skin]))
    return out


MUG = """
gggg.
ccccc
cccCc
cCCC."""
CANE = """
.xxx
x..g
...g
...g
...g
...g
...g
...g
...g
...g
...g
...g
...g
...g"""
LENS = """
.yyyy.
yBBBwY
yBBBBY
yBBBBY
yBBbbY
.YYYY.
...gg.
...gg.
...gg."""
BOARD = """
..yyy..
xxxxxxx
xcccccx
xcEEEcx
xcccccx
xcEEEcx
xcccccx
xxxxxxx"""
SEAM_NARROW = """
............
............
333333333333"""
THERMOS = """
.HH.
kkkk
HHHA
HHAA
vHAA
HHAA
HHAA
.AA."""

ROSTER = {
    'frank': {},

    # Balanced. Coffee never leaves her hand, she drinks while doing the round.
    'marge': dict(
        pal=colors(BLUE, Z='d0663a', t='a84a2b', **{'0': '7d3420', '9': '2a3260'}, p='eda08a', u='b0383c'),
        W=[9, 13, 15, 16, 16, 16, 15, 14, 14], WS=[7, 10, 12, 13, 14, 14, 14, 13, 12], sh=8, hip=3, hips=7, feet=3,
        prop=(MUG, -2, -6), far=(-9, 8), free=(-9, 8),
        idle=dict(front=[(8, {}), (3, dict(free=(-3, 2), eyes='shut')), (6, {}), (3, dict(free=(-9, 8), eyes='fwd')), (4, {})],
                  back=[(8, {}), (3, dict(free=(-3, 2), behind=True)), (6, {}), (3, dict(free=(-9, 8), behind=False)), (4, {})],
                  side=[(8, {}), (3, dict(far=(10, 0), eyes='shut')), (6, {}), (3, dict(far=(-9, 8), eyes='fwd')), (4, {})]),
        head=dict(down="""
......kkkkkk......
.....kNNNNnnk.....
....kNNiyNnnnk....
..kkkkkkkkkkkkkk..
..kZZkZZZZttkZtk..
.kZZZZZZZZttttt0k.
kZZZZZZZZttttt000k
kZZZZtttttt000000k
kZZtZZttt000000t0k
kZtZZZZtt0000t000k
kZZkShhSSSShhSkt0k
kZZkzssssssssSkt0k
kZZkzssssssssSkt0k
kZtkzpssSSsspSk0tk
.kZkzssssssssSk0k.
.kZkzssuuuussSk0k.
..kkkSSSSSSSSkkk..
.....kkkkkkkk.....""", up="""
......kkkkkk......
.....kNNNNnnk.....
....kNNNNNnnnk....
..kkkkkkkkkkkkkk..
..kZZkZZZZttkZtk..
.kZZZZZZZZttttt0k.
kZZZZZZZZttttt000k
kZZZZtZZZtttt0t00k
kZZtZZZttZtt00t00k
kZZZZtZZZtt0t0000k
kZZtZZZttZtt00t00k
kZZZZtZZZtt0t0000k
kZtZZZttZtt00t000k
.kZZtZZZtt0t000tk.
.kZtZZttZt00t000k.
..kkZZtZZtt00kkk..
....kkkkkkkkkk....""", side="""
.......kkkkkk......
......kNNNNnnk.....
.....kNNNNiynnk....
...kkkkkkkkkkkkkk..
..kZZkZZZZZttkttk..
.kZZZZZZZZZtttttk..
kZZZZZZZZZtttt000k.
kZZZZZtttttt00000k.
kZZtZZZtt00000k000k
kZtZZZtt000kkkkkkk.
kZZZtZt0kSSSShhSk..
kZZtZZt0kszzzzzzSk.
kZZZtZt0kszzzzzzzk.
kZtZZZ0tkszpzzzzzzk
.kZZtZ0tkszzzzzzzk.
.kZtZt00kszzuuuzk..
..kkkkkkkSszzzzSk..
.........kkkkkkk...""")),

    # Balanced. A month from retirement: stooped, with a cane, yawning.
    'walt': dict(
        pal=colors(('b8c6da', '8e9fbc', '66779a'), 'pale', Z='5d6a8c', t='47526f', **{'0': '353e57', '9': '20263a', '8': 'eeeae0'},
                   y='a58f52', i='c9b878', Y='7f6d3d', h='eeeae0', q='b7b2a4', j='5b4a3c', J='453828', W='2f2519', K='2f2519'),
        W=[8, 11, 13, 14, 14, 14, 14, 13, 13], WS=[8, 11, 12, 13, 13, 13, 13, 12, 11], lean=2, jump=.35, stride=.7, breath=24,
        shoe=NATURAL_SHOE, eyes={**rig.EYES, 'fwd': 'SSS wew', 'left': 'SSS eww', 'right': 'SSS wwe'},
        prop=(CANE, -4, -3), raised=(CANE, -4, -12), far=(-5, 10), swing=.25,
        idle=dict(front=[(10, {}), (3, dict(eyes='shut', mouth=True, hy=-1)), (6, {}), (3, dict(eyes='fwd', mouth=False, hy=0)), (2, {})],
                  side=[(10, {}), (3, dict(eyes='shut', mouth=True, hy=-1)), (6, {}), (3, dict(eyes='fwd', mouth=False, hy=0)), (2, {})]),
        head=dict(down="""
....kkkkkkkk....
..kkZZZZZtttkk..
.kZZZZiyZZttt0k.
.kZZZZyYZttt00k.
.kZZZZZZttt000k.
.kyYyYyYyYyYYYk.
.k999999999999k.
kk999999999999kk
kShhhhSSSShhhhSk
kSzsssssssssssSk
.kzssssssssssSk.
.kzSsssSSsssSSk.
.k8888sSSs8888k.
.k888888888888k.
..kqq8888888qk..
...kkkkkkkkkk...""", up="""
....kkkkkkkk....
..kkZZZZZtttkk..
.kZZZZZZZttt0k..
.kZZZZZZttt000k.
.kZZZZZttt0000k.
.kYYYYYYYYYYYYk.
.k000000000000k.
.khhhhhhhhhqqqk.
SkhhhhhhhhqqqqkS
SkqhqhhqhqqSqqkT
.ksqssqssqSSSSk.
..kssssssSSSTk..
..kssssssSSSTk..
...kSSSSSSSTk...
....kkkkkkkk....""", side="""
....kkkkkkkk.....
..kkZZZZZZttkk...
.kZZZZZZZiyttt0k.
.kZZZZZZZyYtt00k.
.kZZZZZZttt0000k.
.kYyYyYyYyYyYYk..
.k9999999999999k.
.k8S99999999999kk
.k88SSSSShhhhhSk.
.kSSSszzzzzzzzk..
kSTSSszzzzzzzzzk.
kSTSszzzzzzzsssk.
.kSszzz88888888k.
..kSszz88888888k.
...kSszqq8888qk..
....kkkkkkkkkk...""")),

    # Balanced. Pearl necklaces over the uniform, always spotless.
    'pearl': dict(
        pal=colors(('7f96c9', '5d76ad', '415a8c'), 'dark', Z='3b3440', t='2a2530', **{'0': '1c1922', '9': '1f2b55', 'M': 'f5f1e6', 'm': 'bfbab0'},
                   h='1c1922', a='7a2f3f', u='b5475a'),
        W=[8, 11, 13, 13, 13, 12, 12, 11, 11], WS=[6, 9, 10, 11, 11, 10, 10, 10, 9], sh=7, hip=2, hips=6, feet=3, rise=1,
        deco=dict(down="""
....MmMmMm....
000.mM..Mm.000
.....MmMm.....
..yi......333.
..Yy..........""", ddown="""
......MmMmM..
000...mM.Mm00
.......MmM...
..yi.........
..Yy.........""", dup=SEAM_NARROW, up=SEAM_NARROW, side="""
..........
...0000...
......MmM.
........yi
........Yy
..........
..........
AA........
AA........"""),
        idle=dict(front=[(9, {}), (3, dict(free=(-4, 3))), (3, dict(free=(-3, 2))), (3, dict(free=(-4, 3))), (3, dict(free=(-9, 10))), (3, {})],
                  back=[(9, {}), (3, dict(free=(-4, 3), behind=True)), (3, dict(free=(-3, 2))), (3, dict(free=(-4, 3))), (3, dict(free=(-9, 10), behind=False)), (3, {})]),
        head=dict(down="""
.....kkkkkkkk.....
...kkZZZZZZtttkk..
..kZZZZZZZZtttt0k.
.kZZZZZZZZtttt000k
.kZZZZnNNNnnn0000k
kZZZZZNNiynnn0000k
kZZZZnnnnnnnn0000k
kZZZZkkkkkkkkk000k
kZZZkShhhSShhhSk0k
kZZZkzssssssssSk0k
kZZZkzssssssssSk0k
.kZMkzsssSSsssSkMk
.kZZkzssssssssSk0k
..kZkzssuuuussSkk.
...kkkSSSSSSSSk...
.....kkkkkkkkk....""", up="""
.....kkkkkkkk.....
...kkZZZZZZtttkk..
..kZZZZZZZZtttt0k.
.kZZZZZZZZtttt000k
.kZZZZnNNNnnn0000k
kZZZZZNNNNnnn0000k
kZZZZnnnnnnnn0000k
kZZZZZZZZZtttt000k
kZZZZZZZZtttt0000k
kZZZZZZZtttt00000k
kZZZZZZtttt000000k
.kZZZZZttt000000k.
.kZZZZttt0000000k.
..kZZZtt000000kk..
...kkkkkkkkkkk....""", side="""
.....kkkkkkkk......
...kkZZZZZZtttkk...
..kZZZZZZZZtttt0k..
.kZZZZZZZZZnNNn00k.
.kZZZZZZZnNNiynn0k.
kZZZZZZZZnnnnnnn0k.
kZZZZZZZtttt00000k.
kZZZZZZtttt00kkkkk.
kZZZZZttt00kShhhSk.
kZZZZttt000kszzzzk.
kZZZZtt0000kszzzzzk
.kZZZtt00Mkszzzssk.
.kZZZt0000kszzzzzk.
..kZZt000kszzuuuk..
...kkkkkkkSszzzSk..
.........kkkkkkk...""")),

    # Runner. Tall and skinny, shorts and sneakers, cap on backwards and a whistle round his neck. Can't stand still.
    'gus': dict(
        pal=colors(YELLOW, 'brown', Z='f0cc2e', t='c0961a', **{'0': '86600f', '9': 'f5f1e6', '4': '3c4778', '5': '2a3260', '6': '1c2248', '7': '141936'},
                   h='221a1a', D='120e10', y='f5f1e6', Y='c9c0aa', i='ffffff', v='c5cbd6'),
        W=[7, 10, 11, 11, 11, 10, 10, 10, 10], WS=[6, 8, 9, 9, 10, 10, 10, 9, 9], sh=6, hip=2, feet=3, rise=2, arm=(3.2, 2.8), leg=(4.2, 3.2),
        bare=True, shorts=True, shoe=NATURAL_SHOE, stride=1.25, breath=8,
        deco=dict(down="""
.....kvvk.....
....v....v....
.....v..v.....
wwwwwwwwwwwwww
EEEEEEEEEEEEEE
..............""", ddown="""
.......kvvk...
......v...v...
.......v.v....
wwwwwwwwwwwwww
EEEEEEEEEEEEEE
..............""", dup=None, up="""
..............
..............
..............
wwwwwwwwwwwwww
EEEEEEEEEEEEEE""", side="""
..........
.....kvv..
..........
wwwwwwwwww
EEEEEEEEEE"""),
        head=dict(down="""
....kkkkkkkk....
..kkZZZZZtttkk..
.kZZZZZZZZttt0k.
.kZZZZkkkkZt00k.
.kZZZkhhhhkt00k.
.kZZZkkkkkkt00k.
.kyyyyyyyyyyYYk.
.khhhhhhhhhhhDk.
.kShhhSSSShhhTk.
.kzssssssssssSk.
.kzssssssssssSk.
.kzssssSSssssSk.
.kzsTssssssTsSk.
..kzsswwwwssSk..
...kSSSSSSSSk...
....kkkkkkkk....""", up="""
....kkkkkkkk....
..kkZZZZZtttkk..
.kZZZZZZZZttt0k.
.kZZZZZZZttt00k.
.kZZZZZZttt000k.
.kyyyyyyyyyyYYk.
k00000000000000k
.k000000000000k.
.khhhhhhhhhhDDk.
.khhhhhhhhhDDDk.
SkhhhhhhhhDDDDkS
.khhhhhhhDDDDDk.
..khhhhhDDDDDk..
..kSsssssssSTk..
...kSSSSSSSTk...
....kkkkkkkk....""", side="""
....kkkkkkkk.....
..kkZZZZZZZttkk..
.kZZZZZZZZZttt0k.
.kZZZZZZZZttt00k.
.kZZZZZZZttt000k.
kkyyyyyyyyyyyYYk.
k00000hhhhhhhhhk.
kk000khhhhhhhhhk.
...khhSSSSSShhSk.
...khSszzzzzzzzk.
...kTSszzzzzzzzsk
...kTSszzzzzzsssk
...kSszzzzzzzzzk.
...kSszzzzTwwwwk.
....kSsszzzzsSk..
.....kkkkkkkkk...""")),

    # Runner. The rookie: uniform two sizes too big, cap falling over his eyes, freckles and a clipboard with the rules.
    'rookie': dict(
        pal=colors(YELLOW, 'pale', Z='f0cc2e', t='c0961a', **{'0': '86600f', '9': '6d3210', '8': 'c98f6a'}, h='e0b94f', D='b8922f'),
        W=[9, 12, 14, 14, 14, 14, 14, 14, 14], WS=[7, 9, 11, 11, 12, 12, 12, 11, 11], rise=-2, leg=(5.6, 5), arm=(4.2, 3.8), jump=1.2, breath=12,
        prop=(BOARD, -8, -5), far=(-6, 8), free=(-9, 8),
        eyes={**rig.EYES, 'fwd': 'www wew wew', 'left': 'www eww eww', 'right': 'www wwe wwe'},
        idle=dict(front=[(6, {}), (1, dict(eyes='left')), (5, {}), (1, dict(eyes='right')), (5, {}), (1, dict(eyes='fwd')), (5, {})]),
        head=dict(down="""
.....kkkkkkkk.....
...kkZZZZZZtttkk..
..kZZZZZZZZZttt0k.
.kZZZZZiiZZZttt0k.
.kZZZZZyyZZttt00k.
.kZZZZZZZZZttt00k.
.kZZZZZZZZttt000k.
kyyyyyyyyyyyyyyYYk
k9999999999999999k
.kkzssssssssssSkk.
..kzssssssssssSk..
..kzssssssssssSk..
..kzssssSSssssSk..
..kz8s8ssss8s8Sk..
..kzsssTTTTsssSk..
...kSSSSSSSSSSk...
....kkkkkkkkkk....""", up="""
.....kkkkkkkk.....
...kkZZZZZZtttkk..
..kZZZZZZZZZttt0k.
.kZZZZZZZZZZttt0k.
.kZZZZZZZZZZttt0k.
.kZZZZZZZZZttt00k.
.kZZZZZZZZttt000k.
.kYYYYYYYYYYYYYYk.
.k00000000000000k.
..kk0000000000kk..
..khhhhhhhhhDDDk..
..khhDhhhhDhhDDk..
..khhhhhhhhDDDDk..
...khhhhhhDDDDk...
...kSssssssSTk....
....kkkkkkkkk.....""", side="""
.....kkkkkkkk......
...kkZZZZZZZttkk...
..kZZZZZZZZZZttt0k.
.kZZZZZZZZZiittt0k.
.kZZZZZZZZZyyttt0k.
.kZZZZZZZZZttt000k.
.kZZZZZZZZttt0000k.
.kYyyyyyyyyyyyyYYk.
.khh99999999999999k
.khhhSszzzzzzzzkkk.
.khhTszzzzzzzzzk...
.khhTszzzzzzzzzsk..
..khszzzzzzzzzsssk.
..kSszz8s8zzzzzzk..
..kSszzzzzzTTTzk...
...kSsszzzzzzSk....
....kkkkkkkkkkk....""")),

    # Inspector. Strict: bun, cat-eye glasses, dress buttoned up to the chin and a magnifying glass for the pieces.
    'dolores': dict(
        pal=colors(PURPLE, 'pale', Z='c9c8d6', t='9e9db0', **{'0': '75748a'}, G='3a2a5e', u='8f3050',
                   j='3a2a5e', J='2a1f48', W='1a1430', K='1a1430', h='75748a'),
        W=[7, 9, 11, 11, 11, 10, 9, 9, 10, 11, 11, 12, 13, 13], WS=[6, 8, 9, 10, 10, 9, 8, 8, 9, 10, 10, 11, 12, 12], sh=6, hip=2, rise=-1,
        arm=(3.4, 2.8), leg=(4, 3), shoe=NATURAL_SHOE, stride=.75, jump=.6, prop=(LENS, -4, -8), far=(-6, 8),
        deco=dict(down="""
.....cCCc.....
......cC......
......cC......
..yi..cC......
..Yy..cC......
......cC......
......cC......
....LLLLLL....
....LLyyLL....""", ddown="""
.......cCCc...
........cC....
........cC....
..yi....cC....
..Yy....cC....
........cC....
........cC....
....LLLLLLLL..
....LLLLyyLL..""", dup=None, up="""
.....cCCc.....
..............
..............
..............
..............
..............
..............
....LLLLLL....
....LLLLLL....""", side="""
.......cC.
.......cC.
.......cC.
.......yi.
.......Yy.
.......cC.
..........
..LLLLLLL.
..LLLLLLL."""),
        idle=dict(front=[(9, {}), (3, dict(free=(-3, -2))), (6, {}), (3, dict(free=(-9, 10))), (3, {})],
                  back=[(9, {}), (3, dict(free=(-3, -2), behind=True)), (6, {}), (3, dict(free=(-9, 10), behind=False)), (3, {})],
                  side=[(9, {}), (3, dict(far=(10, -2))), (6, {}), (3, dict(far=(-6, 8))), (3, {})]),
        head=dict(down="""
......kkkk......
.....kZZt0k.....
.....kZt00k.....
...kkkkkkkkkk...
..kZZZZZZttt0k..
.kZZZZZZZttt00k.
.kZZZZZZttt000k.
.kZZZtttt00000k.
GGGGGGGzsGGGGGGG
.kGsssGGGGsssGk.
.kGsssGzsGsssGk.
.k0GGGGSSGGGG0k.
.kzssssssssssSk.
..kzssuuuussSk..
...kSSSSSSSSk...
....kkkkkkkk....""", up="""
......kkkk......
.....kZZt0k.....
.....kZt00k.....
...kkkkkkkkkk...
..kZZZZZZttt0k..
.kZZZZZZZttt00k.
.kZZZZZZttt000k.
.kZZZZZttt0000k.
.kZZZZttt00000k.
.kZZZZtt000000k.
.kZZZtt0000000k.
.kZZtt0000000k..
..kt00000000k...
...kSSSSSSTk....
....kkkkkkkk....""", side="""
...kkkk..........
..kZZt0k.........
..kZt00kkkkk.....
...kkZZZZZZttkk..
..kZZZZZZZZZtt0k.
.kZZZZZZZZZttt0k.
.kZZZZZZZttt000k.
.kZZZZZtt00000k..
.kZZZtSSSGGGGGGGG
.kZZtSzzzGsssGzk.
.kZZtSzzzGsssGzsk
.kZZtSSzzzGGGzsssk
..kZtSszzzzzzzzk.
..ktSszzzuuuzzk..
...kSsszzzzsSk...
....kkkkkkkkk....""")),

    # Inspector. Swapped day for night: long coat, huge owl glasses, a flask; falls asleep standing and wakes with a start.
    'night_owl': dict(
        pal=colors(('8f7ab8', '6b5696', '4a3a70'), 'tan', Z='2e2838', t='221d2b', **{'0': '181420', '9': '181420'}, G='e8c25a', D='a8714f'),
        eyes={**rig.EYES, 'fwd': 'BeB BeB', 'left': 'eBB eBB', 'right': 'BBe BBe', 'shut': 'BBB kkk', 'wide': 'wew wew'},
        W=[8, 11, 12, 12, 12, 12, 12, 12, 12, 13, 13, 13, 14, 14, 14], WS=[7, 9, 10, 10, 10, 10, 10, 10, 11, 11, 11, 12, 12, 13, 13],
        sh=6, hip=2, rise=1, arm=(3.4, 3), leg=(4.2, 3.4), prop=(THERMOS, -6, -4), far=(-6, 8), stride=.85, jump=.8,
        deco=dict(down="""
333......333..
.333.yi.333...
...3.Yy.3.....
......00......
......00......
......00......
......00......
....33003.....
......00......
......00......
......00......
......00......
......00......
......00......
......00......""", ddown="""
333........333
.333...yi.333.
...3...Yy.3...
........00....
........00....
........00....
........00....
......33003...
........00....
........00....
........00....
........00....
........00....
........00....
........00....""", dup=None, up="""
333......333..
.333333333333.
..............
..............
..............
..............
..............
.3333333333...""", side="""
..3333....
..333.....
..........
.......yi.
.......Yy.
.........."""),
        idle=dict(front=[(8, {}), (4, dict(eyes='shut', hy=2)), (6, {}), (1, dict(eyes='wide', hy=-1)), (3, {}), (2, dict(eyes='fwd', hy=0))],
                  side=[(8, {}), (4, dict(eyes='shut', hy=2)), (6, {}), (1, dict(eyes='wide', hy=-1)), (3, {}), (2, dict(eyes='fwd', hy=0))]),
        head=dict(down="""
......k..k.k....
....kkZkkZkZkk..
..kkZZZZZZZZZZk.
.kZZZZZZZZttttk.
.kZZZZZZZZZttt0k
kZZZZZZtttt0000k
.kZZZtttt000000k
.kkZZtt0000000kk
.kzSSSSSSSSSSSk.
.kzGGGssssGGGSk.
.kGBBBGGGGBBBGk.
.kGBBBGssGBBBGk.
.kzGGGsSSsGGGSk.
.kzDDDssssDDDSk.
..kzssaaaassSk..
...kSSSSSSSSk...
....kkkkkkkk....""", up="""
......k..k.k....
....kkZkkZkZkk..
..kkZZZZZZZZZZk.
.kZZZZZZZZttttk.
.kZZZZZZZZZttt0k
kZZZZZZtttt0000k
.kZZZtttt000000k
.kZZZttt000000k.
.kZZtttZ00000tk.
.kZZZtt000t00k..
.kZZtt000000tk..
.kZZtt00000t0k..
..kZt00t0000k...
..kSsssssssSTk..
...kSSSSSSSTk...
....kkkkkkkk....""", side="""
.....k..k.k......
...kkZkkZkZkk....
..kZZZZZZZZZZkk..
.kZZZZZZZZttttZk.
.kZZZZZZZZZtttttk
kZZZZZZtttt00000k
.kZZZtttt000000k.
.kZZtt000000kkkk.
.kZZt0000zzSSSSk.
.kZtt000zzzGGGzk.
.kZt0000zGBBBGzk.
.kZt0000zGBBBGzsk
.kt0000zzzGGGzsssk
..k000SszzDDDzzk.
..kSSszzzzaaazk..
..kSSszzzzzzSk...
...kkkkkkkkkk....""")),

    # Doorman. A wardrobe at the door: huge, tall cap and sunglasses even at night. Doesn't jump, shakes his head.
    'big_tony': dict(
        pal=colors(GREEN, 'olive', Z='2a2c3a', t='1d1e2a', **{'0': '14141e', '9': '0b0b12', '4': '4a4b5e', '5': '33344a', '6': '23243a', '7': '181928', '8': '1f1a1a'}, q='3a3030', v='7f8ba0', h='262022', D='17131a', L='0d0d14'),
        W=[12, 16, 18, 19, 19, 18, 17, 16, 16], WS=[9, 12, 14, 15, 15, 15, 14, 13, 12], sh=9, hip=4, hips=8, feet=5, rise=2, arm=(5, 4), leg=(6.6, 5), leg_side=(8, 5.6),
        jump=.4, stride=.9, eyes=dict.fromkeys(rig.EYES, ''),
        deco=dict(down="""
...................
yyyy...........yyyy
.....yi..y.y.......
.....Yy............
.........y.y.......
...................
.........y.y.......""", ddown="""
.................
yyyy...........yy
.....yi...y.y....
.....Yy..........
..........y.y....
.................
..........y.y....""", dup="""
...............
...............
333333333333333""", up="""
................
................
3333333333333333""", side="""
..........
..yyyy....
..........
.........yi
.........Yy
..........""",),
        idle=dict(front=[(10, {}), (2, dict(hd=-1)), (4, {}), (2, dict(hd=1)), (4, {}), (2, dict(hd=0))]),
        head=dict(down="""
.....kkkkkkkk.....
...kkZZZZZZtttkk..
..kZZZZZZZZZttt0k.
..kZZZZZiiZZtt00k.
..kZZZZZyyZZtt00k.
..kZZZZZZZttt000k.
..kyyyyyyyyyyyYYk.
k9999999999999999k
.k99999999999999k.
.kzzsssssssssssSk.
.kkkkkkkkkkkkkkkk.
.kkvkkkkkkkkvkkkk.
.kzskkkkssskkkkSk.
.k88ssssSSSsssS8k.
.k88888888888888k.
.k88888qq8888888k.
..k88888888888qk..
...kkkkkkkkkkkk...""", up="""
.....kkkkkkkk.....
...kkZZZZZZtttkk..
..kZZZZZZZZZttt0k.
..kZZZZZZZZZtt00k.
..kZZZZZZZZZtt00k.
..kZZZZZZZttt000k.
..kYYYYYYYYYYYYYk.
.k00000000000000k.
.khhhhhhhhhhDDDDk.
.khhhhhhhhhDDDDDk.
.khhhhhhhhDDDDDDk.
kShhhhhhhDDDDDDDTk
kShhhhhhDDDDDDDDTk
.khhhhhhDDDDDDDDk.
..kSSsssssssSSTk..
...kkkkkkkkkkkk...""", side="""
......kkkkkkkk......
....kkZZZZZZZZkk....
...kZZZZZZZZZZZttk..
...kZZZZZZZZiittt0k.
...kZZZZZZZZyyttt0k.
...kZZZZZZZZZttt00k.
...kYyyyyyyyyyyyYYk.
...k9999999999999kk.
...khh99999999999999k
...khhhhzzzzzzzzzkkk.
...khhTTkkkkkkkkkk..
...khhTTzzzzkvkkkk..
...khhSzzzzzzzkkkzsk
...khSzzzzzzzzzzzsssk
....k88zzzzzz888888k.
....kS88zzz88888888k.
....kS8888888888888k.
.....kkkkkkkkkkkkkk..""")),
}

# Diagonals (three quarters), same logic as Frank's: the face slides right, the far eye gets two columns
# and the nose goes to the edge; from behind you only see the tip of the face on the side they're looking.
DIAG = dict(
    walt=dict(ddown="""
....kkkkkkkk.....
..kkZZZZZZttkk...
.kZZZZZZZiyttt0k.
.kZZZZZZZyYtt00k.
.kZZZZZZttt0000k.
.kyYyYyYyYyYyYYk.
.k99999999999999k
.k89999999999999k
.k8SShhhhSShhhSk.
.k8zssssssssssSk.
kSTzsssssssssssSk
kSTzsssssssssSSSk
.kSz8888sSSs8888k
..kS888888888888k
...kqq88888888qk.
....kkkkkkkkkkk..""", dup="""
....kkkkkkkk.....
..kkZZZZZtttkk...
.kZZZZZZZttt00k..
.kZZZZZZttt000k..
.kZZZZZttt0000k..
.kYYYYYYYYYYYYk..
.k0000000000099kk
.khhhhhhhhhhq999k
SkhhhhhhhhhqqSk..
SkqhqhhqhqqSqSSk.
.ksqssqssqSSSSSk.
..kssssssSSSSS8k.
..kssssssSSST88k.
...kSSSSSSST88k..
....kkkkkkkkkk..."""),
    pearl=dict(ddown="""
.....kkkkkkkk......
...kkZZZZZZtttkk...
..kZZZZZZZZtttt0k..
.kZZZZZZZZZtttt000k
.kZZZZZZnNNNnnn000k
kZZZZZZZNNNiynn000k
kZZZZZZnnnnnnnn000k
kZZZZkkkkkkkkkkkk0k
kZZZZkShhhSShhSSk0k
kZZZZkzssssssssSk0k
kZZZZkzssssssssSk0k
.kZZMkzssssSSssSk0k
.kZZZkzssssssssSk0k
..kZZkzsssuuuusSkk.
....kkkSSSSSSSSSk..
......kkkkkkkkkk...""", dup="""
.....kkkkkkkk......
...kkZZZZZZtttkk...
..kZZZZZZZZtttt0k..
.kZZZZZZZZtttt0000k
.kZZZZZnNNNnnn0000k
kZZZZZZNNNNnnn0000k
kZZZZZnnnnnnnn0000k
kZZZZZZZZZtttt0000k
kZZZZZZZZtttt00000k
kZZZZZZZtttt00000Sk
kZZZZZZtttt000000Sk
.kZZZZZttt000000MSk
.kZZZZttt0000000Sk.
..kZZZtt000000kkk..
...kkkkkkkkkkkk...."""),
    gus=dict(ddown="""
....kkkkkkkk.....
..kkZZZZZZtttkk..
.kZZZZZZZZZttt0k.
.kZZZZZZkkkkt00k.
.kZZZZZkhhhhk00k.
.kZZZZZkkkkkkt0k.
kkyyyyyyyyyyyyYYk
k000hhhhhhhhhhDk.
kkhSSShhhSSShhSk.
.khzssssssssssSk.
.kTzsssssssssssSk
.kTzsssssssssSSSk
..kzssTsssssTsSk.
..kzssswwwwssSk..
...kSSSSSSSSSk...
....kkkkkkkkk....""", dup="""
....kkkkkkkk.....
..kkZZZZZtttkk...
.kZZZZZZZZttt0k..
.kZZZZZZZttt00k..
.kZZZZZZttt000k..
.kyyyyyyyyyyYYk..
k00000000000000k.
kk000000000000k..
.khhhhhhhhhhDDSk.
.khhhhhhhhhDDDSk.
SkhhhhhhhhDDDDSSk
.khhhhhhhDDDDDSk.
..khhhhhDDDDDSk..
..kSsssssssSTk...
...kSSSSSSSTk....
....kkkkkkkk....."""),
    rookie=dict(ddown="""
.....kkkkkkkk......
...kkZZZZZZZttkk...
..kZZZZZZZZZZttt0k.
.kZZZZZZZZiiZttt0k.
.kZZZZZZZZyyZtt00k.
.kZZZZZZZZZZttt00k.
.kZZZZZZZZZttt000k.
kyyyyyyyyyyyyyyyYYk
k99999999999999999k
.kkhzssssssssssSkk.
..khzssssssssssSk..
..kTzsssssssssssSk.
..kTzsssssssssSSSk.
..khzss8s8ss8ssSk..
..khzssssTTTTssSk..
...kSSSSSSSSSSSk...
....kkkkkkkkkkk....""", dup="""
.....kkkkkkkk......
...kkZZZZZZtttkk...
..kZZZZZZZZZttt0k..
.kZZZZZZZZZZttt0k..
.kZZZZZZZZZZttt0k..
.kZZZZZZZZZttt00k..
.kZZZZZZZZttt000k..
.kYYYYYYYYYYYYYYk..
.k00000000000099kk.
..kk00000000000999k
..khhhhhhhhhDDDSk..
..khhDhhhhDhhDDSSk.
..khhhhhhhhDDDDSk..
...khhhhhhDDDDSk...
...kSssssssSTk.....
....kkkkkkkkk......"""),
    dolores=dict(ddown="""
.....kkkk........
....kZZt0k.......
....kZt00k.......
...kkkkkkkkkkk...
..kZZZZZZZttt0k..
.kZZZZZZZZttt00k.
.kZZZZZZZttt000k.
.kZZZZtttt00000k.
.kZtSGGGGGGGGGGGG
.kZGGGsssGGssGSk.
.kZTzGsssGGssGSk.
.kZtzGGGGGGGGGSSk
..kZzssssssssSk..
..ktzsssuuuusSk..
...kSSSSSSSSSk...
....kkkkkkkkk....""", dup="""
.....kkkk........
....kZZt0k.......
....kZt00k.......
...kkkkkkkkkk....
..kZZZZZZttt0k...
.kZZZZZZZttt00k..
.kZZZZZZttt000k..
.kZZZZZttt0000k..
.kZZZZttt00000k..
.kZZZZtt00000GGGk
.kZZZtt000000SSk.
.kZZtt0000000Sk..
..kt00000000Sk...
...kSSSSSSTk.....
....kkkkkkkk....."""),
    night_owl=dict(ddown="""
......k..k.k.....
....kkZkkZkZkk...
..kkZZZZZZZZZZk..
.kZZZZZZZZZttttk.
.kZZZZZZZZZZttt0k
kZZZZZZZtttt0000k
.kZZZZtttt000000k
.kkZZZtt0000000kk
.kZzSSSSSSSSSSSk.
.kZzssGGGssGGsSk.
.kZGGGBBBGGBBGSk.
.kZTzGBBBGGBBGSSk
.kZtzsGGGssGGSSSk
..kzssDDDssDDsSk.
..kzsssaaaassSk..
...kSSSSSSSSSk...
....kkkkkkkkk....""", dup="""
......k..k.k.....
....kkZkkZkZkk...
..kkZZZZZZZZZZk..
.kZZZZZZZZttttk..
.kZZZZZZZZZttt0k.
kZZZZZZtttt0000k.
.kZZZtttt000000k.
.kZZZttt000000k..
.kZZtttZ00000tk..
.kZZZtt000t00GGk.
.kZZtt000000tSSk.
.kZZtt00000t0Sk..
..kZt00t0000Sk...
..kSsssssssSTk...
...kSSSSSSSTk....
....kkkkkkkk....."""),
    big_tony=dict(ddown="""
......kkkkkkkk.....
....kkZZZZZZtttkk..
...kZZZZZZZZZttt0k.
...kZZZZZZZiitt00k.
...kZZZZZZZyytt00k.
...kZZZZZZZZttt00k.
...kyyyyyyyyyyyYYk.
.k9999999999999999k
..kh9999999999999k.
..khzsssssssssssSk.
..khkkkkkkkkkkkkkk.
..kTkkkvkkkkkvkkkk.
..kTzskkkksskkkSSk.
..k88sssssssSSSs8k.
..k88888888888888k.
..k8888888qq88888k.
...k88888888888qk..
....kkkkkkkkkkkk...""", dup="""
.....kkkkkkkk......
...kkZZZZZZtttkk...
..kZZZZZZZZZttt0k..
..kZZZZZZZZZtt00k..
..kZZZZZZZZZtt00k..
..kZZZZZZZttt000k..
..kYYYYYYYYYYYYYk..
.k000000000000099kk
.khhhhhhhhhhDDD999k
.khhhhhhhhhDDDDDSk.
.khhhhhhhhDDDDDDSk.
kShhhhhhhDDDDDDDTSk
kShhhhhhDDDDDDDDT8k
.khhhhhhDDDDDDDD88k
..kSSsssssssSST88k.
...kkkkkkkkkkkkkk.."""),
    marge=dict(ddown="""
.......kkkkkk......
......kNNNNnnk.....
.....kNNNiyNnnk....
...kkkkkkkkkkkkkk..
..kZZkZZZZZttkttk..
.kZZZZZZZZZttttt0k.
kZZZZZZZZZttttt000k
kZZZZZtttttt000000k
kZZtZZZttt00000t00k
kZtZZZZttt0000t000k
kZZtkSShhSSShhSSktk
kZZtkzsssssssssSk0k
kZtZkzsssssssssSk0k
kZtZkzsspsSSpssSk0k
.kZtkzsssssssssSk0k
.kZtkzsssuuuussSk0k
..kkkkSSSSSSSSSkkk.
......kkkkkkkkk....""", dup="""
......kkkkkk.......
.....kNNNNnnk......
....kNNNNNnnnk.....
..kkkkkkkkkkkkkkk..
..kZZkZZZZttkZttk..
.kZZZZZZZZtttttt0k.
kZZZZZZZZttttt0000k
kZZZZtZZZtttt0t000k
kZZtZZZttZtt00t000k
kZZZZtZZZtt0t00000k
kZZtZZZttZtt00t00Sk
kZZZZtZZZtt0t0000Sk
kZtZZZttZtt00t000Sk
.kZZtZZZtt0t000tSk.
.kZtZZttZt00t000Sk.
..kkZZtZZtt00kkkk..
....kkkkkkkkkk....."""),
)
for _n, _h in DIAG.items():
    ROSTER[_n]['head'] = {**ROSTER[_n]['head'], **_h}
for _spec in ROSTER.values():
    if _spec.get('deco', {}).get('dup', 0) is None:  # from behind the three-quarter torso is the same as the back view
        _spec['deco']['dup'] = _spec['deco']['up']

NAVY_TRIM = {v: getattr(rig, f'DECO_{v.upper()}').replace('0', 'n') for v in ('down', 'up', 'side', 'ddown', 'dup')}
ROSTER['marge']['deco'] = NAVY_TRIM
ROSTER['pearl']['pal']['n'] = '1f2b55'
COMMON = dict(pelvis=True, up_sym=True, up_swap=True, seal=True)
ROLE = dict(frank='Equilibrado', marge='Equilibrada', walt='Equilibrado', pearl='Equilibrada', gus='Corredor', rookie='Corredor',
            dolores='Detalhista', night_owl='Detalhista', big_tony='Porteiro')


def use(name):
    spec = ROSTER[name]
    rig.G.clear()
    rig.G.update(rig.FRANK, **COMMON)
    rig.G.update(spec)
    if 'head' not in spec:
        rig.G['head'] = rig.HEAD
    PAL.clear()
    PAL.update(BASE_PAL)
    PAL.update({k: hx(v) for k, v in spec.get('pal', {}).items()})


def build(outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    made = {}
    for name in ROSTER:
        use(name)
        anims, flat = rig.write_guard(outdir / f'{name}.pxo')
        at, frames = 0, {}
        for tag, fr in anims:
            frames[tag] = flat[at:at + len(fr)]
            at += len(fr)
        made[name] = frames
        print(name, len(flat), 'frames')
    return made


def review(made, out):
    """Review images: a row with each guard's three views, and a GIF of their habit."""
    Z = 3
    names = list(made)
    bg, text = (128, 138, 128, 255), (20, 20, 28, 255)
    cols = len(names)
    im = Image.new('RGBA', (SIZE * Z * cols, (SIZE + 3) * Z * 3 + 18), bg)
    d = ImageDraw.Draw(im)
    for c, n in enumerate(names):
        d.text((c * SIZE * Z + 8, 4), f'{n} ({ROLE[n]})', fill=text)
        for r, tag in enumerate(('idle_down', 'idle_side', 'idle_up')):
            im.alpha_composite(made[n][tag][0].resize((SIZE * Z, SIZE * Z), 0), (c * SIZE * Z, 18 + r * (SIZE + 3) * Z))
    im.save(out / 'guardas_fila.png')
    Z = 3
    gif = []
    rows = (('idle_down', 24), ('walk_side', 8), ('alert_down', 9))
    for t in range(72):
        g = Image.new('RGBA', (SIZE * Z * cols, SIZE * Z * len(rows)), bg)
        for r, (tag, _) in enumerate(rows):
            for c, n in enumerate(names):
                fr = made[n][tag]
                k = min(t % 36, len(fr) - 1) if tag.startswith('alert') else t % len(fr)
                g.alpha_composite(fr[k].resize((SIZE * Z, SIZE * Z), 0), (c * SIZE * Z, r * SIZE * Z))
        gif.append(g.convert('RGB').quantize(200))
    gif[0].save(out / 'guardas_anim.gif', save_all=True, append_images=gif[1:], duration=83, loop=0)


if __name__ == '__main__':
    made = build(REPO / 'art/guards')
    if len(sys.argv) > 1:
        review(made, Path(sys.argv[1]))
