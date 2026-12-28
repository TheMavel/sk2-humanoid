"""Verkabelung: sucht fuer jedes Kabel den Weg am Knochen entlang, setzt Stecker und Klemmen, legt Schlaufen ueber die Gelenke.
python -X utf8 kabel.py [name ...]  -> build/kabel.json (liest koerper2.py und die Web-Ansicht)
Punkte lokal je Frame, linke Seite. Ueber ein Gelenk laeuft das Kabel frei: feste Laenge, zwischen zwei Klemmen."""
import os, sys, json, time, hashlib, copy, numpy as np
os.environ['MODELL'] = 'modell_roh'                                           # Wegsuche am Modell ohne Kabel und Rillen: vorher OHNE_KABEL=1 python koerper2.py
from concurrent.futures import ProcessPoolExecutor
from scipy.ndimage import distance_transform_edt as edt, map_coordinates
from skimage.graph import MCP_Geometric
import pose2, punkte
from pruefen import SEILPOSEN
SK2 = pose2.SK2; MOD = pose2.MOD; H = 2.
nrm = lambda v: np.asarray(v, float)/np.linalg.norm(v)
# ---------- freie Schlaufe: feste Laenge, die Enden stehen in Klemmenrichtung, der Ueberschuss woelbt sich in Richtung b ----------
from schlaufe import NK, IT, schlaufe
def biegeradius(P):
    a, b, c = P[:-2], P[1:-1], P[2:]; A = np.linalg.norm(np.cross(b-a, c-a), axis=1)/2; return float(np.min(np.linalg.norm(b-a, axis=1)*np.linalg.norm(c-b, axis=1)*np.linalg.norm(c-a, axis=1)/np.maximum(4*A, 1e-9)))
# ---------- Hindernisse eines Frames ----------
GEL = [(j[0], j[2], j[3]) for f in MOD['frames'].values() for j in f['joints']]; HAND = ('f1', 'f2', 'f3', 'f4', 'da', 'db', 'dc', 'hand')
def haltungen():
    L = [dict(p) for p in SEILPOSEN]
    for g, a, b in GEL:
        if g[:2] in ('f1', 'f2', 'f3', 'f4') or g.startswith('daumen') or g == 'kiefer': continue
        L += [{g: float(w)} for w in np.linspace(a, b, 5)]
    return L
