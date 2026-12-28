"""SK-2 Mini in der Physik des Grossen: echte Massen und Einbauorte aus dem CAD des Kleinen (cad/massen_cad.py, build/kauf.json, build/kabel.json), umgerechnet ueber Aehnlichkeit: Laengen durch lam, Massen durch M0, Zeiten durch sqrt(lam).
So bleibt g = 9,81 und der Regler sieht einen 1,70-m-Koerper, aber mit Geometrie, Massenverteilung, Motorkraft und Tempo des Kleinen.
python -X utf8 klein.py masse|gang|bew|stoss|fehler [Stuecke]   -> k_klein.json"""
import os, sys, json, numpy as np; os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import warnings; warnings.filterwarnings('ignore')
HIER = os.path.dirname(os.path.abspath(__file__)); MINI = os.path.dirname(HIER); GS = os.path.join(os.path.dirname(MINI), 'sk2', 'sim'); os.environ['KOERPER'] = MINI; sys.path[:0] = [GS, os.path.join(MINI, 'cad')]
import plan2, masse as ma
LAM = ma.LAM; m_ = lambda p: np.array(p, float)/1000/LAM                       # mm des Kleinen -> m im Rechner
for n in ('TAILLE', 'LENDE', 'NACKEN', 'SCHULTER', 'ELLBOGEN', 'HANDGELENK', 'HUEFTE', 'KNIE', 'KNOECHEL'): setattr(plan2, n, m_(getattr(ma, n)))
# Spitze Nm, Dauer Nm, Leerlauf 1/min, kg, EUR, Verlust bei Dauermoment W, Traegheit am Abtrieb kgm2. EduLite 05: Handbuch EL05 (6 / 1,8 Nm, 430 1/min, 242 g; Ueberlast 4 Nm 14 s, 3 Nm 44 s, 2 Nm 300 s). Verlust und Traegheit: ANNAHME
MO = {'E05': dict(name='RobStride EduLite 05', peak=6., dauer=1.8, rpm=430, kg=.242, eur=84, P=12., J=1.0e-3), 'M': dict(name='ST3215', peak=2.94, dauer=.98, rpm=45, kg=.055, eur=28, P=5., J=5e-3)}
AN = {'huefte_dreh': ('E05', 1, 1.), 'huefte_seit': ('E05', 1, ma.RG/ma.RS), 'huefte_vor': ('E05', 1, ma.RGH/ma.RSH), 'knie': ('E05', 1, ma.RG/ma.RS), 'fuss_nick': ('E05', 2, ma.FUSS_X/ma.RS), 'fuss_seit': ('E05', 2, ma.FUSS_Y/ma.RS), 'rumpf_dreh': ('E05', 1, 1.), 'rumpf_nick': ('E05', 1, ma.RGN/ma.RSN),
      'schulter_vor': ('M', 1, 1.), 'schulter_seit': ('M', 1, 1.), 'schulter_dreh': ('M', 1, 1.), 'ellbogen': ('M', 1, 1.)}
ZU = lambda f: 'rumpf' if f in ('hals', 'kopf', 'kiefer') else 'unterarm' if f in ('elle', 'hand') else f; MITTE = ('becken', 'taille', 'rumpf')
KAUF = json.load(open(MINI+'/build/kauf.json', encoding='utf8')); CAD = json.load(open(HIER+'/massen_cad.json')); FR = {n: np.array(p) for n, p in KAUF['frames'].items()}
def kabel():
    """Kabelgewicht je Koerper aus den verlegten Laengen (g/m je Leitung, mit Schlauch)."""
    p = MINI+'/build/kabel.json'
    if not os.path.exists(p): return []
    GM = dict(haupt=36., bein=26., stich=21., arm=21., servo=14., mark=12., daten=16., sensor=10., knopf=8.); o = {}
    for k in json.load(open(p, encoding='utf8'))['kabel']:
        P = k['pts']
        for a, b in zip(P, P[1:]): l = np.linalg.norm(np.array(b[1:])-a[1:]) if a[0] == b[0] else 25.; f = a[0]; o.setdefault((f, k['seite']), []).append((l*GM[k['typ']]/1e6, FR[f]+np.array(a[1:])))
    return [dict(name='Kabel', frame=f, kg=sum(q[0] for q in L)*1.15, welt=sum(q[0]*q[1] for q in L)/sum(q[0] for q in L), d=[20, 20, 60], seite=s) for (f, s), L in o.items()]
