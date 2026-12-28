"""Welche Knochen wachsen: Bauraum, feste Anschluesse, Sperrraeume (Motoren, Seile), Lager und Lasten. Lokale Koordinaten des Frames, linke Seite, mm / N.
python -X utf8 knochen.py <name>   -> build/wuchs_<name>.npz"""
import sys, os, numpy as np
W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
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
# ---- Motorlagen im Oberschenkel (lokal, Mittelebene y = 23): (x, z, r) ----
OS = dict(vor=(18, -84, 39.3), knie=(-24, -152, 39.3), w1=(34, -200, 28.5), w2=(-11, -239, 28.5)); OY = (2.0, 44.5)
KNIE_ROLLE = dict(w1=(51., 18.), w2=(44., 12.)); SPULE_Y = dict(w1=60., w2=53.); FUSS_X, FUSS_Y, FUEHR_Z = 37.5, 18.75, -352.     # Ebene y, Rollenradius
def wadenseile_oben():
    o = []
    for w in ('w1', 'w2'):
        x, z, _ = OS[w]; y, r = KNIE_ROLLE[w]
        for s in (1, -1): o.append((w, s, (x+s*15, SPULE_Y[w], z), (s*r, y, -416.)))
    return o
def wadenseile_unten():
    """Kreuzweise: w1 vorn aussen + hinten innen, w2 vorn innen + hinten aussen -> Summe nickt, Differenz kippt."""
    o = []
    for w, q in (('w1', 1), ('w2', -1)):
        y, r = KNIE_ROLLE[w]
        for s in (1, -1): o.append((w, s, (s*r, y, 0.), (s*FUSS_X, s*q*FUSS_Y, FUEHR_Z)))
    return o
def oberschenkel():
    K = (0, 0, -416); KR = ('vor', 'knie'); mo = lambda P, z=1.5: oder(*[zyl(P, (OS[k][0], 0, OS[k][1]), 'y', OS[k][2]+z, 2.9 if k in KR else -14, 45.5 if k in KR else OY[1]) for k in OS], *[zyl(P, (OS[k][0], 0, OS[k][1]), 'y', 19, -14, -3.1) for k in KR])
    huelle = lambda P: (np.abs(P[..., 0]-2) <= np.interp(-P[..., 2], [-50, 60, 150, 260, 330, 416, 450], [46, 64, 70, 58, 40, 34, 30])) & (P[..., 1] >= -26) & (P[..., 1] <= np.interp(-P[..., 2], [0, 260, 330, 416], [56, 56, 40, 34])) & (P[..., 1] >= np.interp(-P[..., 2], [0, 300, 416], [-24, -24, -34])) & (P[..., 2] <= 40)
    fest = lambda P: oder(zyl(P, (0, 0, 0), 'y', 24, 46, 55, 9), zyl(P, (0, 0, 0), 'y', 24, -24, -15, 9), *[zyl(P, (OS[k][0], 0, OS[k][1]), 'y', OS[k][2]*.98, *((-3, 2.8, 17) if k in KR else (45, 50, OS[k][2]*.62))) for k in OS], zyl(P, K, 'y', 20, 21, 32, 8), zyl(P, K, 'y', 20, -32, -21, 8))
    leer = lambda P: oder(mo(P), ohne(zyl(P, (0, 0, 0), 'y', 50, -14, 45), quader(P, (-6, -3.3, -70), (70, 2.9, -24))), zyl(P, K, 'y', 54, -20, 20), quader(P, (-46, -14, -372), (46, -3.3, -100)), P[..., 2] < -436, *[kaps(P, a, b, 4.5) for _, _, a, b in wadenseile_oben()], *[zyl(P, (OS[w][0], 0, OS[w][1]), 'y', 21, 50.5, 70) for w in ('w1', 'w2')])
    kn = lambda Q: oder(zyl(Q, K, 'y', 20, 21, 32, 0), zyl(Q, K, 'y', 20, -32, -21, 0)); lag = lambda Q: oder(zyl(Q, (0, 0, 0), 'y', 14, 46, 55), zyl(Q, (0, 0, 0), 'y', 14, -24, -15)); mt = lambda k: (lambda Q: zyl(Q, (OS[k][0], 0, OS[k][1]), 'y', OS[k][2], *((-3, 2.8) if k in KR else (45, 50))))
    return dict(name='oberschenkel', lo=(-75, -36, -440), hi=(75, 60, 42), h=4.4, design=huelle, fest=fest, leer=leer, lager=lag, stuetze=[(lambda Q: mt('vor')(Q) & (np.abs(Q[..., 2]+84) < 12), 0)], gleich=True, anteil=0.115, filter=1.5,
                lasten=[(kn, kraft(90, 0, 520), 1), (kn, kraft(-110, 0, 300), 1), (kn, summe(kraft(0, 80, 260), moment(K, (0, 0, 9e3))), 1.2), 
                        # Seilzuege: Hueftseil 1000 N, Knieseil 900 N in der Ebene y = -9, Wadenseile je 600 N aussen (y = 60/53, Umlenkung auf der Knieachse)
                        (mt('vor'), summe(kraft(0, 0, 1000), moment((18, 0, -84), (-9e3, 12e3, 0))), .7), (*paar(mt('knie'), kn, summe(kraft(0, 0, -900), moment((-24, 0, -152), (8.1e3, 15e3, 0))), summe(kraft(0, 0, 900), moment(K, (-8.1e3, 0, 0)))), .7),
                        (*paar(lambda Q: mt('w1')(Q) | mt('w2')(Q), kn, summe(kraft(0, 0, -1200), moment((8, 47.5, -220), (-11e3, 0, 0))), summe(kraft(0, 0, 1200), moment(K, (57e3, 0, 0)))), .7)])