_P = {}; _R = {}; NUR = {}                                                       # NUR['nur']: nur diese Stuecke (Kabel, Nr.) neu, die uebrigen aus NUR['alt']
def daten():
    if not _P:
        _P['fein'], _P['druck'] = punkte.lade(1.2); _P['seil'], _P['frei'] = punkte.seile(); rng = np.random.default_rng(1)
        _P['grob'] = {k: v[rng.permutation(len(v))[:max(300, len(v)//5)]] for k, v in _P['fein'].items() if not any(k[0].startswith(h) for h in HAND[:-1])}
    return _P
class Raum:
    """Raster um den Frame: Abstand zu festen Teilen, zu Bewegtem und Seilen, naechster Druckteil-Punkt."""
    def __init__(s, frame, lo, hi, ohne=()):
        D = daten(); s.lo = np.array(lo, float); s.n = np.ceil((np.array(hi)-lo)/H).astype(int); s.f = frame; G = [np.zeros(s.n, bool) for _ in range(3)]
        sch = hashlib.md5(open(pose2.MODELL+'.npz', 'rb').read()+repr((s.lo.tolist(), s.n.tolist(), haltungen())).encode()).hexdigest(); ab = f'{SK2}/build/raum_{frame}.npz'
        if os.path.exists(ab) and str(np.load(ab)['sch']) == sch: G = [*np.load(ab)['G']]
        else: s.fuelle(D, G, frame); np.savez_compressed(ab, G=np.array(G), sch=sch)
        s.d = [edt(~g)*H if g.any() else np.full(s.n, 99.) for g in G[:2]]; s.dd, s.ix = edt(~G[2], return_indices=True) if G[2].any() else (np.full(s.n, 99.), None); s.dd = s.dd*H; s.belegt = np.zeros(s.n, bool); s.db = np.full(s.n, 99.)
    def fuelle(s, D, G, frame):
        def setz(g, P):
            i = np.floor((P-s.lo)/H).astype(int); ok = ((i >= 0) & (i < s.n)).all(1); g[tuple(i[ok].T)] = True
        sp = np.array([1, -1, 1])
        for (f, sd), P in D['fein'].items():
            if f != frame: continue
            setz(G[0], P)
            if sd == 'L' and (frame, 'C') in D['fein']: setz(G[0], P*sp)          # Gegenseite im selben Mittelteil
        for (f, sd), P in D['druck'].items():
            if f == frame:
                setz(G[2], P)
                if sd == 'L' and (frame, 'C') in D['fein']: setz(G[2], P*sp)
        for (f, sd), P in D['seil'].items():
            if f == frame:
                setz(G[1], P)
                if sd == 'L' and (frame, 'C') in D['fein']: setz(G[1], P*sp)
        ecke = np.array([[x, y, z, 1] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float); hi_ = s.lo+s.n*H; ges = {}
        for p in haltungen():
            W = {q: pose2.fk(p, q) for q in (1, -1)}; I = np.linalg.inv(W[1][frame])
            for (f, sd), P in [*D['grob'].items(), *[(k, v) for k, v in D['seil'].items() if not any(k[0].startswith(h) for h in HAND[:-1])]]:
                if f == frame: continue
                for q in ((1, -1) if sd == 'L' else (1,)):
                    T = I@W[q][f]; k = (f, sd, q, len(P)); t_ = np.round(T, 2)
                    if any(np.allclose(t_, x, atol=.02) for x in ges.get(k, [])): continue
                    ges.setdefault(k, []).append(t_); Q = P[:: 1 if len(P) < 4000 else 1]@T[:3, :3].T+T[:3, 3]
                    if (Q.min(0) < hi_).all() and (Q.max(0) > s.lo).all(): setz(G[1], Q)
            for a, b, r, sd in D['frei']:
                for q in ((1, -1) if sd == 'L' else (1,)):
                    A, B = [(I@W[q][x[0]]@[*x[1:], 1])[:3] for x in (a, b)]; m = int(np.linalg.norm(B-A)/2)+2; setz(G[1], A+(B-A)*np.linspace(0, 1, m)[:, None])
    def zu(s, p): return tuple(np.clip(np.floor((np.asarray(p)-s.lo)/H).astype(int), 0, s.n-1))
    def wert(s, F, P): return map_coordinates(F, ((np.asarray(P)-s.lo)/H-.5).T, order=1, mode='nearest')
    def eng(s, r): return np.minimum(np.minimum(s.d[0]-r-.6, s.d[1]-r-1.6), s.db-r-.4)
    def weg(s, a, b, r, frei=(), a0=None, b0=None, rm=0.):
        """guenstigster Weg a -> b: nah am Knochen, mit Abstand zu allem. frei: Punkte, um die herum die Enge erlaubt ist (Stecker, Klemmen, Bohrungen)."""
        s.halt = r+3.2; E = s.eng(r); zu = E < 0; frisch = np.zeros(s.n, bool)
        for q, R in [(a, r+4.5), (b, r+4.5), *frei]:
            i0 = np.clip(np.floor((np.asarray(q)-R-s.lo)/H).astype(int), 0, s.n); i1 = np.clip(np.ceil((np.asarray(q)+R-s.lo)/H).astype(int)+1, 0, s.n); u = tuple(slice(*x) for x in zip(i0, i1)); g = np.meshgrid(*[(s.lo[k]+H*(np.arange(i0[k], i1[k])+.5)-q[k])**2 for k in range(3)], indexing='ij', sparse=True); nah = g[0]+g[1]+g[2] < R*R; frisch[u] |= nah & zu[u]; zu[u] &= ~nah
        Es = np.clip(E, -4, 4); s.ge = np.stack(np.gradient(Es), -1); s.gd = np.stack(np.gradient(s.dd), -1); s.Es = Es; best = None; fe = np.minimum(s.d[0], s.d[1]); m0 = None
        for nah_, weit in ((.22, 2.), (.10, 4.), (.03, 7.)):                       # erst dicht am Knochen, dann mit immer mehr Luft
            C = 1+nah_*np.clip(s.dd-r-2, 0, 14)+1.2*np.clip(weit-E, 0, weit); C[frisch] = 6.; C[zu] = -1; m = MCP_Geometric(C, fully_connected=True); ko, _ = m.find_costs([s.zu(a)], [s.zu(b)])
            if not np.isfinite(ko[s.zu(b)]): return None
            P = s.lo+(np.array(m.traceback(s.zu(b)))+.5)*H; P[0], P[-1] = a, b; P = np.vstack([a0, P, b0]); P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > .3]]
            for druck, zug, f in ((.45, .03, 1.12), (.25, .03, 1.2), (.45, .07, 1.12), (.25, .08, 1.25), (.12, .05, 1.2), (.03, .05, 1.2)):      # mehrere Abstimmungen, die beste zaehlt
                Q = s.glatt(P, frei[0][1], frei[1][1], rm*f, druck, zug); l = float(np.linalg.norm(np.diff(Q, axis=0), axis=1).sum()); rb = biegeradius(Q[1:-1]); e = float((s.wert(fe, Q[3:-3])-r).min()) if len(Q) > 7 else 9.; sc = 12*max(0, 1-rb/rm)+20*max(0, FEST*1.05-rb/rm)+1.*max(0, .3-e)+3*max(0, -1.5-e)+.006*l
                if best is None or sc < best[0]: best = (sc, Q, rb/rm, e)
                if rb >= rm and e >= .3: break
            if best[2] > FEST*1.05 and best[3] > -1.: break
        return best[1]
    def glatt(s, P, ea=8., eb=8., rm=0., druck=.45, zug=.03):
        """Weg ausrunden: Biegesteife gegen Abstand zu allem, mit leichtem Zug zum Knochen. Die beiden ersten und letzten Punkte stehen in Steckerrichtung."""
        def teile(P):
            L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = max(8, int(L[-1]/4)+1); return np.stack([np.interp(np.linspace(0, L[-1], n), L, P[:, k]) for k in range(3)], 1)
        A, B = P[:2].copy(), P[-2:].copy(); ta, tb = nrm(A[1]-A[0]), nrm(B[1]-B[0]); P = teile(P); Es = s.Es; zieh = lambda X, f: np.stack([s.wert(f[..., k], X) for k in range(3)], 1)
        for it in range(500):
            if it % 60 == 59: P = teile(P)
            h = min(np.linalg.norm(np.diff(P, axis=0), axis=1).mean(), 4.5); P[1] = P[0]+ta*h; P[-2] = P[-1]-tb*h; X = P[2:-2]; e = s.wert(Es, X); fr = np.minimum(np.linalg.norm(X-A[0], axis=1)-ea, np.linalg.norm(X-B[1], axis=1)-eb); w = np.clip(fr/4, 0, 1)[:, None]
            g = zieh(X, s.ge); dr = druck*(1 if it < 380 else (500-it)/120+.12); g /= np.linalg.norm(g, axis=1, keepdims=True)+.15; P[2:-2] = X+.55*((-P[:-4]+4*P[1:-3]+4*P[3:-1]-P[4:])/6-X)+zug*((P[1:-3]+P[3:-1])/2-X)+w*g*np.clip(.9-e, 0, 3)[:, None]*dr-zieh(X, s.gd)*np.clip(s.wert(s.dd, X)-s.halt, 0, 6)[:, None]*.03
            if it > 200 and rm:                                                   # kleinster Biegeradius als feste Bedingung: Pfeilhoehe je Dreiergruppe hoechstens h1 h2 / 2R
                m = np.ones(len(P)); m[:2] = m[-2:] = 0
                for _ in range(6):
                    a, b, c = P[:-2], P[1:-1], P[2:]; h1 = np.linalg.norm(b-a, axis=1); h2 = np.linalg.norm(c-b, axis=1); q = (h1/(h1+h2))[:, None]; v = b-a*(1-q)-c*q; l = np.linalg.norm(v, axis=1); u = np.maximum(l-h1*h2/(2*rm), 0)/np.maximum(l, 1e-6); w0 = m[1:-1]+.25*m[:-2]+.25*m[2:]; g = (.7*u/np.maximum(w0, .25))[:, None]*v; D_ = np.zeros_like(P); D_[1:-1] -= g; D_[:-2] += g*.5; D_[2:] += g*.5; P = P+D_*m[:, None]
                    v = np.diff(P, axis=0); l = np.linalg.norm(v, axis=1); g = (.45*(l-l.mean())/np.maximum(l, 1e-6)/np.maximum(m[:-1]+m[1:], 1))[:, None]*v; D_ = np.zeros_like(P); D_[:-1] += g; D_[1:] -= g; P = P+D_*m[:, None]      # gleichmaessige Teilung
        return P
    def merke(s, P, r, neu=True):
        """verlegtes Kabel wird Hindernis fuer die naechsten."""
        for a, b in zip(P, P[1:]):
            for t in np.linspace(0, 1, 5): s.belegt[s.zu(a+(b-a)*t)] = True
        if neu: s.db = edt(~s.belegt)*H-r
    def knochen(s, p):
        """naechster Punkt auf einem Druckteil."""
        if s.ix is None: return None
        i = s.zu(p); j = [int(s.ix[k][i]) for k in range(3)]; return s.lo+(np.array(j)+.5)*H
# ---------- Kabelplan ----------
import knochen as kn
M_ = lambda name, d=None, w=None: dict(art='M', name=name, d=d, w=w)         # Motorstecker; d: Richtung (sonst gesucht), w: 'n' = Kabel laufen laengs der Motorachse
P_ = lambda f, p, d=None, eng=0, klemme=1: dict(art='P', f=f, p=np.array(p, float), d=None if d is None else nrm(d), eng=eng, klemme=klemme)      # fester Punkt; d: Laufrichtung, eng: Radius, in dem Material weichen darf (Bohrung)
HINTEN = 6.8                                                                  # Steckerabstand von der Rueckseite; kabelplan.py kann ihn aendern
exec(open(os.path.join(SK2, 'cad', 'kabelplan.py'), encoding='utf8').read())
STECK = {(q['name']): q for q in MOD['stecker']}               # Stecker sitzt laut Datenblattzeichnung (RS00) 6,8 mm vor der Rueckseite am Umfang; RS02 genauso ANGENOMMEN
def stecker(q, d, w='t'):
    """Steckermitte und die beiden Kabelabgaenge (rein, raus)."""
    n = np.array(q['n']); c = np.array(q['front'])-n*(q['l']-HINTEN); d = nrm(np.asarray(d, float)-n*np.dot(d, n)); t = n if w == 'n' else np.cross(n, d); a = c+d*(q['r']+7); return c, d, t, [a+t*9, a-t*9]
def welt(f, p, s=1, pose={}): return (pose2.fk(pose, s)[f]@[*p, 1])[:3]
def q_arm(k, z, l):
    """am Gelenkuebergang darf der Halter laenger sein."""
    return z < 6 or z > l-6
def frame_arbeit(f):
    """alle Kabelstuecke im Frame f der Reihe nach verlegen."""
    t0 = time.time(); aus = []; log = []; W = pose2.fk({}, 1); I = np.linalg.inv(W[f]); JOB = []
    for k in PLAN:
        for i, k_ in enumerate(k['w']): k_['i'] = i
        f_ = lambda q: STECK[q['name']]['frame'] if q['art'] == 'M' else q['f']; ort = lambda q: np.array(STECK[q['name']]['front']) if q['art'] == 'M' else q['p']
        JOB += [(k, i) for i in range(len(k['w'])) if f_(k['w'][i]) == f]
    if not JOB: return f, [], {}, []
    P = daten()['fein']; Q = np.vstack([v for (g, sd), v in P.items() if g == f]); lo, hi = Q.min(0)-26, Q.max(0)+26
    if (f, 'C') in P and (f, 'L') in P: m = max(-lo[1], hi[1]); lo[1], hi[1] = -m, m
    if f not in _R: _R[f] = Raum(f, lo, hi)
    R = copy.copy(_R[f]); R.d = [R.d[0].copy(), R.d[1]]; R.belegt = np.zeros(R.n, bool); R.db = np.full(R.n, 99.); ST = {}
    # 1. Stecker drehen: freier Platz radial, nah an den Nachbarn
    for k, i in JOB:
        q = k['w'][i]
        if q['art'] != 'M' or q['name'] in ST: continue
        s = STECK[q['name']]; n = np.array(s['n']); nb = [(I@[*welt(f_(k['w'][j]), ort(k['w'][j])), 1])[:3] for j in (i-1, i+1) if 0 <= j < len(k['w'])]; r = LEITUNG[k['typ']][1]; u = nrm(np.cross(n, (.13, .31, .94))); v = np.cross(n, u); best = None; E = R.eng(r)
        for w in np.arange(0, 360, 10) if q['d'] is None else [None]:
            d = np.array(q['d'], float) if w is None else u*np.cos(np.radians(w))+v*np.sin(np.radians(w)); c, d, t, ab = stecker(s, d, q['w']); pr = np.array([c+d*(s['r']+h)+t*z for h in (7, 11, 16) for z in (-11, 0, 11)]+[c+d*(s['r']+7)+t*z for z in (-17, 17)]); e = np.clip(R.wert(E, pr), -3, 5); sc = 6*e.min()+e.mean()-.10*sum(np.linalg.norm(c+d*s['r']-x) for x in nb)
            if best is None or sc > best[0]: best = (sc, d, e.min())
        ST[q['name']] = dict(d=best[1].tolist(), w=q['w'] or 't', frei=round(float(best[2]), 1)); c, d, t, ab = stecker(s, best[1], q['w'])
        sp = [1, -1] if (f, 'C') in P and s['seite'] == 'L' else [1]
        for y in sp:
            for h in np.arange(1, 13, 1.5):
                for z in np.arange(-9, 10, 3): R.d[0][R.zu((c+d*(s['r']+h)+t*z)*[1, y, 1])] = 0
        R.d[0] = edt(R.d[0] > 0)*H if len(ST) else R.d[0]
    # 2. Wege
    if NUR:
        for (id_, i), T in NUR['alt'].items():
            if T['f'] != f or (id_, i) in NUR['nur']: continue
            k = next(k for k in PLAN if k['id'] == id_)
            for y in ((1, -1) if k['seite'] == 'L' and (f, 'C') in P else (1,)): R.merke(np.array(T['P'])*[1, y, 1], LEITUNG[k['typ']][1], False)
        R.db = edt(~R.belegt)*H-2.
    def knoten(k, i, richt):
        """Punkt und Laufrichtung am Knoten i; richt -1: ankommend, +1: abgehend."""
        q = k['w'][i]
        if q['art'] == 'P': return q['p'], q['d'], q['eng']
        s = STECK[q['name']]; sp = np.array([1, -1, 1]) if q.get('spiegel') else np.ones(3); c, d, t, ab = stecker(s, ST[q['name']]['d'], ST[q['name']]['w']); nb = [None if not 0 <= j < len(k['w']) else (I@[*welt(f_(k['w'][j]), ort(k['w'][j])), 1])[:3]*(sp if q.get('spiegel') and f_(k['w'][j]) == f else 1) for j in (i-1, i+1)]
        A, B = ab; an = lambda a, b: (0 if a is None else np.linalg.norm(a-A))+(0 if b is None else np.linalg.norm(b-B))
        e = [A, B] if an(*nb) <= an(*nb[::-1]) else [B, A]; p = e[0 if richt < 0 else 1]; return p*sp, nrm((c+d*(s['r']+7)-p) if richt < 0 else (p-c-d*(s['r']+7)))*sp, 8
    for k, i in sorted(JOB, key=lambda j: ({'haupt': 0, 'mark': 1, 'arm': 2, 'bein': 2}.get(j[0]['typ'], 3), PLAN.index(j[0]), j[1])):
        if i+1 >= len(k['w']) or f_(k['w'][i+1]) != f: continue
        if NUR and (k['id'], i) not in NUR['nur']: continue
        r = LEITUNG[k['typ']][1]; (a, da, ea), (b, db, eb) = knoten(k, i, 1), knoten(k, i+1, -1); a_, b_ = a if da is None else a+da*min(6, np.linalg.norm(b-a)/3), b if db is None else b-db*min(6, np.linalg.norm(b-a)/3)
        if k.get('direkt') or np.linalg.norm(b-a) < 14 or min(ea, eb) > 40: Pf = np.array([a, a_, b_, b])
        else:
            Pf = R.weg(a_, b_, r, [(a, max(ea, r+2)), (b, max(eb, r+2))], a, b, LEITUNG[k['typ']][2])
            if Pf is None: log.append(f"{k['id']}: kein Weg in {f} {np.round(a).tolist()} -> {np.round(b).tolist()}"); Pf = np.array([a, a_, b_, b])
        Pf = Pf[np.r_[True, np.linalg.norm(np.diff(Pf, axis=0), axis=1) > .3]]; R.merke(Pf, r)
        if k['seite'] == 'L' and (f, 'C') in P: R.merke(Pf*[1, -1, 1], r)
        e = R.wert(np.minimum(R.d[0], R.d[1]), Pf[3:-3])-r if len(Pf) > 7 else np.array([9.]); kl = []
        # Klemmen: alle 45 mm, wo ein Druckteil nah ist
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Pf, axis=0), axis=1))]; ziel = np.arange(24, L[-1]-18, 45) if L[-1] > 60 else []; ziel = [*ziel]
        for q, l0 in ((k['w'][i], 3.), (k['w'][i+1], L[-1]-3.)):
            if q['art'] == 'P' and q['klemme'] and q['d'] is not None and q['eng'] in (5, 6): ziel.append(l0)
        for z in ziel:
            p = np.array([np.interp(z, L, Pf[:, j]) for j in range(3)]); t = nrm(np.array([np.interp(min(z+3, L[-1]), L, Pf[:, j])-np.interp(max(z-3, 0), L, Pf[:, j]) for j in range(3)])); kp = R.knochen(p)
            if kp is not None and r < np.linalg.norm(kp-p) < (62 if q_arm(k, z, L[-1]) else 30): kl.append(dict(p=p.round(2).tolist(), t=t.round(3).tolist(), k=kp.round(2).tolist(), r=r))
        rb = biegeradius(Pf[1:-1]) if len(Pf) > 7 else 99.; aus.append(dict(id=k['id'], i=i, f=f, biege=round(rb, 1), P=Pf.round(2).tolist(), luft=round(float(e.min()), 1), klemmen=kl, laenge=float(L[-1])))
    return f, aus, ST, log+[f'{f}: {time.time()-t0:.0f} s']
