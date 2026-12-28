"""Kollisionen und Seile in allen simulierten Bewegungen (sim/bew_*.npz), alle Koerperteile links und rechts gegeneinander.
python -X utf8 pruef_bew.py [namen...]   ohne Namen: alle. Ergebnis build/pruef_bewegung.json"""
import os, sys, json, numpy as np
from multiprocessing import Pool
import pruefen as pr, pose2
SK2 = pose2.SK2; DT = .2; GRENZE = .25                                     # s zwischen zwei Haltungen; cm3 mehr als in Ruhe
def haltung(a):
    nm, t = a; W = pose2.welt(f'bew_{nm}.npz@{t}')[1]; g = pose2.gangbild(f'bew_{nm}.npz', t); s = {}
    for seite in 'lr':                                                      # Seile gegen Material, rechts gespiegelt gerechnet
        p = {**g['z'], **g[seite]}; p['rumpf_dreh'] = p.get('rumpf_dreh', 0)*(1 if seite == 'l' else -1)
        for k, v in pr.seillauf(p).items(): s[k] = max(s.get(k, 0), v)
    pr.AUS.discard('spule'); return nm, t, pr.ueberlapp(W, pr.paare(True)), s
if __name__ == '__main__':
    nn = sys.argv[1:] or sorted(f[4:-4] for f in os.listdir(os.path.join(SK2, 'sim')) if f.startswith('bew_') and f.endswith('.npz')); J = []
    for n in nn: T = float(np.load(os.path.join(SK2, 'sim', f'bew_{n}.npz'))['t'][-1]); J += [(n, round(float(t), 3)) for t in np.arange(.1, T, DT)]
    W = {1: pose2.fk({}, 1), -1: pose2.fk({}, -1)}; nul = pr.ueberlapp(W, pr.paare(True)); ruhe = pr.seillauf({}); pr.AUS.discard('spule'); Z = {n: dict(koll={}, seil={}, haltungen=0) for n in nn}
    with Pool(10) as p:
        for n, t, o, s in p.imap_unordered(haltung, J, chunksize=4):
            Z[n]['haltungen'] += 1
            for k, v in o.items():
                d = v-nul[k]
                if d > GRENZE and d > Z[n]['koll'].get(k, (0,))[0]: Z[n]['koll'][k] = (round(d, 2), t)
            for k, v in s.items():
                if v > max(3.5, ruhe.get(k, 0)+1) and v > Z[n]['seil'].get(k, (0,))[0]: Z[n]['seil'][k] = (v, t)
    for n in nn: print(f"{n:8s} {Z[n]['haltungen']:3d} Haltungen  Knochen: {Z[n]['koll'] or 'frei'}  Seile: {Z[n]['seil'] or 'frei'}")
    if len(nn) > 5: json.dump(Z, open(os.path.join(SK2, 'build', 'pruef_bewegung.json'), 'w'), indent=1)
