"""Bewegung -> Filmdaten fuer blender/film.py.  KOERPER=<ordner> python -X utf8 film_daten.py <name> [bew|gang|dreh|zerlegt] [von] [bis] [fps] [tempo]
Schreibt <koerper>/build/film_<name>.npz: je Bild und Teil die Weltmatrix (m), dazu Seil- und Kabelpunkte und feste Requisiten."""
import os, sys, json, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(ROOT, 'sk2', 'cad')]
import pose2 as p2
from geo import trans
from concurrent.futures import ProcessPoolExecutor
MINI = bool(os.environ.get('KOERPER')); LAM = p2.MOD['frames']['becken']['off'][2]/900.; TZ = LAM**.5; OFF = p2.MOD['frames']['becken']['off']; SP = np.diag([1., -1, 1, 1])
def bild(a):
    art, nm, t, ex = a
    if art in ('bew', 'gang'):
        dat = f'bew_{nm}.npz' if art == 'bew' else ('gang_klein.npz' if MINI else 'gang_final.npz'); g = p2.gangbild(dat, t); B = g['basis'].copy(); B[:3, 3] *= LAM; V = B@trans([-x for x in OFF])
    else: g = p2.POSEN['stand']; V = None
    W = {1: p2.fk({**g['z'], **g['l']}, 1), -1: p2.fk({**g['z'], **g['r']}, -1)}
    if V is None: V = trans((0, 0, bild.boden+ex*430*LAM))
    TE = bild.teile; W = {s: {n: V@T for n, T in w.items()} for s, w in W.items()}; M = []; L = []
    for t_ in p2.MOD['teile']:
        for s in ((1, -1) if t_['seite'] == 'L' else (1,)):
            T = W[s][t_['frame']].copy()
            if ex: w = TE.get(t_['teil'], {}).get('weg', {}); w = np.array(w.get(t_['frame'], w.get('*', [0, 0, 0])), float); f = bild.frames.get(t_['frame'], [0, 0, 0]); T = T@trans(w*ex*LAM); T[:3, 3] += (np.array(f, float)*[1, s, 1])*ex*LAM
            M.append(T@SP if s < 0 else T)
    if art != 'zerlegt':
        for c in p2.MOD['seile']:
            for s in ((1, -1) if c['seite'] == 'L' else (1,)): L.append(np.array([(W[s][q[0]]@[q[1], q[2], q[3], 1])[:3] for q in c['pts']]))
        for c in p2.MOD.get('kabel', []):
            for s in ((1, -1) if c['seite'] == 'L' else (1,)): L.append(np.array(p2.kabelpunkte(c, W[s])))
    return np.array(M, np.float32), [np.float32(x) for x in L]