def unterschenkel():
    A = (0, 0, -416); F = 24
    huelle = lambda P: (np.hypot((P[..., 0]+6-np.interp(-P[..., 2], [0, 120, 416], [0, -8, 0]))/np.interp(-P[..., 2], [0, 100, 300, 416, 440], [40, 44, 30, 26, 24]), P[..., 1]/np.interp(-P[..., 2], [0, 60, 120, 330, 390, 440], [20, 26, 36, 30, 34, 34])) <= 1) & (P[..., 2] < 34)
    fest = lambda P: oder(zyl(P, (0, 0, 0), 'y', 20, -11, 11, 8), zyl(P, A, 'y', 15, 22, 32, 5), zyl(P, A, 'y', 15, -32, -22, 5), zyl(P, (0, 0, 0), 'y', 46, -14, -4, 30), zyl(P, (30., 6., -86.), 'y', 8, -3, 15))      # letzter: Knoten zweier Streben. Ohne ihn faellt eine weg und der Knochen gibt doppelt so viel nach
    leer = lambda P: oder(zyl(P, A, 'y', 40, -21, 21), quader(P, (-10, -15, -500), (6, 15, -40)), zyl(P, (0, 0, 0), 'y', 34, 11.5, 33), zyl(P, (0, 0, 0), 'y', 34, -33, -15), P[..., 2] < -432, *[kaps(P, a, b, 4.5) for _, _, a, b in wadenseile_unten()], *[kaps(P, (sx*FUSS_X, sy*FUSS_Y, FUEHR_Z), (sx*FUSS_X, sy*FUSS_Y, -432), 5) for sx in (1, -1) for sy in (1, -1)])
    an = lambda Q: oder(zyl(Q, A, 'y', 15, 22, 32), zyl(Q, A, 'y', 15, -32, -22)); lag = lambda Q: oder(zyl(Q, (0, 0, 0), 'y', 14, -11, 11))
    return dict(name='unterschenkel', lo=(-52, -38, -436), hi=(52, 38, 36), h=3.6, design=huelle, fest=fest, leer=leer, lager=lag, stuetze=[(lambda Q: zyl(Q, (0, 0, 0), 'y', 46, -14, -4, 30) & (np.abs(Q[..., 0]) > 30), 2)], gleich=True, anteil=0.175, filter=1.5,
                lasten=[(an, kraft(85, 0, 520), 1), (an, kraft(-85, 0, 350), 1), (an, summe(kraft(0, 60, 300), moment(A, (0, 0, 8e3))), 1)])
def fuss():
    huelle = lambda P: (P[..., 0] > -62) & (P[..., 0] < 182) & (np.abs(P[..., 1]) < np.interp(P[..., 0], [-62, -30, 60, 130, 182], [30, 36, 38, 44, 34])) & (P[..., 2] > -62) & (P[..., 2] < np.interp(P[..., 0], [-62, -20, 25, 60, 120, 182], [-28, 12, 12, -14, -42, -54]))
    fest = lambda P: oder(zyl(P, (0, 0, 0), 'x', 14, 20, 30, 5), zyl(P, (0, 0, 0), 'x', 14, -30, -20, 5), quader(P, (-62, -34, -62), (-30, 34, -57)), quader(P, (110, -42, -62), (180, 42, -57)), quader(P, (32, -25, -12), (43, 25, -3)), quader(P, (-43, -25, -12), (-32, 25, -3)))
    leer = lambda P: oder(zyl(P, (0, 0, 0), 'x', 34, -19, 19), quader(P, (-19, -60, -30), (19, 60, 40)))
    vo = lambda Q: quader(Q, (150, -40, -62), (178, 40, -55)); he = lambda Q: quader(Q, (-62, -32, -62), (-40, 32, -55)); sei = lambda Q: quader(Q, (110, 20, -62), (180, 44, -55)); lag = lambda Q: oder(zyl(Q, (0, 0, 0), 'x', 14, 20, 30), zyl(Q, (0, 0, 0), 'x', 14, -30, -20))
    return dict(name='fuss', lo=(-64, -46, -62), hi=(184, 46, 18), h=3.0, design=huelle, fest=fest, leer=leer, lager=lag, anteil=0.17, filter=1.5, lasten=[(vo, kraft(30, 0, 330), 1), (he, kraft(-30, 0, 420), 1), (sei, kraft(0, 25, 260), 1)])
