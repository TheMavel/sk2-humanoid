"""Posen und Gangbilder fuer SK-2: Weltmatrizen + Seilpunkte als Renderjob.  python -X utf8 pose2.py ../build/job.json"""
import os, sys, json, numpy as np
HIER = os.path.dirname(os.path.abspath(__file__)); SK2 = os.environ.get('KOERPER') or os.path.dirname(HIER); sys.path[:0] = [os.path.join(SK2, 'cad'), HIER, os.path.join(os.path.dirname(SK2), 'cad'), os.path.join(SK2, 'sim'), os.path.join(os.path.dirname(HIER), 'sim')]
from geo import rot, trans, MY
# MODELL=modell_roh: ohne Kabel und Rillen (kabel.py)
MODELL = os.path.join(SK2, 'build', os.environ.get('MODELL', 'modell')); MOD = json.load(open(MODELL+'.json', encoding='utf-8')); ZENTRAL = ('becken', 'taille', 'rumpf', 'hals', 'kopf', 'kiefer')
def fk(pose, seite):
    W = {}
    for n, f in MOD['frames'].items():
        T = (W[f['parent']] if f['parent'] else np.eye(4)) @ trans(f['off'])
        for j, ax, lo, hi, d in f['joints']:
            q = pose.get(j, d); q = -q if seite < 0 and n in ZENTRAL and abs(ax[1]) < .5 else q; T = T @ rot(ax, q)
        W[n] = T
    return {n: MY @ T for n, T in W.items()} if seite < 0 else W
FAUST = {**{f'f{i}_grund': 60 for i in (1, 2, 3, 4)}, **{f'f{i}_mitte': 58 for i in (1, 2, 3, 4)}, 'daumen_opp': 48, 'daumen_mitte': 35, 'daumen_spitze': 30}
LOCKER = dict(f1_grund=16, f2_grund=20, f3_grund=24, f4_grund=28, f1_mitte=20, f2_mitte=22, f3_mitte=24, f4_mitte=26, daumen_opp=30)
POSEN = {
 'stand': dict(z={}, l=dict(LOCKER, schulter_seit=8), r=dict(LOCKER, schulter_seit=8)),
 'gruss': dict(z=dict(kopf_dreh=-12, kopf_nick=2, rumpf_dreh=-4), l=dict(LOCKER, schulter_seit=9, schulter_vor=6, ellbogen=26, unterarm_dreh=-92, huefte_vor=2, knie=6, fuss_nick=4),
   r=dict(schulter_vor=30, schulter_seit=30, schulter_dreh=52, ellbogen=98, unterarm_dreh=-158, hand_nick=-10, f1_grund=2, f2_grund=0, f3_grund=2, f4_grund=4, f1_mitte=6, f2_mitte=6, f3_mitte=7, f4_mitte=9, daumen_opp=12, huefte_vor=9, knie=9, fuss_nick=0)),
 'seit': dict(z={}, l=dict(LOCKER, schulter_seit=62, schulter_vor=12, ellbogen=48), r=dict(LOCKER, schulter_seit=8)),
 'heben': dict(z=dict(kopf_nick=6), l=dict(LOCKER, schulter_vor=78, schulter_seit=8, ellbogen=22, unterarm_dreh=-20), r=dict(LOCKER, schulter_vor=20, schulter_seit=60, ellbogen=70)),
 'hocke': dict(z=dict(rumpf_nick=18), l=dict(LOCKER, huefte_vor=62, knie=92, fuss_nick=30, schulter_vor=50, ellbogen=30), r=dict(LOCKER, huefte_vor=62, knie=92, fuss_nick=30, schulter_vor=50, ellbogen=30)),
}
_G = {}
def gangbild(datei, t):
    """Pose aus dem Simulationsprotokoll zur Zeit t."""
    import plan2
    if datei not in _G: _G[datei] = dict(np.load(os.path.join(SK2, 'sim', datei)))
    L = _G[datei]; k = int(np.searchsorted(L['t'], t)); G = plan2.baue()['gel']; q = {g: float(np.degrees(L['q'][k][i])) for i, g in enumerate(G)}; kurz = lambda s: {g[:-1]: v for g, v in q.items() if g[-1] == s and g[:-1] in plan2.ANTRIEB}
    ze = {g: v for g, v in q.items() if g in plan2.ANTRIEB}; B = np.eye(4); B[:3, :3] = L['R'][k]; B[:3, 3] = L['p'][k]*1000
    return dict(z=ze, l={**LOCKER, **kurz('L')}, r={**LOCKER, **kurz('R')}, basis=B)
