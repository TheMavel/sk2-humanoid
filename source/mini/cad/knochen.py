"""SK-2 Mini, 90 cm: welche Knochen wachsen. Bauraum, feste Anschluesse, Sperrraeume (Motoren, Seile, Montagewege), Lager und Lasten. Lokale Koordinaten des Frames, linke Seite, mm / N.
Lasten wie beim Grossen, Kraefte x 0.36 (Gewicht), Momente x 0.19 (Gewicht x Laenge); Seilkraefte aus den Spitzenmomenten des EduLite 05.
python -X utf8 knochen.py <name> [Schritte]   -> build/wuchs_<name>.npz"""
import sys, os, numpy as np
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0] = [os.path.join(W, 'cad')]; sys.path += [os.path.join(os.path.dirname(W), 'sk2', 'cad'), os.path.join(os.path.dirname(W), 'cad')]
from masse import *
def zyl(P, c, ax, r, l0, l1, ri=0.):
    """Zylinder um Achse ax ('x','y','z') durch c; laengs von l0 bis l1 (absolut), Innenradius ri."""
    a = 'xyz'.index(ax); o = [i for i in range(3) if i != a]; d = np.hypot(P[..., o[0]]-c[o[0]], P[..., o[1]]-c[o[1]]); return (d <= r) & (d >= ri) & (P[..., a] >= l0) & (P[..., a] <= l1)
def quader(P, lo, hi): return ((P >= np.array(lo)) & (P <= np.array(hi))).all(-1)
def oder(*m): return np.logical_or.reduce(m)
def kaps(P, a, b, r):
    a, b = np.array(a, float), np.array(b, float); q = P-a; d = b-a; t = np.clip((q@d)/(d@d), 0, 1); return np.linalg.norm(q-t[..., None]*d, axis=-1) <= r
def ohne(a, b): return a & ~b
def kraft(*v): v = np.array(v, float); return lambda Q: np.broadcast_to(v/len(Q), Q.shape)
def moment(c, M):
    """Reines Drehmoment M als Kraeftepaar auf die Knoten, ohne Restkraft (c nur zur Lesbarkeit)."""
    def f(Q): r = Q-Q.mean(0); M_ = np.array(M, float); F = np.cross(M_, r); s = np.cross(r, F).sum(0)@M_/max(M_@M_, 1e-9); return F/s
    return f
def summe(*fs): return lambda Q: sum(f(Q) for f in fs)
def auf(mk, f):
    """Kraft f nur auf die Knoten in mk."""
    def g(Q): m = mk(Q); o = np.zeros(Q.shape); assert m.any(), 'Teillast ohne Knoten'; o[m] = f(Q[m]); return o
    return g
def paar(ma, mb, fa, fb): return (lambda Q: oder(ma(Q), mb(Q)), summe(auf(ma, fa), auf(mb, fb)))      # innere Kraft: Seil zieht Motor und Gelenk zueinander
def sp(s, a, b): return (a[0], min(s*a[1], s*b[1]), a[2]), (b[0], max(s*a[1], s*b[1]), b[2])
RP, RL, RF = 25.6, 18.6, 23.8                                                 # Motorplatte aussen, Loch fuer den Abtrieb, Freiraum um das Gehaeuse
KNOTEN = (36., 8., -82.)                                                       # Verteilerplatine im Oberschenkel: vorn in der Tasche zwischen den Motoren
LA, LI = 13., 9.5                                                              # Lagerauge 6800 (10 x 19 x 5): aussen, innen

KNIE_MAX = 110.                                                             # Anschlag am Knie; Hinsetzen braucht 106 Grad
def schienbein_weg(P):
    """Raum, den der Unterschenkel bei stark gebeugtem Knie braucht (Umriss je Hoehe als Superellipse, 1,4 mm Luft)."""
    if not isinstance(P, np.ndarray): return quader(P, (500, 500, 500), (501, 501, 501))      # exakte Form: den Weg schneidet koerper.py mit dem echten Netz
    H = np.array([(-89, -7.8, 23.2, .4, 19.1), (-77, -9.1, 22.5, .4, 19.7), (-65, -10.4, 21.6, .5, 21.8), (-53, -5.9, 25.7, .5, 21.3), (-41, -5.3, 26.2, -.6, 20.8), (-35, -6.9, 23.9, -1.1, 21.), (-29, -6.1, 25.5, -2.4, 24.8), (-20, -2.7, 29.3, -2.5, 25.3)]); X, Y_, Z_ = P[..., 0], P[..., 1], P[..., 2]+BEIN; R = np.zeros(X.shape, bool)
    for w in np.radians(np.arange(92., KNIE_MAX+.1, 3.)):
        x, z = np.cos(w)*X-np.sin(w)*Z_, np.sin(w)*X+np.cos(w)*Z_; cx, ax, cy, ay = (np.interp(z, H[:, 0], H[:, i]) for i in (1, 2, 3, 4))
        R |= (np.abs((x-cx)/(ax+1.4))**4+np.abs((Y_-cy)/(ay+1.4))**4 <= 1) & (z < -16) & (z > -92)
    return R
