"""Bewegungen fuer die Ansicht: Protokolle aus sim/bew_*.npz und ein Schubs aus gang.py -> doku/site/bewegung.txt (30 Bilder/s, int16, Differenzen, gzip, base64) und build/bewegung.json (Kennzahlen).
python -X utf8 bew2.py [schubs]   (schubs: Lauf mit Stoss neu rechnen)"""
import os, sys, json, gzip, base64, warnings, numpy as np; warnings.filterwarnings('ignore'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
HIER = os.path.dirname(os.path.abspath(__file__)); SK2 = os.path.dirname(HIER); SIM = os.path.join(SK2, 'sim'); sys.path[:0] = [HIER, SIM]; os.chdir(SIM)
import bewegung as b, drehbuch, konzept, gang as g
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation as Ro
BPS = 30; SCHUBS = dict(stoss=60., richtung=(0, 1, 0), t_stoss=1+5.4*.48, n_schritt=10)
# Name, Anzeige, Blickrichtung, Abstand
LISTE = [('treppe', 'Treppe steigen', (.35, 1, .16), 1.32), ('sitzen', 'Hinsetzen', (.75, 1, .14), 1.08), ('kiste', 'Kiste heben', (1, .75, .14), 1.05), ('hocke', 'Kniebeuge', (1, .8, .1), 1.), ('gruss', 'Winken', (1, .35, .08), 1.02), ('schuss', 'Ball schießen', (.6, -1, .14), 1.25),
         ('sprung', 'Springen', (1, .8, .06), 1.12), ('waage', 'Standwaage', (.3, -1, .1), 1.12), ('boxen', 'Boxen', (1, -.45, .1), 1.05), ('tanz', 'Tanzen', (1, .25, .08), 1.08), ('drehen', 'Umdrehen', (1, .6, .14), 1.05), ('schubs', 'Schubs abfangen', (1, .5, .1), 1.12)]
def schubs():
    L = g.laufe(zeige=False, feder=konzept.feder_fn(g), **{**konzept.NENN, **SCHUBS}); assert L['ok']; X = [b.motoren(t.copy(), o.copy()) for t, o in zip(L['tm'], L['om'])]
    np.savez_compressed('bew_schubs.npz', mx=np.array([x[1] for x in X]), my=np.array([x[2] for x in X]), **{k: v for k, v in L.items() if k in ('t', 'p', 'R', 'q', 'tm', 'om', 'com', 'fz', 'ok')})
if sys.argv[1:] == ['schubs']: schubs(); print('schubs neu')
kopf, bl, KZ = [], [], {}; GELR = [['z' if x[-1] not in 'LR' or x in b.plan2.ANTRIEB else {'L': 'l', 'R': 'r'}[x[-1]], x if x in b.plan2.ANTRIEB else x[:-1]] for x in b.GEL]
for nm, titel, blick, weit in LISTE:
    L = dict(np.load(f'bew_{nm}.npz')); assert L['ok'], nm; S = drehbuch.STUECKE[nm]() if nm in drehbuch.STUECKE else dict(kurven={}); t = L['t']; t0 = 0. if nm != 'schubs' else .5; T = float(t[-1]); n = int((T-t0)*BPS); u = t0+np.arange(n+1)/BPS
    f = lambda y: np.stack([np.interp(u, t, z) for z in np.asarray(y, float).reshape(len(t), -1).T], 1); w = 1/BPS/np.median(np.diff(t)); mi = lambda y: f(gaussian_filter1d(np.asarray(y, float), w/3, axis=0)); q4 = Ro.from_matrix(L['R']).as_quat(); [q4.__setitem__(i, -q4[i]) for i in range(1, len(q4)) if q4[i]@q4[i-1] < 0]
    tt = np.arange(int(T/.001)+2)*.001; ku = lambda k, d: np.interp(u, tt, b.Kurve(S['kurven'].get(k, [(0, d)]), tt, .05).y)
    P = L['tm']*L['om']+b.PV*L['tm']**2; W = P.sum(1); off = np.zeros(n+1)
    if nm == 'schubs': off = f(gaussian_filter1d(L['p'][:, 0], .45/np.median(np.diff(t)), mode='nearest'))[:, 0]
    else: off[:] = {'treppe': .42}.get(nm, 0. if nm != 'sitzen' else -.12)
    obj = np.zeros((n+1, 3)); req = {}
    if 'kiste' in S:
        k = S['kiste']; h = f(L['hand']); mitte = (h[:, :3]+h[:, 3:])/2-[0, 0, k['gr'][2]/2]; a, e = k['t']; fest0 = np.array([.33, 0, k['z']]); obj = np.where((u < a+.05)[:, None], fest0, np.where((u > e-.05)[:, None], fest0, mitte)); obj[:, 2] = np.maximum(obj[:, 2], k['gr'][2]/2); req = dict(kiste=k['gr'])
    if 'ball' in S: obj = f(L['obj']); req = dict(ball=S['ball']['r']); vb = np.linalg.norm(np.gradient(L['obj'], t, axis=0), axis=1).max()
    if 'stufen' in S: req = dict(stufen=S['stufen'])
    if 'stuhl' in S: req = dict(stuhl=S['stuhl'])
    if nm == 'schubs': req = dict(stoss=[SCHUBS['t_stoss']-t0, *SCHUBS['richtung']])
    A = np.c_[f(L['p'])*1e4, f(q4)*32000, np.degrees(f(L['q']))*100, np.stack([ku('kopf_dreh', 0), ku('kopf_nick', 0), ku('unterarm_drehL', -78), ku('unterarm_drehR', -78)], 1)*100, np.stack([ku('griffL', .3), ku('griffR', .3)], 1)*1000, mi(L['mx'])*1000, np.clip(mi(W), 0, None), obj*1e3, off*1e4]; A = np.round(A).astype(np.int64); assert abs(A).max() < 32767, (nm, abs(A).max(0))
    D = np.diff(A, axis=0, prepend=0).astype(np.int16); kopf.append(dict(k=nm, n=titel, blick=blick, weit=weit, bilder=n+1, sp=A.shape[1], req=req)); bl.append(D.T.tobytes())
    z = b.kennzahl({**L, 'grund': ''}); KZ[nm] = dict(n=titel, T=T-t0, W=z['W'], Wmax=z['Wmax'], Wh=float(np.clip(W, 0, None).mean()*T/3600), last=z['last'], spitze=z['spitze'])
    if nm == 'sprung':
        ho = []
        for i in range(len(t)): R_, P_, _ = b.dyn.kin(L['p'][i], L['R'][i], L['q'][i], b.par, b.off, b.ax); ho.append(min((P_[k]+R_[k]@e)[2] for k in b.FUSS for e in b.ECK))
        KZ[nm].update(hoehe=float(max(ho)), luft=float((L['fz'][:, :, 2].sum(1) < 1).sum()*np.median(np.diff(t))))
    if nm == 'schuss': KZ[nm]['ball'] = float(vb)
j = json.dumps(dict(bps=BPS, g=GELR, m=[b.mname(i) for i in range(b.n-1)], dauer=[round(float(x), 3) for x in b.RD], stk=kopf), ensure_ascii=False, separators=(',', ':')).encode(); j += b' '*(-len(j) % 4); roh = np.uint32(len(j)).tobytes()+j+b''.join(bl); gz = base64.b64encode(gzip.compress(roh, 9)); os.makedirs(os.path.join(SK2, 'doku/site'), exist_ok=True); open(os.path.join(SK2, 'doku/site/bewegung.txt'), 'wb').write(gz)
# Gehen: Kennzahlen aus dem eingeschwungenen Gang
L = dict(np.load('gang_final.npz')); i0, i1 = konzept.fenster(L); X = [b.motoren(a.copy(), o.copy()) for a, o in zip(L['tm'][i0:i1], L['om'][i0:i1])]; z = b.kennzahl(dict(t=L['t'][i0:i1], mx=np.array([x[1] for x in X]), tm=L['tm'][i0:i1], om=L['om'][i0:i1], q=L['q'][i0:i1], ok=True)); KZ = {'gehen': dict(n='Gehen', T=0, W=z['W'], Wmax=z['Wmax'], last=z['last'], spitze=z['spitze']), **KZ}
json.dump(KZ, open(os.path.join(SK2, 'build/bewegung.json'), 'w'), indent=1); print(f'bewegung.txt {len(gz)/1e6:.2f} MB roh {len(roh)/1e6:.2f}')
for k, x in KZ.items(): m = max(x['last'], key=x['last'].get); print(f"{k:8s} {x['T']:5.1f} s  {x['W']:4.0f} W im Mittel, {x['Wmax']:5.0f} W Spitze, am meisten {m} {x['last'][m]*100:.0f} %", {a: round(c, 2) for a, c in x.items() if a in ('hoehe', 'luft', 'ball')})