TEILE = [dict(q, welt=FR[q['frame']]+np.array(q['c'])) for q in KAUF['teile']]+kabel()
def liste():
    """(Koerper, Name, kg, Ort in mm, Abmessung in mm), links und rechts ausgeschrieben."""
    L = []
    for q in TEILE:
        b = ZU(q['frame']); p = q['welt']
        if b in MITTE: L.append((b, q['name'], q['kg'], p, q['d'])); L += [(b, q['name'], q['kg'], p*[1, -1, 1], q['d'])] if q['seite'] == 'L' else []
        else: L += [(b+t, q['name'], q['kg'], p*[1, s, 1], q['d']) for s, t in ((1, 'L'), (-1, 'R'))]
    return L
LI = liste(); GEDRUCKT = sum(d['m']*(1 if k in MITTE else 2) for k, d in CAD.items()); KG = sum(x[2] for x in LI)+GEDRUCKT; M0 = KG/float(os.environ.get('RECHNER_KG', '22.61'))      # im Rechner so schwer wie der grosse Koerper
_CAD = os.path.join(HIER, f'_cad_{os.getpid()}.json'); json.dump({k: dict(m=d['m']/M0, c=(np.array(d['c'])/LAM).tolist(), I=(np.array(d['I'])/M0/LAM**2).tolist()) for k, d in CAD.items()}, open(_CAD, 'w')); plan2.CAD = _CAD
plan2.massen = lambda: [(k, n, w/M0, m_(p), m_(d)) for k, n, w, p, d in LI]
TZ = np.sqrt(LAM); PW = M0*LAM**.5                                          # echte Watt = PW * Watt im Rechner
def grenzen(gel):
    o = []
    for g in gel: t, k, n = AN[plan2.basis(g)]; mo = MO[t]; e = plan2.ETA*k*n/(M0*LAM); o.append((mo['peak']*e, mo['dauer']*e, mo['rpm']*np.pi/30/n*TZ, mo['J']*k*n*n/(M0*LAM**2), mo['P']*k/(mo['dauer']*e)**2/PW))
    return map(np.array, zip(*o))
plan2.grenzen = grenzen
import gang as g, bewegung as b, konzept, drehbuch
_TXT = open(_CAD).read(); os.remove(_CAD); b.RD = b.DA/b.PK
GU = json.load(open(HIER+'/gummi.json')) if os.path.exists(HIER+'/gummi.json') else dict(nick=[-15, 45], ruecken=[0, 0]); JN = g.J_['rumpf_nick']
def feder(q, fs): t = np.zeros(len(q)); t[JN] = np.interp(q[JN], np.radians(GU['nick']), GU['ruecken'])/(M0*LAM); return t      # Rueckengummi des Kleinen, aus der Zeichnung gerechnet
def zaehle():
    z = {}
    for q in KAUF['teile']:
        if 'typ' in q: z[q['typ']] = z.get(q['typ'], 0)+(2 if q['seite'] == 'L' else 1)
    return z
GANG = dict()                                                              # Abweichungen vom Gang des Grossen
def lauf(a):
    nm, kw = a; L = g.laufe(zeige=False, feder=feder, **{**konzept.NENN, **GANG, **kw}); o = dict(ok=bool(L['ok']), grund=str(L['grund']), **kw)
    if L['ok'] and not kw.get('stoss'): k = konzept.kenn(g, L); o.update(v=k['v']*np.sqrt(LAM), W=(k['kupfer']+k['mech'])*PW, last=k['last'], spitze=k['spitze'])
    if nm == 'nenn' and L['ok']: np.savez_compressed(HIER+'/gang_klein.npz', **L)
    return nm, o
KW = {'hocke': dict(h1=.62, h2=.58, bn=30, rn=60), 'kiste': dict(h=.58, bn=32, rn=64), 'treppe': dict(TS=2.2, h=.14), 'sprung': dict(dz=-.06)}
def buch(nm):
    D = drehbuch.STUECKE[nm](**KW.get(nm, {}))
    if nm == 'sprung': D['kurven']['r_nick'] = [(t, x+(5 if i in (4, 5) else 0)) for i, (t, x) in enumerate(D['kurven']['r_nick'])]      # leichter Oberkoerper: vorgebeugt abspringen, sonst schlaegt er hinten an
    return D
