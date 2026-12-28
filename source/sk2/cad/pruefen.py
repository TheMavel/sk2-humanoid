"""Pruefungen am fertigen Modell. python -X utf8 pruefen.py hebel|kollision|gang|seile   -> build/pruef_<name>.json"""
import os, sys, json, itertools, numpy as np
from multiprocessing import Pool
HIER = os.path.dirname(os.path.abspath(__file__)); SK2 = os.environ.get('KOERPER') or os.path.dirname(HIER); sys.path[:0] = [os.path.join(SK2, 'cad'), HIER, os.path.join(os.path.dirname(SK2), 'cad'), os.path.join(SK2, 'sim'), os.path.join(os.path.dirname(HIER), 'sim')]
import manifold3d as m3, pose2
from geo import cyl, nrm, man
MOD = pose2.MOD; ZEN = pose2.ZENTRAL
_K = {}; AUS = {'stahl', 'augering', 'linse', 'rohr'}
def koerper(frame, seite):
    """Alle festen Teile eines Frames (ohne Stahlachsen, Seile, Gummi) als ein Koerper."""
    k = (frame, seite)
    if k not in _K:
        if 'Z' not in _K: _K['Z'] = np.load(pose2.MODELL+'.npz')
        L = []
        for t in MOD['teile']:
            if t['frame'] != frame or t['mat'] in AUS or t['layer'] == 'gummi': continue
            v, f = _K['Z'][f"v{t['i']}"], _K['Z'][f"f{t['i']}"]
            for s in ((1, -1) if frame in ZEN and t['seite'] == 'L' else (1,)):
                M = man(v*np.array([1, s, 1]), f if s > 0 else f[:, ::-1]); L.append(M)
        _K[k] = m3.Manifold.batch_boolean(L, m3.OpType.Add).simplify(.15) if L else None
    return _K[k]
def setze(M, W): return M.transform(W[:3].astype(float))
HAUPT = ['becken', 'taille', 'rumpf', 'hals', 'kopf', 'h1', 'h2', 'oberschenkel', 'unterschenkel', 'kreuz', 'fuss', 's1', 's2', 'oberarm', 'elle', 'unterarm', 'hand']
def ueberlapp(W, paare):
    o = {}
    for (a, sa), (b, sb) in paare:
        A, B = koerper(a, 1), koerper(b, 1); A, B = setze(A, W[sa][a]), setze(B, W[sb][b]); ba, bb = A.bounding_box(), B.bounding_box()
        if any(ba[i] > bb[i+3] or bb[i] > ba[i+3] for i in range(3)): o[f'{a}{"L" if sa > 0 else "R"}-{b}{"L" if sb > 0 else "R"}'] = 0.; continue
        o[f'{a}{"L" if sa > 0 else "R"}-{b}{"L" if sb > 0 else "R"}'] = (A ^ B).volume()/1000
    return o
def paare(alle=False):
    L = [(n, 1) for n in HAUPT]; R = [(n, -1) for n in HAUPT if n not in ZEN]; P = list(itertools.combinations(L, 2)) if not alle else []
    if alle: P = list(itertools.combinations(L+R, 2))
    return P
GEL = {'huefte_vor': (-25, 95, 9), 'huefte_seit': (-15, 35, 6), 'huefte_dreh': (-30, 22, 6), 'knie': (0, 115, 9), 'fuss_nick': (-40, 30, 7), 'fuss_seit': (-15, 15, 5), 'schulter_vor': (-40, 135, 9), 'schulter_seit': (0, 90, 7), 'schulter_dreh': (-70, 70, 6), 'ellbogen': (0, 100, 9), 'unterarm_dreh': (-170, 5, 6), 'hand_nick': (-60, 70, 6), 'rumpf_nick': (-15, 45, 6), 'rumpf_dreh': (-35, 35, 5)}
if os.environ.get('KOERPER'): import knochen as _kn; GEL['knie'] = (0, _kn.KNIE_MAX, 9)
def lauf(a):
    g, w = a; p = {g: w} if g else {}
    if g == 'schulter_vor': p['schulter_seit'] = 8
    W = {1: pose2.fk(p, 1), -1: pose2.fk({}, -1)}; return g, w, ueberlapp(W, paare())
def gangl(a):
    d, t = a; W = pose2.welt(f'{d}@{t}')[1]; return t, ueberlapp(W, paare(True))
def laenge(name, p):
    W = pose2.fk(p, 1); return [sum(np.linalg.norm(b-a) for a, b in zip(P, P[1:])) for P in [[(W[q[0]] @ [*q[1:4], 1])[:3] for q in c['pts']] for c in MOD['seile'] if c['muskel'] == name and c['seite'] == 'L']]
