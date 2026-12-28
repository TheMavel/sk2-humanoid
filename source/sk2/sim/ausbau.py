"""Ausbau von SK-2 mit staerkeren Motoren an denselben Stellen, gleiche Physik und gleicher Regler.   AUSBAU=rs06|rs03|akku|0  python -X utf8 ausbau.py feld|bew|fest
rs06: alle sieben RobStride 02 werden RobStride 06 (Uebersetzung 2,5 statt 3), 'Huefte drehen' bekommt RobStride 02 statt 00. Verlust und Traegheit der neuen Motoren sind ANNAHMEN (nach Masse und Durchmesser hochgerechnet)."""
import os, sys, json, numpy as np; os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import warnings; warnings.filterwarnings('ignore')
import plan2
HIER = os.path.dirname(os.path.abspath(__file__)); W = os.environ.get('AUSBAU', 'rs06')
plan2.MOTOR['RS06'] = dict(peak=36., dauer=11., rpm=480, kg=.621, eur=221, d=.088, l=.049, P_dauer=36., J=5.1e-3)      # Seeed 210 $ + 5 %
plan2.MOTOR['RS03'] = dict(peak=60., dauer=20., rpm=195, kg=.880, eur=236, d=.106, l=.056, P_dauer=55., J=10.6e-3)    # Seeed 225 $ + 5 %
A = plan2.ANTRIEB; _m = plan2.massen; NEU = {}
if W == 'rs06':
    A.update(huefte_vor=('RS06', 1, 2.5), knie=('RS06', 1, 2.5), huefte_seit=('RS06', 1, 2.5), rumpf_nick=('RS06', 1, 2.5), huefte_dreh=('RS02', 1, 1.)); NEU = {'Motor Huefte vor': 'RS06', 'Motor Knie': 'RS06', 'Motor Huefte seitlich': 'RS06', 'Motor Rumpf beugen': 'RS06', 'Motor Huefte drehen': 'RS02'}
if W == 'rs03': A.update(huefte_vor=('RS03', 1, 1.6), knie=('RS03', 1, 1.6), huefte_seit=('RS06', 1, 2.5), rumpf_nick=('RS06', 1, 2.5), huefte_dreh=('RS02', 1, 1.)); NEU = {'Motor Huefte vor': 'RS03', 'Motor Knie': 'RS03', 'Motor Huefte seitlich': 'RS06', 'Motor Rumpf beugen': 'RS06', 'Motor Huefte drehen': 'RS02'}
AKKU = 2.1 if W == 'akku' else None      # akku: unveraenderte Motoren, aber Akku mit Schutzschaltung und Gehaeuse (24 Zellen je 72 g = 1,73 kg)
plan2.massen = lambda: [(k, n, plan2.MOTOR[NEU[n]]['kg'] if n in NEU else AKKU if AKKU and n.startswith('Akku') else w, p, d) for k, n, w, p, d in _m()]
import gang as g, bewegung as b, konzept, drehbuch
feder = konzept.feder_fn(g)
def lauf(a):
    nm, kw = a
    if 'stoerung' in kw: nm, o = konzept.fehl((nm, {**konzept.NENN, **kw})); return nm, o
    L = g.laufe(zeige=False, feder=feder, **{**konzept.NENN, 'n_schritt': 14, **kw}); o = dict(ok=bool(L['ok']), grund=str(L['grund']), **kw)
    if L['ok']: k = konzept.kenn(g, L); i = slice(*konzept.fenster(L)); P = (L['tm'][i]*L['om'][i]+g.PV*L['tm'][i]**2).sum(1); o.update(v=k['v'], W=float(P.mean()), W_ohne_rueck=float(np.maximum(P, 0).mean()), Wmax=float(P.max()), last=k['last'])
    return nm, o
def stueck(a):
    nm, kw = a; L = b.spiele(getattr(drehbuch, nm)(**kw), feder=feder, zeige=False); o = dict(ok=bool(L['ok']), grund=str(L['grund']), **kw)
    if L['ok']: z = b.kennzahl(L); m = max(z['last'], key=z['last'].get); o.update(W=z['W'], Wmax=z['Wmax'], motor=m, last=z['last'][m])
    return nm+str(kw), o
if __name__ == '__main__':
    from multiprocessing import Pool
    was = sys.argv[1]; dat = os.path.join(HIER, 'k_ausbau.json'); K = json.load(open(dat)) if os.path.exists(dat) else {}; K.setdefault(W, {}); K[W]['masse'] = float(g.MT); K[W]['eur'] = sum(plan2.MOTOR[t]['eur']*(1 if n == 'Motor Rumpf beugen' else 2) for n, t in NEU.items())
    if was == 'feld':
        J = [(f'{sl}|{T}', dict(sl=sl, T=T)) for T in (.40, .44, .48) for sl in (.38, .44, .50, .56)]
        with Pool(12) as p: E = p.map(lauf, J, chunksize=1)
        K[W]['feld'] = dict(E); print(W, round(g.MT, 1), 'kg'); [print(n, f"Soll {o['sl']/o['T']:.2f} echt {o['v']:.2f} m/s, {o['W']:.0f} W, max {max(o['last'].values())*100:.0f} % {max(o['last'], key=o['last'].get)}" if o['ok'] else o['grund']) for n, o in E]
    if was == 'bew':
        J = [(n, {}) for n in ('schuss', 'boxen', 'waage', 'treppe', 'sprung', 'hocke')]+[('kiste', dict(kg=k)) for k in (3., 6., 8., 10.)]
        with Pool(10) as p: E = p.map(stueck, J, chunksize=1)
        K[W]['bew'] = dict(E); [print(n, f"{o['W']:.0f} W, {o['motor']} {o['last']*100:.0f} %" if o['ok'] else o['grund']) for n, o in E]
    if was == 'fest':                                                         # Nenngang, schneller Gang; dazu Massenfehler und seitliche Stoesse
        J = [(f'{sl}|{T}', dict(sl=sl, T=T)) for sl, T in ((.38, .55), (.38, .48), (.40, .46), (.42, .46), (.42, .48), (.44, .48))]+[(f'masse {s}', dict(n_schritt=12, stoerung=dict(seed=s, m=.15, c=.01))) for s in range(1, 10)]
        J += [(f'stoss {f} {r}', dict(n_schritt=12, stoss=float(f), richtung=(0, r, 0), t_stoss=1+5.4*.48)) for f in (30, 60, 90) for r in (1, -1)]
        with Pool(11) as p: E = p.map(lauf, J, chunksize=1)
        K[W]['fest'] = dict(E); print(W, round(g.MT, 2), 'kg', K[W]['eur'], 'EUR'); [print(n, 'ok' if o['ok'] and 'v' not in o else 'gestuerzt' if 'v' not in o else f"{o['v']:.2f} m/s, {o['W']:.0f} W (ohne Rueckgewinn {o['W_ohne_rueck']:.0f}, Spitze {o['Wmax']:.0f}), max {max(o['last'].values())*100:.0f} % {max(o['last'], key=o['last'].get)}" ) for n, o in E]
    json.dump(K, open(dat, 'w'), indent=1, default=float)
