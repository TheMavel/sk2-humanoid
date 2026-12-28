"""Aus Dichtefeld (topo.py) wird ein Bauteil: glatte Wuchsform + exakte Anschluesse - exakte Sperrraeume.
Die Beschreibung in knochen.py wird dafuer ein zweites Mal ausgewertet, diesmal mit echten Koerpern statt Voxelmasken."""
import os, sys, numpy as np, trimesh, functools
HIER = os.path.dirname(os.path.abspath(__file__)); SK2 = os.environ.get('KOERPER') or os.path.dirname(HIER); SK1 = os.path.dirname(SK2)      # KOERPER: Ordner eines anderen Koerpers (../mini) mit eigenem cad, sim, build
sys.path[:0] = [os.path.join(SK2, 'cad'), HIER, os.path.join(SK1, 'cad')]
from geo import *
import geo, knochen
from scipy.ndimage import zoom, gaussian_filter, label
GR = 600.
class Kp:                                                                   # Koerper mit Mengenoperationen
    def __init__(s, M): s.M = M
    def __and__(s, o): return Kp(s.M ^ o.M)
    def __or__(s, o): return Kp(s.M + o.M)
class Achse:
    def __init__(s, k): s.k = k
    def _halb(s, w, oben):
        a = [2*GR]*3; c = [0., 0., 0.]; c[s.k] = w+(GR if oben else -GR); return Kp(m3.Manifold.cube(a, True).translate(c))
    def __lt__(s, w): return s._halb(w, False)
    __le__ = __lt__
    def __gt__(s, w): return s._halb(w, True)
    __ge__ = __gt__
class Raum:
    def __getitem__(s, i): return Achse(i[1] if isinstance(i, tuple) else i)
AX = dict(x=(1, 0, 0), y=(0, 1, 0), z=(0, 0, 1))
def _zyl(P, c, ax, r, l0, l1, ri=0.):
    i = 'xyz'.index(ax); m = np.array(c, float); m[i] = (l0+l1)/2; M = cyl(m, AX[ax], r, l1-l0, seg=72, fase=min(.8, (l1-l0)*.15))
    if ri: M -= cyl(m, AX[ax], ri, l1-l0+4, seg=56)
    return Kp(M)
def _quader(P, lo, hi): lo, hi = np.array(lo, float), np.array(hi, float); return Kp(m3.Manifold.cube(list(hi-lo)).translate(list(lo)))
def _oder(*m): return Kp(union([a.M for a in m]))
def _kaps(P, a, b, r): return Kp(hull(ball(a, r, 20), ball(b, r, 20)))
def exakt(fn, streben=True):
    """streben=False: Kapseln (vorgegebene Streben) weglassen, sie stecken schon weich verschliffen in der Wuchsform."""
    alt = knochen.zyl, knochen.quader, knochen.oder, knochen.ohne, knochen.kaps; knochen.zyl, knochen.quader, knochen.oder, knochen.ohne, knochen.kaps = _zyl, _quader, _oder, lambda a, b: Kp(a.M-b.M), _kaps if streben else (lambda P, a, b, r: Kp(m3.Manifold()))
    try: return fn(Raum()).M
    finally: knochen.zyl, knochen.quader, knochen.oder, knochen.ohne, knochen.kaps = alt
ISO = dict(rumpf=.34, oberschenkel=.34, unterschenkel=.39, oberarm=.33, unterarm=.34)                                                                    # Schwelle je Knochen, wo .42 duenne Streben abreisst (enden.py)
# Aufraeumen: g = Voxel (mm), steg = kleinster Radius einer Strebe, sym = links/rechts gleich, rund = Glaettung (mm), dick = Aufmass ringsum fuer Steifigkeit (mm)
SAUBER = dict(rumpf=dict(g=1.6, steg=3.4, sym=True, rund=2.4), schulter=dict(g=1.3, steg=3.2, rund=2.0), becken=dict(g=1.4, steg=3.2, sym=True, rund=2.0), oberschenkel=dict(g=1.5, steg=3.2, rund=2.2),
              unterschenkel=dict(g=1.3, steg=3.0, rund=1.9, dick=.7), fuss=dict(g=1.1, steg=2.4, rund=1.6), oberarm=dict(g=1.1, steg=2.9, rund=1.6), unterarm=dict(g=1.1, steg=2.7, rund=1.6, dick=.7))