def stueck(a):
    nm, s = a; L = b.spiele(buch(nm), feder=feder, stoer=b.stoer(s) if s else None, zeige=False); o = dict(ok=bool(L['ok']), grund=str(L['grund']))
    if L['ok']: z = b.kennzahl(L); m = max(z['last'], key=z['last'].get); o.update(W=z['W']*PW, Wmax=z['Wmax']*PW, motor=m, last=z['last'][m], grenze=[k for k, (x, y) in z['grenze'].items() if x < b.LO[g.J_[k]]-1 or y > b.HI[g.J_[k]]+1])
    if L['ok'] and not s: np.savez_compressed(f'{HIER}/bew_{nm}.npz', **L)
    if nm == 'sprung' and L['ok'] and not s: o['luft'] = float((L['fz'][:, :, 2].sum(1) < 1).sum()*np.median(np.diff(L['t'])))*TZ
    return nm, s, o
if __name__ == '__main__':
    from multiprocessing import Pool
    was = sys.argv[1]; dat = HIER+f'/k_klein_{was}.json'; K = {}
    if was == 'masse':
        open(_CAD, 'w').write(_TXT); B = plan2.baue(); os.remove(_CAD); je = {}
        for k, n, w, p, d in LI: je[n.split(' ')[0]] = je.get(n.split(' ')[0], 0)+w
        c = ((B['org']+B['c'])*B['m'][:, None]).sum(0)/B['m'].sum(); z = zaehle(); K = dict(kg=KG, gedruckt=GEDRUCKT, M0=M0, lam=LAM, motoren=z, motor_eur=sum(MO[t]['eur']*n for t, n in z.items()), je=je, schwerpunkt_mm=(c*LAM*1000).tolist(), koerper={q[0]: float(B['m'][i]*M0) for i, q in enumerate(B['L'])}); print({k: v for k, v in K.items()})
    if was == 'gang':
        J = [('nenn', dict(sl=.38, T=.55)), ('langsam', dict(sl=.25, T=.55)), ('sehr_langsam', dict(sl=.12, T=.70)), ('stehen', dict(sl=0., T=.6, abr=0.))]
        with Pool(4) as p: K = dict(p.map(lauf, J, chunksize=1))
        for k, x in K.items(): print(k, x['ok'], x['grund'], *([f"{x['v']:.2f} m/s, {x['W']:.0f} W", {q: round(w*100) for q, w in x['last'].items() if w > .35}] if x['ok'] else []))
    if was == 'stoss':
        R = {'vorn': (1, 0, 0), 'hinten': (-1, 0, 0), 'links': (0, 1, 0), 'rechts': (0, -1, 0)}; T = konzept.NENN['T']; J = [(f'{r}|{f}|{ph}', dict(n_schritt=11, stoss=f, richtung=v, t_stoss=1+(5+ph)*T)) for f in (30, 60, 90) for r, v in R.items() for ph in (.2, .4, .6, .8)]
        with Pool(12) as p: E = dict(p.map(lauf, J, chunksize=1))
        K['stoss'] = {k: v['ok'] for k, v in E.items()}; K['stoss_N'] = {f: f*M0 for f in (30, 60, 90)}; print(sum(K['stoss'].values()), 'von', len(J), {f'{r}|{f}': sum(v for k, v in K['stoss'].items() if k.startswith(f'{r}|{f}|')) for f in (30, 60, 90) for r in R}, {f: round(x, 1) for f, x in K['stoss_N'].items()})
    if was in ('bew', 'fehler'):
        nn = sys.argv[2:] or list(drehbuch.STUECKE); J = [(x, s) for s in (range(1, 5) if was == 'fehler' else (0,)) for x in nn]; E = {}
        with Pool(11) as p:
            for nm, s, o in p.imap_unordered(stueck, J, chunksize=1): E.setdefault(nm, []).append(o)
        for x in nn: print(x, f"{sum(o['ok'] for o in E[x])}/{len(E[x])}", [o['grund'] for o in E[x] if not o['ok']], *([f"{o['W']:.0f} W, {o['Wmax']:.0f} W Spitze, {o['motor']} {o['last']*100:.0f} %", o['grenze']] if was == 'bew' and (o := E[x][0])['ok'] else []))
        K = json.load(open(dat)) if os.path.exists(dat) else {}; K.update({x: E[x][0] if was == 'bew' else [sum(o['ok'] for o in E[x]), len(E[x])] for x in nn})
    json.dump(K, open(dat, 'w'), indent=1, default=float)
