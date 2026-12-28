"""Roboterbeschreibung (URDF) aus dem Rechenmodell: Koerper, Gelenke, Massen, Traegheiten, Motorgrenzen, dazu ein Anzeigenetz je Koerper.
[KOERPER=<mini>] python -X utf8 urdf.py  -> <koerper>/druck/urdf/{sk2|sk2_mini}.urdf + meshes/*.stl, danach Gegenprobe gegen das CAD (pose2.fk)."""
import os, sys, struct, shutil, numpy as np, xml.etree.ElementTree as ET
HIER = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HIER)); MINI = bool(os.environ.get('KOERPER')); K = os.environ.get('KOERPER') or ROOT+'/sk2'
sys.path[:0] = [HIER, ROOT+'/sk2/sim']+([ROOT+'/mini/sim'] if MINI else [])
if MINI: import klein; LAM, M0 = klein.LAM, klein.M0
else: LAM, M0 = 1., 1.
import gang as g, pose2 as p2
NAME = 'sk2_mini' if MINI else 'sk2'
EN = dict(becken='pelvis', taille='waist', rumpf='torso', h1='hip_yaw_link', h2='hip_roll_link', oberschenkel='thigh', unterschenkel='shin', kreuz='ankle_cross', fuss='foot', s1='shoulder_yoke', s2='shoulder_ball', oberarm='upper_arm', unterarm='forearm')
GE = dict(rumpf_dreh='waist_yaw', rumpf_nick='waist_pitch', huefte_dreh='hip_yaw', huefte_seit='hip_roll', huefte_vor='hip_pitch', knie='knee', fuss_nick='ankle_pitch', fuss_seit='ankle_roll', schulter_vor='shoulder_pitch', schulter_seit='shoulder_roll', schulter_dreh='shoulder_yaw', ellbogen='elbow')
IDX = {v: k for k, v in g.IX.items()}; seit = lambda n: n[-1] if n[-1] in 'LR' and n[:-1] in EN else ''
def en(n, T): s = seit(n) if T is EN else (n[-1] if n[-1] in 'LR' and n[:-1] in T else ''); return T[n[:-1] if s else n]+({'L': '_left', 'R': '_right'}.get(s, ''))
ZU = lambda f: 'rumpf' if f in ('hals', 'kopf', 'kiefer') else 'unterarm' if f in ('elle', 'hand', 'da', 'db', 'dc') or f[0] == 'f' and f[1:2].isdigit() else f
SIMG = {x[:-1] if x[-1] in 'LR' else x for x in g.GEL}
def netze(ziel):
    """Alle Teile je Koerper in Nullstellung, Punkte auf ein Raster gezogen (Anzeige, nicht zum Drucken)."""
    Z = np.load(p2.MODELL+'.npz'); W = {1: p2.fk({j: 0. for j in SIMG}, 1), -1: p2.fk({j: 0. for j in SIMG}, -1)}; o = {}; r = .9 if MINI else 1.5
    for t in p2.MOD['teile']:
        if t['mat'] == 'kabel' or t['layer'] == 'kabel': continue
        V, F = Z[f"v{t['i']}"].astype(float), Z[f"f{t['i']}"].astype(np.int64)
        for s in ((1, -1) if t['seite'] == 'L' else (1,)):
            T = W[s][t['frame']]; b = ZU(t['frame']); mitte = b in ('becken', 'taille', 'rumpf'); k = b if mitte else b+('L' if s > 0 else 'R')
            v = V@T[:3, :3].T+T[:3, 3]; f = F[:, ::-1] if np.linalg.det(T[:3, :3]) < 0 else F                # fk spiegelt die rechte Seite selbst
            o.setdefault(k, []).append((v, f))
    ORG = g.B['org']*LAM*1000; os.makedirs(ziel, exist_ok=True); n = {}
    for k, L in o.items():
        v = np.vstack([a for a, _ in L]); c = np.cumsum([0]+[len(a) for a, _ in L]); f = np.vstack([b+c[i] for i, (_, b) in enumerate(L)]); rr = r
        while True:
            u, inv = np.unique(np.round(v/rr).astype(np.int64), axis=0, return_inverse=True); q = np.zeros((len(u), 3)); np.add.at(q, inv.ravel(), v); q /= np.bincount(inv.ravel())[:, None]; h = inv.ravel()[f]; h = h[(h[:, 0] != h[:, 1]) & (h[:, 1] != h[:, 2]) & (h[:, 0] != h[:, 2])]; h = h[np.unique(np.sort(h, 1), axis=0, return_index=True)[1]]
            if len(h) < 190000: break                                                                                                        # MuJoCo liest hoechstens 200.000 Dreiecke je STL
            rr *= 1.2
        q = q-ORG[g.IX[k]]; tri = q[h].astype('<f4'); nn = np.cross(tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]); nn = nn/np.maximum(np.linalg.norm(nn, axis=1), 1e-9)[:, None]
        a = np.zeros(len(tri), np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])); a['n'] = nn; a['v'] = tri; open(f'{ziel}/{en(k, EN)}.stl', 'wb').write(b'\0'*80+struct.pack('<I', len(a))+a.tobytes()); n[k] = len(a)
    return n