FEST = .75                                                                    # fest verlegt genuegen drei Aderdurchmesser, bewegt gelten vier (LEITUNG)
def boegen(TE, still=False):
    """kleinster Biegeradius jedes festen Laufs, auch ueber die Nahtstellen der Teilstuecke hinweg."""
    aus = []
    for k in PLAN:
        L = []; w = LEITUNG[k['typ']][2]*FEST
        for i in range(len(k['w'])):
            if (k['id'], i) not in TE: continue
            T = TE[k['id'], i]; P = np.array(T['P'])
            if L and L[-1][0] == T['f'] and not (k['typ'] in ('servo', 'arm') and k['w'][i]['art'] == 'P' and k['w'][i]['d'] is None) and np.linalg.norm(L[-1][1][-1]-P[0]) < .5: L[-1][1] = np.vstack([L[-1][1], P[1:]])
            else: L.append([T['f'], P])
        for f, P in L:
            P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > .05]]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
            if l[-1] < 9: continue
            Q = np.stack([np.interp(np.linspace(0, l[-1], int(l[-1]/3.5)+1), l, P[:, j]) for j in range(3)], 1)
            for _ in range(2): Q[1:-1] = (Q[:-2]+2*Q[1:-1]+Q[2:])/4
            R_ = np.array([biegeradius(Q[j:j+3]) for j in range(len(Q)-2)]); j = int(R_.argmin()); aus.append((k['id'], f, round(float(R_[j]), 1), w))
            if R_[j] < w and not still: print(f"   Bogen zu eng: {k['id']} in {f} bei {np.round(Q[j+1]).tolist()}: {R_[j]:.1f} < {w:.1f}")
    return aus