def hebel(name, g, w=0., basis={}, h=.5): return (np.array(laenge(name, {**basis, g: w+h}))-laenge(name, {**basis, g: w-h}))/np.radians(2*h)      # mm je rad
SEILPOSEN = [{}]+[dict(schulter_vor=v, schulter_seit=s, schulter_dreh=d, ellbogen=e) for v, s, d, e in ((-40, 0, 0, 0), (45, 0, -60, 90), (90, 45, 60, 45), (130, 0, 0, 0), (0, 90, 0, 90), (45, 90, 60, 0))]+[dict(huefte_vor=h, knie=k, fuss_nick=f) for h, k, f in ((0, 0, -25), (0, 0, 20), (40, 40, 0), (70, 90, 20), (90, 115, 25), (-20, 10, 15))]+[
    dict(huefte_seit=s, huefte_dreh=d, fuss_seit=f) for s, d, f in ((-15, 0, 12), (25, 0, -12), (0, -30, 0), (0, 22, 0))]+[dict(unterarm_dreh=u, hand_nick=n) for u in (-165, -80, 0) for n in (-45, 0, 45)]+[dict(rumpf_nick=n, rumpf_dreh=d) for n, d in ((-10, 0), (30, 0), (0, 30))]+[{f'{f}_{g}': 60 for f in ('f1', 'f2', 'f3', 'f4') for g in ('grund', 'mitte')}]
SEILPOSEN = [{g: min(v, GEL['knie'][1]) if g == 'knie' else v for g, v in p.items()} for p in SEILPOSEN]
def seillauf(p):
    AUS.add('spule')                                                        # an der eigenen Servospule beginnt das Seil
    W = pose2.fk(p, 1); o = {}; ML = {}
    for c in MOD['seile']:
        if c['mat'] not in ('seil', 'gummi') or c['seite'] == 'R': continue
        P = [(W[q[0]] @ [*q[1:4], 1])[:3] for q in c['pts']]; r = min(c['r'], 1.5)
        for a, b, qa, qb in zip(P, P[1:], c['pts'], c['pts'][1:]):
            l = np.linalg.norm(b-a)
            if l < 24: continue
            e = (b-a)/l; Z_ = cyl((a+b)/2, e, r, l-20, seg=10); bz = Z_.bounding_box()
            for n in ('becken', 'rumpf', 'oberarm', 'unterarm', 'oberschenkel', 'unterschenkel', 'fuss', 'h1', 'h2', 's1', 's2', 'elle', 'hand', 'taille'):
                if p and qa[0] == qb[0] == n: continue                      # im eigenen Koerper aendert sich nichts
                if n not in ML: M = setze(koerper(n, 1), W[n]); ML[n] = (M, M.bounding_box())
                M, bm = ML[n]
                if any(bz[i] > bm[i+3] or bm[i] > bz[i+3] for i in range(3)): continue
                v = (Z_ ^ M).volume()/(np.pi*r**2)
                if v > 3: k = f"{c['muskel']} in {n} ({qa[0]}->{qb[0]})"; o[k] = round(max(o.get(k, 0), v), 1)
    return o
