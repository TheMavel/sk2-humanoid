"""SK-2: einzige Quelle fuer Masse, Gelenke, Motoren, Federn. Einheiten: m, kg, Nm, s. x vorn, y links, z oben.

Neutral: Arme haengen, Beine gestreckt, Boden z = 0. Nur links definiert, rechts gespiegelt.
"""
import os, json
import numpy as np
H, G = 1.70, 9.81
HUEFTE = np.array([0., .095, .900]); KNIE = np.array([0., .095, .484]); KNOECHEL = np.array([0., .095, .068])
TAILLE = np.array([-.02, 0, .985]); LENDE = np.array([-.03, 0, 1.045]); NACKEN = np.array([-.02, 0, 1.455])
SCHULTER = np.array([0., .185, 1.385]); ELLBOGEN = np.array([0., .185, 1.080]); HANDGELENK = np.array([0., .185, .835])
# Motoren. RobStride: github.com/RobStride/Product_Information (Stand 13.07.2026). P_dauer = Verlust bei Dauermoment (ANNAHME). Bauform RS00 ANNAHME.
MOTOR = {
    'RS02': dict(peak=17., dauer=7., rpm=410, kg=.380, eur=168, d=.0785, l=.0415, P_dauer=25., J=2.5e-3),
    'RS00': dict(peak=14., dauer=5., rpm=315, kg=.310, eur=145, d=.0570, l=.0510, P_dauer=20., J=2.0e-3),
    'M':    dict(peak=2.94, dauer=.98, rpm=45, kg=.055, eur=28, P_dauer=5., J=0),
}
# Gelenk: (Motor, Anzahl parallel, Uebersetzung Seil/Flaschenzug). Doppelt genutzte Differenziale: zwei Motoren wirken gemeinsam auf Nick.
ANTRIEB = {
    'huefte_dreh': ('RS00', 1, 1.0), 'huefte_seit': ('RS02', 1, 2.5), 'huefte_vor': ('RS02', 1, 3.0), 'knie': ('RS02', 1, 3.0),
    'fuss_nick': ('RS00', 2, 2.5), 'fuss_seit': ('RS00', 2, 1.25),
    'rumpf_dreh': ('RS00', 1, 1.0), 'rumpf_nick': ('RS02', 1, 3.0),
    'schulter_vor': ('RS00', 1, 2.0), 'schulter_seit': ('RS00', 1, 2.0), 'schulter_dreh': ('RS00', 1, 1.0), 'ellbogen': ('RS00', 1, 2.0),
}
ETA = .92                                                                 # Seiltrieb mit Umlenkungen (Annahme wie SB-2)
# Servos: Unterarm drehen, Handgelenk 2 (Differenzial), Hand 5, Hals 3
SERVO = dict(unterarm=3, hand=5, hals=3)

# ---- Koerper: name, parent, Gelenk, Achse, Ursprung ----
def koerper():
    L = [('becken', None, None, None, np.array([0, 0, .900])),
         ('taille', 'becken', 'rumpf_dreh', (0, 0, 1), TAILLE), ('rumpf', 'taille', 'rumpf_nick', (0, 1, 0), LENDE)]
    for s, t in ((1, 'L'), (-1, 'R')):
        m = lambda p: p*np.array([1, s, 1])
        L += [('h1'+t, 'becken', 'huefte_dreh'+t, (0, 0, s), m(HUEFTE)), ('h2'+t, 'h1'+t, 'huefte_seit'+t, (s, 0, 0), m(HUEFTE)), ('oberschenkel'+t, 'h2'+t, 'huefte_vor'+t, (0, -1, 0), m(HUEFTE)),
              ('unterschenkel'+t, 'oberschenkel'+t, 'knie'+t, (0, 1, 0), m(KNIE)), ('kreuz'+t, 'unterschenkel'+t, 'fuss_nick'+t, (0, -1, 0), m(KNOECHEL)), ('fuss'+t, 'kreuz'+t, 'fuss_seit'+t, (s, 0, 0), m(KNOECHEL)),
              ('s1'+t, 'rumpf', 'schulter_vor'+t, (0, -1, 0), m(SCHULTER)), ('s2'+t, 's1'+t, 'schulter_seit'+t, (s, 0, 0), m(SCHULTER)), ('oberarm'+t, 's2'+t, 'schulter_dreh'+t, (0, 0, s), m(SCHULTER)),
              ('unterarm'+t, 'oberarm'+t, 'ellbogen'+t, (0, -1, 0), m(ELLBOGEN))]
    return L
