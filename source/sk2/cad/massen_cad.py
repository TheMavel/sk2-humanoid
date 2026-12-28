"""Gedruckte und gedrehte Teile aus dem Modell -> Masse, Schwerpunkt, Traegheit je Simulationskoerper (sim/massen_cad.json). Motoren, Akku, Elektronik kommen aus plan2."""
import json, os, numpy as np, trimesh
W = os.environ.get('KOERPER') or os.path.dirname(os.path.dirname(os.path.abspath(__file__))); M = json.load(open(W+'/build/modell.json', encoding='utf8')); Zz = np.load(W+'/build/modell.npz')
ZU = lambda f: 'rumpf' if f in ('hals', 'kopf', 'kiefer') else 'unterarm' if f in ('elle', 'hand', 'da', 'db', 'dc') or f[0] == 'f' and f[1:2].isdigit() else f
P = {}
for n, f in M['frames'].items(): P[n] = np.array(f['off'])+(P[f['parent']] if f['parent'] else 0)
RHO = dict(knochen=1.27e-6, schwarz=1.27e-6, blau=1.27e-6, stahl=7.85e-6*.55, gummisohle=1.2e-6)   # Stahlachsen hohl gerechnet (55 %)
FUELL = dict(kopf=.40, kiefer=.55, hals=.8)                                   # Schaedel: duenne Wand + wenig Fuellung (ANNAHME), sonst voll
K = {}
for t in M['teile']:
    if t['layer'] == 'kabel' or t['layer'] == 'servo' and t['mat'] not in ('blau', 'stahl') or t['mat'] not in RHO: continue      # Kabel und Stecker: sim/k_kabelmasse.json
    v = Zz[f"v{t['i']}"].astype(float)+P[t['frame']]; m = trimesh.Trimesh(v, Zz[f"f{t['i']}"], process=False); mp = m.mass_properties; w = mp['volume']*RHO[t['mat']]*FUELL.get(t['frame'], 1.); sp = mp['center_mass']/1000; I = mp['inertia']*1e-6*w/max(mp['volume'], 1e-9)
    b = ZU(t['frame']); zentral = b in ('becken', 'taille', 'rumpf')
    for s in ((1, -1) if zentral and t['seite'] == 'L' else (1,)): F = np.diag([1, s, 1.]); K.setdefault(b, []).append((w, F@sp, F@I@F))
out = {}
for b, L in K.items():
    m = sum(l[0] for l in L); c = sum(l[0]*l[1] for l in L)/m; I = sum(l[2]+l[0]*((l[1]-c)@(l[1]-c)*np.eye(3)-np.outer(l[1]-c, l[1]-c)) for l in L); m2 = m*1.08       # 8 % fuer Lager, Schrauben, Seile (ANNAHME)
    out[b] = dict(m=m2, c=c.tolist(), I=(I*1.08).tolist()); print(f'{b:14s} {m2:.3f} kg  Schwerpunkt {np.round(c, 3)}')
json.dump(out, open(W+'/sim/massen_cad.json', 'w'), indent=1)