def oberschenkel():
    K = (0, 0, -BEIN); M = OS; mi, au = ('vor', 'knie'), ('w1', 'w2'); c = lambda k: (M[k][0], 0, M[k][1])
    huelle = lambda P: (np.abs(P[..., 0]) <= np.interp(-P[..., 2], [-16, 0, 40, 170, 195, 220, 236], [14, 20, 41, 41, 26, 16, 14])) & (P[..., 1] >= -32.5) & (P[..., 1] <= np.interp(-P[..., 2], [0, 20, 60, 180, 200, 236], [24, 36, 41, 41, 33, 27])) & (P[..., 2] <= 14) & (P[..., 2] >= -BEIN-14)
    fest = lambda P: oder(zyl(P, (0, 0, 0), 'y', LA, 13.5, 20, LI), zyl(P, (0, 0, 0), 'y', LA, -32.5, -26.5, LI), *[zyl(P, c(k), 'y', RP, YI-PLATTE, YI, RL) for k in mi], *[zyl(P, c(k), 'y', RP, YA, YA+PLATTE, RL) for k in au],
                          zyl(P, K, 'y', 12, 20.5, 26.5, 5), zyl(P, K, 'y', 12, -32.5, -26.5, 5))
    leer = lambda P: oder(*[zyl(P, c(k), 'y', RF, YI, 60) for k in mi], *[zyl(P, c(k), 'y', RF, -60, YA) for k in au], *[zyl(P, c(k), 'y', RL-.2, -26, 0) for k in mi], *[zyl(P, c(k), 'y', RL-.2, 0, 60) for k in au],      # Motoren samt Montageweg (Huefte und Knie von aussen, Waden von innen), Abtrieb
                          *[kaps(P, (M['vor'][0]+s*RSH, YS, M['vor'][1]), (s*RGH, YS, 0), 3.4) for s in (1, -1)], *[kaps(P, (M['knie'][0]+s*RS, YS, M['knie'][1]), (s*RG, YS, -BEIN), 3.4) for s in (1, -1)], *[zyl(P, c(k), 'y', 18, -26, YI-PLATTE-.1) for k in mi],      # Hueft- und Knieseil, Spulen
                          zyl(P, (0, 0, 0), 'y', 44, -17.6, 13.2), zyl(P, (0, 0, 0), 'y', 28.5, -26.3, -17), quader(P, (-60, -34, -24), (-15, 34, 40)), P[..., 2] > 13.5,      # Hueftkreuz, Seilscheibe, Lagerbock von 'Huefte seitlich'
                          zyl(P, K, 'y', 33, -26.2, 20.2), quader(P, (-60, -26.2, -BEIN-20), (0, 20.2, -BEIN+22)), P[..., 2] < -BEIN-13.5, schienbein_weg(P),
                          *[kaps(P, a, b, 2.6) for _, _, a, b in wade_oben()], *[zyl(P, c(k), 'y', 17.5, YA+PLATTE, 60) for k in au],
                          quader(P, (14, -13, -96), (60, 32, -67)), quader(P, (0, -14, -192), (26, 1, -166)),      # Tasche fuer Verteiler und drei Motorstecker, kleine Tasche fuer den Stecker von Wade 2
                          kaps(P, (0, -39, -20), (34, -27, -58), 3.6), kaps(P, (34, -27, -58), (37, -8, -80), 3.6))      # Beinkabel
    kn = lambda Q: oder(zyl(Q, K, 'y', 12, 20.5, 26.5), zyl(Q, K, 'y', 12, -32.5, -26.5)); lag = lambda Q: oder(zyl(Q, (0, 0, 0), 'y', LA, 13.5, 20), zyl(Q, (0, 0, 0), 'y', LA, -32.5, -26.5)); mt = lambda k: (lambda Q: zyl(Q, c(k), 'y', RP, *((YI-PLATTE-1, YI+1) if k in mi else (YA-1, YA+PLATTE+1))))
    dm = -21+15.7                                                              # Hebel Seilebene - Platte
    return dict(name='oberschenkel', lo=(-46, -36, -238), hi=(46, 44, 18), h=2.4, design=huelle, fest=fest, leer=leer, lager=lag, stuetze=[(lambda Q: mt('vor')(Q) & (np.abs(Q[..., 2]-M['vor'][1]) < 6), 0)], gleich=True, anteil=.15, filter=1.5,
                lasten=[(kn, kraft(32, 0, 190), 1), (kn, kraft(-40, 0, 110), 1), (kn, summe(kraft(0, 30, 95), moment(K, (0, 0, 1.7e3))), 1.2),
                        (mt('vor'), summe(kraft(0, 0, 500), moment(c('vor'), (500*dm, 6e3, 0))), .7), (*paar(mt('knie'), kn, summe(kraft(0, 0, -450), moment(c('knie'), (-450*dm, 6e3, 0))), summe(kraft(0, 0, 450), moment(K, (450*-18, 0, 0)))), .7),
                        (*paar(lambda Q: mt('w1')(Q) | mt('w2')(Q), kn, summe(kraft(0, 0, -700), moment((0, 31, -145), (-700*8.3, 0, 0))), summe(kraft(0, 0, 700), moment(K, (700*43, 0, 0)))), .7)])