def armseil(s, z):
    """Punkt auf dem Ellbogenseil (Ebene y = 36): aeussere Tangente von der Spule (r 14, z -117) zur Scheibe (r 28, z -305)."""
    si = 14/188.; co = np.sqrt(1-si*si); a, b = np.array([14*co, -117+14*si]), np.array([28*co, -305+28*si]); return np.array([s*np.interp(-z, [-a[1], -b[1]], [a[0], b[0]]), 36., z])
ROHR_Z = (-142., -279.)                                                        # Knochenroehren um die beiden Ellbogenseile
def oberarm():
    E = (0, 0, -305); seile = lambda P, r: oder(*[kaps(P, armseil(s, ROHR_Z[0]), armseil(s, ROHR_Z[1]), r) for s in (1, -1)])
    huelle = lambda P: ((np.hypot(P[..., 0]/np.interp(-P[..., 2], [70, 117, 180, 305, 330], [38, 42, 30, 24, 22]), P[..., 1]/np.interp(-P[..., 2], [70, 117, 180, 270, 330], [40, 44, 34, 34, 34])) <= 1) | seile(P, 7) | (np.abs(P[..., 0]) <= np.interp(-P[..., 2], [136, 285], [20, 33])) & (P[..., 1] >= 10) & (P[..., 1] <= 41) & (P[..., 2] <= -136) & (P[..., 2] >= -285)) & (P[..., 2] < -76)
    fest = lambda P: oder(zyl(P, (0, 0, 0), 'z', 27, -84, -77, 8), zyl(P, (0, 0, -117), 'y', 28, 24, 30.5, 17), zyl(P, E, 'y', 15, 21, 31, 6), zyl(P, E, 'y', 15, -31, -21, 6), seile(P, 5.6))
    leer = lambda P: oder(zyl(P, (0, 0, -117), 'y', 30, -28, 23.9), zyl(P, (0, 0, -117), 'y', 18.5, 30.6, 44), zyl(P, E, 'y', 40, -20, 20), P[..., 2] < -321, zyl(P, E, 'y', 32, 31.5, 44), zyl(P, E, 'y', 32, -44, -31.6))
    el = lambda Q: oder(zyl(Q, E, 'y', 15, 21, 31), zyl(Q, E, 'y', 15, -31, -21)); lag = lambda Q: zyl(Q, (0, 0, 0), 'z', 27, -84, -79)
    return dict(name='oberarm', lo=(-46, -48, -324), hi=(46, 48, -74), h=3.0, design=huelle, fest=fest, leer=leer, lager=lag, gleich=True, anteil=0.108, filter=1.5, lasten=[(el, kraft(60, 0, -80), 1), (el, kraft(0, 60, -40), 1), (el, summe(kraft(-40, 0, 80), moment(E, (0, 0, 9e3))), 1),
                        # Ellbogenseil zieht mit 700 N in der Ebene y = 36 Motorplatte und Gabel zueinander
                        (*paar(lambda Q: zyl(Q, (0, 0, -117), 'y', 28, 24, 30.5), el, summe(kraft(0, 0, -700), moment((0, 27, -117), (-6.3e3, 12e3, 0))), summe(kraft(0, 0, 700), moment(E, (25e3, 0, 0)))), .7)])
def unterarm():
    H = (0, 0, -245)
    r_ = lambda P: np.hypot(P[..., 0]/np.interp(-P[..., 2], [20, 64, 150, 215, 262], [31, 46, 42, 27, 20]), P[..., 1]/np.interp(-P[..., 2], [20, 64, 150, 215, 262], [31, 46, 43, 32, 30])); huelle = lambda P: (r_(P) <= 1) & (P[..., 2] < -20)
    fest = lambda P: oder(zyl(P, (0, 0, 0), 'z', 30, -28, -21, 11), zyl(P, H, 'y', 11, 18, 28, 3), zyl(P, H, 'y', 11, -28, -18, 3), zyl(P, (0, 0, 0), 'z', 46, -119, -109, 40))
    leer = lambda P: oder(quader(P, (-26, -29.2, -212), (52, 29.2, -30)), zyl(P, H, 'y', 30, -17, 17), P[..., 2] < -257)
    ha = lambda Q: oder(zyl(Q, H, 'y', 11, 18, 28), zyl(Q, H, 'y', 11, -28, -18)); lag = lambda Q: zyl(Q, (0, 0, 0), 'z', 30, -28, -23)
    return dict(name='unterarm', lo=(-50, -50, -260), hi=(50, 50, -18), h=3.0, design=huelle, fest=fest, leer=leer, lager=lag, anteil=0.16, filter=1.5, lasten=[(ha, kraft(50, 0, -60), 1), (ha, kraft(0, 50, -60), 1), (ha, summe(kraft(-50, 0, 40), moment(H, (0, 0, 5e3))), 1)])
