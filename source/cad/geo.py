"""Geometrie-Baukasten: Sweeps, Fasenkoerper, SDF-Knochen, Frames (FK), Servos, Seile."""
import numpy as np, trimesh, math
import manifold3d as m3
from skimage.measure import marching_cubes

def nrm(v): v = np.asarray(v, float); return v/np.linalg.norm(v)

def man(v, f):
    return m3.Manifold(m3.Mesh(np.asarray(v, np.float32), np.asarray(f, np.uint32)))

def tri(M):
    me = M.to_mesh(); return np.asarray(me.vert_properties)[:, :3].astype(float), np.asarray(me.tri_verts).astype(np.int64)

def catmull(P, n=8):
    P = np.asarray(P, float)
    Q = np.vstack([2*P[0]-P[1], P, 2*P[-1]-P[-2]])
    out = []
    for i in range(1, len(Q)-2):
        p0, p1, p2, p3 = Q[i-1], Q[i], Q[i+1], Q[i+2]
        for t in np.arange(n)/n:
            out.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t**3))
    out.append(P[-1]); return np.array(out)

def sweep(ctrl, p=3.0, n=8, k=32, ref=(0, 1, 0), smooth=True):
    """ctrl: [x, y, z, w (quer zu ref), d (entlang ref)] -> Superellipsen-Schlauch als Manifold."""
    C = np.asarray(ctrl, float)
    C = catmull(C, n) if smooth and len(C) > 2 else C
    P, W, D = C[:, :3], np.maximum(C[:, 3], .8)/2, np.maximum(C[:, 4], .8)/2
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    a = np.arange(k)/k*2*np.pi + .01
    c, s = np.cos(a), np.sin(a)
    e = 2/p
    cu, sv = np.sign(c)*np.abs(c)**e, np.sign(s)*np.abs(s)**e
    V = []
    for i in range(len(P)):
        v = np.asarray(ref, float) - T[i]*np.dot(ref, T[i]); v = nrm(v)
        u = np.cross(v, T[i])
        V.append(P[i] + np.outer(cu*W[i], u) + np.outer(sv*D[i], v))
    m = len(P); V = np.vstack(V + [P[:1], P[-1:]])
    F = []
    for i in range(m-1):
        for j in range(k):
            a0, a1 = i*k+j, i*k+(j+1) % k; b0, b1 = a0+k, a1+k
            F += [[a0, a1, b1], [a0, b1, b0]]
    for j in range(k):
        F += [[m*k, (j+1) % k, j], [m*k+1, (m-1)*k+j, (m-1)*k+(j+1) % k]]
    F = np.array(F)
    M = man(V, F)
    if M.volume() < 0: M = man(V, F[:, ::-1])
    return M

def cyl(c, ax, r, l, r2=None, seg=40, fase=0.0):
    r2 = r if r2 is None else r2
    M = m3.Manifold.cylinder(l, r, r2, seg, True)
    if fase:
        M = m3.Manifold.cylinder(l-2*fase, r, r2, seg, True) + m3.Manifold.cylinder(l, r-fase, r2-fase, seg, True)
        M = m3.Manifold.batch_hull([M])
    return place(M, c, ax)

def basis(z, x=None):
    z = nrm(z)
    if x is None: x = (1, 0, 0) if abs(z[0]) < .9 else (0, 1, 0)
    x = np.asarray(x, float); x = nrm(x - z*np.dot(x, z)); y = np.cross(z, x)
    return np.stack([x, y, z], 1)

def place(M, c, z=(0, 0, 1), x=None):
    R = basis(z, x); T = np.hstack([R, np.asarray(c, float).reshape(3, 1)])
    return M.transform(T)

def box(l, w, h, f=1.5):
    """Quader mit Fase, zentriert in x/y, Unterseite z=0."""
    p = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for z0, sz in ((0, 1), (h, -1)):
                x, y = sx*l/2, sy*w/2
                p += [[x-sx*f, y, z0+sz*f], [x, y-sy*f, z0+sz*f], [x-sx*f, y-sy*f, z0]]
    return m3.Manifold.hull_points(np.array(p))