def schreibe():
    Z = K+'/druck/urdf'; shutil.rmtree(Z, ignore_errors=True); N = netze(Z+'/meshes'); f = lambda v: ' '.join(f'{x:.6g}' for x in np.atleast_1d(v)); mm = M0; R = ET.Element('robot', name=NAME)
    R.append(ET.Comment(' Generated from the CAD and the simulation model. Digital design, never built. Masses, inertias and motor limits are calculated or taken from data sheets. Units: m, kg, rad, N m. '))
    for i in range(g.n):
        k = IDX[i]; l = ET.SubElement(R, 'link', name=en(k, EN)); I = ET.SubElement(l, 'inertial'); ET.SubElement(I, 'origin', xyz=f(g.c[i]*LAM), rpy='0 0 0'); ET.SubElement(I, 'mass', value=f(g.m[i]*mm)); J = np.array(g.I[i])*mm*LAM**2; J = np.diag(J) if J.ndim == 1 else J
        ET.SubElement(I, 'inertia', ixx=f(J[0, 0]), ixy=f(J[0, 1]), ixz=f(J[0, 2]), iyy=f(J[1, 1]), iyz=f(J[1, 2]), izz=f(J[2, 2]))
        if k in N: v = ET.SubElement(l, 'visual'); ET.SubElement(ET.SubElement(v, 'geometry'), 'mesh', filename=f'meshes/{en(k, EN)}.stl', scale='0.001 0.001 0.001')
        if k.startswith('fuss'):
            S = np.array(g.plan2.SOHLE)*LAM; a, b = S.min(0), S.max(0); c = ET.SubElement(l, 'collision'); h = .01*LAM; ET.SubElement(c, 'origin', xyz=f([(a[0]+b[0])/2, (a[1]+b[1])/2, -.068*LAM+h/2]), rpy='0 0 0'); ET.SubElement(ET.SubElement(c, 'geometry'), 'box', size=f([b[0]-a[0], b[1]-a[1], h]))
    for i in range(1, g.n):
        j = i-1; q = ET.SubElement(R, 'joint', name=en(g.GEL[j], GE), type='revolute'); ET.SubElement(q, 'parent', link=en(IDX[int(g.par[i])], EN)); ET.SubElement(q, 'child', link=en(IDX[i], EN)); ET.SubElement(q, 'origin', xyz=f(g.off[i]*LAM), rpy='0 0 0'); ET.SubElement(q, 'axis', xyz=f(g.ax[i]))
        ET.SubElement(q, 'limit', lower=f(np.radians(g.LO[j])), upper=f(np.radians(g.HI[j])), effort=f(g.PK[j]*mm*LAM), velocity=f(g.W0[j]/LAM**.5)); ET.SubElement(q, 'dynamics', damping='0', friction='0')
    ET.indent(R); p = f'{Z}/{NAME}.urdf'; ET.ElementTree(R).write(p, encoding='utf-8', xml_declaration=True); return p, N
