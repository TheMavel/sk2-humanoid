"""Sucht Befestigungspunkte fuer eine Kabelschlaufe ueber ein Gelenk: verschiebt beide Enden und Richtungen zufaellig, prueft Biegeradius und Luft ueber den Gelenkbereich.
python -X utf8 schlaufen_suche.py <Kabel-ID> <von-frame> [Sekunden] [Streuung mm]"""
import os, sys, json, time, itertools, numpy as np
MINI = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.environ['KOERPER'] = MINI; os.environ['MODELL'] = 'modell_roh'; sys.path.insert(0, os.path.join(os.path.dirname(MINI), 'sk2', 'cad')); os.chdir(sys.path[0])
import kabel as kb, pose2
KEGEL = float(os.environ.get('KEGEL', 0))
GEL = {'rumpf>becken': dict(rumpf_nick=(-15, 0, 15, 30, 45), rumpf_dreh=(-35, -17, 0, 17, 35)), 'rumpf>s1': dict(schulter_vor=(-45, -20, 0, 25, 47, 70, 90, 115, 135)), 'elle>unterarm': dict(unterarm_dreh=(-170, -130, -85, -45, 0, 5)), 'becken>oberschenkel': dict(huefte_vor=(-25, 0, 35, 70, 95), huefte_seit=(-6, 12, 35), huefte_dreh=(-30, 0, 30)), 'unterschenkel>fuss': dict(fuss_nick=(-45, -20, 0, 25), fuss_seit=(-15, 0, 15))}
def vorbereiten(kid, von):
    a = json.load(open(MINI+'/build/kabel_roh.json')); K = [k for k in kb.ketten(a['stecker'], {(x['id'], x['i']): x for x in a['teile']}) if k['id'] == kid][0]; j = [j for j in K['frei'] if K['P'][j][0] == von][0]; P = K['P'][j-1:j+3]
    g = GEL[f'{P[1][0]}>{P[2][0]}']; H = [dict(zip(g, w)) for w in itertools.product(*g.values())]; k = dict(id=kid, typ=K['typ'], seite=K['seite'], P=P, frei=[1], straff=[0], enden=[True, True]); return k, H
def arbeit(a):
    kid, von, sek, st, saat = a; k0, H = vorbereiten(kid, von); R = np.random.default_rng(saat); t0 = time.time(); w0 = pose2.fk({}, 1); w = kb.LEITUNG[k0['typ']][2]; n_ = kb.nrm; best = []; mit = None; kb.schlaufe(np.zeros(3), np.array([0, 0, 1.]), np.ones(3), np.array([0, 0, 1.]), 4., np.array([1., 0, 0]))
    A0, tA0, B0, tB0 = k0['P'][1][1], n_(k0['P'][1][1]-k0['P'][0][1]), k0['P'][2][1], n_(k0['P'][2][1]-k0['P'][3][1]); fa, fb = k0['P'][1][0], k0['P'][2][0]; zahl = 0
    while time.time()-t0 < sek:
        zahl += 1
        if mit is None or R.random() < .45: A, tA, B, tB, fak, wi = A0+R.normal(0, st, 3), n_(tA0+R.normal(0, .5, 3)), B0+R.normal(0, st, 3), n_(tB0+R.normal(0, .5, 3)), R.choice([1., 1.06, 1.15, 1.3]), R.uniform(0, 2*np.pi)
        else: q = mit[1]; A, tA, B, tB, fak, wi = q[0]+R.normal(0, 2, 3), n_(q[1]+R.normal(0, .15, 3)), q[2]+R.normal(0, 2, 3), n_(q[3]+R.normal(0, .15, 3)), max(1., q[4]+R.normal(0, .04)), q[5]+R.normal(0, .3)
        if KEGEL and (-tA[2] < KEGEL or tB[2] < KEGEL): continue                  # beide Enden ungefaehr senkrecht, damit der Weg im Knochen nicht umkehren muss
        k = dict(k0, P=[(fa, A-tA*3), (fa, A), (fb, B), (fb, B-tB*3)]); L0 = max(kb.pruefe(([k], None, None, p, False))[1][0, 0][1] for p in H[::2]+H[-1:]); W0 = w0[fa]; Bw = (w0[fb]@[*B, 1])[:3]; Aw = (W0@[*A, 1])[:3]; e = n_(Bw-Aw); u = n_(np.cross(e, (.13, .31, .94))); v = np.cross(e, u); b = {(0, 0): W0[:3, :3].T@(u*np.cos(wi)+v*np.sin(wi))}; L = {(0, 0): L0*fak+.6}
        bi, lu, wo = 99., 99., ''
        for p in H:
            o = kb.pruefe(([k], L, b, p))[1][0, 0]; bi = min(bi, o[2])
            if o[3] < lu: lu, wo = o[3], o[4]
            if min(lu, 2)+2*min(bi/w-1, .06)*2.5 < (mit[0] if mit else -9)-.4: break
        s = min(lu, 2.)+2*min(bi/w-1, .06)*2.5-.008*L[0, 0]
        if mit is None or s > mit[0]: mit = (s, (A, tA, B, tB, fak, wi), bi, lu, wo, L[0, 0])
    return (*mit, zahl, fa, fb, w)
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    kid, von = sys.argv[1:3]; sek = float(sys.argv[3]) if len(sys.argv) > 3 else 35; st = float(sys.argv[4]) if len(sys.argv) > 4 else 7; N = int(os.environ.get('N', 4))
    with ProcessPoolExecutor(N) as ex: E = sorted(ex.map(arbeit, [(kid, von, sek, st, i) for i in range(N)]), key=lambda x: -x[0])
    f = lambda v, n=1: '('+', '.join(f'{x:.{n}f}' for x in v)+')'
    for s, q, bi, lu, wo, L, z, fa, fb, w in E[:3]: print(f'{kid} {s:.2f}: {fa} {f(q[0])} dir {f(q[1], 2)} | {fb} {f(q[2])} dir_plan {f(-q[3], 2)} | Biege {bi:.1f} (min {w}) Luft {lu:.1f} {wo} Laenge {L:.0f} ({z} Versuche)')
