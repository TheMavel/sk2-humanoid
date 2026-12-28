"""Schnelle Kontrollbilder ohne Blender (Tiefenpuffer in numba).  bild(teile, seile, ziel, richtung, breite_mm) -> RGB. Nur zur Pruefung."""
import numpy as np, numba as nb
@nb.njit(cache=True)
def _dreiecke(P, F, C, N, W, H, Z, B):
    for k in range(len(F)):
        a, b, c = P[F[k, 0]], P[F[k, 1]], P[F[k, 2]]; x0 = max(int(min(a[0], b[0], c[0])), 0); x1 = min(int(max(a[0], b[0], c[0]))+1, W-1); y0 = max(int(min(a[1], b[1], c[1])), 0); y1 = min(int(max(a[1], b[1], c[1]))+1, H-1)
        d = (b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(d) < 1e-9: continue
        for y in range(y0, y1+1):
            for x in range(x0, x1+1):
                u = ((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/d; v = ((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/d; w = 1-u-v
                if u < -1e-6 or v < -1e-6 or w < -1e-6: continue
                z = u*a[2]+v*b[2]+w*c[2]
                if z < Z[y, x]: Z[y, x] = z; B[y, x, 0] = C[k, 0]*N[k]; B[y, x, 1] = C[k, 1]*N[k]; B[y, x, 2] = C[k, 2]*N[k]
FARBE = dict(rot=(.8, .12, .1), strom=(.95, .5, .1), stecker=(.95, .75, .2), knochen=(.88, .87, .85), schwarz=(.2, .21, .23), blau=(.41, .51, .6), servo=(.16, .17, .19), servo2=(.24, .25, .28), stahl=(.72, .74, .77), spule=(.41, .51, .6), gummisohle=(.1, .1, .1), rohr=(.8, .9, 1.), augering=(.5, .8, 1.), linse=(.05, .05, .08), seil=(.75, .77, .8), gummi=(.35, .47, .6), kabel=(1., .45, .1), neu=(1, .3, .2), daten=(.95, .75, .1))
def bild(netze, seile=(), ziel=(0, 0, 0), dir=(1, 0, 0), breite=300., res=(900, 900), oben=(0, 0, 1)):
    """netze: [(V, F, farbe)], seile: [(P, r, farbe)] in mm (Welt)."""
    d = np.array(dir, float); d /= np.linalg.norm(d); r = np.cross(np.array(oben, float), d); r /= np.linalg.norm(r); u = np.cross(d, r); W, H = res; s = W/breite; R = np.stack([r, u, d]); Z = np.full((H, W), 1e9); B = np.full((H, W, 3), .19); li = np.array([.45, .6, .66]); li /= np.linalg.norm(li); ziel = np.array(ziel, float)
    def male(V, F, f):
        Q = (np.asarray(V, float)-ziel)@R.T; T = Q[F]; n = np.cross(T[:, 1]-T[:, 0], T[:, 2]-T[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True)+1e-12; n[n[:, 2] < 0] *= -1; h = .34+.66*np.clip(n@li, 0, 1); P = np.stack([W/2+Q[:, 0]*s, H/2-Q[:, 1]*s, -Q[:, 2]], 1); _dreiecke(P, np.asarray(F, np.int64), np.tile(np.array(FARBE.get(f, f) if isinstance(f, str) else f, float), (len(F), 1)), h, W, H, Z, B)
    for V, F, f in netze:
        if len(F): male(V, F, f)
    for P, r_, f in seile:
        P = np.asarray(P, float); V, Fa = [], []; k = 8; w = np.arange(k)*2*np.pi/k
        for a, b in zip(P, P[1:]):
            e = b-a; l = np.linalg.norm(e)
            if l < 1e-3: continue
            e /= l; q = np.cross(e, (.3, .5, .81)); q /= np.linalg.norm(q); p = np.cross(e, q); o = len(V)*2*k; ring = np.outer(np.cos(w), q)*r_+np.outer(np.sin(w), p)*r_; V.append(np.vstack([a+ring, b+ring])); Fa += [(o+i, o+(i+1) % k, o+k+i) for i in range(k)]+[(o+(i+1) % k, o+k+(i+1) % k, o+k+i) for i in range(k)]
        if V: male(np.vstack(V), np.array(Fa), f)
    return (np.clip(B, 0, 1)**(1/1.15)*255).astype(np.uint8)
def modell(p=None, nur=None, ohne=(), seite=(1, -1)):
    """Netze und Seile des Modells in Pose p (gleich links/rechts), nur: Frames."""
    import pose2, json; Zz = np.load(pose2.SK2+'/build/modell.npz'); p = p or {}; W = {s: pose2.fk(p, s) for s in (1, -1)}; N, S = [], []
    for t in pose2.MOD['teile']:
        if nur and t['frame'] not in nur or t['layer'] in ohne or t['mat'] in ohne: continue
        for s in (seite if t['seite'] == 'L' else (1,)): M = W[s][t['frame']]; N.append((Zz[f"v{t['i']}"]@M[:3, :3].T+M[:3, 3], Zz[f"f{t['i']}"], t['mat']))
    for c in pose2.MOD['seile']:
        if 'seile' in ohne or nur and not any(q[0] in nur for q in c['pts']) or c['muskel'] in ohne: continue
        for s in (seite if c['seite'] == 'L' else (1,)): S.append(([(W[s][q[0]]@[*q[1:4], 1])[:3] for q in c['pts']], c['r'], {'schwarz': 'schwarz', 'gummi': 'gummi', 'kabel': 'kabel', 'strom': 'strom', 'daten': 'daten'}.get(c['mat'], 'seil')))
    for c in pose2.MOD.get('kabel', []):
        if 'kabel' in ohne or nur and not any(q[0] in nur for q in c['pts']): continue
        for s in (seite if c['seite'] == 'L' else (1,)): S.append((pose2.kabelpunkte(c, W[s]), c['r'], c['mat']))
    return N, S
def blatt(bilder, datei, spalten=3):
    from PIL import Image
    h, w = bilder[0].shape[:2]; z = -(-len(bilder)//spalten); A = np.zeros((h*z, w*spalten, 3), np.uint8)
    for i, b in enumerate(bilder): A[i//spalten*h:(i//spalten+1)*h, i % spalten*w:(i % spalten+1)*w] = b
    Image.fromarray(A).save(datei)