def becken():
    Y = 95
    huelle = lambda P: quader(P, (-52, -134, 30), (58, 134, 128))
    fest = lambda P: oder(*[zyl(P, (0, s*Y, 0), 'z', 36, 66, 74, 26) for s in (1, -1)], *[zyl(P, (0, s*Y, 0), 'z', 36, 116, 124, 0) for s in (1, -1)], zyl(P, (-20, 0, 0), 'z', 40, 76, 84, 24))
    leer = lambda P: oder(*[zyl(P, (0, s*Y, 0), 'z', 30, 0, 115.5) for s in (1, -1)], *[ohne(quader(P, (-200, min(s*46, s*200), -200), (-18, max(s*46, s*200), 112)), zyl(P, (0, s*Y, 0), 'z', 47, -300, 200)) for s in (1, -1)], *[zyl(P, (0, s*Y, 0), 'z', 66, -200, 64) for s in (1, -1)], zyl(P, (-20, 0, 0), 'z', 31, 0, 75), zyl(P, (-20, 0, 0), 'z', 66, 86, 140), quader(P, (28, -48, 40), (58, 48, 76)))
    lag = lambda Q: zyl(Q, (-20, 0, 0), 'z', 40, 76, 84); re = lambda Q: zyl(Q, (0, Y, 0), 'z', 36, 66, 124); li = lambda Q: zyl(Q, (0, -Y, 0), 'z', 36, 66, 124)
    return dict(name='becken', lo=(-54, -136, 30), hi=(60, 136, 130), h=4.0, design=huelle, fest=fest, leer=leer, lager=lag, anteil=0.15, filter=1.5,
                spiegel=True, lasten=[(re, summe(kraft(60, 0, 450), moment((0, Y, 95), (-16e3, 12e3, 0))), 1), (re, summe(kraft(-60, 30, 380), moment((0, Y, 95), (-12e3, -14e3, 8e3))), 1)])
def brust(P):
    """1 = Aussenhaut des Brustkorbs (Frame rumpf)."""
    C = np.array([32., 0, 223]); z = P[..., 2]-C[2]
    return np.sqrt(((P[..., 0]-C[0])/np.interp(z, [-190, -90, 40, 160], [70, 88, 98, 84]))**2+(P[..., 1]/np.interp(z, [-190, -90, 40, 110, 160], [70, 112, 142, 142, 120]))**2+(np.maximum(np.abs(z)-60, 0)/np.where(z > 0, 118., 155.))**2.0)
# Verschraubungen Schulterguertel <-> Brustkorb: A Pfannendach, B Brustbein, C1 oben neben der Wirbelsaeule, C2 Schulterblatt hinten (linke Seite; je Brust-Seite, Trennflaeche, Guertel-Seite)
PASS = dict(A=((12, 104, 381), (48, 126, 390.8), (12, 104, 391), (48, 126, 400)), B=((88, 8, 332), (104, 32, 350.8), (88, 8, 351), (106, 32, 361)),
            C1=((-36, 25, 345), (-16, 43, 361.8), (-36, 25, 362), (-16, 43, 371)), C2=((-51.8, 54, 282), (-38, 78, 304), (-62, 54, 282), (-52, 78, 304)))
