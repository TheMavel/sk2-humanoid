import sys, json, numpy as np, itertools
from multiprocessing import Pool
def einer(a):
    import konzept, gang as g, haltung; nm, kw = a; L = g.laufe(zeige=False, feder=konzept.feder_fn(g), **{**konzept.NENN, 'n_schritt': 14, **kw})
    if not bool(L['ok']): return nm, None
    i0, i1 = np.searchsorted(L['t'], [L['t_geh'][0]+4*L['T'], L['t_geh'][1]-3*L['T']]); s = slice(i0, i1); e = np.sqrt((L['tm'][s]**2).mean(0))/g.DA; v = (L['p'][i1, 0]-L['p'][i0, 0])/(L['t'][i1]-L['t'][i0]); return nm, dict(v=float(v), last=float(e[:13].max()), **haltung.messe(L))
if __name__ == '__main__':
    J = eval(sys.argv[1]); J = [(str(k), k) for k in J]
    with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 6) as p:
        for n, r in p.imap(einer, J): print(n, '\n    ', r and {k: round(x, 2) for k, x in r.items()} or 'STURZ', flush=True)