def ball(c, r, seg=48): return m3.Manifold.sphere(r, seg).translate(list(map(float, c)))
def hull(*M): return m3.Manifold.batch_hull(list(M))
def union(L): return m3.Manifold.batch_boolean(list(L), m3.OpType.Add)

# ---------- SDF ----------
def smin(a, b, k):
    h = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-h)+a*h-k*h*(1-h)
def smax(a, b, k): return -smin(-a, -b, k)
def sph(P, c, r): return np.linalg.norm(P-np.array(c, float), axis=-1)-r
def ell(P, c, rr):
    p = (P-np.array(c, float)); rr = np.array(rr, float)
    k0 = np.linalg.norm(p/rr, axis=-1); k1 = np.linalg.norm(p/rr**2, axis=-1)
    return k0*(k0-1)/np.maximum(k1, 1e-9)
def cap(P, a, b, ra, rb=None):
    rb = ra if rb is None else rb; a, b = np.array(a, float), np.array(b, float)
    pa, ba = P-a, b-a; h = np.clip((pa@ba)/(ba@ba), 0, 1)
    return np.linalg.norm(pa-h[..., None]*ba, axis=-1)-(ra+(rb-ra)*h)
def rbox(P, c, half, r):
    q = np.abs(P-np.array(c, float))-np.array(half, float)+r
    return np.linalg.norm(np.maximum(q, 0), axis=-1)+np.minimum(q.max(-1), 0)-r
def sdf(fn, lo, hi, step):
    lo = np.array(lo, float)+.137*step
    xs = [np.arange(lo[i], hi[i], step) for i in range(3)]
    P = np.stack(np.meshgrid(*xs, indexing='ij'), -1).astype(np.float32)
    v, f, _, _ = marching_cubes(fn(P), 0., spacing=(step,)*3)
    m = trimesh.Trimesh(v+lo, f[:, ::-1], process=True)
    if m.volume < 0: m.invert()
    trimesh.smoothing.filter_taubin(m, iterations=6)
    M = man(m.vertices, m.faces)
    return M

# ---------- Kinematik ----------
def rot(ax, deg):
    return trimesh.transformations.rotation_matrix(math.radians(deg), ax)
def trans(p):
    T = np.eye(4); T[:3, 3] = p; return T
MY = np.diag([1., -1., 1., 1.])

def umschlingen(A, B, C, R, hin=None, n=9):
    """Kuerzester Weg A->B aussen um die Kugel (C, R): Bogenpunkte oder [] wenn frei."""
    A, B, C = (np.asarray(q, float) for q in (A, B, C)); a, b = A-C, B-C; la, lb = np.linalg.norm(a), np.linalg.norm(b)
    t = np.clip(np.dot(-a, b-a)/max(np.dot(b-a, b-a), 1e-9), 0, 1); p = a+(b-a)*t; dp = np.linalg.norm(p)
    if la <= R or lb <= R or dp < 1e-6: return []
    um = hin is not None and np.dot(p, hin) < 0                          # Rille erzwingt die Seite
    if dp >= R and not um: return []
    e = p/dp*(-1 if um else 1); d = nrm((b-a)-e*np.dot(b-a, e))                               # e: Seite, d: Laufrichtung
    wa, wb = np.arctan2(np.dot(a, d), np.dot(a, e)), np.arctan2(np.dot(b, d), np.dot(b, e))
    w0, w1 = wa+np.arccos(R/la), wb-np.arccos(R/lb)
    if w1 <= w0: return []
    return [C+R*(np.cos(w)*e+np.sin(w)*d) for w in np.linspace(w0, w1, n)]
def pfad(pts, W):
    """Seilpunkte in Weltkoordinaten; ('@frame', x, y, z, R) ist eine Umschlingungskugel."""
    w = [(W[q[0].lstrip('@')] @ [q[1], q[2], q[3], 1])[:3] for q in pts]; o = []
    for i, q in enumerate(pts):
        if q[0][0] == '@': o += umschlingen(o[-1], w[i+1], w[i], q[4], W[q[0][1:]][:3, :3] @ q[5:8] if len(q) > 5 else None)
        else: o.append(w[i])
    return o

