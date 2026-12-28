"""Grenztests parallel: Tempo, Huefthoehe, Stoesse, Masse- und Reibungsfehler. -> grenzen.json"""
import json, os, sys, io, contextlib, numpy as np
from multiprocessing import Pool
os.environ['OPENBLAS_NUM_THREADS'] = '1'
def lauf(a):
    name, kw = a; import gang, warnings; warnings.filterwarnings('ignore'); st = kw.pop('stoerung', None); m0, I0, c0 = gang.m.copy(), gang.I.copy(), gang.c.copy()
    if st:                                                                # Regler kennt das Modell, die Physik bekommt andere Massen
        rng = np.random.default_rng(st['seed']); f = 1+rng.uniform(-st['m'], st['m'], len(m0)); echt = (m0*f, I0*f[:, None, None], c0+rng.uniform(-st['c'], st['c'], c0.shape)); s0 = gang.dyn.schritt
        class D: pass
        d = D(); [setattr(d, k, getattr(gang.dyn, k)) for k in dir(gang.dyn) if not k.startswith('__')]
        d.schritt = lambda *b: s0(*b[:13], echt[0], echt[2], echt[1], *b[16:]); gang.dyn = d
    b = io.StringIO()
    with contextlib.redirect_stdout(b):
        L = gang.laufe(zeige=False, **kw)
        if L['ok']: T, E = gang.auswerten(L)
        else: T, E = {}, {}
    r = dict(name=name, ok=bool(L['ok']), t=float(L['t'][-1]), strecke=float(L['strecke']), kipp=float(np.degrees(np.arccos(np.clip(L['R'][:, 2, 2].min(), -1, 1)))), **{k: float(v) for k, v in E.items()})
    if T:
        r['eff_max'] = max((round(float(z['eff']/z['dauer']), 2), g) for g, z in T.items()); r['spitze_max'] = max((round(float(z['saett']), 3), g) for g, z in T.items()); r['gel'] = {g: {k: float(x) for k, x in z.items()} for g, z in T.items()}
    return r
if __name__ == '__main__':
    J = []; T0 = float(sys.argv[1]) if len(sys.argv) > 1 else .46; S0 = float(sys.argv[2]) if len(sys.argv) > 2 else .28; X = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
    for sl, T in ((S0, T0), (.36, .46), (.42, .46), (.48, .46), (.54, .45), (.6, .45)): J.append((f'tempo {sl/T:.2f} ({sl}/{T})', dict(X, sl=sl, T=T, n_schritt=12)))
    for h in (.840, .865, .875): J.append((f'hoehe {h}', dict(X, sl=S0, T=T0, n_schritt=12, hoehe=h)))
    for F, r in ((40, (0, 1, 0)), (80, (0, 1, 0)), (40, (0, -1, 0)), (80, (0, -1, 0)), (80, (1, 0, 0)), (140, (1, 0, 0)), (80, (-1, 0, 0)), (140, (-1, 0, 0))): J.append((f'stoss {F} N {r}', dict(X, sl=S0, T=T0, n_schritt=14, stoss=F, richtung=r)))
    for s in (1, 2, 3): J.append((f'modellfehler {s}', dict(X, sl=S0, T=T0, n_schritt=12, stoerung=dict(seed=s, m=.15, c=.01))))
    J.append(('glatt mu 0.35', dict(X, sl=S0, T=T0, n_schritt=12, mu=.35)))
    with Pool(11, maxtasksperchild=1) as p: E = p.map(lauf, J, chunksize=1)
    for e in E: print(f"{e['name']:26s} {'OK   ' if e['ok'] else 'STURZ'} t={e['t']:.1f} {e['strecke']:.2f} m  kipp {e['kipp']:.0f}°  waerme {e.get('heiz', 0):.0f} W mech {e.get('mech_plus', 0):.0f}/{e.get('mech_minus', 0):.0f}  {e.get('eff_max')} {e.get('spitze_max')}")
    json.dump(E, open('grenzen.json', 'w'), indent=1)
