"""Schwebt etwas? Abstand jedes Knochenstuecks zum naechsten anderen festen Teil im selben Frame.  python -X utf8 lose.py"""
import numpy as np, pruefen as p, manifold3d as m3
from geo import man
Z = np.load(p.pose2.MODELL+'.npz'); F = {}
for t in p.MOD['teile']:
    if t['mat'] in ('augering', 'linse', 'rohr') or t['layer'] == 'gummi': continue
    for c in man(Z[f"v{t['i']}"], Z[f"f{t['i']}"]).decompose(): F.setdefault(t['frame'], []).append((t['mat'], c, t['region']))
n = 0
for f, L in F.items():
    for i, (m, c, r) in enumerate(L):
        if m == 'gummisohle': continue
        b = c.bounding_box(); g = [(c.min_gap(d, 12.), m2, round(d.volume()/1000, 1)) for j, (m2, d, _) in enumerate(L) if j != i and all(b[k] < d.bounding_box()[k+3]+12 and d.bounding_box()[k] < b[k+3]+12 for k in range(3))]; k = min(g, key=lambda x: x[0], default=(12, '-', 0))
        # zusammenhaengend: Graph ueber Beruehrung
        L[i] = (m, c, r)
    # Komponenten ueber Beruehrung (< .35 mm)
    N = len(L); par = list(range(N))
    def w(a):
        while par[a] != a: a = par[a]
        return a
    for i in range(N):
        bi = L[i][1].bounding_box()
        for j in range(i):
            bj = L[j][1].bounding_box()
            if w(i) != w(j) and all(bi[k] < bj[k+3]+.4 and bj[k] < bi[k+3]+.4 for k in range(3)) and L[i][1].min_gap(L[j][1], 1.) < .35: par[w(i)] = w(j)
    G = {}
    for i in range(N): G.setdefault(w(i), []).append(i)
    if len(G) > 1:
        S = sorted(G.values(), key=lambda q: -sum(L[i][1].volume() for i in q)); haupt = S[0]
        for q in S[1:]:
            d, j = min(((L[i][1].min_gap(L[k][1], 40.), L[k][0]) for i in q for k in haupt), key=lambda x: x[0]); b = np.array([L[i][1].bounding_box() for i in q]); n += 1
            print(f"{f:13s} {L[q[0]][2]:7s} {'+'.join(sorted({L[i][0] for i in q})):16s} {sum(L[i][1].volume() for i in q)/1000:6.1f} cm3 bei {np.round((b[:, :3].min(0)+b[:, 3:].max(0))/2).astype(int).tolist()}  Luft {d:.1f} mm zu {j}")
print(n, 'schwebende Gruppen')