def unterschenkel():
    F = (0, 0, -BEIN)
    huelle = lambda P: (np.hypot((P[..., 0]+3-np.interp(-P[..., 2], [0, 60, 220], [0, -5, 0]))/np.interp(-P[..., 2], [0, 50, 160, 220, 232], [20, 24, 18, 14, 13]), (P[..., 1]-np.interp(-P[..., 2], [0, 45], [-3, 0]))/np.interp(-P[..., 2], [0, 32, 64, 175, 205, 232], [22, 19, 20, 17, 19, 19])) <= 1) & (P[..., 2] < 15)
    fest = lambda P: oder(zyl(P, (0, 0, 0), 'y', LA+.5, -17, 18.5, LI), zyl(P, (0, 0, 0), 'y', RG+1.6, YS-3.2, YS+3.2, 20), zyl(P, F, 'y', 10, 12.5, 18, 4), zyl(P, F, 'y', 10, -18, -12.5, 4), zyl(P, (16., 3., -46.), 'y', 4.5, -2, 8))
    leer = lambda P: oder(zyl(P, F, 'y', 22, -12, 12), quader(P, (-5, -8, -260), (3.5, 8, -26)), zyl(P, (0, 0, 0), 'y', 19, 19, 30), zyl(P, (0, 0, 0), 'y', 34, YS+3.8, -12.2) & (P[..., 2] > 12), P[..., 2] < -BEIN-10.5, *[kaps(P, a, b, 2.6) for _, _, a, b in wade_unten()], *[kaps(P, (sx*FUSS_X, sy*FUSS_Y, FUEHR_Z), (sx*FUSS_X, sy*FUSS_Y, -232), 3) for sx in (1, -1) for sy in (1, -1)])
    an = lambda Q: oder(zyl(Q, F, 'y', 10, 12.5, 18), zyl(Q, F, 'y', 10, -18, -12.5)); lag = lambda Q: zyl(Q, (0, 0, 0), 'y', LA+.5, -17, 18.5)
    return dict(name='unterschenkel', lo=(-32, -28, -232), hi=(32, 24, 32), h=2.0, design=huelle, fest=fest, leer=leer, lager=lag, stuetze=[(lambda Q: zyl(Q, (0, 0, 0), 'y', RG+1.6, YS-3.2, YS+3.2, 20) & (np.abs(Q[..., 0]) > 20), 2)], gleich=True, anteil=.21, filter=1.5,
                lasten=[(an, kraft(31, 0, 190), 1), (an, kraft(-31, 0, 128), 1), (an, summe(kraft(0, 22, 110), moment(F, (0, 0, 1.5e3))), 1)])