# ---- Massen: zugekaufte Teile hier (Koerper, Name, kg, Ort, Abmessung; Orte links wie im CAD-Modell), Gedrucktes aus cad/massen_cad.py ----
CAD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'massen_cad.json')
KABEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'k_kabelmasse.json')
def massen():
    q, r, sv = MOTOR['RS02']['kg'], MOTOR['RS00']['kg'], MOTOR['M']['kg']; RX, RY, RZ = (.051, .057, .057), (.057, .051, .057), (.057, .057, .051); QX, QY = (.042, .078, .078), (.078, .042, .078)
    M = [('becken', 'Motor Rumpf drehen', r, (-.02, 0, .9504), RZ), ('becken', 'Elektronik', .15, (.043, 0, .958), (.022, .084, .03)),
         ('rumpf', 'Motor Rumpf beugen', q, (-.03, -.027, 1.130), QY), ('rumpf', 'Akku 12S2P', 1.75, (.011, 0, 1.218), (.084, .162, .076)), ('rumpf', 'Rechner', .25, (.01, 0, 1.290), (.054, .08, .038)), ('rumpf', 'Platinen in den Wirbeln', .15, (-.077, 0, 1.313), (.02, .045, .20)),
         ('rumpf', 'Stromverteiler', .18, (.010, -.066, 1.279), (.052, .034, .022)), ('rumpf', 'Spannungswandler', .15, (.010, .066, 1.279), (.052, .034, .022)), ('rumpf', 'Not-Aus', .04, (-.085, 0, 1.433), (.02, .024, .024)),
         ('rumpf', 'Armfedern mit Schnecken', .16, (-.005, 0, 1.245), (.03, .22, .13)), ('rumpf', 'Kamera, Ton', .10, (.03, 0, 1.61), (.05, .1, .05)), ('rumpf', 'Halsservos', 3*sv, (-.03, 0, 1.39), (.05, .08, .04))]
    for s, t in ((1, 'L'), (-1, 'R')):
        def a(k, n, m, p, d): M.append((k+t if k not in ('becken', 'rumpf') else k, n, m, (p[0], s*p[1], p[2]), d))
        a('becken', 'Motor Huefte drehen', r, (0, .095, .990), RZ); a('h1', 'Motor Huefte seitlich', q, (-.080, .095, .962), QX)
        a('oberschenkel', 'Motor Huefte vor', q, (.018, .119, .816), QY); a('oberschenkel', 'Motor Knie', q, (-.024, .119, .748), QY); a('oberschenkel', 'Motor Wade 1', r, (.034, .114, .700), RY); a('oberschenkel', 'Motor Wade 2', r, (-.011, .114, .661), RY)
        a('rumpf', 'Motor Schulter vor', r, (.004, .0715, 1.322), RY); a('rumpf', 'Motor Schulter seitlich', r, (-.0355, .073, 1.385), RX); a('s2', 'Motor Oberarm drehen', r, (0, .185, 1.3345), RZ)
        a('oberarm', 'Motor Ellbogen', r, (0, .183, 1.268), RY); a('unterarm', '8 Servos', 8*sv, (-.003, .185, .960), (.035, .05, .18)); a('unterarm', 'Handplatine', .03, (-.004, .151, .948), (.03, .009, .05))
    for k, (m, c) in json.load(open(KABEL, encoding='utf8')).items():            # Kabel mit Steckern, verlegt in cad/kabel.py
        if k in ('taille', 'rumpf', 'becken'): M.append((k, 'Kabel', m, tuple(c), (.03, .06, .15)))
        else: M += [(k+t, 'Kabel', m, (c[0], s*c[1], c[2]), (.02, .02, .10)) for s, t in ((1, 'L'), (-1, 'R'))]
    return M