def sp(s, a, b): return (a[0], min(s*a[1], s*b[1]), a[2]), (b[0], max(s*a[1], s*b[1]), b[2])
PLATINE_Z = (190., 242., 294., 346.)                                          # Platinen in den Wirbeln
ARMFEDER = np.array([24., 91., 125.]); SCHNECKE = np.array([34., 116., 277.])  # Armfeder: unterer Haken am Akkurahmen, oben die Schneckenscheibe auf der Spule von 'Schulter vor'
KANAL_ELLE = [(-28, -7, -9.5), (-23.5, -2.2, -9.5), (-17, 0, -9.5), (-8.5, 0, -9.5), (-4.25, 0, -10.6), (-1.1, 0, -13.7), (0, 0, -18), (0, 0, -26)]; RICHT_ELLE = [(.5, .87, 0), (.87, .5, 0), (1, 0, 0), (1, 0, 0), (.87, 0, -.5), (.5, 0, -.87), (0, 0, -1), (0, 0, -1)]        # Armkabel: quer hinein, dann genau in der Drehachse nach unten
KANAL_JOCH = [(-7, -66, 0), (-7, -57, 0), (-9.8, -53.3, 0), (-16, -51.8, 0), (-24, -50, 0), (-32, -45, 0), (-38, -38, 0), (-43, -31, -2), (-46, -25, -4)]      # Armkabel im Schulterjoch: aus der Hohlachse durch den hinteren Buegel nach aussen
KANAL_BRUST = [(33, 86.5, 314.5), (31.2, 91, 321), (28.4, 94, 327.5), (25.9, 97, 332.2), (25.3, 101, 334.8)]      # Armkabel: durch den Fuehrungsblock in die Hohlachse
KANAL_KOPF = [(80, 28, 113), (60, 27, 108), (30, 23, 84), (8, 20, 54), (-9, 18, 26), (-16, 17.2, 10)]      # Kamerakabel durch den Schaedel zum Nacken
SEIT = (20., 73., 340.)                                                       # Motor 'Schulter seitlich': Abtriebsseite, Achse x, Spule bei x = 30 genau auf der hohlen Schulterachse
def schulter():
    """Schulterguertel links: Schluesselbein + Schulterblatt + Schulterdach. Haelt den Arm auch ohne den Ring am Brustkorb."""
    S = np.array([30., 185, 340]); q = lambda k: (lambda P: quader(P, *PASS[k][2:])); po = lambda a, r, y: (30+r*np.sin(np.radians(a)), y, 340+r*np.cos(np.radians(a)))      # Dach: Winkel von oben (vorn +), Abstand zur Gelenkachse, Breite
    ro = lambda a, y: (lambda P: kaps(P, po(a, 57, y), po(a, 57.1, y), 10))
    VORN_ = [po(9, 71, 124), po(8, 62, 140), po(7, 57.5, 158), po(5, 57, 178), po(-3, 57, 196), po(-16, 57, 206), po(-31, 57, 201), po(-43, 57, 186), po(-50, 57, 166), po(-52, 57.5, 146), po(-50, 61, 128), (-8, 104, 392)]      # Rand des Schulterdachs, liegt wie das Akromion von hinten ueber der Kugel; vorn bleibt Platz fuer den gehobenen Arm
    def design(P):
        x, y, z = P[..., 0], P[..., 1], P[..., 2]; b = brust(P); innen = (y <= 126.5) & (b >= 1.03) & (b <= 1.8) & (y >= 7) & (z <= 427) & (np.hypot(x-10, y) > 48) & ((x < 30) | (z > 346)) & ((x > -24) | (y > 28)) & ((x < 45) | (z < 420))
        rr = np.hypot(x-30, z-340); a = np.degrees(np.arctan2(x-30, z-340)); return innen | (y > 126.5) & (rr > 50.5) & (rr < np.interp(y, [126, 150], [78, 64])) & (a > -58) & (a < 13) & (((a+22)/34)**2+(np.maximum(y-160, 0)/54)**2 < 1.15)
    SB = [(97, 20, 357), (86, 44, 374), (66, 76, 391), (46, 104, 405), (31, 124, 415)]     # Schluesselbein, leicht S-foermig
    RAND_ = [(-57, 66, 296), (-50.5, 71, 335), (-49, 64.5, 368), (-34, 80, 386), (-8, 104, 392)]      # innerer Rand des Schulterblatts
    kern = lambda P: oder(*[kaps(P, a, b, 6.5) for a, b in zip(SB, SB[1:])], kaps(P, SB[-1], VORN_[0], 7.5), *[kaps(P, a, b, 5.6) for a, b in zip(VORN_, VORN_[1:])], *[kaps(P, a, b, 5.5) for a, b in zip(RAND_, RAND_[1:])], kaps(P, (-31, 51.5, 368), (-26, 37, 367), 5.5))      # fester Kern: Schluesselbein und Grat des Schulterdachs
    fest = lambda P: oder(zyl(P, (21, 115, 0), 'z', 10, 391, 400), zyl(P, (39, 115, 0), 'z', 10, 391, 400), zyl(P, (97, 20, 0), 'z', 12, 351, 361), zyl(P, (-26, 34, 0), 'z', 10, 362, 371), zyl(P, (0, 66, 293), 'x', 12, -62, -52), kern(P), kaps(P, po(-23, 57, 166), po(-21, 57, 170), 6))
    leer = lambda P: oder(zyl(P, S, 'y', 42, 98, 126.4), zyl(P, S, 'y', 50.4, 126.4, 260), zyl(P, (0, SEIT[1], SEIT[2]), 'x', 30, -36, 40), *[quader(P, np.array(PASS[k][0])-3*(np.arange(3) != ax), np.array(PASS[k][1])+3*(np.arange(3) != ax)) for k, ax in (('A', 2), ('B', 2), ('C1', 2), ('C2', 0))])
    return dict(name='schulter', lo=(-70, 2, 268), hi=(114, 224, 430), h=4.5, design=design, fest=fest, leer=leer, lager=lambda Q: oder(q('B')(Q), q('C1')(Q), q('C2')(Q)), gleich=True, anteil=0.05, filter=1.6,
                lasten=[(q('A'), summe(kraft(0, 0, -160), moment(S, (-10.2e3, 0, 0))), 1), (q('A'), summe(kraft(120, 60, 0), moment(S, (3.3e3, -6.6e3, -7.7e3))), 1), (q('A'), summe(kraft(0, -200, 0), moment(S, (-11e3, 0, 0))), .8), (ro(-14, 203), kraft(0, -150, -100), .6), (ro(-14, 203), kraft(80, 0, -200), .6), (ro(-22, 170), kraft(0, 0, -300), .8), (ro(-46, 175), kraft(200, 0, -120), .6)])      # letzte vier: Sturz auf das Schulterdach (Spitze seitlich, Spitze schraeg, Mitte von oben, von hinten)
