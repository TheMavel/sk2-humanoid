"""Stossfestigkeit: 0,1 s Stoss am Brustkorb, 8 Richtungen x Staerken, zwei Zeitpunkte. python stoss.py '{"abr":0}' """
import json, sys, os
os.environ['OPENBLAS_NUM_THREADS'] = '1'
from multiprocessing import Pool
import numpy as np
def lauf(a):
    import gang, warnings; warnings.filterwarnings('ignore'); L = gang.laufe(zeige=False, **a[1]); return a[0], bool(L['ok'])
if __name__ == '__main__':
    X = json.loads(sys.argv[1]) if len(sys.argv) > 1 else {}; F = json.loads(sys.argv[2]) if len(sys.argv) > 2 else [40, 80, 120]; R = {'vorn': (1, 0, 0), 'hinten': (-1, 0, 0), 'links': (0, 1, 0), 'rechts': (0, -1, 0)}
    J = [((n, f, ph), dict(dict(sl=.32, T=.46, n_schritt=11), **X, stoss=f, richtung=r, t_stoss=1+(5+ph)*.46)) for f in F for n, r in R.items() for ph in (.3, .65)]
    with Pool(12) as p: E = dict(p.imap_unordered(lauf, J))
    for n in R: print(f'{n:7s}', '  '.join(f"{f} N: {'ja' if E[n, f, .3] else '--'}/{'ja' if E[n, f, .65] else '--'}" for f in F))