def rotv(a, t): a = np.array(a, float); X = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3)+np.sin(t)*X+(1-np.cos(t))*X@X
def gegenprobe(p):
    """URDF neu einlesen, zufaellige Haltungen, Gelenkorte gegen pose2.fk aus dem CAD."""
    R = ET.parse(p).getroot(); J = {}
    for q in R.iter('joint'): J[q.find('child').get('link')] = (q.find('parent').get('link'), np.array([float(x) for x in q.find('origin').get('xyz').split()]), [float(x) for x in q.find('axis').get('xyz').split()], q.get('name'), float(q.find('limit').get('lower')), float(q.find('limit').get('upper')))
    m = sum(float(l.find('inertial/mass').get('value')) for l in R.iter('link')); rng = np.random.default_rng(1); mx = 0; O = np.array(p2.MOD['frames']['becken']['off']); RG = {v: k for k, v in GE.items()}
    for l in R.iter('link'):
        t = {a: float(l.find('inertial/inertia').get(a)) for a in ('ixx', 'ixy', 'ixz', 'iyy', 'iyz', 'izz')}; w = np.linalg.eigvalsh([[t['ixx'], t['ixy'], t['ixz']], [t['ixy'], t['iyy'], t['iyz']], [t['ixz'], t['iyz'], t['izz']]]); assert w[0] > 0, l.get('name')
        if w[0]+w[1] < w[2]*.999: print('  Traegheit verletzt Dreiecksregel:', l.get('name'), w)
    for _ in range(20):
        W = {en('becken', EN): np.eye(4)}; Q = {}
        for c, (pa, o, a, n, lo, hi) in J.items():
            Q[n] = rng.uniform(lo, hi); T = np.eye(4); T[:3, :3] = rotv(a, Q[n]); T[:3, 3] = o; W[c] = W[pa]@T
        for s, e in ((1, 'left'), (-1, 'right')):
            P = {RG[n[:-len(e)-1] if n.endswith('_'+e) else n]: np.degrees(v) for n, v in Q.items() if n.endswith('_'+e) or n in GE.values()}; V = p2.fk(P, s)
            for fr, nm in EN.items():
                y = W[nm if fr in ('becken', 'taille', 'rumpf') else f'{nm}_{e}'][:3, 3]*1000; fq = 'elle' if fr == 'unterarm' else fr; mx = max(mx, float(np.abs(V[fq][:3, 3]-O-y).max()))
    print(NAME, len(J)+1, 'Koerper', len(J), 'Gelenke', round(m, 2), 'kg, groesster Lagefehler gegen das CAD', round(mx, 4), 'mm')
def spiegelprobe(p):
    import trimesh; V = 0
    for l in EN.values():
        a, b = (f'{os.path.dirname(p)}/meshes/{l}_{s}.stl' for s in ('left', 'right'))
        if os.path.exists(a): A, B = (trimesh.load(x) for x in (a, b)); V = max(V, np.abs(A.bounds[:, [0, 2]]-B.bounds[:, [0, 2]]).max(), abs(A.bounds[0][1]+B.bounds[1][1]), abs(A.bounds[1][1]+B.bounds[0][1]))
    print('  links gegen rechts gespiegelt, groesste Abweichung', round(float(V), 2), 'mm')
if __name__ == '__main__': p, N = schreibe(); print(p, sum(N.values()), 'Dreiecke', {k: v for k, v in N.items() if v > 150000}); gegenprobe(p); spiegelprobe(p)