# ---------- zusammensetzen, Schlaufen auslegen, in Bewegung pruefen ----------
def ketten(ST, TE):
    """je Kabel: Punkte [(frame, p)] und Stellen, an denen es frei ueber ein Gelenk laeuft."""
    aus = []
    for k in PLAN:
        P = []; frei = []; W = k['w']; f_ = lambda q: STECK[q['name']]['frame'] if q['art'] == 'M' else q['f']
        for i, q in enumerate(W):
            if (k['id'], i) in TE:
                T = TE[k['id'], i]; neu = [(T['f'], np.array(p)) for p in T['P']]
                if P and P[-1][0] == T['f'] and np.linalg.norm(P[-1][1]-neu[0][1]) < .5: neu = neu[1:]
                elif P and P[-1][0] != T['f']: frei.append(len(P)-1)
                P += neu
            elif i and (k['id'], i-1) in TE: pass
            else:
                neu = [(q['f'], q['p']-q['d']*3), (q['f'], q['p']+q['d']*3)] if q['art'] == 'P' else None
                if neu is None:                                               # Motorstecker am Ende einer freien Strecke
                    s = STECK[q['name']]; c, d, t, ab = stecker(s, ST[q['name']]['d'], ST[q['name']]['w']); w0 = pose2.fk({}, 1); vor = (np.linalg.inv(w0[s['frame']])@w0[P[-1][0]]@[*P[-1][1], 1])[:3]; a = min(ab, key=lambda x: np.linalg.norm(x-vor)); z = c+d*(s['r']+7); neu = [(s['frame'], a), (s['frame'], a+(z-a)*.35)]
                if P and P[-1][0] != neu[0][0]: frei.append(len(P)-1)
                P += neu
        aus.append(dict(id=k['id'], typ=k['typ'], seite=k['seite'], P=P, frei=frei, enden=[W[0]['art'] == 'P', W[-1]['art'] == 'P'], straff=[STRAFF.get((P[j][0], P[j+1][0]), 0) if 'STRAFF' in globals() else 2 if (P[j][0], P[j+1][0]) == ('rumpf', 's1') else int(P[j][0] in ('elle', 'kopf')) for j in frei]))
    return aus
