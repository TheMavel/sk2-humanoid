"""Kennzahlen SK-1 gegen SK-2 und der endgueltige Gang.  python -X utf8 konzept.py teil   (teil: gang|sk1|stoss|statik), danach: python konzept.py alles"""
import sys, json, os, warnings, numpy as np; warnings.filterwarnings('ignore'); os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); import plan2
NENN = dict(sl=.38, T=.48, abr=18., n_schritt=16, rollen=(-.05, .17), neig=5., eil=1.5, seitl=1., amax=55., hd=60., fgw=5.); HIER = os.path.dirname(os.path.abspath(__file__))
def speicher(n, d): json.dump(d, open(f'k_{n}.json', 'w'), indent=1, default=float); print(n, json.dumps(d, default=float)[:900])
def fenster(L): T = float(L['T']); return np.searchsorted(L['t'], [1+4*T, 1+(int(len(L['t'])) and 10)*T])
def kenn(g, L):
    i0, i1 = fenster(L); s = slice(i0, i1); v = (L['com'][i1, 0]-L['com'][i0, 0])/(L['t'][i1]-L['t'][i0]); tm = L['tm'][s]; e = np.sqrt((tm**2).mean(0))/g.DA; me = tm*L['om'][s]; P = (g.PV*tm**2).sum(1).mean()
    return dict(v=float(v), kupfer=float(P), mech=float(np.maximum(me, 0).sum(1).mean()), last={n: float(e[j]) for n, j in g.J_.items() if n[-1] != 'R'}, spitze={n: float(abs(tm[:, j]).max()/g.PK[j]) for n, j in g.J_.items() if n[-1] != 'R'}, eff={n: float(np.sqrt((tm[:, j]**2).mean())) for n, j in g.J_.items() if n[-1] != 'R'})
def feder_fn(g, ru=1.):
    """Federmomente je Gelenk: Armfeder (schwerelos.py) und Rueckengummi (gummi.py, aus der Zeichnung gerechnet). fs (Fuesse am Boden) braucht nur der Aufrufer."""
    D = json.load(open(os.path.join(HIER, 'gummi.json'))); AF = np.array(json.load(open(os.path.join(HIER, 'schwerelos.json')))['moment']); AG = np.radians(np.arange(-40, 136, 5)); N = np.radians(D['nick']); J = g.J_
    def feder(q, fs):
        t = np.zeros(len(q)); t[J['rumpf_nick']] = ru*np.interp(q[J['rumpf_nick']], N, D['ruecken'])
        for s in 'LR': t[J['schulter_vor'+s]] = np.interp(q[J['schulter_vor'+s]], AG, AF)
        return t
    return feder
def lauf(a):
    import gang as g; nm, kw, fe, datei = a; L = g.laufe(zeige=False, feder=feder_fn(g) if fe else None, **{**NENN, **kw}); 
    if datei: np.savez_compressed(datei, **L)
    return nm, dict(ok=bool(L['ok']), **(kenn(g, L) if L['ok'] else {}), **kw)
def fehl(a):
    import gang as g, grenzen; nm, kw = a; kw['feder'] = feder_fn(g); r = grenzen.lauf((nm, kw)); return nm, dict(ok=r['ok'], strecke=r['strecke'], kipp=r['kipp'])
if __name__ == '__main__':
    from multiprocessing import Pool
    t = sys.argv[1]
    if t == 'gang':
        J = [('ohne', {}, 0, None), ('mit', {}, 1, 'gang_final.npz'), ('schnell', dict(sl=.46, T=.46, abr=16.), 1, None), ('schneller', dict(sl=.52, T=.45, abr=18.), 1, None), ('langsam', dict(sl=.25, T=.55), 1, None), ('stehen', dict(sl=0., T=.6, abr=0.), 1, None)]
        with Pool(6) as p: speicher('gang', dict(p.map(lauf, J, chunksize=1)))
    if t == 'stoss':
        R = {'vorn': (1, 0, 0), 'hinten': (-1, 0, 0), 'links': (0, 1, 0), 'rechts': (0, -1, 0)}; T = NENN['T']
        J = [(f'{r}|{f}|{ph}', dict(n_schritt=11, stoss=f, richtung=v, t_stoss=1+(5+ph)*T), 1, None) for f in (30, 60, 90) for r, v in R.items() for ph in (.2, .4, .6, .8)]
        with Pool(12) as p: E = dict(p.map(lauf, J, chunksize=1))
        speicher('stoss', {k: v['ok'] for k, v in E.items()})
    if t == 'fehler':                                                     # Physik weicht vom Plan des Reglers ab: Massen +-15 %, Schwerpunkte +-1 cm, glatter Boden
        J = [(f'masse {s}', dict(NENN, n_schritt=12, stoerung=dict(seed=s, m=.15, c=.01))) for s in range(1, 10)]+[(f'reibung {mu}', dict(NENN, n_schritt=12, mu=mu)) for mu in (.35, .25, .2)]
        with Pool(12, maxtasksperchild=1) as p: speicher('fehler', dict(p.map(fehl, J, chunksize=1)))
    if t == 'statik':
        B = plan2.baue(); m, c, org, ix = B['m'], B['c'], B['org'], B['idx']; PK, DA, W0, JM, PV = plan2.grenzen(B['gel']); J_ = {g: i for i, g in enumerate(B['gel'])}; S = json.load(open('schwerelos.json')); o = {}
        arm = [k for k in ('s1L', 's2L', 'oberarmL', 'unterarmL')]; ma = sum(m[ix[k]] for k in arm); M = sum(m[ix[k]]*9.81*(1.385-(org[ix[k]]+c[ix[k]])[2]) for k in arm); j = J_['schulter_vorL']
        M, rest = S['vor90']; bk = [k for k in ('oberschenkelL', 'unterschenkelL', 'kreuzL', 'fussL')]; I = sum(m[ix[k]]*(.9-(org[ix[k]]+c[ix[k]])[2])**2 for k in bk)
        o = dict(masse=m.sum(), arm_kg=ma, arm_Nm=M, arm_rest=rest, P_arm_ohne=2*PV[j]*M**2, P_arm_mit=2*PV[j]*rest**2, arm_waerme=S['waerme'], last_dauer=(DA[j]-rest)/(S['vor90_1kg'][0]-S['vor90'][0]), last_ohne=(DA[j]-M)/(S['vor90_1kg'][0]-S['vor90'][0]), last_spitze=(PK[j]-rest)/(S['vor90_1kg'][0]-S['vor90'][0]), bein_I=I, bein_kg=sum(m[ix[k]] for k in bk), motoren=dict(plan2.zaehle()), eur=sum(plan2.MOTOR[t]['eur']*k for t, k in plan2.zaehle().items()))
        o['zugspitze_knie_N'] = plan2.MOTOR['RS02']['peak']/.015; speicher('statik', o)