if __name__ == '__main__':
    was = sys.argv[1]; out = {}
    if was == 'hebel':
        r_s = 15.
        for w in (-25, 0, 20):
            n, s, k = (hebel('Wade', g, w if g == 'fuss_nick' else 0, dict(fuss_nick=w) if g != 'fuss_nick' else {}) for g in ('fuss_nick', 'fuss_seit', 'knie')); m = [i for i in range(len(n)) if abs(n[i]) > 1]
            print(f'Fuss {w:4d} Grad: Hebel nicken {np.round(n[m], 1)} mm, kippen {np.round(s[m], 1)} mm'); out[f'fuss{w}'] = [n[m].tolist(), s[m].tolist()]
        # Finger: Hebel Grundgelenk, Kraft an der Spitze
        for nm, gs, L in (('Zeigefinger', 'f1', 43+26+23), ('Mittelfinger', 'f2', 48+30+24)):
            RB = json.load(open(os.path.join(SK2, 'sim', 'k_reibung.json')))[nm]['verlust']; H = hebel(nm, gs+'_grund', 20); M = [hebel(nm, gs+'_mitte', 20)]; hb = -H.min(); F1, F2 = [mo*1000/9.7*(1-RB)*hb/L for mo in (.98, 2.94)]
            print(f'{nm}: Beugehebel Grundgelenk {hb:.1f} mm, Strecker {H.max():.1f} mm, Handgelenk-Kopplung {np.round(hebel(nm, "hand_nick", 0), 2)} mm/rad -> Spitze {F1:.1f} N dauernd, {F2:.1f} N kurz ({100*RB:.0f} % Reibung im Seilweg, sim/reibung.py)'); out[nm] = dict(hebel=float(hb), F=[F1, F2], reibung=RB)
        S = json.load(open(os.path.join(SK2, 'sim', 'schwerelos.json'))); out['arm_ohne'], out['arm_mit'] = S['ohne'], S['mit']; print('Arm 95 %-Haltemoment (vor, seit, dreh, Ellbogen) ohne Feder', np.round(S['ohne'], 2), 'mit', np.round(S['mit'], 2))
    if was == 'kollision':
        J = [(None, 0)]+[(g, float(w)) for g, (a, b, n) in GEL.items() for w in np.linspace(a, b, n)]
        with Pool(6) as p: E = p.map(lauf, J, chunksize=3)
        nul = E[0][2]; print('Neutral, Ueberlappung > 0,2 cm3:', {k: round(v, 1) for k, v in nul.items() if v > .2})
        for g in GEL:
            z = []
            for g_, w, o in E:
                if g_ == g: z += [(w, k, round(v-nul[k], 1)) for k, v in o.items() if v-nul[k] > .25]
            frei = [w for g_, w, o in E if g_ == g and not any(x[0] == w for x in z)]; out[g] = dict(frei=[min(frei), max(frei)] if frei else None, treffer=z); print(f'{g:14s} frei {min(frei):.0f} bis {max(frei):.0f} Grad' if frei else f'{g:14s} nie frei', ' Treffer:', z[:6])
        out['neutral'] = nul
    if was == 'gang':
        d = sys.argv[2]; L = np.load(os.path.join(SK2, 'sim', d)); t0 = float(L['t_geh'][0]); T = float(L['T']); ts = [t0+(5+u)*T for u in np.linspace(0, 2, 13)[:-1]]
        with Pool(4) as p: E = p.map(gangl, [(d, t) for t in ts])
        W = {1: pose2.fk({}, 1), -1: pose2.fk({}, -1)}; nul = ueberlapp(W, paare(True)); z = {}
        for t, o in E:
            for k, v in o.items():
                if v-nul[k] > .25: z[k] = max(z.get(k, 0), round(v-nul[k], 1))
        print('Kollisionen beim Gehen (cm3 ueber neutral):', z or 'keine'); out = z
    if was == 'seile':
        with Pool(9) as p: E = p.map(seillauf, SEILPOSEN, chunksize=1)
        for pose, o in zip(SEILPOSEN, E):
            for k, v in o.items():
                if v > out.get(k, (0,))[0]: out[k] = (v, pose)
        print(f'Seile und Federn, die Material schneiden, in {len(SEILPOSEN)} Haltungen (groesste Laenge in mm, Haltung):'); [print('  ', k, *v) for k, v in sorted(out.items(), key=lambda q: -q[1][0])] or print('   keine')
    if was == 'innen':                                                    # Motor, Akku, Elektronik gegen gedruckte Teile desselben Koerperteils
        Zz = np.load(pose2.MODELL+'.npz'); out = {}
        for f in {t['frame'] for t in MOD['teile']}:
            tl = [t for t in MOD['teile'] if t['frame'] == f]; mk = lambda t: man(Zz[f"v{t['i']}"], Zz[f"f{t['i']}"]); B_ = [mk(t) for t in tl if t['layer'] == 'knochen' and t['mat'] in ('knochen', 'schwarz')]
            if not B_: continue
            B_ = m3.Manifold.batch_boolean(B_, m3.OpType.Add)
            for t in tl:
                if t['layer'] != 'servo' or t['mat'] in ('stahl', 'spule'): continue
                for c in (mk(t) ^ B_).decompose():
                    if c.volume() > 150: b = np.array(c.bounding_box()).reshape(2, 3); out[f"{f} {t['mat']} {t['region']} bei {b.mean(0).round().tolist()} Groesse {(b[1]-b[0]).round().tolist()}"] = round(c.volume()/1000, 2)
        print('Motor oder Elektronik steckt im Druckteil (cm3):'); [print('  ', k, v) for k, v in sorted(out.items(), key=lambda q: -q[1])] or print('   nirgends')
    json.dump(out, open(os.path.join(SK2, 'build', f'pruef_{was}.json'), 'w'), indent=1, default=float)
    if was == 'enden':                                                    # sitzt jedes Seil- und Federende an einem festen Teil?
        from geo import ball
        for c in MOD['seile']:
            for q in (c['pts'][0], c['pts'][-1]):
                g = koerper(q[0], 1).min_gap(ball(np.array(q[1:4], float), max(c['r'], 1.), 12), 60.); k = f"{c['muskel']} an {q[0]} {np.round(q[1:4]).tolist()}"
                if g > 2.5: out[k] = round(g, 1)
        print('Enden ohne Halt (Abstand mm):'); [print('  ', k, v) for k, v in out.items()] or print('   keine'); json.dump(out, open(os.path.join(SK2, 'build', 'pruef_enden.json'), 'w'), indent=1)