def fuss():
    f = LAM; huelle = lambda P: (P[..., 0] > -33) & (P[..., 0] < 96) & (np.abs(P[..., 1]) < np.interp(P[..., 0], [-33, -16, 32, 69, 96], [16, 19, 20, 23, 18])) & (P[..., 2] > -32.5) & (P[..., 2] < np.interp(P[..., 0], [-33, -11, 13, 32, 64, 96], [-14, 8, 8, -6, -21, -28]))
    fest = lambda P: oder(zyl(P, (0, 0, 0), 'x', 9, 11, 17, 4), zyl(P, (0, 0, 0), 'x', 9, -17, -11, 4), quader(P, (-33, -18, -32.5), (-16, 18, -29.7)), quader(P, (58, -22, -32.5), (95, 22, -29.7)), *[quader(P, (min(s*18.6, s*26), -15.5, -8), (max(s*18.6, s*26), 15.5, -3)) for s in (1, -1)])
    leer = lambda P: oder(zyl(P, (0, 0, 0), 'x', 19.5, -10.5, 10.5), quader(P, (-10.5, -32, -16), (10.5, 32, 22)))
    vo = lambda Q: quader(Q, (80, -21, -33), (95, 21, -29)); he = lambda Q: quader(Q, (-33, -17, -33), (-21, 17, -29)); sei = lambda Q: quader(Q, (58, 10.5, -33), (95, 23, -29)); lag = lambda Q: oder(zyl(Q, (0, 0, 0), 'x', 9, 11, 17), zyl(Q, (0, 0, 0), 'x', 9, -17, -11))
    return dict(name='fuss', lo=(-34, -25, -32.5), hi=(98, 25, 10), h=1.6, design=huelle, fest=fest, leer=leer, lager=lag, anteil=.20, filter=1.5, lasten=[(vo, kraft(11, 0, 120), 1), (he, kraft(-11, 0, 152), 1), (sei, kraft(0, 9, 94), 1)])
def becken():
    Y = float(HUEFTE[1]); Z0, Z1 = HD_Z-PLATTE, HD_Z
    huelle = lambda P: quader(P, (-34, -80, 37), (36, 80, 84))
    fest = lambda P: oder(*[zyl(P, (0, s*Y, 0), 'z', RP, Z0, Z1, RL) for s in (1, -1)], zyl(P, (0, 0, 0), 'z', RP, RD_Z, RD_Z+PLATTE, RL), *[quader(P, *sp(s, (26, 22, 46), (35, 30, 52))) for s in (1, -1)])
    leer = lambda P: oder(*[zyl(P, (0, s*Y, 0), 'z', RF, HD_Z, 120) for s in (1, -1)], *[zyl(P, (0, s*Y, 0), 'z', RL-.2, 0, 60) for s in (1, -1)], zyl(P, (0, 0, 0), 'z', RF, 0, RD_Z), zyl(P, (0, 0, 0), 'z', 44, RD_Z+PLATTE+.1, 120), zyl(P, (0, 0, 0), 'z', RL-.2, 0, 100),
                          *[ohne(quader(P, (-200, min(s*12, s*200), -200), (-6, max(s*12, s*200), 200)), oder(zyl(P, (0, s*Y, 0), 'z', 29.5, -300, 300), zyl(P, (0, 0, 0), 'z', 30, -300, 300))) for s in (1, -1)], quader(P, (24, -21, 42), (50, 21, 75)), quader(P, (18, -10.5, 36), (50, 10.5, 48)))      # hinten schwenkt 'Huefte seitlich' mit, vorn sitzt die Knotenplatine
    lag = lambda Q: zyl(Q, (0, 0, 0), 'z', RP, RD_Z-1, RD_Z+PLATTE+1, RL); hu = lambda s: (lambda Q: zyl(Q, (0, s*Y, 0), 'z', RP, Z0-1, Z1+1))
    return dict(name='becken', lo=(-36, -80, 38), hi=(38, 80, 84), h=2.4, design=huelle, fest=fest, leer=leer, lager=lag, anteil=.20, filter=1.5, spiegel=True,
                lasten=[(hu(1), summe(kraft(22, 0, 165), moment((0, Y, 41), (-3.0e3, 2.3e3, 0))), 1), (hu(1), summe(kraft(-22, 11, 140), moment((0, Y, 41), (-2.3e3, -2.7e3, 6e3))), 1)])
