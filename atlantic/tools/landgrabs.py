"""Plays simulate.py's land grab many times and keeps the results for war.py. Uses most processor cores; same seed and number give the same games.
usage: python -I landgrabs.py <map.json> <games> <seed> <bank.json> [leanings.json with settler or growth]"""
import json, os, random, sys
argv = sys.argv; sys.argv = ['simulate.py', argv[1], '0']; w = {'__name__': 'world'}
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'simulate.py'), encoding='utf-8').read(), 'simulate.py', 'exec'), w); sys.argv = argv
if len(argv) > 5: w['LEAN'].update(json.load(open(argv[5])))
def grab(k):
    log = w['play'](random.Random(int(argv[3])*100000+k))
    return {t: {n: [v[2]+4*v[0], v[1], v[5], [(q, w['res'][q]) for q in v[6]]] for n, v in m.items()} for t, m in log.items()}
if __name__ == '__main__':
    from multiprocessing import Pool
    with Pool(int(os.environ.get('CORES', max(1, min(12, (os.cpu_count() or 4)-4))))) as p: games = p.map(grab, range(int(argv[2])), chunksize=4)
    json.dump({'map': os.path.abspath(argv[1]), 'games': games}, open(argv[4], 'w')); print(len(games), 'land grabs')