def rumpf():
    """Frame-Ursprung (-30, 0, 1045); hier mit Weltbezug x+30, z-1045."""
    o = np.array([-30, 0, 1045.]); S = np.array([0, 0, 1385.])-o; C = np.array([2, 0, 1268.])-o
    rad = brust
    schale = lambda P: (rad(P) <= 1) & (rad(P) >= .86) & (P[..., 2] > 12)
    fest = lambda P: oder(*[zyl(P, (0, 0, 0), 'y', 22, *sorted((s*42, s*50)), 9) for s in (1, -1)], *[zyl(P, S, 'y', 34.5, *sorted((s*113, s*126)), 27.5) for s in (1, -1)], *[zyl(P, (0, s*SEIT[1], SEIT[2]), 'x', 29.5, 20.2, 25, 19) for s in (1, -1)], *[quader(P, *sp(s, (20.2, 92, 326), (25, 101.6, 354))) for s in (1, -1)], *[quader(P, *sp(s, (20.2, 92, 329), (39, 101.6, 351))) for s in (1, -1)], ohne(quader(P, (-26, -40, 317), (54, 40, 322.8)), quader(P, (2, -26, 300), (42, 26, 330))), zyl(P, (10, 0, 0), 'z', 34, 398, 406, 14), *[zyl(P, (S[0]+4, 0, S[2]-63), 'y', 29, *sorted((s*97.2, s*102)), 19) for s in (1, -1)], zyl(P, (0, 0, 85), 'y', 39, -5.8, -.2, 17.5), ohne(quader(P, (-10, -86, 128), (90, 86, 133)), quader(P, (14, -64, 100), (70, 64, 150))), ohne(quader(P, (-10, -86, 214), (90, 86, 219)), quader(P, (14, -64, 200), (70, 64, 230))), quader(P, (-40, -9, 84), (-24, 9, 406)), quader(P, (-40, -9, 392), (-8, 9, 406)), *[quader(P, *sp(s, *PASS[k][:2])) for s in (1, -1) for k in PASS], *[quader(P, *sp(s, (12, 116, 366), (48, 126, 382))) for s in (1, -1)], *[quader(P, *sp(s, (13, 80, 112), (35, 101, 125))) for s in (1, -1)], *[quader(P, *sp(s, (13, 78, 112), (35, 87, 133))) for s in (1, -1)], *[quader(P, *sp(s, (-50, 22, 145), (-37, 38, 161))) for s in (1, -1)], *[kaps(P, (-45, s*61, 293), (-33, s*8, z), 6.) for s in (1, -1) for z in (274, 311)], *[kaps(P, (-43.5, s*33, 148), (-38.5, s*50, 100), 5.) for s in (1, -1)])      # Querfortsaetze zum Schulterblatt, Strebe zum Anker der Rueckenfeder, Rahmen fuer den Akku, Wirbelsaeule, Anschluesse des Schulterguertels, Haken der Armfeder, Anker der Rueckenfeder
    saeule = lambda P: oder(quader(P, (-52, -52, 0), (30, 52, 130)), quader(P, (-46, -40, 120), (-8, 40, 400)), quader(P, (-46, -126, 300), (62, 126, 404)) & (rad(P) <= 1), *[quader(P, (-46, min(s*96, s*103), 232), (100, max(s*96, s*103), 312)) & (rad(P) <= 1) for s in (1, -1)], *[quader(P, *sp(s, (-8, 96, 330), (68, 126, 391))) for s in (1, -1)])
    leer = lambda P: oder(quader(P, (-90, -25, 164), (-40.2, 25, 372)), *[kaps(P, (24, s*93.6, 141.5), (x, s*113.5, 262), 10.4) for s in (1, -1) for x in (20, 34)], *[zyl(P, (SCHNECKE[0], 0, SCHNECKE[2]), 'y', 25, *sorted((s*102.1, s*123))) for s in (1, -1)],      # Armfeder und Schneckenscheibe
                         
                          # Motor 'Schulter seitlich' (kommt von hinten herein), Spule, Seile zum Fuehrungsauge; Halsservos
                          *[zyl(P, (0, s*SEIT[1], SEIT[2]), 'x', 30, -90, 20.1) for s in (1, -1)], *[zyl(P, (0, s*SEIT[1], SEIT[2]), 'x', 18.6, 25.1, 44) for s in (1, -1)], *[quader(P, *sp(s, (25.1, 73, 324), (36, 91.9, 356))) for s in (1, -1)], *[quader(P, *sp(s, (6, 11, 323), (55, 43, 374))) for s in (1, -1)], quader(P, (-22, -13, 323), (7, 36, 374)), *[quader(P, *sp(s, a, b)) for s in (1, -1) for a, b in (((9, 101, 391), (51, 129, 412)), ((85, 5, 351), (118, 35, 412)), ((-39, 22, 362), (-13, 46, 412)), ((-70, 51, 279), (-52, 81, 307)))], quader(P, (-4, -84, 134), (86, 84, 213)), zyl(P, (0, 0, 85), 'y', 41, -50, -5.9), zyl(P, (0, 0, 85), 'y', 20, -.1, 14), quader(P, (-48, 0, 30), (48, 13, 86)), zyl(P, (0, 0, 0), 'y', 58, -40, 40), *[zyl(P, (S[0]+4, 0, S[2]-63), 'y', 31, *sorted((s*44, s*97.1))) for s in (1, -1)], *[zyl(P, (S[0]+4, 0, S[2]-63), 'y', 22, *sorted((s*102.1, s*115))) for s in (1, -1)], *[quader(P, (-6, min(s*102.1, s*113), 270), (68, max(s*102.1, s*113), 345)) for s in (1, -1)], *[zyl(P, S, 'y', 40, *sorted((s*101.7, s*112.4))) for s in (1, -1)], *[zyl(P, S, 'y', 27.4, *sorted((s*110, s*160))) for s in (1, -1)], *[zyl(P, S, 'y', 50, *sorted((s*126.4, s*160))) for s in (1, -1)], quader(P, (10, -44, 224), (70, 44, 268)))
    lag = lambda Q: oder(*[zyl(Q, (0, 0, 0), 'y', 22, *sorted((s*42, s*50))) for s in (1, -1)], False & (Q[..., 0] > 0)); mb = lambda Q: zyl(Q, (0, 0, 85), 'y', 39, -7, 1); ms = lambda Q: zyl(Q, (34, 0, 277), 'y', 29, 95, 103); sch = lambda s: (lambda Q: zyl(Q, S, 'y', 35, *sorted((s*112, s*127)))); mq = lambda Q: oder(zyl(Q, (0, SEIT[1], SEIT[2]), 'x', 29.5, 19, 26), quader(Q, (19, 91, 326), (39, 102, 354))); ko = lambda Q: zyl(Q, (10, 0, 0), 'z', 34, 398, 406); ak = lambda Q: ohne(quader(Q, (-10, -86, 128), (90, 86, 133)), quader(Q, (14, -64, 100), (70, 64, 150))); a2 = lambda Q: ohne(quader(Q, (-10, -86, 214), (90, 86, 219)), quader(Q, (14, -64, 200), (70, 64, 230)))
    pq = lambda k: (lambda Q: quader(Q, *PASS[k][:2])); fuss = lambda Q: quader(Q, (12, 79, 111), (36, 102, 126)); rf = lambda Q: quader(Q, (-50, 22, 145), (-37, 38, 161))
    # Schulterguertel als mittragender Nachbar: Schluesselbein, Schulterblatt, Schulterdach bis y = 150, verschraubt an A, B, C1, C2
    BAR = [((97, 20, 357), (86, 44, 374), 7), ((86, 44, 374), (66, 76, 391), 7), ((66, 76, 391), (46, 104, 405), 7), ((46, 104, 405), (31, 124, 415), 8), ((31, 124, 415), (30, 146, 417), 9), ((-26, 34, 367), (-30, 58, 376), 7), ((-30, 58, 376), (4, 92, 394), 7), ((4, 92, 394), (31, 124, 415), 9), ((-57, 66, 293), (-46, 82, 338), 7), ((-46, 82, 338), (-12, 106, 382), 7), ((-12, 106, 382), (12, 112, 398), 9), ((-30, 58, 376), (-12, 106, 382), 6)]
    m1 = lambda a, s: (a[0], s*a[1], a[2])
    gast = lambda P: oder(*[kaps(P, m1(a, s), m1(b, s), q) for a, b, q in BAR for s in (1, -1)], *[zyl(P, (x, s*115, 0), 'z', 10, 388, 402) for x in (21, 39) for s in (1, -1)], *[zyl(P, (97, s*20, 0), 'z', 12, 349, 361) for s in (1, -1)], *[zyl(P, (-26, s*34, 0), 'z', 10, 360, 371) for s in (1, -1)], *[zyl(P, (0, s*66, 293), 'x', 12, -62, -50) for s in (1, -1)])
    dach = lambda Q: kaps(Q, (31, 124, 415), (30, 146, 417), 9)
    return dict(name='rumpf', lo=(-72, -150, -26), hi=(136, 150, 410), h=6.0, spiegel=True, design=lambda P: schale(P) | saeule(P), fest=fest, leer=leer, lager=lag, stuetze=[(lambda Q: mb(Q) & (np.abs(Q[..., 2]-85) < 14), 0)], gast=gast, gleich=True, anteil=0.085, filter=1.5,
                lasten=[(sch(1), summe(kraft(0, 0, -160), moment(S+[0, 120, 0], (20e3, -24e3, 0))), 1), (sch(1), summe(kraft(120, 60, 0), moment(S+[0, 120, 0], (0, 0, 20e3))), 1),
                        (ko, kraft(45, 30, -40), .8), (lambda Q: oder(ak(Q), a2(Q), rf(Q)), summe(auf(ak, kraft(60, 40, -90)), auf(a2, kraft(30, 20, -40)), auf(rf, kraft(-14, -4, -80))), .8), (*paar(fuss, ms, kraft(0, 45, 290), summe(kraft(0, -45, -290), moment((24, 99.6, 277), (-4.8e3, -2.9e3, .5e3)))), .8), (sch(1), kraft(0, -200, 0), .7),
                        (*paar(ms, sch(1), summe(kraft(0, 0, 600), moment((34, 99.6, 277), (4.4e3, 12e3, 0))), summe(kraft(0, 0, -600), moment(S+[0, 121, 0], (8e3, 0, 0)))), .7), (mb, summe(kraft(0, 0, -800), moment((0, -3, 85), (-7.2e3, 15e3, 0))), .7),
                        (*paar(mq, sch(1), summe(kraft(0, 1000, 0), moment((22, 73, 340), (0, 0, 7.5e3))), kraft(0, -1000, 0)), .8), (sch(1), summe(kraft(0, 0, -120), moment(S+[0, 120, 0], (28e3, 0, 0))), .8),
                        (dach, summe(kraft(-42, -91, -395), moment((30, 135, 416), (-15e3, 0, 0))), .8)])