CB = A(1, 0, 118)                                                             # Mitte des Brustkorbs (lokal)
def brust(P):
    """1 = Aussenhaut des Brustkorbs (Frame rumpf)."""
    z = P[..., 2]-CB[2]
    return np.sqrt(((P[..., 0]-CB[0])/np.interp(z, [-100, -50, 20, 60], [38, 52, 58, 46]))**2+(P[..., 1]/np.interp(z, [-100, -50, 10, 45, 70], [37, 58, 82, 86, 74]))**2+(np.maximum(np.abs(z)-34, 0)/np.where(z > 0, 62., 95.))**2.)
FRONT = [(30, 42, 72), (30, 42, 142), (46, 20, 66), (46, 20, 146)]            # Schraubpunkte fuer die vordere Brustkorbhaelfte (x, |y|, z)
def rumpf():
    (ax0, ay0, az0), (ax1, ay1, az1) = AKKU; sx, _, sz = S; NM = (0, 0, NICK_Z)
    design = lambda P: ((brust(P) <= 1) & (brust(P) >= .80) & (P[..., 2] > 6) & (P[..., 0] < 34)) | saeule(P)
    saeule = lambda P: oder(quader(P, (-34, -40, -13), (24, 40, 70)), quader(P, (-50, -20, 0), (-16, 20, 160)) & (brust(P) <= 1.06), quader(P, (-44, -90, 92), (46, 90, 178)) & (brust(P) <= 1.05), *[quader(P, *sp(s, (-24, 40, 66), (52, 48, 148))) & (brust(P) <= 1) for s in (1, -1)], quader(P, (-46, -40, 140), (50, 40, 152)))
    fest = lambda P: oder(*[zyl(P, (0, 0, 0), 'y', LA, *sorted((s*31, s*37)), LI) for s in (1, -1)], zyl(P, NM, 'y', RP, NICK_Y, NICK_Y+PLATTE, RL),
                          ohne(quader(P, (ax0-3, -43, az0-3), (ax1+2, 43, az0-.3)), quader(P, (ax0+8, -30, 0), (ax1-9, 30, 100))), ohne(quader(P, (ax0-3, -43, az1+.3), (ax1+2, 43, az1+3)), quader(P, (ax0+8, -30, 100), (ax1-9, 30, 200))),      # Rahmen unter und ueber dem Akku
                          *[zyl(P, S, 'y', 22.5, *sorted((s*81.5, s*89.5)), 18.6) for s in (1, -1)], *[zyl(P, S, 'y', 21, *sorted((s*78.4, s*81.6)), 13.5) for s in (1, -1)],      # Lagersitz der Schulter, Servoplatte
                          ohne(quader(P, (-24.5, -38, 178.7), (8, 15.5, 181.7)), zyl(P, (NACKEN[0], 0, 0), 'z', 12, 170, 190)), *[quader(P, *sp(s, (-46, 18, z), (-38, 26, z+8))) for s in (1, -1) for z in (72, 140)],      # Halsservo, Ecken fuer den Rechner
                          *[quader(P, *sp(s, (x-4, y-4, z-4), (x+3, y+4, z+4))) for x, y, z in FRONT for s in (1, -1)], *[quader(P, *sp(s, (18, 26, z), (25, 36, z+7))) for s in (1, -1) for z in (22, 58)], *[quader(P, *sp(s, (-34, 10, 62), (-26, 18, 70))) for s in (1, -1)])
    leer = lambda P: oder(zyl(P, NM, 'y', RF, -60, NICK_Y), zyl(P, NM, 'y', RL-.2, 0, 40), quader(P, (-34, 18.6, -40), (34, 25.8, 30)), zyl(P, NM, 'y', 15, 18.6, 30), zyl(P, (0, 0, 0), 'y', 32, -30.4, 30.4),      # Motor Rumpf beugen (kommt von rechts), Seil, Taillengelenk
                          quader(P, (ax0-.4, ay0-.4, az0-.3), (90, ay1+.4, az1+.3)), quader(P, (AKKU[1][0]+2.1, -36, 60), (90, 36, 150)),      # Akku kommt von vorn
                          quader(P, PI[0]-[.4, .4, .4], PI[1]+[.4, .4, .4]), quader(P, STROM[0]-[.5, .5, .5], STROM[1]+[40, .5, .5]),
                          *[quader(P, *sp(s, (-12.9, 42.6, sz-34.6), (12.9, 78.3, sz+12))) for s in (1, -1)], *[zyl(P, S, 'y', 18.5, *sorted((s*82, s*120))) for s in (1, -1)], *[zyl(P, S, 'y', 40, *sorted((s*89.6, s*140))) for s in (1, -1)], *[zyl(P, S, 'y', 13.4, *sorted((s*70, s*100))) for s in (1, -1)],      # Schulterservos, Lager
                          quader(P, (-34, -31, 9), (-9, -12, 35)), kaps(P, (36, -24, 20), (15, -24, 9), 3.8), kaps(P, (15, -24, 9), (14, -24, -20), 3.8), kaps(P, (-31, -21, 68), (-20, -25, 6), 2.8), kaps(P, (-20, -25, 6), (-22, -24, -20), 2.8), quader(P, (-60, -10.8, 46.4), (-13, 10.8, 60.6)), *[kaps(P, (-29, s*13, 160), (-29, s*13, 190), 2.8) for s in (1, -1)],      # Stecker Rumpf beugen, Strom und Daten zum Becken, Ladebuchse, Kopfkabel
                          quader(P, (-19, -34.6, 143), (7, 12, 178.6)), zyl(P, (NACKEN[0], 0, 0), 'z', 40, 181.8, 220), P[..., 2] < -12.9)
    lag = lambda Q: oder(*[zyl(Q, (0, 0, 0), 'y', LA, *sorted((s*31, s*37))) for s in (1, -1)]); mb = lambda Q: zyl(Q, NM, 'y', RP, NICK_Y-1, NICK_Y+PLATTE+1); sch = lambda s: (lambda Q: zyl(Q, S, 'y', 22.5, *sorted((s*78, s*90)))); ko = lambda Q: quader(Q, (-24, -38, 178), (8, 16, 182)); ak = lambda Q: quader(Q, (ax0-3, -43, az0-3.2), (ax1+2, 43, az0)); a2 = lambda Q: quader(Q, (ax0-3, -43, az1), (ax1+2, 43, az1+3.2))
    vorn = lambda Q: oder(*[quader(Q, *sp(1, (x-4, y-4, z-4), (x+3, y+4, z+4))) for x, y, z in FRONT])
    return dict(name='rumpf', lo=(-54, -92, -14), hi=(56, 92, 184), h=3.2, spiegel=True, design=design, fest=fest, leer=leer, lager=lag, stuetze=[(lambda Q: mb(Q) & (np.abs(Q[..., 2]-NICK_Z) < 8), 0)], gleich=True, anteil=.115, filter=1.5,
                lasten=[(sch(1), summe(kraft(0, 0, -58), moment(S+[0, 85, 0], (3.8e3, -3.6e3, 0))), 1), (sch(1), summe(kraft(43, 22, 0), moment(S+[0, 85, 0], (0, 0, 3.8e3))), 1), (sch(1), kraft(0, -72, 0), .7), (sch(1), kraft(-40, 0, -110), .6), (ko, summe(kraft(16, 11, -20), moment((0, 0, 180), (1e3, 1.5e3, 0))), .8),
                        (lambda Q: oder(ak(Q), a2(Q)), summe(auf(ak, kraft(25, 16, -45)), auf(a2, kraft(20, 12, -10))), .9), (mb, summe(kraft(0, 0, -420), moment((0, 17, NICK_Z), (-420*5.3, 6e3, 0))), .7), (vorn, kraft(-60, 0, -40), .6)])