class Koerper:
    def __init__(s):
        s.frames, s.parts, s.seile, s.muskel_n = {}, {}, [], {}
    def frame(s, name, parent, pos, joints=()):
        """pos: Weltposition in Neutralstellung (links). joints: [(name, achse, min, max)] in Reihenfolge."""
        s.frames[name] = dict(parent=parent, pos=np.asarray(pos, float), joints=list(joints))
    def add(s, frame, layer, mat, region, M):
        s.parts.setdefault((frame, layer, mat, region), []).append(M)
    def loc(s, frame, w): return np.asarray(w, float)-s.frames[frame]['pos']
    def fk(s, pose, seite=1):
        """Weltmatrizen aller Frames. pose: {gelenk: grad}. seite -1: gespiegelte Koerperhaelfte."""
        W = {}
        for n, f in s.frames.items():
            pp = s.frames[f['parent']]['pos'] if f['parent'] else np.zeros(3)
            T = (W[f['parent']] if f['parent'] else np.eye(4)) @ trans(f['pos']-pp)
            for j, ax, *_ in f['joints']: T = T @ rot(ax, pose.get(j, 0))
            W[n] = T
        return W
    # ----- Servo mit Trommel -----
    def servo(s, frame, typ, base, n, lng, region, muskel, halter=True):
        n, lng = nrm(n), nrm(lng); base = np.asarray(base, float)
        l, w, h = {'S': (23.2, 12.1, 28.5), 'M': (45.2, 24.7, 35.0)}[typ]
        off, rt, dt, gap = {'S': (5.6, 7.4, 5.0, 1.2), 'M': (11.3, 13.5, 8.0, 2.0)}[typ]
        P = lambda M, c: place(M, c, n, lng)
        s.add(frame, 'servo', 'servo', region, P(box(l, w, h*.72, .8), base))
        s.add(frame, 'servo', 'servo2', region, P(box(l-.6, w-.6, h*.26, 1.4), base+n*h*.74))
        ohr = {'S': 0, 'M': 0}[typ]
        a = base+lng*off
        s.add(frame, 'servo', 'stahl', region, cyl(a+n*(h+gap*.4), n, rt*.35, gap*1.6))
        z0 = a+n*(h+gap)
        sp = union([cyl(z0+n*.7, n, rt, 1.4, fase=.3), cyl(z0+n*dt/2, n, rt*.72, dt), cyl(z0+n*(dt-.7), n, rt, 1.4, fase=.3)])
        for q in range(5):
            aa = q/5*2*np.pi; d = lng*math.cos(aa)+np.cross(n, lng)*math.sin(aa)
            sp -= cyl(z0+d*rt*.48+n*dt/2, n, rt*.13, dt*3, seg=16)
        s.add(frame, 'servo', 'spule', region, sp)
        s.add(frame, 'servo', 'stahl', region, cyl(z0+n*(dt+.3), n, rt*.24, 1.6, fase=.3))
        if halter:
            s.add(frame, 'knochen', 'knochen', region, P(box(l+5, w+4, 3.2, 1.0), base-n*3.2))
            for q in (-1, 1):
                s.add(frame, 'knochen', 'stahl', region, cyl(base+lng*q*(l/2+.9)-n*.2, n, 1.5 if typ == 'M' else 1.0, 1.4, seg=18))
        s.muskel_n[muskel] = s.muskel_n.get(muskel, 0)+1
        return dict(frame=frame, c=z0+n*dt/2, n=n, r=rt*.72, dt=dt, muskel=muskel, region=region, typ=typ)
    def zug(s, sp, vias, strang=2, faecher=0.0, r=None, mat='seil', rollen=(), anker=None):
        """Seil(e) von der Trommel ueber vias [(frame, punkt)] zum Ansatz. faecher: Aufspreizung am Ansatz (mm)."""
        r = r or (.55 if sp['typ'] == 'S' else .8)
        kug = {k: v for k, v in enumerate(vias) if v[0][0] == '@'}; echt = [v for v in vias if v[0][0] != '@']; alle = vias; vias = echt
        f1, p1 = vias[0]; tgt = np.asarray(p1, float)+s.frames[f1]['pos']-s.frames[sp['frame']]['pos']
        d = tgt-sp['c']; d = d-sp['n']*np.dot(d, sp['n']); d = nrm(d); q = np.cross(sp['n'], d)
        wp = [sp['c']+s.frames[sp['frame']]['pos']]+[np.asarray(p, float)+s.frames[f]['pos'] for f, p in vias]
        for k in rollen:                                                   # Umlenkrolle am Via k
            a, b, c = wp[k], wp[k+1], wp[k+2]; ax = np.cross(b-a, c-b); ax = nrm(ax) if np.linalg.norm(ax) > 1e-6 else np.array([0, 1., 0])
            inn = nrm(nrm(a-b)+nrm(c-b)); rr = 5.0 if sp['typ'] == 'M' else 2.6; br = 3.2+1.7*strang
            m0 = b+inn*(rr+.2)-s.frames[vias[k][0]]['pos']
            s.add(vias[k][0], 'servo', 'stahl', sp['region'], union([cyl(m0, ax, rr, br, seg=28), cyl(m0+ax*br/2, ax, rr+1.6, 1.4, seg=28), cyl(m0-ax*br/2, ax, rr+1.6, 1.4, seg=28)]))
        if anker is None: anker = sp['typ'] == 'M'
        if anker:
            f, p = vias[-1]; p = np.asarray(p, float); e = max(faecher, 2)
            s.add(f, 'servo', 'spule', sp['region'], hull(ball(p-q*(e+2), 3.4, 20), ball(p+q*(e+2), 3.4, 20)))
        for i in range(strang):
            u = 0 if strang == 1 else (i/(strang-1)*2-1)
            st = sp['c']+q*sp['r']*(1 if u >= 0 else -1)+sp['n']*((i % 3)-1)*sp['dt']*.18
            pts = [(sp['frame'], st)]
            for k, (f, p) in enumerate(vias):
                spr = (faecher if k == len(vias)-1 else min(1.2, 1.0*strang*.4))*u
                pts.append((f, np.asarray(p, float)+q*spr))
            for k, (f, c, R, *h) in sorted(kug.items()): pts.insert(k+1, (f, np.asarray(c, float), R, *[float(x) for hh in h for x in hh]))
            s.seile.append(dict(pts=pts, r=r, mat=mat, muskel=sp['muskel'], region=sp['region']))
    def gummi(s, pts, region, n=3, dicke=3.0, breit=(3, 9, 3), quer=None):
        """Buendel Gummiseile ueber pts [(frame, p)], in der Mitte aufgefaechert (Muskelbauch)."""
        wp = [np.asarray(p, float)+s.frames[f]['pos'] for f, p in pts]
        q = nrm(quer if quer is not None else np.cross(wp[-1]-wp[0], wp[len(wp)//2]-wp[0]))
        b = np.interp(np.linspace(0, 1, len(pts)), np.linspace(0, 1, len(breit)), breit)
        for i in range(n):
            u = 0 if n == 1 else i/(n-1)*2-1
            s.seile.append(dict(pts=[(f, np.asarray(p, float)+q*u*bb) for (f, p), bb in zip(pts, b)], r=dicke, mat='gummi', muskel='Gummiseil', region=region, glatt=1))
        for k in (0, -1):
            f, p = pts[k]; p = np.asarray(p, float); e = b[k]+1
            s.add(f, 'gummi', 'schwarz', region, hull(ball(p-q*e, dicke+1.6, 20), ball(p+q*e, dicke+1.6, 20)))
    def band(s, pts, region, r=2.0, mat='gummi', muskel='Gummiband'):
        s.seile.append(dict(pts=[(f, np.asarray(p, float)) for f, p in pts], r=r, mat=mat, muskel=muskel, region=region))