def enden(K, j, W):
    """Endpunkte und Richtungen der freien Strecke j in der Haltung W."""
    P = K['P']; x = lambda q: (W[q[0]]@[*q[1], 1])[:3]; u = lambda q, p: W[q[0]][:3, :3]@nrm(q[1]-p[1]); return x(P[j]), u(P[j], P[j-1]), x(P[j+1]), u(P[j+2], P[j+1])
def pruefe(a):
    """eine Haltung: Laengen, Biegeradien und Abstaende aller freien Strecken."""
    from scipy.spatial import cKDTree
    K, L, B_, p, *luft = a; luft = luft[0] if luft else True; W = pose2.fk(p, 1); WR = pose2.fk(p, -1); D = daten(); o = {}
    if 'baum' not in _P: _P['baum'] = {k: cKDTree(v[::3]) for k, v in D['fein'].items()}; _P['sb'] = {k: cKDTree(v) for k, v in D['seil'].items()}
    for n, k in enumerate(K):
        r = LEITUNG[k['typ']][1]
        for m, j in enumerate(k['frei']):
            A, ta, B, tb = enden(k, j, W); d = float(np.linalg.norm(B-A))
            if L is None: o[n, m] = (d, schlaufe(A, ta, B, tb, 0, ta)[1]); continue
            Q, l = schlaufe(A, ta, B, tb, L[n, m], W[k['P'][j][0]][:3, :3]@B_[n, m]); ab = (99., '')
            for baum in ((_P['baum'], _P['sb']) if luft else ()):
                for (f, sd), t in baum.items():
                    for WW in ((W, WR) if sd == 'L' else (W,)):
                        I = np.linalg.inv(WW[f]); X = Q[3:-3]@I[:3, :3].T+I[:3, 3]; e = t.query(X, distance_upper_bound=12)[0].min()-r
                        if e < ab[0]: ab = (float(e), f+('' if WW is W else ' (andere Seite)')+(' Seil' if baum is _P['sb'] else ''))
            if luft:                                                              # Seile, die gerade frei ueber ein Gelenk laufen
                for a_, b_, r_, sd in D['frei']:
                    for WW in ((W, WR) if sd == 'L' else (W,)):
                        A_, B__ = [(WW[x[0]]@[*x[1:], 1])[:3] for x in (a_, b_)]; v_ = B__-A_; l_ = float(v_@v_)
                        if l_ < 1: continue
                        X = Q[2:-2]; t_ = np.clip((X-A_)@v_/l_, 0, 1); e = np.linalg.norm(X-A_-t_[:, None]*v_, axis=1).min()-r-r_
                        if e < ab[0]: ab = (float(e), f'Seil {a_[0]}-{b_[0]}')
            o[n, m] = (d, l, biegeradius(Q), *ab)
    return p, o