def oberarm():
    E = (0, 0, ELL); Z = OA_SERVO
    huelle = lambda P: (np.hypot(P[..., 0]/np.interp(-P[..., 2], [69, 90, 125, 161, 173], [20, 21, 16, 12, 11]), P[..., 1]/np.interp(-P[..., 2], [69, 82, 125, 161, 173], [20, 24, 20, 15, 14])) <= 1) & (P[..., 2] < -69) & (P[..., 1] < 21)
    fest = lambda P: oder(zyl(P, (0, 0, 0), 'z', 18, -73.2, -69.2, 6), ohne(quader(P, (-13, 17.7, Z-34.5), (13, 20.7, Z+12)), zyl(P, (0, 0, Z), 'y', 10.5, 0, 40)), zyl(P, E, 'y', 11, -13.5, 13.5, 6.6))
    leer = lambda P: oder(quader(P, (-60, -17.7, Z-34.3), (12.6, 17.65, Z+11.7)), zyl(P, (0, 0, Z), 'y', 10.4, 0, 40), zyl(P, (0, 0, Z), 'y', 17, 20.8, 40), zyl(P, E, 'y', 30, 13.8, 40), zyl(P, E, 'y', 30, -40, -13.8), quader(P, (4, -40, -220), (60, 40, ELL+12)), P[..., 2] < ELL-10.8)
    el = lambda Q: zyl(Q, E, 'y', 11, -13.5, 13.5); lag = lambda Q: zyl(Q, (0, 0, 0), 'z', 18, -74, -69); mo = lambda Q: quader(Q, (-13, 17, Z-34.5), (13, 21, Z+12))
    return dict(name='oberarm', lo=(-24, -26, -174), hi=(24, 22, -68), h=1.6, design=huelle, fest=fest, leer=leer, lager=lag, gleich=True, anteil=.17, filter=1.5,
                lasten=[(el, kraft(21, 0, -28), 1), (el, kraft(0, 21, -14), 1), (el, summe(kraft(-14, 0, 28), moment(E, (0, 0, 1.7e3))), 1), (*paar(mo, el, summe(kraft(0, 0, -210), moment((0, 19, Z), (-210*5, 2.9e3, 0))), summe(kraft(0, 0, 210), moment(E, (210*24, 0, 0)))), .7)])