ISO, SAUBER = getattr(knochen, 'ISO', ISO), getattr(knochen, 'SAUBER', SAUBER)      # ein anderer Koerper bringt eigene Werte mit
def graph(K):
    """Skelett -> Zweige: Liste (Punkte, Grad am Anfang, Grad am Ende). Knoten = Punkte mit mehr als zwei Nachbarn."""
    from scipy.ndimage import convolve, find_objects
    P = np.argwhere(K); ix = {tuple(p): i for i, p in enumerate(P)}; nb = [[] for _ in P]; O = [(a, b, c) for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) if (a, b, c) != (0, 0, 0)]
    for i, p in enumerate(P): nb[i] = [ix[q] for o in O if (q := (p[0]+o[0], p[1]+o[1], p[2]+o[2])) in ix]
    gr = np.array([len(n) for n in nb]); kn = gr > 2; kl = np.full(len(P), -1); nk = 0
    for i in np.nonzero(kn)[0]:                                             # benachbarte Knoten zu einem Haufen
        if kl[i] >= 0: continue
        st = [i]; kl[i] = nk
        while st:
            a = st.pop()
            for b in nb[a]:
                if kn[b] and kl[b] < 0: kl[b] = nk; st.append(b)
        nk += 1
    da = np.zeros(len(P), bool); Z = []
    for i in np.nonzero(~kn)[0]:
        if da[i]: continue
        zw = [i]; da[i] = True; en = []
        for richt in range(2):                                              # in beide Richtungen laufen
            a = i; w = []
            while True:
                n = [b for b in nb[a] if not kn[b] and not da[b]]; h = [b for b in nb[a] if kn[b]]
                if n: a = n[0]; da[a] = True; w.append(a)
                else: en.append(kl[h[0]] if h else -1); break
            zw = w[::-1]+zw if richt else zw+w
        if len(zw) == 1: h = {kl[b] for b in nb[i] if kn[b]}; en = (list(h)+[-1, -1])[:2]
        Z.append((np.array(zw), en[1], en[0]))
    return P, Z, kl
def putze(S, fest, leer, g, steg, name=''):
    """Lose Enden weg, duenne Stege auf Mindestradius, Stege ohne Platz dafuer weg. S, fest, leer: Voxelmasken (fest = vorgegebene Anschluesse, bleiben unangetastet)."""
    from scipy.ndimage import distance_transform_edt as edt
    from skimage.morphology import skeletonize
    n_e = n_s = n_d = 0; nah = edt(~fest)*g; el = np.ones((3, 3, 3))
    def gross(S):
        lb, n = label(S, el); return S if n < 2 else lb == np.bincount(lb.ravel())[1:].argmax()+1
    def weg_(S, P, w):
        """Alles, was naeher an den Zweigen w liegt als am uebrigen Skelett."""
        K = np.zeros(S.shape, bool); R = np.zeros(S.shape, bool); R[tuple(P.T)] = True
        for i in w: K[tuple(P[i].T)] = True
        return S & ~((edt(~K) < edt(~(R & ~K))) & ~fest)
    S = gross(S)
    for runde in range(8):
        for _ in range(4):                                                  # lose Enden
            D = edt(S)*g; P, Z, kl = graph(skeletonize(S)); w_ = []
            for w, a, b in Z:
                if (a < 0) == (b < 0): continue
                Q = P[w]; fr, wz = (Q[0], Q[-1]) if a < 0 else (Q[-1], Q[0])
                if nah[tuple(fr)] < D[tuple(fr)]+2.5 or len(w)*g < D[tuple(wz)]*.9: continue      # endet an einem Anschluss, oder nur eine Rundung der Oberflaeche
                w_.append(w)
            if not w_: break
            n_e += len(w_); S = gross(weg_(S, P, w_))
        P = np.argwhere(skeletonize(S)); D = edt(S)*g; du = P[(D[tuple(P.T)] < steg) & (nah[tuple(P.T)] > 0)]; n_s = max(n_s, len(du))
        if len(du): B = np.zeros(S.shape, bool); B[tuple(du.T)] = True; S = S | (edt(~B)*g <= steg) & ~leer
        D = edt(S)*g; P, Z, kl = graph(skeletonize(S)); w_ = []              # Stege, die an einem Sperrraum duenn bleiben
        for w, a, b in sorted(Z, key=lambda z: D[tuple(P[z[0]].T)].min()):
            Q = P[w]; d = np.where(nah[tuple(Q.T)] > 0, D[tuple(Q.T)], 99).min()
            if d < .62*steg and len(w)*g > 3:
                lb, n = label(gross(weg_(S, P, [w]))); 
                if S.sum()-(lb > 0).sum() < 6*np.pi*steg**2*max(len(w)*g, 12)/g**3: w_ = [w]; break      # nichts anderes haengt daran
        if not w_: break
        n_d += 1; S = gross(weg_(S, P, w_))
    print(f'   {name}: {n_e} lose Enden und {n_d} zu duenne Stege entfernt, {n_s*g:.0f} mm Streben verstaerkt', flush=True); return S
