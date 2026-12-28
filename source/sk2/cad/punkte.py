"""Oberflaechenpunkte aller Teile und Seile je Frame, fuer schnelle Platzsuche (kabel.py)."""
import numpy as np, pose2
MOD = pose2.MOD
def lade(d=1.3, ohne=()):
    """{(frame, seite): Punkte}, dazu {.. 'druck'}: nur gedruckte Teile. d: mm2 je Punkt."""
    Z = np.load(pose2.MODELL+'.npz'); rng = np.random.default_rng(0); P, D = {}, {}
    for t in MOD['teile']:
        if t['teil'] in ohne or t['layer'] == 'kabel' or t['teil'] == 'Kabelhalter': continue
        v, f = Z[f"v{t['i']}"].astype(float), Z[f"f{t['i']}"]; a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]; A = np.linalg.norm(np.cross(b-a, c-a), axis=1)/2; n = rng.poisson(A/d); i = np.repeat(np.arange(len(f)), n); u, w = rng.random((2, len(i))); m = u+w > 1; u[m], w[m] = 1-u[m], 1-w[m]
        q = np.vstack([a[i]+u[:, None]*(b-a)[i]+w[:, None]*(c-a)[i], v]); k = (t['frame'], t['seite']); P.setdefault(k, []).append(q)
        if t['layer'] == 'knochen' and t['mat'] in ('knochen', 'schwarz', 'blau'): D.setdefault(k, []).append(q)
    return {k: np.vstack(v) for k, v in P.items()}, {k: np.vstack(v) for k, v in D.items()}
def seile(schritt=2., ohne=()):
    """{(frame, seite): Punkte} der Seilstuecke, die ganz im selben Frame liegen, plus Liste der Stuecke zwischen zwei Frames."""
    S, F = {}, []
    for c in MOD['seile']:
        if c['mat'] in ('strom', 'daten') or c['muskel'] in ohne: continue
        for p, q in zip(c['pts'], c['pts'][1:]):
            a, b = np.array(p[1:]), np.array(q[1:]); n = int(np.linalg.norm(b-a)/schritt)+2
            if p[0] == q[0]: S.setdefault((p[0], c['seite']), []).append(a+(b-a)*np.linspace(0, 1, n)[:, None])
            else: F.append((p, q, c['r'], c['seite']))
    return {k: np.vstack(v) for k, v in S.items()}, F