SOHLE = [(-.055, -.038), (-.055, .038), (.175, -.042), (.175, .042)]          # Fusskontakt relativ zum Knoechel (x, y), z = -.068

def baue():
    L = koerper(); idx = {k[0]: i for i, k in enumerate(L)}; n = len(L)
    par = np.array([-1 if k[1] is None else idx[k[1]] for k in L]); org = np.array([k[4] for k in L], float)
    ax = np.array([(0, 0, 0) if k[3] is None else k[3] for k in L], float); off = np.array([org[i]-(org[par[i]] if par[i] >= 0 else 0) for i in range(n)])
    m = np.zeros(n); mc = np.zeros((n, 3)); MM = massen(); CD = json.load(open(CAD)); GD = []
    for k, d in CD.items():
        for s, t in ((1, 'L'), (-1, 'R')) if k not in ('becken', 'taille', 'rumpf') else ((1, ''),): F = np.diag([1, s, 1.]); GD.append((idx[k+t], d['m'], F@np.array(d['c']), F@np.array(d['I'])@F))
    for k, _, w, p, _ in MM: m[idx[k]] += w; mc[idx[k]] += w*(np.array(p)-org[idx[k]])
    for i, w, p, _ in GD: m[i] += w; mc[i] += w*(p-org[i])
    c = mc/m[:, None]; I = np.zeros((n, 3, 3))
    for i, w, p, J in GD: r = p-org[i]-c[i]; I[i] += J+w*(r@r*np.eye(3)-np.outer(r, r))
    for k, _, w, p, d in MM:
        i = idx[k]; r = np.array(p)-org[i]-c[i]; d = np.array(d)
        I[i] += w/12*np.diag([d[1]**2+d[2]**2, d[0]**2+d[2]**2, d[0]**2+d[1]**2]) + w*(r@r*np.eye(3)-np.outer(r, r))
    gel = [k[2] for k in L[1:]]
    return dict(L=L, idx=idx, par=par, off=off, ax=ax, m=m, c=c, I=I, gel=gel, org=org)
def basis(g): return g[:-1] if g[-1] in 'LR' and g[:-1] in ANTRIEB else g
def grenzen(gel):
    pk, da, w0, J, Pv = [], [], [], [], []
    for g in gel:
        t, k, n = ANTRIEB[basis(g)]; mo = MOTOR[t]
        pk.append(mo['peak']*k*n*ETA); da.append(mo['dauer']*k*n*ETA); w0.append(mo['rpm']*np.pi/30/n); J.append(mo['J']*k*n*n); Pv.append(mo['P_dauer']*k/(mo['dauer']*k*n*ETA)**2)
    return map(np.array, (pk, da, w0, J, Pv))
def zaehle():
    from collections import Counter
    z = Counter()
    for g, (t, k, n) in ANTRIEB.items():
        if g == 'fuss_seit': continue                                      # gleiche zwei Motoren wie fuss_nick
        z[t] += k*(1 if g.startswith('rumpf') else 2)
    z['M'] = 2*(SERVO['unterarm']+SERVO['hand'])+SERVO['hals']; return z
if __name__ == '__main__':
    B = baue(); print('Masse', round(B['m'].sum(), 2), 'kg', dict(zaehle()), sum(zaehle().values()), 'Motoren', sum(MOTOR[t]['eur']*k for t, k in zaehle().items()), 'EUR')
    for i, k in enumerate(B['L']): print(f"{k[0]:16s} {B['m'][i]:.2f} kg  Schwerpunkt {np.round(B['org'][i]+B['c'][i], 3)}")
    c = ((B['org']+B['c'])*B['m'][:, None]).sum(0)/B['m'].sum(); print('Gesamtschwerpunkt', c.round(3))