def entgrate(M, name, g=.9, r=1.1):
    """Hauchduenne Schnittreste (duenner als 2r) abtrennen, die mehr als 2 mm vom tragenden Material wegstehen."""
    from scipy.ndimage import distance_transform_edt as edt
    import duenn; v, f = tri(M); S, lo = duenn.voxel(v, f, g); K = edt(S)*g > r; O = edt(~K)*g <= r+.05; T = S & ~O; A = T & (edt(~O)*g > 2.0); lb, n = label(T, np.ones((3, 3, 3))); ja = np.unique(lb[A]); ja = [i for i in ja if i and (lb == i).sum()*g**3 > 4] if len(ja) < 60 else ja[ja > 0]
    if not len(ja): return M
    B = np.pad(edt(~np.isin(lb, ja))*g <= .75, 1) & ~np.pad(edt(~O)*g < .4, 1); v, f, _, _ = marching_cubes(B.astype(np.float32), .5, spacing=(g,)*3); W = man(v+lo-g*.5, f[:, ::-1]); W = W if W.volume() > 0 else man(v+lo-g*.5, f); v0 = M.volume(); M = M-W; print(f'   {name}: {len(ja)} Schnittreste entfernt ({(v0-M.volume())/1e3:.1f} cm3)', flush=True); return M
def feld(name, iso=None):
    """Aufgeraeumte Voxelform des gewachsenen Knochens: (Maske, Ursprung, Voxel)."""
    from scipy.ndimage import map_coordinates
    iso = iso or ISO.get(name, .42); c = SAUBER[name]; g = c['g']; D = np.load(os.path.join(SK2, 'build', f'wuchs_{name}.npz')); h = float(D['h']); T = knochen.ALLE[name](); x = np.pad(np.where(D['des'], D['x'], 0), 2); lo = np.array(D['lo'])-2*h+0.; n = np.ceil(np.array(x.shape)*h/g).astype(int)
    if c.get('sym'): m = lo[1]+n[1]*g/2; lo[1] -= m; n[1] += 0                                # Gitter symmetrisch zu y = 0
    P = np.stack(np.meshgrid(*[lo[i]+(np.arange(n[i])+.5)*g for i in range(3)], indexing='ij'), -1); o = np.array(D['lo'])-2*h; X = map_coordinates(x, np.moveaxis((P-o)/h-.5, -1, 0), order=1, mode='nearest'); X = gaussian_filter(X, .55*h/g)
    S = X > iso; F = T['fest'](P); L = T['leer'](P)
    if c.get('sym'): S = S | S[:, ::-1]
    des = T['design'](P) if not c.get('sym') else T['design'](P) | T['design'](P)[:, ::-1]
    S = (S | F) & ~L; return putze(S, F & ~L, L, g, c['steg']+c['rund']**2/2/c['steg'], name), lo, g, F & ~L, L      # Zuschlag: das Glaetten nimmt duennen Streben rund r^2/2R