def kabelpunkte(c, W):
    """Kabel als Punktfolge in der Welt: fest am Knochen, frei (feste Laenge) ueber die Gelenke."""
    from schlaufe import schlaufe
    x = lambda q: (W[q[0]]@[*q[1:4], 1])[:3]; Q = [x(q) for q in c['pts']]; P = []; n = lambda v: v/np.linalg.norm(v)
    for i, q in enumerate(Q):
        P.append(q)
        if i in c['frei']: m = c['frei'].index(i); P += list(schlaufe(q, n(q-Q[i-1]), Q[i+1], n(Q[i+2]-Q[i+1]), c['L'][m], W[c['pts'][i][0]][:3, :3]@np.array(c['bauch'][m], float))[0][1:-1])
    return P
def welt(name):
    p = POSEN[name] if isinstance(name, str) and name in POSEN else gangbild(*name.split('@')[:1], float(name.split('@')[1])); W = {1: fk({**p['z'], **p['l']}, 1), -1: fk({**p['z'], **p['r']}, -1)}
    if 'basis' in p: V = p['basis'] @ trans((0, 0, -900))
    elif os.environ.get('KOERPER'):                                             # anderer Koerper: Sohle aus dem Netz
        Zs = np.load(MODELL+'.npz'); F = np.vstack([Zs[f"v{t['i']}"] for t in MOD['teile'] if t['frame'] == 'fuss']); V = trans((0, 0, -min((F@W[s]['fuss'][2, :3]+W[s]['fuss'][2, 3]).min() for s in (1, -1))))
    else: V = trans((0, 0, -min((W[s]['fuss'] @ [x, 0, -68, 1])[2] for s in (1, -1) for x in (-55, 175))))
    W = {s: {n: V @ T for n, T in w.items()} for s, w in W.items()}; teile, seile = [], []
    for t in MOD['teile']:
        for s in ((1, -1) if t['seite'] == 'L' else (1,)): teile.append(dict(i=t['i'], mat=t['mat'], layer=t['layer'], region=t['region'], frame=t['frame'], s=s, M=W[s][t['frame']].tolist()))
    for c in MOD['seile']:
        for s in ((1, -1) if c['seite'] == 'L' else (1,)): seile.append(dict(P=[np.round((W[s][q[0]] @ [q[1], q[2], q[3], 1])[:3], 2).tolist() for q in c['pts']], r=c['r'], glatt=c.get('glatt', 0), mat=c['mat'], muskel=c['muskel'], region=c['region']))
    for c in MOD.get('kabel', []):
        for s in ((1, -1) if c['seite'] == 'L' else (1,)): seile.append(dict(P=[np.round(q, 2).tolist() for q in kabelpunkte(c, W[s])], r=c['r'], glatt=0, mat=c['mat'], muskel=c['id'], region='Kabel'))
    return dict(teile=teile, seile=seile), W
if __name__ == '__main__':
    job = json.load(open(sys.argv[1], encoding='utf-8')); out = {}
    for sh in job['shots']:
        if sh['pose'] not in out: out[sh['pose']] = welt(sh['pose'])
        if 'an' in sh: fr, s, p = sh['an']; sh['target'] = (out[sh['pose']][1][s][fr] @ [*p, 1])[:3].tolist()
    job['posen'] = {k: v[0] for k, v in out.items()}; job['root'] = SK2.replace('\\', '/'); job['npz'] = os.path.join(SK2, 'build', 'modell.npz').replace('\\', '/'); job.setdefault('out', 'renders'); json.dump(job, open(sys.argv[1].replace('.json', '_fertig.json'), 'w'))