def start(boden, teile, frames): bild.boden, bild.teile, bild.frames = boden, teile, frames
if __name__ == '__main__':
    a = sys.argv[1:]; name, art = a[0], (a[1] if len(a) > 1 else 'bew'); von, bis, fps, tempo = (float(a[i]) if len(a) > i else d for i, d in ((2, 0.), (3, -1.), (4, 30.), (5, 1.)))
    J_ = json.load(open(os.path.join(p2.SK2, 'build', 'teile.json'), encoding='utf8')); _, W0 = p2.welt('stand'); F = np.vstack([np.load(p2.MODELL+'.npz')[f"v{t['i']}"] for t in p2.MOD['teile'] if t['frame'] == 'fuss']); b0 = p2.fk({**p2.POSEN['stand']['z'], **p2.POSEN['stand']['l']}, 1)['fuss']; boden = -float((F@b0[2, :3]+b0[2, 3]).min())
    if art in ('bew', 'gang'):
        d = np.load(os.path.join(p2.SK2, 'sim', f'bew_{name}.npz' if art == 'bew' else ('gang_klein.npz' if MINI else 'gang_final.npz'))); T = float(d['t'][-1]); bis = min(bis if bis > 0 else T, T); z = np.arange(von, bis, tempo/fps/TZ if MINI else tempo/fps); J = [(art, name, float(t), 0.) for t in z]
    elif art == 'dreh': n = int((bis if bis > 0 else 8)*fps); J = [('dreh', name, 0., 0.)]
    else: n = int((bis if bis > 0 else 8)*fps); u = np.linspace(0, 1, n); e = np.clip((.5-np.abs(u-.5))*3.2-.12, 0, 1); e = e*e*(3-2*e); J = [('zerlegt', name, 0., float(x)) for x in e]
    with ProcessPoolExecutor(6, initializer=start, initargs=(boden, J_['teile'], J_['frames'])) as ex: R = list(ex.map(bild, J, chunksize=4))
    info = [dict(i=t['i'], mat=t['mat'], s=s) for t in p2.MOD['teile'] for s in ((1, -1) if t['seite'] == 'L' else (1,))]; seil = [dict(r=c['r'], mat=c['mat'], glatt=c.get('glatt', 0)) for c in p2.MOD['seile'] for _ in range(2 if c['seite'] == 'L' else 1)]+[dict(r=c['r'], mat=c['mat'], glatt=0) for c in p2.MOD.get('kabel', []) for _ in range(2 if c['seite'] == 'L' else 1)]
    REQ = []; Q = lambda x0, x1, y0, y1, z0, z1, m: REQ.append([x0, x1, y0, y1, z0, z1, m]); ball = None
    if art == 'bew':
        sys.path[:0] = [os.path.join(p2.SK2, 'sim'), os.path.join(ROOT, 'sk2', 'sim')]
        if MINI: import klein; S = klein.buch(name)
        else: import drehbuch; S = drehbuch.STUECKE[name]()
        if 'stufen' in S:
            r = S['stufen']
            for i in range(r['n']): Q(r['x0']+r['l']*i, r['x0']+r['l']*r['n']+.32, -.4, .4, r['h']*i, r['h']*(i+1), 'blau' if i % 2 else 'hell')
        if 'stuhl' in S:
            r = S['stuhl']; (p, q), (c, e), z = r['x'], r['y'], r['z']; Q(p, q, c, e, z-.05, z, 'blau'); [Q(x, x+.03, y, y+.03, 0, z-.05, 'hell') for x in (p+.02, q-.05) for y in (c+.01, e-.04)]; [Q(p-.02, p+.01, y, y+.03, z-.05, z+.42, 'hell') for y in (c+.01, e-.04)]; Q(p-.02, p+.005, c+.01, e-.01, z+.22, z+.42, 'blau')
        tj = np.array([j[2] for j in J])
        if 'kiste' in S:
            c = S['kiste']; h = d['hand'][np.searchsorted(d['t'], tj).clip(0, len(d['t'])-1)]; o = (h[:, :3]+h[:, 3:])/2-[0, 0, c['gr'][2]/2] if h.ndim == 2 else (h[:, 0]+h[:, 1])/2-[0, 0, c['gr'][2]/2]; f0 = np.array([.33, 0, c['z']]); o = np.where((tj < c['t'][0]+.05)[:, None] | (tj > c['t'][1]-.05)[:, None], f0, o); o[:, 2] = np.maximum(o[:, 2], c['gr'][2]/2); ball = dict(art='kiste', gr=c['gr'], P=(o*LAM).tolist())
        if 'ball' in S: ball = dict(art='ball', r=S['ball']['r']*LAM, P=(d['obj'][np.searchsorted(d['t'], tj).clip(0, len(d['t'])-1)]*LAM).tolist())
    REQ = [[*(x*LAM for x in r[:6]), r[6]] for r in REQ]; out = dict(M=np.array([r[0] for r in R])); nL = len(R[0][1])
    for k in range(nL):
        pz = {len(r[1][k]) for r in R}; assert len(pz) == 1, (k, pz); out[f'L{k}'] = np.array([r[1][k] for r in R])
    meta = dict(teile=info, seile=seil if nL else [], req=REQ, ding=ball, fps=fps, n=len(J), bilder=n if art == 'dreh' else len(J), art=art, lam=LAM, npz=os.path.join(p2.SK2, 'build', 'modell.npz').replace('\\', '/'), hoehe=1.7*LAM)
    ziel = os.path.join(p2.SK2, 'build', f'film_{name}.npz'); np.savez_compressed(ziel, meta=json.dumps(meta), **out); print(name, art, len(J), 'Bilder', round(os.path.getsize(ziel)/1e6, 1), 'MB')