def wuchs(name, iso=None, plus=None, minus=None, zeige=False):
    """Knochen als Manifold in lokalen Koordinaten: aufgeraeumte Form, weich verrundet, dann exakte Anschluesse dazu und exakte Sperrraeume weg."""
    from scipy.ndimage import distance_transform_edt as edt
    import hashlib, inspect; q_ = os.path.join(SK2, 'build', f'wuchs_{name}.npz'); ab = os.path.join(SK2, 'build', f'form_{name}.npz'); sch = hashlib.md5((str(os.path.getmtime(q_))+inspect.getsource(knochen)+repr(SAUBER[name])+repr(iso or ISO.get(name))+''.join(inspect.getsource(k) for k in (putze, graph, feld))).encode()).hexdigest()
    if os.path.exists(ab) and str(np.load(ab)['sch']) == sch: D_ = np.load(ab); S, lo, g, F, L = D_['S'], D_['lo'], float(D_['g']), D_['F'], D_['L']
    else: S, lo, g, F, L = feld(name, iso); np.savez_compressed(ab, S=S, lo=lo, g=g, F=F, L=L, sch=sch)
    T = knochen.ALLE[name](); r = SAUBER[name]['rund']; S = np.pad(S, 3)
    d = np.where(S, edt(S)-.5, .5-edt(~S))*g; d = gaussian_filter(np.clip(d, -4*r, 4*r), r/g); d = d+.12*r+SAUBER[name].get('dick', 0); d = np.where(np.abs(d) < .02*g, np.where(d < 0, -.02*g, .02*g), d); v, f, _, _ = marching_cubes(d.astype(np.float32), 0., spacing=(g,)*3); v = v+lo+g*(.5-3)      # Abstandsfeld glaetten: Uebergaenge werden zu Kehlen, Streben behalten ihre Dicke
    m = trimesh.Trimesh(v, f[:, ::-1], process=True); assert m.is_watertight, name
    if m.volume < 0: m.invert()
    trimesh.smoothing.filter_taubin(m, iterations=10); M = man(m.vertices, m.faces); assert M.status() == m3.Error.NoError, M.status()
    M = M.simplify(.10)+exakt(T['fest'], name not in ('rumpf', 'schulter')); M = M-exakt(T['leer']); M = M if name == 'fuss' else entgrate(M, name)      # Fuss: der duenne Saum liegt auf der Sohle auf
    if plus is not None: M += plus
    if minus is not None: M -= minus
    Q = sorted(M.decompose(), key=lambda q: -q.volume()); weg = sum(q.volume() for q in Q[1:])
    if weg > 300: print(f'   <<< {name}: {weg/1e3:.1f} cm3 haengen lose', [np.round(np.array(q.bounding_box()).reshape(2, 3).mean(0)).tolist() for q in Q[1:] if q.volume() > 100])
    return Q[0]
if __name__ == '__main__':                                                  # Musterblatt: alle fertigen Knochen nebeneinander
    import json
    arr, teile = {}, []; x = 0
    for nm in knochen.ALLE:
        if not os.path.exists(os.path.join(SK2, 'build', f'wuchs_{nm}.npz')): continue
        M = wuchs(nm); v, f = tri(M); b = v.min(0), v.max(0); q_ = len(arr)//2; arr[f'v{q_}'], arr[f'f{q_}'] = v.astype(np.float32), f.astype(np.int32)
        print(f'{nm:14s} {M.volume()/1e3:.0f} cm3 {M.volume()*1.27e-3:.0f} g  Teile {len(M.decompose())}  Dreiecke {len(f)}'); w = b[1]-b[0]
        for q, wi in enumerate((0, 90)):
            c = trimesh.transformations.rotation_matrix(np.radians(wi), (0, 0, 1)); T = np.eye(4); T[:3, 3] = -(b[0]+b[1])/2; T = c@T; T[:3, 3] += [0, x+max(w[0], w[1])/2, w[2]/2+2]; teile.append(dict(i=len(arr)//2-1, mat='knochen', M=T.tolist(), s=1, frame=nm+str(q))); x += max(w[0], w[1])+25
    np.savez(os.path.join(SK2, 'build', 'muster.npz'), **arr)
    job = dict(npz=os.path.join(SK2, 'build', 'muster.npz').replace('\\', '/'), root=SK2.replace('\\', '/'), out='renders', posen=dict(m=dict(teile=teile, seile=[])), samples=32,
               shots=[dict(name='muster', pose='m', res=[1900, 760], target=[0, x/2, 215], dir=[1, -.1, .12], dist=x/1000*2.05+.6, lens=75, light=1.6)])
    json.dump(job, open(os.path.join(SK2, 'build', 'muster.json'), 'w'))
