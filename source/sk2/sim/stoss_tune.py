"""Vergleicht Reglerwerte gegen Stoesse: Anzahl bestandener Faelle je Richtung."""
import sys, collections
from multiprocessing import Pool
import konzept as k
def f(a):
    i, kw, r, F, ph = a; import gang as g; V = {'vorn': (1, 0, 0), 'hinten': (-1, 0, 0), 'links': (0, 1, 0), 'rechts': (0, -1, 0)}; T = k.NENN['T']
    return i, r, F, bool(g.laufe(zeige=False, feder=k.feder_fn(g), **{**k.NENN, 'n_schritt': 10, 'stoss': F, 'richtung': V[r], 't_stoss': 1+(5+ph)*T, **kw})['ok'])
if __name__ == '__main__':
    KW = eval(sys.argv[1]); FF = eval(sys.argv[2]); J = [(i, kw, r, F, ph) for i, kw in enumerate(KW) for F in FF for r in ('vorn', 'hinten', 'links', 'rechts') for ph in (.3, .65)]; c = collections.Counter()
    with Pool(int(sys.argv[3]) if len(sys.argv) > 3 else 5) as p:
        for i, r, F, ok in p.imap_unordered(f, J): c[i, F, r] += ok
    for i, kw in enumerate(KW): print(kw, {F: {r: c[i, F, r] for r in ('vorn', 'hinten', 'links', 'rechts')} for F in FF}, sum(v for q, v in c.items() if q[0] == i))