UA_SERVO = -88.
def unterarm():
    Z = UA_SERVO; huelle = lambda P: (np.hypot((P[..., 0]+np.interp(-P[..., 2], [66, 90, 130], [0, 5, 0]))/np.interp(-P[..., 2], [66, 85, 122, 130], [20, 27, 17, 14]), P[..., 1]/np.interp(-P[..., 2], [66, 85, 122, 130], [20, 20, 18, 18])) <= 1) & (P[..., 2] < -66)
    fest = lambda P: oder(zyl(P, (0, 0, 0), 'z', 18, -70.5, -66.5, 6), quader(P, (-9, -17, -130), (9, 17, -126.5)), ohne(quader(P, (11.2, -13, Z-34.5), (14.2, 13, Z+12)), zyl(P, (0, 0, Z), 'x', 10.5, 0, 40)))
    leer = lambda P: oder(quader(P, (-60, -12.7, Z-34.4), (11.1, 12.7, Z+11.8)), zyl(P, (0, 0, Z), 'x', 10.4, 0, 60), zyl(P, (0, 0, Z), 'x', 17, 14.3, 60), quader(P, (14.3, -12, -140), (60, 12, Z)), P[..., 2] < -130.2)
    ha = lambda Q: quader(Q, (-9, -17, -131), (9, 17, -126)); lag = lambda Q: zyl(Q, (0, 0, 0), 'z', 18, -71, -66); mo = lambda Q: quader(Q, (11, -13, Z-34.5), (15, 13, Z+12))
    return dict(name='unterarm', lo=(-34, -22, -130.4), hi=(24, 22, -65.6), h=1.4, design=huelle, fest=fest, leer=leer, lager=lag, anteil=.20, filter=1.5, lasten=[(ha, kraft(18, 0, -22), 1), (ha, kraft(0, 18, -22), 1), (ha, summe(kraft(-18, 0, 14), moment((0, 0, -128), (0, 0, 1e3))), 1), (*paar(mo, ha, kraft(0, 0, -150), kraft(0, 0, 150)), .6)])
ALLE = dict(oberschenkel=oberschenkel, unterschenkel=unterschenkel, fuss=fuss, oberarm=oberarm, unterarm=unterarm, becken=becken, rumpf=rumpf)
MAT = dict(E=2000., rho=1.27e-6)                                            # PETG, kg/mm3
if __name__ == '__main__':
    import numba, topo; numba.set_num_threads(int(os.environ.get('FAEDEN', '4'))); nm = sys.argv[1]; T = ALLE[nm](); R = topo.optimiere(T, int(sys.argv[2]) if len(sys.argv) > 2 else 30); topo.putzen(R, T); N, V = topo.nachweis(R, T, MAT['E'])
    print(f"{nm:14s} fertig: {V/1e3:.0f} cm3, {V*MAT['rho']*1e3:.0f} g PETG voll; je Last (Verformung mm, Spannung MPa): "+'  '.join(f'{a:.2f}/{b:.0f}' for a, b, _ in N), flush=True)
    np.savez_compressed(os.path.join(W, 'build', f'wuchs_{nm}.npz'), x=R['x'].astype(np.float32), des=R['des'], fest=R['fest'], leer=R['leer'], lo=R['lo'], h=R['h'], nachweis=np.array(N), V=V)