ALLE = dict(oberschenkel=oberschenkel, unterschenkel=unterschenkel, fuss=fuss, oberarm=oberarm, unterarm=unterarm, becken=becken, rumpf=rumpf, schulter=schulter)
MAT = dict(E=2000., rho=1.27e-6)                                            # PETG, kg/mm3
if __name__ == '__main__':
    import numba, topo; numba.set_num_threads(int(os.environ.get('FAEDEN', '4'))); nm = sys.argv[1]; T = ALLE[nm](); R = topo.optimiere(T, int(sys.argv[2]) if len(sys.argv) > 2 else 34); np.savez_compressed(os.path.join(W, 'build', f'roh_{nm}.npz'), x=R['x'].astype(np.float32), des=R['des'], fest=R['fest'], leer=R['leer'], lo=R['lo'], h=R['h']); topo.putzen(R, T); N, V = topo.nachweis(R, T, MAT['E']); g_ = R['gast']; V -= g_.sum()*R['h']**3; R['x'][g_] = 0; R['des'] &= ~g_; R['fest'] &= ~g_
    print(f"{nm:14s} fertig: {V/1e3:.0f} cm3, {V*MAT['rho']*1e3:.0f} g PETG voll; je Last (Verformung mm, Spannung MPa): "+'  '.join(f'{a:.2f}/{b:.0f}' for a, b, _ in N), flush=True)
    np.savez_compressed(os.path.join(W, 'build', f'wuchs_{nm}.npz'), x=R['x'].astype(np.float32), des=R['des'], fest=R['fest'], leer=R['leer'], lo=R['lo'], h=R['h'], nachweis=np.array(N), V=V)