def auslegen(K):
    H_ = [p for p in haltungen() if not any(g[:2] in ('f1', 'f2', 'f3', 'f4') or g.startswith('daumen') for g in p)]
    with ProcessPoolExecutor(8) as ex:
        schlaufe(np.zeros(3), np.array([0, 0, 1.]), np.ones(3), np.array([0, 0, 1.]), 4., np.array([1., 0, 0])); E = list(ex.map(pruefe, [(K, None, None, p) for p in H_], chunksize=4)); L = {}; w0 = pose2.fk({}, 1)
        L0 = {q: max(o[q][1] for _, o in E) for q in E[0][1]}; d1 = {q: max(o[q][0] for _, o in E) for q in E[0][1]}; w0 = pose2.fk({}, 1); LB = []
        # Laenge (vier Stufen) und Richtung des Bauchs (acht, quer zur Strecke): erst Biegeradius, dann unter den sechs besten die Luft
        for fa in (1.0, 1.05, 1.1, 1.18, 1.32):
            for z in range(8):
                B_, L_ = {}, {}
                for n, k in enumerate(K):
                    for m, j in enumerate(k['frei']):
                        A, ta, B, tb = enden(k, j, w0); e = nrm(B-A) if np.linalg.norm(B-A) > 1 else ta; u = nrm(np.cross(e, (.13, .31, .94))); v = np.cross(e, u); B_[n, m] = w0[k['P'][j][0]][:3, :3].T@(u*np.cos(z*np.pi/4)+v*np.sin(z*np.pi/4)); L_[n, m] = d1[n, m]+(.02 if k['straff'][m] == 1 else (fa-1)*8+.1) if k['straff'][m] else L0[n, m]*fa+.6
                LB.append((L_, B_))
        HH = H_; nh = len(HH); T = list(ex.map(pruefe, [(K, *q, p, False) for q in LB for p in HH], chunksize=32)); Q6 = {}
        for n, k in enumerate(K):
            for m, j in enumerate(k['frei']): w = LEITUNG[k['typ']][2]; bi = np.array([min(o[n, m][2] for _, o in T[z*nh:(z+1)*nh]) for z in range(len(LB))]); sc = np.minimum(bi/w, 1.1)-.012*(np.arange(len(LB))//8); Q6[n, m] = (np.argsort(-sc)[:6], sc)
        W6 = [({q: LB[Q6[q][0][z]][0][q] for q in Q6}, {q: LB[Q6[q][0][z]][1][q] for q in Q6}) for z in range(6)]; T = list(ex.map(pruefe, [(K, *q, p) for q in W6 for p in HH], chunksize=8)); L, BB = {}, {}
        for q in Q6: z = int(np.argmax([min(min(o[q][3] for _, o in T[z*nh:(z+1)*nh]), 2.)*.35+Q6[q][1][Q6[q][0][z]] for z in range(6)])); L[q], BB[q] = W6[z][0][q], W6[z][1][q]
        E = list(ex.map(pruefe, [(K, L, BB, p) for p in H_], chunksize=4))
    for n, k in enumerate(K):
        k['L'] = []; k['bauch'] = [np.round(BB[n, m], 3).tolist() for m in range(len(k['frei']))]
        for m, j in enumerate(k['frei']):
            z = [(o[n, m], p) for p, o in E]; ds = [x[0][0] for x in z]; rb = min(z, key=lambda x: x[0][2]); ab = min(z, key=lambda x: x[0][3]); k['L'].append(round(L[n, m], 1)); k.setdefault('info', []).append(dict(von=k['P'][j][0], nach=k['P'][j+1][0], L=round(L[n, m]), abstand=[round(min(ds)), round(max(ds))], biege=round(rb[0][2], 1), biege_in=rb[1], luft=round(ab[0][3], 1), luft_an=ab[0][4], luft_in=ab[1]))
            i = k['info'][-1]; w = LEITUNG[k['typ']][2]; print(f"  {k['id']:24s} {i['von']}->{i['nach']}: Laenge {i['L']} (Abstand {i['abstand'][0]}..{i['abstand'][1]}), Biegeradius {i['biege']:.0f} {'<<<' if i['biege'] < w else 'ok'} {i['biege_in'] if i['biege'] < w else ''}, Luft {i['luft']:.1f} {'<<< '+i['luft_an']+' '+str(i['luft_in']) if i['luft'] < 0 else 'ok'}")
    return K
if __name__ == '__main__':
    t0 = time.time(); datei = SK2+'/build/kabel_roh.json'; FR = sorted({STECK[q['name']]['frame'] if q['art'] == 'M' else q['f'] for k in PLAN for q in k['w']}, key=lambda f: f not in ('rumpf', 'becken', 'oberschenkel', 'unterarm')); alt = json.load(open(datei)) if len(sys.argv) > 1 else dict(stecker={}, teile=[])
    if len(sys.argv) > 1: FR = [f for f in FR if f in sys.argv[1:]]            # nur einzelne Frames neu
    ST = {k: v for k, v in alt['stecker'].items() if STECK[k]['frame'] not in FR}; TE = {(a['id'], a['i']): a for a in alt['teile'] if a['f'] not in FR}
    E = []
    if FR:
        with ProcessPoolExecutor(6) as ex: E = list(ex.map(frame_arbeit, FR))
    for f, aus, st, log in E:
        ST.update(st); [print('  ', l) for l in log]
        for a in aus: TE[a['id'], a['i']] = a
    json.dump(dict(stecker=ST, teile=list(TE.values())), open(datei, 'w'), indent=0); print('Stecker, freier Platz (mm):', {k: v['frei'] for k, v in ST.items()})
    for k in PLAN: print(f"{k['id']:26s}", ' '.join(f"{TE[k['id'], i]['f']}:{TE[k['id'], i]['laenge']:.0f}/{TE[k['id'], i]['luft']:.1f}/{TE[k['id'], i].get('biege', 99):.0f}" for i in range(len(k['w'])) if (k['id'], i) in TE))
    boegen(TE)
    if os.environ.get('NUR_WEGE'): sys.exit()
    K = auslegen(ketten(ST, TE))
    json.dump(dict(stecker=[dict(name=n, frame=STECK[n]['frame'], seite=STECK[n]['seite'], c=(stecker(STECK[n], v['d'], v['w'])[0]).tolist(), n=STECK[n]['n'], r=STECK[n]['r'], d=v['d'], w=v['w']) for n, v in ST.items()], klemmen=[dict(q, f=a['f'], seite=[k for k in PLAN if k['id'] == a['id']][0]['seite'], id=a['id']) for a in TE.values() for q in a['klemmen']],
                   kabel=[dict(id=k['id'], typ=k['typ'], seite=k['seite'], r=LEITUNG[k['typ']][1], aufbau=LEITUNG[k['typ']][0], mat=LEITUNG[k['typ']][3], pts=[[f, *np.round(p, 2).tolist()] for f, p in k['P']], frei=k['frei'], L=k['L'], bauch=k['bauch'], enden=k['enden'], info=k.get('info', []),
                               laenge=round(sum(float(np.linalg.norm(b[1]-a[1])) for i, (a, b) in enumerate(zip(k['P'], k['P'][1:])) if i not in k['frei'])+sum(k['L']))) for k in K]), open(SK2+'/build/kabel.json', 'w', encoding='utf8'), ensure_ascii=False, indent=0)
    print(f'{time.time()-t0:.0f} s')
