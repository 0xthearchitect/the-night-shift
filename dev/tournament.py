#!/usr/bin/env python3
"""Tournament: plays games with each thief bot and prints the table.
python3 dev/tournament.py [--games=40] [--bots=burro,mestre] [--json=out.json] [anything else goes to thief_tournament.gd]"""
import collections, concurrent.futures as cf, json, os, subprocess, sys

BOTS = ['burro', 'novato', 'cauteloso', 'profissional', 'mestre', 'oraculo']
ROOT = os.environ.get('PROJECT', os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def play(args):
    bot, games, extra = args
    out = subprocess.run(['godot', '--headless', '-s', 'tests/thief_tournament.gd', '--', f'--bot={bot}', f'--games={games}'] + extra,
                         capture_output=True, text=True, cwd=ROOT).stdout
    return [json.loads(l) for l in out.splitlines() if l.startswith('{')]


def main():
    games, bots, extra, dump = 40, BOTS, [], None
    for a in sys.argv[1:]:
        if a.startswith('--games='):
            games = int(a[8:])
        elif a.startswith('--bots='):
            bots = a[7:].split(',')
        elif a.startswith('--json='):
            dump = a[7:]
        else:
            extra.append(a)
    per_job = 5
    jobs = [(b, per_job, extra) for b in bots for _ in range(games // per_job)]
    with cf.ThreadPoolExecutor(10) as ex:
        results = [g for gs in ex.map(play, jobs) for g in gs]
    print(f"{'thief':13} {'games':>5} {'wins':>6} {'caught':>8} {'blown':>8} {'time':>6} {'pieces':>6} {'found':>7} {'length':>8}")
    for b in bots:
        rs = [r for r in results if r['bot'] == b]
        n = max(len(rs), 1)
        c = collections.Counter(r['result'] for r in rs)
        won = [r['t'] for r in rs if r['result'] == 'win']
        print(f"{b:13} {len(rs):5} {c['win'] * 100 / n:5.0f}% {(c['caught'] + c['busted']) * 100 / n:7.0f}% {c['cover_blown'] * 100 / n:7.0f}% {c['timeout'] * 100 / n:5.0f}% "
              f"{sum(r['stolen'] for r in rs) / n:6.1f} {sum(r['discoveries'] for r in rs) / n:7.1f} {sum(r['t'] for r in rs) / n:7.0f}s")
    caught = [r for r in results if r['result'] in ('caught', 'busted') and r['bot'] != 'burro']
    if caught:
        n = len(caught)
        for title, key in (('Caught by', 'role'), ('Where', 'room'), ('Doing what', 'doing')):
            print(f"{title}: " + ', '.join(f"{k} {v * 100 // n}%" for k, v in collections.Counter(r[key] for r in caught).most_common(7)))
    kinds = sorted({k for r in results for k in r.get('surprises', [])})
    if kinds:  # levels/museum_imprevistos.tscn: how often each thief wins on nights with each surprise
        print('Imprevistos (ganha): ' + ', '.join(
            f"{k} " + '/'.join(f"{sum(r['result'] == 'win' for r in rs) * 100 // max(len(rs), 1)}%"
                               for b in bots for rs in [[r for r in results if r['bot'] == b and k in r['surprises']]])
            for k in kinds) + f"  ({'/'.join(bots)})")
        print(f"Watchman got out of the locker: {sum(r['result'] == 'watchman' for r in results) * 100 // len(results)}% of nights")
    if any(r.get('lies') for r in results):  # levels/museum_mentiras.tscn
        print('Mentiras por noite: ' + ', '.join(
            f"{b} {sum(r['lies'] for r in rs) / max(len(rs), 1):.1f} ({sum(r['contradictions'] for r in rs)} contradictions)"
            for b in bots for rs in [[r for r in results if r['bot'] == b]]))
    if dump:
        json.dump(results, open(dump, 'w'))


if __name__ == '__main__':
    main()
