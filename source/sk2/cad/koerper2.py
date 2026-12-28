"""SK-2: ganzer Koerper. Gewachsene Knochen (knochen.py/topo.py), Antriebe nah an der Koerpermitte, Ringseile, Schwerkraftfedern.
Koordinaten je Frame lokal in mm, Neutralstellung, linke Seite; rechts gespiegelt.
python -X utf8 koerper2.py   -> build/modell.npz + build/modell.json
"""
import os, sys, json
HIER = os.path.dirname(os.path.abspath(__file__)); SK2 = os.path.dirname(HIER); SK1 = os.path.dirname(SK2)
sys.path[:0] = [HIER, os.path.join(SK2, 'sim')]
import numpy as np
from bau import *
import knochen as kn, plan2
Y, YN, X, XN, Z, ZN = (0, 1, 0), (0, -1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)
K = Koerper(); SEITE = ['C']; TEIL = ['']; ANTR = ['']; _add = K.add     # TEIL: Name des Bauteils fuer Ansicht und Stueckliste
K.add = lambda fr, layer, mat, reg, M: _add(fr, layer, mat, reg+'|'+SEITE[0]+'|'+TEIL[0], M)
def T_(name): TEIL[0] = name
class als:
    """with als('Name'): alles darin gehoert zu diesem Bauteil."""
    def __init__(s, n): s.n = n
    def __enter__(s): s.a = TEIL[0]; TEIL[0] = s.n
    def __exit__(s, *a): TEIL[0] = s.a
class _L(list):
    def append(s, d): d['seite'] = SEITE[0]; list.append(s, d)
K.seile = _L(); mm = lambda p: np.asarray(p, float)*1000
H, KN, FU, S, EL, HG = map(mm, (plan2.HUEFTE, plan2.KNIE, plan2.KNOECHEL, plan2.SCHULTER, plan2.ELLBOGEN, plan2.HANDGELENK))
# ---------- Frames: Gelenknamen und Achsen wie sim/plan2.py ----------
K.frame('becken', None, (0, 0, 900))
K.frame('taille', 'becken', mm(plan2.TAILLE), [('rumpf_dreh', Z, -35, 35, 0)])
K.frame('rumpf', 'taille', mm(plan2.LENDE), [('rumpf_nick', Y, -15, 45, 0)])
K.frame('hals', 'rumpf', mm(plan2.NACKEN), [('kopf_dreh', Z, -60, 60, 0), ('kopf_nick', Y, -25, 30, 0), ('kopf_roll', X, -20, 20, 0)])
K.frame('kopf', 'hals', (-16, 0, 1500)); K.frame('kiefer', 'kopf', (-2, 0, 1572), [('kiefer', Y, 0, 18, 2)])
K.frame('h1', 'becken', H, [('huefte_dreh', Z, -30, 22, 0)]); K.frame('h2', 'h1', H, [('huefte_seit', X, -15, 35, 0)])
K.frame('oberschenkel', 'h2', H, [('huefte_vor', YN, -25, 95, 0)]); K.frame('unterschenkel', 'oberschenkel', KN, [('knie', Y, 0, 115, 0)])
K.frame('kreuz', 'unterschenkel', FU, [('fuss_nick', YN, -40, 30, 0)]); K.frame('fuss', 'kreuz', FU, [('fuss_seit', X, -15, 15, 0)])
K.frame('s1', 'rumpf', S, [('schulter_vor', YN, -40, 135, 0)]); K.frame('s2', 's1', S, [('schulter_seit', X, 0, 90, 6)])
K.frame('oberarm', 's2', S, [('schulter_dreh', Z, -70, 70, 0)]); K.frame('elle', 'oberarm', EL, [('ellbogen', YN, 0, 100, 14)])
K.frame('unterarm', 'elle', EL, [('unterarm_dreh', Z, -170, 5, -78)]); K.frame('hand', 'unterarm', HG, [('hand_nick', YN, -60, 70, 0), ('hand_seit', X, -25, 30, 0)])
FING = [('f1', 30, -93, 43, 26, 23, 'Zeige'), ('f2', 10, -97, 48, 30, 24, 'Mittel'), ('f3', -10, -93, 45, 28, 24, 'Ring'), ('f4', -29, -84, 35, 21, 21, 'Klein')]
for n, y, z, a, b, c, _ in FING:
    q = HG+[0, y, z]
    K.frame(n+'a', 'hand', q, [(n+'_spreiz', X, -18, 18, {'f1': 5, 'f2': 1, 'f3': -4, 'f4': -10}[n]), (n+'_grund', YN, -15, 90, 8)])
    K.frame(n+'b', n+'a', q-[0, 0, a], [(n+'_mitte', YN, 0, 100, 12)]); K.frame(n+'c', n+'b', q-[0, 0, a+b], [(n+'_mitte', YN, 0, 60, 8)])
D0 = HG+[9, 27, -26]
K.frame('da', 'hand', D0, [('daumen_ab', X, 10, 70, 44), ('daumen_opp', YN, 0, 60, 22), ('daumen_rolle', Z, -80, -80, -62), ('daumen_grund', YN, -10, 50, 6)])
K.frame('db', 'da', D0+[0, 0, -44], [('daumen_mitte', YN, 0, 60, 10)]); K.frame('dc', 'db', D0+[0, 0, -78], [('daumen_spitze', YN, 0, 80, 12)])

# ---------- Bausteine ----------
FRN = dict(becken='Becken', taille='Taille', rumpf='Brustkorb', hals='Hals', kopf='Kopf', kiefer='Kiefer', h1='Hüfte', h2='Hüfte', oberschenkel='Knie', unterschenkel='Knöchel', kreuz='Knöchel', fuss='Fuß', s1='Schulter', s2='Schulter', oberarm='Oberarm', elle='Ellbogen', unterarm='Unterarm', hand='Hand', **{f: 'Hand' for f in [f'f{i}{k}' for i in range(1, 5) for k in 'abc']+['da', 'db', 'dc']})
def rohrweg(P, r): P = [np.asarray(q, float) for q in P]; return union([hull(ball(a, r, 20), ball(b, r, 20)) for a, b in zip(P, P[1:])])
STECKER = []                                                                  # Stecker der grossen Motoren (kabel.py)
def bone(fr, reg, M, mat='knochen'): K.add(fr, 'knochen', mat, reg, M)
def pin(fr, reg, c, ax, r, l):
    with als('Achsen und Kappen '+FRN.get(fr, fr)): K.add(fr, 'knochen', 'stahl', reg, cyl(c, ax, r, l, seg=32, fase=min(.5, r*.2)))
def kappe(fr, reg, c, ax, r, l):
    with als('Achsen und Kappen '+FRN.get(fr, fr)): K.add(fr, 'knochen', 'blau', reg, cyl(c, ax, r, l, seg=48, fase=min(1.0, l*.3)))
MASS = {'RS02': (78.5, 41.5), 'RS00': (57., 51.)}; MOTOREN = {}
def motor(fr, typ, front, n, reg, name, nr=''):
    """front: Mitte der Abtriebsseite, n: Abtriebsrichtung. Gehaeuse mit Kuehlrippen, Abtriebsflansch."""
    d, l = MASS[typ]; n = nrm(n); f = np.asarray(front, float); r = d/2; alt_ = TEIL[0]; T_('Motor '+name+nr); ANTR[0] = name; STECKER.append(dict(name=name+nr, typ=typ, frame=fr, front=f.tolist(), n=n.tolist(), r=r, l=l, seite=SEITE[0]))
    g = cyl(f-n*l*.5, n, r, l, seg=72, fase=1.6)
    for k in np.linspace(.30, .70, 5): g -= cyl(f-n*l*k, n, r+3, 2.0, seg=72)-cyl(f-n*l*k, n, r-1.6, 4, seg=72)
    K.add(fr, 'servo', 'servo', reg, g); K.add(fr, 'servo', 'servo2', reg, cyl(f+n*.4, n, r*.80, 1.0, seg=64, fase=.3)); K.add(fr, 'servo', 'stahl', reg, cyl(f+n*1.0, n, r*.40, 1.6, seg=48, fase=.4))
    u = nrm(np.cross(n, (0.13, .31, .94))); w = np.cross(n, u)
    K.add(fr, 'servo', 'stahl', reg, union([cyl(f+n*1.0+(u*np.cos(a)+w*np.sin(a))*r*.68, n, 1.5, 1.2, seg=14) for a in np.arange(8)*np.pi/4]))
    MOTOREN.setdefault(name, []).append((typ, fr, SEITE[0])); T_(alt_)
def spule(fr, c, ax, r, reg, w=9., speichen=0, welle=None, mat='blau', loch=0, von=None):
    """Seilscheibe: Rille auf Radius r, Bordscheiben."""
    alt_ = TEIL[0]; T_('Seilscheibe '+(von or ANTR[0]))
    ax = nrm(ax); c = np.asarray(c, float); M = cyl(c, ax, r-.8, w, seg=72)+cyl(c+ax*(w/2-1), ax, r+2.2, 2, seg=72, fase=.5)+cyl(c-ax*(w/2-1), ax, r+2.2, 2, seg=72, fase=.5)
    u = nrm(np.cross(ax, (0.13, .31, .94))); v = np.cross(ax, u)
    for q in range(speichen): a = (q+.5)*2*np.pi/speichen; M -= cyl(c+(u*np.cos(a)+v*np.sin(a))*r*.60, ax, r*.235, w*3, seg=28)
    if loch: M -= cyl(c, ax, loch, w*3, seg=48)
    K.add(fr, 'servo', mat, reg, M)
    if welle: K.add(fr, 'servo', 'stahl', reg, cyl(c, ax, welle, w+2.5, seg=32, fase=.5))
    T_(alt_)
RIEMEN = []
def tangenten(c1, r1, c2, r2, ax):
    """Aeussere Tangenten zweier Kreise in der Ebene senkrecht zu ax -> [(P1, P2, Normale)]*2"""
    c1, c2, ax = np.asarray(c1, float), np.asarray(c2, float), nrm(ax); d = c2-c1; d = d-ax*np.dot(d, ax); L = np.linalg.norm(d); e = d/L; q = np.cross(ax, e); si = (r1-r2)/L; co = np.sqrt(1-si*si)
    return [(c1+r1*(e*si+s*q*co), c2+r2*(e*si+s*q*co), e*si+s*q*co) for s in (1, -1)]
def bogen(c, r, ax, a, b, ueber, n=18):
    """Kreisbogen von Punkt a nach b um c, ueber die Richtung 'ueber'."""
    ax = nrm(ax); u = nrm(a-c); v = np.cross(ax, u); w = np.arctan2(np.dot(b-c, v), np.dot(b-c, u)); m_ = np.arctan2(np.dot(ueber, v), np.dot(ueber, u))
    w = w % (2*np.pi); m_ = m_ % (2*np.pi); w = w if m_ < w else w-2*np.pi
    return [c+r*(u*np.cos(t)+v*np.sin(t)) for t in np.linspace(0, w, n)]
def ringseil(fr, c1, r1, c2, r2, ax, reg, name, gelenk=None, r=1.0):
    """Geschlossenes Seil um Motorspule und Gelenkscheibe: ein Motor zieht beide Richtungen."""
    c1, c2 = np.asarray(c1, float), np.asarray(c2, float); (a1, a2, _), (b1, b2, _) = tangenten(c1, r1, c2, r2, ax); e = nrm(c2-c1)
    P = [a1, a2]+bogen(c2, r2, ax, a2, b2, e)[1:]+[b1]+bogen(c1, r1, ax, b1, a1, -e)[1:]
    K.seile.append(dict(pts=[(fr, p) for p in P], r=r, mat='seil', muskel=name, region=reg)); RIEMEN.append((name, gelenk, r2/r1))
def seil(pts, name, reg, r=.9, mat='seil', glatt=0): K.seile.append(dict(pts=[(f, np.asarray(p, float)) for f, p in pts], r=r, mat=mat, muskel=name, region=reg, glatt=glatt))
def rohr(fr, pts, reg, ra, ri):
    """Durchsichtiges Gleitroehrchen (PTFE) fest im Knochen; das Seil laeuft darin."""
    P = [np.asarray(q, float) for q in pts]; z = lambda r_, k: union([cyl((a+b)/2, b-a, r_, np.linalg.norm(b-a)+(k if len(P) == 2 else 0), seg=14) for a, b in zip(P, P[1:])]+[ball(q, r_, 14) for q in P[1:-1]])
    with als('Gleitröhrchen'): K.add(fr, 'seil', 'rohr', reg, z(ra, 0)-z(ri, 2))
    ROHRE.append((fr, sum(np.linalg.norm(b-a) for a, b in zip(P, P[1:]))))
ROHRE = []
def oese(fr, c, ax, reg, R=5.0, w=5.): spule(fr, c, ax, R-1.2, reg, w=w, welle=1.6, mat='stahl')
def feder(fr, a, b, reg, name, R=6., dr=1.1, wdg=None, haken=10.):
    """Zugfeder aus Stahl zwischen a und b (fest im Frame)."""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b-a); e = (b-a)/L; u = nrm(np.cross(e, (.3, .5, .81))); v = np.cross(e, u); wdg = wdg or int((L-2*haken)/(2.6*dr)); t = np.linspace(0, 1, wdg*12)
    P = [a, a+e*haken*.6]+[a+e*(haken+(L-2*haken)*x)+R*(u*np.cos(2*np.pi*wdg*x)+v*np.sin(2*np.pi*wdg*x)) for x in t]+[b-e*haken*.6, b]
    K.seile.append(dict(pts=[(fr, p) for p in P], r=dr, mat='stahl', muskel=name, region=reg))
def gummi(pts, reg, name, n=3, dicke=3., breit=(3, 9, 3), quer=None):
    i0 = len(K.seile)
    with als('Gummifeder '+{'Aufrichtfeder': 'Rücken'}.get(name, name)): K.gummi(pts, reg, n, dicke, breit, quer)
    for s in K.seile[i0:]: s['muskel'] = name

W = lambda fr, *p: np.array(p, float)-K.frames[fr]['pos']
print('Knochen aus dem Dichtefeld ...', flush=True); GEW = {}
def gewachsen(name, fr, reg, seiten, **k): M = wuchs(name, **k); GEW[name] = (M.volume()*1.27e-6, seiten); bone(fr, reg, M); return M

# =============================================================== BECKEN + TAILLE
T_('Becken')
FREI = [(cyl((-54, 0, 62), X, 32.5, 10)+cyl((-44, 0, 62), X, 19.5, 13)).rotate([0, 0, float(w)]).translate([0, 95, 0]) for w in np.linspace(-32, 24, 15)]      # Freischnitt fuer das drehende Hueftgelenk
gewachsen('becken', 'becken', 'Huefte', 1, minus=union(FREI+[m_.mirror((0, 1, 0)) for m_ in FREI]))
motor('becken', 'RS00', (-20, 0, 75.9), Z, 'Rumpf', 'Rumpf drehen')
T_('Platinen im Becken'); K.add('becken', 'servo', 'schwarz', 'Rumpf', box(22, 84, 30, 2).translate([43., 0., 44.])); K.add('becken', 'servo', 'blau', 'Rumpf', box(2, 60, 3, .6).translate([54.6, 0., 58.])); K.add('becken', 'servo', 'blau', 'Rumpf', union([cyl((27.5, y, 67), X, 3.2, 13, seg=20) for y in (-32, -14, 14, 32)]))      # Abstandshalter
T_('Taillengelenk')
bone('taille', 'Rumpf', union([cyl((0, 0, 4.7), Z, 32, 6.6, seg=72, fase=1.5)]+[hull(cyl((-10, q*22, 6), Z, 15, 8, fase=1), cyl((-10, q*24, 60), Y, 17, 10, seg=48, fase=1.2)) for q in (-1, 1)]))
spule('taille', (-10, 6, 60), Y, 45, 'Rumpf', w=9, speichen=6, von='Rumpf beugen'); pin('taille', 'Rumpf', (-10, 0, 60), Y, 8, 108); [kappe('taille', 'Rumpf', (-10, q*53, 60), Y, 13, 4) for q in (-1, 1)]
# =============================================================== RUMPF
T_('Brustkorb')
KB_ = rohrweg(kn.KANAL_BRUST, 3.1); KB_ = KB_+KB_.mirror((0, 1, 0)); BRUST = gewachsen('rumpf', 'rumpf', 'Rumpf', 1, minus=KB_); R = lambda *p: W('rumpf', *p)
motor('rumpf', 'RS02', (0, -6, 85), Y, 'Rumpf', 'Rumpf beugen'); spule('rumpf', (0, 6, 85), Y, 15, 'Rumpf', w=9); ringseil('rumpf', (0, 6, 85), 15, (0, 6, 0), 45, Y, 'Rumpf', 'Rumpf beugen', 'rumpf_nick')
T_('Akku'); K.add('rumpf', 'servo', 'schwarz', 'Rumpf', box(84, 162, 76, 4).translate([41., 0., 135.])); K.add('rumpf', 'servo', 'blau', 'Rumpf', union([box(3, 120, 4, .8).translate([83., 0., float(z)]) for z in (152, 172, 192)]))
T_('Rechner'); K.add('rumpf', 'servo', 'servo2', 'Rumpf', box(54, 80, 38, 3).translate([40., 0., 227.])); K.add('rumpf', 'servo', 'blau', 'Rumpf', box(40, 60, 2, .5).translate([40., 0., 265.])); K.add('rumpf', 'servo', 'blau', 'Rumpf', union([cyl((x, y, 219.5), Z, 3, 20, seg=20) for x in (21, 59) for y in (-32, 32)]))      # Abstandshalter
for q in (-1, 1): gummi([('rumpf', (-44, q*30, 150)), ('rumpf', (-58, q*26, 70)), ('taille', (-52, q*24, 6))], 'Rumpf', 'Aufrichtfeder', 3, 4.0, (4.4, 9, 4.4), quer=Y)
T_('Taillengelenk'); bone('taille', 'Rumpf', hull(cyl((-24, -26, 6), Z, 9, 8, fase=1), cyl((-24, 26, 6), Z, 9, 8, fase=1), cyl((-54, 0, 6), Y, 5, 56, fase=1)))
# ---------- Wirbelsaeule = Nervenbahn: vier Wirbel tragen je eine Platine, dahinter laeuft das Rueckenmark (Strom + CAN FD) bis ins Becken ----------
for zp in kn.PLATINE_Z:
    B_ = box(17.4, 48, 48, 1.5).translate([-48.2, 0., zp-24.])-box(12.6, 42.4, 42.4, .5).translate([-46.2, 0., zp-21.2])-box(40, 32, 32, .5).translate([-60., 0., zp-16.])-box(30, 60, 12, .5).translate([-46., 0., zp-6.])      # Wirbelbogen, hinten und seitlich offen
    DF = hull(cyl((-55, 0, zp+19), Y, 4, 7, fase=.8), cyl((-55, 0, zp-18), Y, 4, 7, fase=.8), cyl((-71, 0, zp-10), Y, 4, 5, fase=.8))-hull(cyl((-51, 0, zp+13), Y, 3.4, 20), cyl((-51, 0, zp-12), Y, 3.4, 20), cyl((-61, 0, zp-7), Y, 3.4, 20))
    nr_ = kn.PLATINE_Z[::-1].index(zp)+1; T_(f'Wirbel {nr_}'); bone('rumpf', 'Rumpf', B_+DF); T_(f'Platine Wirbel {nr_}')
    K.add('rumpf', 'servo', 'blau', 'Rumpf', box(1.6, 42, 42, .3).translate([-46.6, 0., zp-21.])); K.add('rumpf', 'servo', 'servo', 'Rumpf', union([box(2.2, 11, 11, .3).translate([-48.4, 0., zp-3.])]+[box(3.4, 7, 5, .4).translate([-49., q*13., zp+d]) for q in (-1, 1) for d in (-16., 11.)]))
# ---------- Rippen und Brustbein: leicht, schuetzen Akku, Rechner und Armfedern, tragen spaeter die weiche Huelle. Seitlich flacher als die Aussenhaut, damit der Arm frei haengt ----------
def rippe(q, zb, zm, zf):
    P = [(-33, q*6, zb, 5, 8), (-37, q*24, zb+1, 5, 8)]
    for w in np.radians(np.linspace(152, 9, 13)):
        t = np.degrees(w); z = np.interp(t, [0, 28, 62, 152], [zf, zm+.35*(zf-zm), zm, zb]); a_ = np.interp(z-223, [-190, -90, 40, 160], [70, 88, 98, 84])*np.sqrt(max(.2, 1-(max(abs(z-223)-60, 0)/(118. if z > 223 else 155.))**2))
        P.append((32+a_*.985*np.cos(w), q*124*np.sin(w)**.86*min(1, a_/92), z, 5, 8))
    P.append((np.interp(zf, [206, 232, 262, 292, 322], [125, 128, 128, 122, 112])-1, q*7, zf-1, 5, 8))      # bis ans Brustbein
    return sweep(P, p=2.6, n=4, k=14, ref=(0, 0, 1))
RIPPEN = [(276, 246, 292), (250, 216, 268), (224, 188, 246), (198, 162, 228), (172, 140, 214)]
T_('Rippen und Brustbein'); bone('rumpf', 'Rumpf', union([rippe(q, *r) for q in (-1, 1) for r in RIPPEN]+[sweep([(98, 0, 341, 60, 14), (112, 0, 322, 40, 9), (122, 0, 292, 24, 8), (128, 0, 262, 26, 8), (128, 0, 232, 24, 8), (125, 0, 206, 12, 7)], p=3, n=6, k=28, ref=(1, 0, .2)), hull(box(17, 62, 6, 1.5).translate([97., 0., 344.8]), box(13, 54, 6, 1.5).translate([99., 0., 334.]))]))      # oben die Auflage fuer beide Schluesselbeine
# Rueckenmark und Strom: kabel.py
# Schulterantrieb im Brustkorb, Armfeder mit Schneckenscheibe
SEITE[0] = 'L'; SR = R(*S); B2 = 117.                                                  # B2: Schelle mit Drehlager am Unterarm
ms = SR+[4, 0, -63]; motor('rumpf', 'RS00', (ms[0], 97, ms[2]), Y, 'Schulter', 'Schulter vor'); spule('rumpf', (ms[0], 107, ms[2]), Y, 17, 'Schulter'); ringseil('rumpf', (ms[0], 107, ms[2]), 17, (SR[0], 107, SR[2]), 34, Y, 'Schulter', 'Schulter vor', 'schulter_vor')
T_('Schultergürtel'); gewachsen('schulter', 'rumpf', 'Schulter', 2, minus=BRUST+KB_); T_('Schrauben Schultergürtel')                              # Schluesselbein + Schulterblatt + Schulterdach, verschraubt mit Brustbein, Ruecken und Gelenkpfanne
for a, n in ((( 21, 115, 400), Z), ((39, 115, 400), Z), ((97, 14, 361), Z), ((97, 26, 361), Z), ((-26, 34, 371), Z), ((-62, 60, 293), X), ((-62, 72, 293), X)): K.add('rumpf', 'knochen', 'stahl', 'Schulter', cyl(np.array(a, float)+np.array(n)*(1 if n is Z else -1)*1.2, n, 3.6, 3, seg=6, fase=.4))      # M5-Schrauben
# Armfeder: Stahlfeder vom Akkurahmen zur Schneckenscheibe auf der Spule von 'Schulter vor' (sim/schwerelos.py). Kein Seil laeuft aussen am Arm.
SW = json.load(open(os.path.join(SK2, 'sim', 'schwerelos.json'))); FU, SN = kn.ARMFEDER, kn.SCHNECKE; FL = SW['nw']*SW['d']*1000+16+SW['x0']*1000; OB = SN+[-SW['p0']*1000, 0, 0]; FE = nrm(OB-FU); FO = FU+FE*FL
KON = np.array(SW['kontur']); KON = KON[np.r_[True, np.linalg.norm(np.diff(KON, axis=0), axis=1) > .05]]
def schnecke(plus, dicke): return hull(*[cyl((x, 0, z), Y, max(1.2, plus), dicke, seg=20) for x, z in np.vstack([KON, [[0, 0]]])])
T_('Schneckenscheibe Armfeder')
for M_ in (schnecke(0, 4.4).translate([float(v) for v in SN]), cyl(SN-[0, 2.8, 0], Y, 15.5, 1.6, seg=72, fase=.4), cyl(SN+[0, 2.8, 0], Y, 15.5, 1.6, seg=72, fase=.4)-union([cyl(SN+[9.5*np.cos(w), 2.8, 9.5*np.sin(w)], Y, 2.6, 9, seg=24) for w in np.linspace(0, 2*np.pi, 7)[:-1]])): K.add('rumpf', 'servo', 'blau', 'Schulter', M_)
pin('rumpf', 'Schulter', SN-[0, 2, 0], Y, 2.5, 14); feder('rumpf', FO, FU, 'Schulter', 'Armfeder', R=SW['D']*500, dr=SW['d']*500, wdg=int(SW['nw'])); seil([('rumpf', OB), ('rumpf', FO)], 'Armfeder', 'Schulter'); pin('rumpf', 'Schulter', FU, X, 2.5, 20)
# ---------- Schulter seitlich: Motor sitzt hinter dem Schulterblatt in der Brust. Beide Seile laufen durch die hohle Schulterachse in die Gelenkkugel ----------
MS = np.array(kn.SEIT); RS, RK = 13.5, 27.; CS = MS+[10, 0, 0]; motor('rumpf', 'RS00', MS, X, 'Schulter', 'Schulter seitlich'); spule('rumpf', CS, X, RS, 'Schulter')
T_('Kreuzrollenlager Schulter'); K.add('rumpf', 'knochen', 'stahl', 'Schulter', cyl((SR[0], 119.5, SR[2]), Y, 27.4, 10, seg=72, fase=.6)-cyl((SR[0], 119.5, SR[2]), Y, 15.1, 20, seg=64))      # Kreuzrollenlager 30 x 55 x 10
ROL = np.array([0, -39.5, 9.]); RR = 7.; DR = np.radians(47.5)                          # Rollen hinter der Kugel; Fuehrungsauge um die halbe Schwenkweite verdreht, damit sich die Seile nur +-88 Grad umeinander drehen
yz = lambda r_, w: np.array([0, r_*np.cos(np.radians(w)), r_*np.sin(np.radians(w))])
v_ = -ROL; D_ = np.linalg.norm(v_); TW = np.degrees(np.arctan2(v_[2], v_[1])+np.arcsin((RR+RK)/D_)); K0 = TW+90   # Seilrichtung nach der Rolle, Auflaufwinkel auf der Kugel
def schulterseil():
    G1 = CS+[0, 27.8, 0]; gu = lambda u, y: np.array([CS[0]+2*np.sin(DR)*u, y, CS[2]+2*np.cos(DR)*u]); P = {}
    for u in (1, -1):
        t = [q for q in tangenten(CS, RS, G1, 2., X) if (q[0][2]-CS[2])*u > 0][0][0]; m_ = np.array([1, 1, u]); a0 = [CS+yz(RS, w)*m_ for w in np.linspace(180, np.degrees(np.arctan2((t[2]-CS[2])*u, t[1]-CS[1])), 9)]
        rr = [('s1', (ROL+yz(RR, w))*m_) for w in np.linspace(-90, TW-90, 7)]; kk = [('s1', yz(RK, w)*m_) for w in np.linspace(K0, 38 if u > 0 else 30, 14)]
        P[u] = [('rumpf', q) for q in a0]+[('rumpf', gu(u, 92.)), ('rumpf', gu(u, 101.6)), ('s1', (0, -46., 2.*u))]+rr+kk
    K.seile.append(dict(pts=P[1][::-1]+P[-1][1:], r=1.0, mat='seil', muskel='Schulter seitlich', region='Schulter')); RIEMEN.append(('Schulter seitlich', 'schulter_seit', RK/RS))
    for u in (1, -1): rohr('rumpf', [gu(u, 91.), gu(u, 102.)], 'Schulter', 1.9, 1.2)
schulterseil()
# =============================================================== SCHULTER: s1 = Joch um die Kugel, s2 = Gelenkkugel mit Seilrille + Deltakaefig um den Drehmotor
spule('s1', (0, -78, 0), Y, 34, 'Schulter', speichen=6, loch=11, von='Schulter vor'); T_('Hohlachse Schulter'); K.add('s1', 'knochen', 'stahl', 'Schulter', cyl((0, -65.5, 0), Y, 15, 34, seg=64, fase=.6)-cyl((0, -65.5, 0), Y, 11, 60, seg=48))      # Hohlachse
nabe = cyl((0, -52, 0), Y, 27, 10, seg=72, fase=1.6)-cyl((0, -52, 0), Y, 11, 30, seg=48)-hull(cyl((0, -45, 9), X, 9, 10), cyl((0, -45, -9), X, 9, 10))
joch = [hull(cyl((q*20, -52, 0), Y, 15, 9, fase=1.5), cyl((q*31, -46, 0), nrm((q*.7, -.7, 0)), 14, 8, fase=1.5))+hull(cyl((q*31, -46, 0), nrm((q*.7, -.7, 0)), 14, 8, fase=1.5), cyl((q*38.5, -26, 0), X, 12, 8, fase=1.5))+hull(cyl((q*38.5, -26, 0), X, 12, 8, fase=1.5), cyl((q*38.5, 0, 0), X, 13, 8, fase=1.5)) for q in (-1, 1)]
fen = [hull(cyl((q*38.5, -30, 0), X, 5.5, 30), cyl((q*38.5, -20, 0), X, 5.5, 30)) for q in (-1, 1)]
wange = [hull(cyl((q*5.6, ROL[1], 9), X, 4.6, 3, fase=.6), cyl((q*5.6, ROL[1], -9), X, 4.6, 3, fase=.6), cyl((q*5.6, -48, 12), X, 5, 3, fase=.6), cyl((q*5.6, -48, -12), X, 5, 3, fase=.6)) for q in (-1, 1)]
JOCH = union([nabe]+joch+wange)-cyl((0, -70, 0), Y, 11, 40, seg=48)-union(fen)+rohrweg(kn.KANAL_JOCH[2:6], 5.4)-rohrweg(kn.KANAL_JOCH, 3.1)-ball((0, 0, 0), 32.2, 96); T_('Schulterjoch'); bone('s1', 'Schulter', JOCH); T_('Umlenkrollen Schulter')
for u in (1, -1):
    c_ = ROL*[1, 1, u]; K.add('s1', 'servo', 'stahl', 'Schulter', union([cyl(c_, X, RR-1., 6.4, seg=40)]+[cyl(c_+[q*2.7, 0, 0], X, RR+.7, 1.0, seg=40, fase=.2) for q in (-1, 1)])); pin('s1', 'Schulter', c_, X, 1.8, 14.6)
pin('s1', 'Schulter', (.5, 0, 0), X, 6, 86); kappe('s1', 'Schulter', (43.6, 0, 0), X, 11, 2.6); kappe('s1', 'Schulter', (-42.9, 0, 0), X, 11, 1.2)
keil = hull(*[cyl(yz(q_, w), X, .5, 12, seg=8) for q_, w in ((0, 0), (90, 24), (90, -20), (90, -60), (90, -116))]); rille = cyl((0, 0, 0), X, 40, 4.6, seg=128)-cyl((0, 0, 0), X, RK-1, 20, seg=128)-keil
KUG = ball((0, 0, 0), 31, 112)-rille-cyl((0, 0, 0), X, 6.1, 90)-union([cyl((q*33.5, 0, 0), X, 14, 8, seg=56) for q in (-1, 1)]); T_('Schulterkugel'); bone('s2', 'Schulter', KUG, 'blau'); T_('Deltakäfig')
def deltakaefig(ra=33., ri=29.4, zo=-23.5, zu=-75.):
    """Muskelfaser-Kaefig um den Drehmotor: zwei gegenlaeufige Scharen schraeger Rippen zwischen Teller und Ring."""
    L = [cyl((0, 0, zo+2.0), Z, ra, 5, seg=96, fase=1.2), cyl((0, 0, zu+2.5), Z, ra, 5, seg=96, fase=1.0)-cyl((0, 0, zu+2.5), Z, ri, 20, seg=80)]; rm = (ra+ri)/2
    for d in (1, -1):
        for k in range(6): L.append(sweep([(rm*np.cos(a), rm*np.sin(a), z, 5.2, 5.0) for a, z in zip(np.linspace(0, d*np.radians(75), 9)+k*np.pi/3, np.linspace(zo, zu+3, 9))], p=2.8, n=3, k=16))
    return (union(L)^cyl((0, 0, (zo+zu)/2), Z, ra, 80, seg=96))-cyl((0, 0, zu/2-13), Z, ri, abs(zu)-24.5+1.5, seg=80)
KAE = deltakaefig()-ball((0, 0, 0), 30.6, 96)-rille; bone('s2', 'Schulter', KAE)
motor('s2', 'RS00', (0, 0, -76), ZN, 'Schulter', 'Oberarm drehen')
# =============================================================== OBERARM, ELLBOGEN
T_('Oberarm'); gewachsen('oberarm', 'oberarm', 'Arm', 2); kappe('oberarm', 'Arm', (0, 0, -80.5), Z, 28.4, 3)
motor('oberarm', 'RS00', (0, 23.5, -117), Y, 'Arm', 'Ellbogen'); spule('oberarm', (0, 36, -117), Y, 14, 'Arm', w=8); pin('oberarm', 'Arm', (0, 28, -117), Y, 6, 8); ringseil('oberarm', (0, 36, -117), 14, (0, 36, -305), 28, Y, 'Arm', 'Ellbogen', 'ellbogen')
for s_ in (1, -1): rohr('oberarm', [kn.armseil(s_, kn.ROHR_Z[0]+7), kn.armseil(s_, kn.ROHR_Z[1]-4)], 'Arm', 2.0, 1.3)      # die Ellbogenseile laufen in zwei Knochenroehren
elle = union([cyl((0, 0, 0), Y, 17, 39, fase=2), hull(cyl((0, 0, 0), Y, 14, 34), cyl((0, 0, -17), Z, 24, 5, fase=1))])-union([cyl((0, q*30.3, 0), Y, 17, 20) for q in (-1, 1)]); elle -= rohrweg(kn.KANAL_ELLE, 3.1); T_('Ellbogenteil'); bone('elle', 'Arm', elle); spule('elle', (0, 36, 0), Y, 28, 'Arm', w=8, speichen=5); pin('elle', 'Arm', (0, 0, 0), Y, 5.6, 95)
kappe('elle', 'Arm', (0, -34.5, 0), Y, 12, 5)
# =============================================================== UNTERARM: 8 Servos
T_('Unterarm'); gewachsen('unterarm', 'unterarm', 'Arm', 2); K.add('unterarm', 'knochen', 'blau', 'Arm', cyl((0, 0, -20.6), Z, 21, 1, seg=64)-cyl((0, 0, -20.6), Z, 10.5, 9, seg=48)); HK = 'Hand'
SV = [('Unterarm drehen', 0, 1), ('Handgelenk', 0, -1), ('Handgelenk', 1, 1), ('Daumen beugen', 1, -1), ('Zeigefinger', 2, 1), ('Ring- und Kleinfinger', 2, -1), ('Mittelfinger', 3, 1), ('Daumen gegenueber', 3, -1)]; SP = []
for name, reihe, q in SV: T_('Servo '+name); SP.append(K.servo('unterarm', 'M', (-22, q*16.4, -53-45.4*reihe), X, Z, 'Arm', name, halter=False)); MOTOREN.setdefault(name, []).append(('M', 'unterarm', 'L'))
T_('Servoträger'); bone('unterarm', 'Arm', union([box(4, 57, 182, 1).translate([-24.5, 0., -212.])]+[])-union([slot_ for slot_ in [hull(cyl((-24, y, -60-45*k), X, 5, 20), cyl((-24, y, -80-45*k), X, 5, 20)) for k in range(4) for y in (-16, 16)]]+[hull(cyl((-24, 0, -122), X, 4.5, 20), cyl((-24, 0, -140), X, 4.5, 20))]), 'schwarz')
seil([('unterarm', SP[0]['c']+[0, SP[0]['r'], 0]), ('unterarm', (23, 14, -31)), *[('unterarm', (26*np.cos(a), 26*np.sin(a), -17)) for a in np.linspace(.4, 2*np.pi-.4, 22)], ('unterarm', (23, -2, -31)), ('unterarm', SP[0]['c']+[0, -SP[0]['r'], 0])], 'Unterarm drehen', 'Arm')
for k, q in ((1, -1), (2, 1)):
    for u in (1, -1): seil([('unterarm', SP[k]['c']+[2, u*SP[k]['r'], 0]), ('unterarm', (27+u*1.5, q*22, -120)), ('unterarm', (25+u*1.5, q*20, -203)), ('unterarm', (19.5 if u > 0 else 6.5, q*15, -226)), ('hand', (u*13, q*9, -9))], 'Handgelenk', 'Arm')
YF = {n: y for n, y, *_ in FING}
def finger(i, namen, name):
    for t, f in enumerate(namen):
        L1 = [q for q in FING if q[0] == f][0]; y = YF[f]; s = SP[i]; yo = (t-(len(namen)-1)/2)*3
        sg = np.sign(s['c'][1]); yi = s['c'][1]-sg*s['r']*.8                        # Beugeseil verlaesst die Spule auf der Innenseite und laeuft gerade zum Handgelenk
        x4 = 25. if s['c'][2] > -170 else 22.; y4 = yi+sg*t*3; ya, yh = y*.25+yo*.6, y*.25; w = 22/41.; hin = ('unterarm', (x4+(5-x4)*w, y4+(ya-y4)*w, -226))
        vor = [('unterarm', (24.6, y4, s['c'][2]-26))] if s['c'][2] > -170 else []
        seil([('unterarm', s['c']+[2, -sg*s['r']*.8, 0]), *vor, ('unterarm', (x4, y4, -204)), hin, ('hand', (5, ya, 2)), ('hand', (6, y*.62, -30)), ('hand', (7.6, y*.94, -60)), ('hand', (9.4, y, L1[2]+13)), (f+'a', (8.6, 0, -13)), (f+'a', (6.4, 0, -L1[3]+9)), (f+'b', (6.4, 0, -8)), (f+'b', (5.6, 0, -L1[4]+6)), (f+'c', (5.2, 0, -7))], name, HK, r=.6)
        yb = s['c'][1]+sg*(s['r']*.8-t*2.6); seil([('unterarm', s['c']+[-2, sg*s['r']*.8, 0]), *([('unterarm', (22.4+2, yb, s['c'][2]-26))] if s['c'][2] > -170 else []), ('unterarm', (x4-2.6, yb*.9, -204)), ('unterarm', (-5, y*.32+yo, -228)), ('hand', (-8, y*.25, 2)), ('hand', (-13.5, y*.9, -52)), ('hand', (-12.4, y, L1[2]+13)), (f+'a', (-11.0, 0, -6)), (f+'a', (-8.2, 0, -L1[3]+6)), (f+'b', (-7.6, 0, -6)), (f+'b', (-7, 0, -L1[4]+6)), (f+'c', (-6, 0, -8))], name, HK, r=.6)
finger(4, ['f1'], 'Zeigefinger'); finger(6, ['f2'], 'Mittelfinger'); finger(5, ['f3', 'f4'], 'Ring- und Kleinfinger')
seil([('unterarm', SP[3]['c']+[2, SP[3]['r']*.8, 0]), ('unterarm', (28, -1, -128)), ('unterarm', (28, 0, -204)), ('unterarm', (15, 7.5, -226)), ('hand', (4, 14, 2)), ('da', (6, 0, 2)), ('da', (6.4, 0, -34)), ('db', (6.2, 0, -8)), ('db', (5.6, 0, -26)), ('dc', (5, 0, -8))], 'Daumen beugen', HK, r=.6)
seil([('unterarm', SP[7]['c']+[2, SP[7]['r']*.8, 0]), ('unterarm', (21, -5, -204)), ('unterarm', (14.5, -1.5, -226)), ('hand', (8, 2, 2)), ('hand', (13, -6, -40)), ('da', (4, -8, -20))], 'Daumen gegenueber', HK, r=.6)

# =============================================================== KOPF und HAND: Formen aus SK-1 (dort beschrieben), ohne deren Servos
quelle = open(os.path.join(SK1, 'cad', 'koerper.py'), encoding='utf-8').read(); ab = lambda a, b: quelle[quelle.index(a):quelle.index(b)]
def slot(c, ax, lang, l, w, t): return hull(*[cyl(np.asarray(c, float)+nrm(lang)*s*(l-w)/2, ax, w/2, t, seg=28) for s in (-1, 1)])
_servo, _zug = K.servo, K.zug; K.servo = lambda *a, **k: None; K.zug = lambda *a, **k: None
T_('Kopf')
exec(ab('# =============================================================== KOPF', '# =============================================================== OBERARM'))
SEITE[0] = 'L'; m = None; T_('Hand')
exec(ab('# =============================================================== HAND', '# =============================================================== OBERSCHENKEL'))
K.servo, K.zug = _servo, _zug
# =============================================================== HALS: Saeule mit Kugelgelenk, drei Servos im Brustkorb
SEITE[0] = 'C'; HL = 'Hals'; T_('Hals')
bone('hals', HL, sweep([(0, 0, 4, 26, 26), (2, 0, 26, 19, 20), (4, 0, 60, 18, 20), (6, 0, 100, 30, 34)], p=2.6, n=8), 'schwarz'); K.add('hals', 'knochen', 'stahl', HL, ball((0, 0, 0), 12, 40))
bone('hals', HL, union([cyl((2+z*.035, 0, z), Z, 17, 7, seg=48, fase=1.6) for z in (22, 40, 58, 76)]))
kr = cyl((0, 0, 38), Z, 34, 5, seg=64, fase=1)-cyl((0, 0, 38), Z, 26, 20, seg=64); bone('hals', HL, kr+union([hull(cyl((27*np.cos(a), 27*np.sin(a), 38), Z, 4, 5), cyl((8*np.cos(a), 8*np.sin(a), 38), Z, 4, 5)) for a in np.radians([60, 180, 300])]))
for i, a in enumerate(np.radians([60, 180, 300])):
    b = R(-20, 0, 1392)+np.array([17*np.cos(a), 30*np.sin(a), 0]); b = b+[0, 0, 0]
    T_('Servo Kopf'); s = K.servo('rumpf', 'M', (b[0], b[1], b[2]-22), Z, (0, 1, 0) if abs(np.sin(a)) < .1 else (1, 0, 0), HL, 'Kopf (3 Seile)', halter=False); MOTOREN.setdefault('Kopf (3 Seile)', []).append(('M', 'rumpf', 'C'))
    seil([('rumpf', s['c']+[s['r'], 0, 0]), ('rumpf', R(-20+31*np.cos(a), 31*np.sin(a), 1452)), ('hals', (30*np.cos(a), 30*np.sin(a), 38))], 'Kopf (3 Seile)', HL)

# =============================================================== HUEFTE
SEITE[0] = 'L'; HU = 'Huefte'
motor('becken', 'RS00', (0, 95, 64.5), ZN, HU, 'Huefte drehen')
T_('Hüftgelenk oben'); bone('h1', HU, union([cyl((0, 0, 56), Z, 27, 11, seg=64, fase=1.4), hull(cyl((-8, 0, 56), Z, 25, 11, fase=1.2), box(8, 78, 19, 2).translate([-54., 0., 42.5]))-hull(cyl((-44, 0, 62), X, 18.5, 12.4), cyl((-44, 0, 100), X, 18.5, 12.4), cyl((-44, 0, 0), X, 41, 12.4)),
     hull(cyl((-54, 0, 62), X, 31, 8, fase=1), cyl((-54, 0, 0), X, 24, 8, seg=56, fase=1))-cyl((-54, 0, 62), X, 17, 20)])); kappe('h1', HU, (0, 0, 62.4), Z, 26, 2)
motor('h1', 'RS02', (-59, 0, 62), X, HU, 'Huefte seitlich'); spule('h1', (-44, 0, 62), X, 15, HU, w=9); ringseil('h1', (-44, 0, 62), 15, (-44, 0, 0), 37.5, X, HU, 'Huefte seitlich', 'huefte_seit')
spule('h2', (-44, 0, 0), X, 37.5, HU, speichen=6, von='Huefte seitlich'); pin('h2', HU, (-34, 0, 0), X, 12, 56)
T_('Hüftgelenk unten'); bone('h2', HU, union([cyl((-22, 0, 0), X, 19, 34, seg=56, fase=2), hull(cyl((-14, 6, 0), X, 17, 22, fase=2), cyl((0, 20, 0), Y, 19, 46, seg=56, fase=2))])-cyl((0, -30.2, 0), Y, 45, 33))
spule('h2', (0, -9, 0), Y, 36, HU, speichen=6, von='Huefte vor'); pin('h2', HU, (0, 15, 0), Y, 8.6, 84); kappe('h2', HU, (0, -27, 0), Y, 15, 4); kappe('h2', HU, (0, 57.0, 0), Y, 13, 2)
# =============================================================== OBERSCHENKEL
T_('Oberschenkel'); gewachsen('oberschenkel', 'oberschenkel', 'Bein', 2); BE = 'Bein'; OS = kn.OS; KP = np.array([0, 0, -416.])
motor('oberschenkel', 'RS02', (OS['vor'][0], 3, OS['vor'][1]), YN, BE, 'Huefte vor'); spule('oberschenkel', (OS['vor'][0], -9, OS['vor'][1]), Y, 12, BE); ringseil('oberschenkel', (OS['vor'][0], -9, OS['vor'][1]), 12, (0, -9, 0), 36, Y, BE, 'Huefte vor', 'huefte_vor')
motor('oberschenkel', 'RS02', (OS['knie'][0], 3, OS['knie'][1]), YN, BE, 'Knie'); spule('oberschenkel', (OS['knie'][0], -9, OS['knie'][1]), Y, 15, BE); ringseil('oberschenkel', (OS['knie'][0], -9, OS['knie'][1]), 15, KP+[0, -9, 0], 45, Y, BE, 'Knie', 'knie')
for w in ('w1', 'w2'):
    x, z, _ = OS[w]; y, r = kn.KNIE_ROLLE[w]; motor('oberschenkel', 'RS00', (x, 44.5, z), Y, BE, 'Wade', ' '+w[1]); spule('oberschenkel', (x, kn.SPULE_Y[w], z), Y, 15, BE, w=6.5); pin('oberschenkel', BE, (x, (44.5+kn.SPULE_Y[w])/2, z), Y, 7, kn.SPULE_Y[w]-44.5)
    spule('unterschenkel', (0, y, 0), Y, r, BE, w=6)
pin('oberschenkel', BE, KP+[0, 10, 0], Y, 7.6, 92); [kappe('oberschenkel', BE, KP+[0, y, 0], Y, 15, 4) for y in (-34, 57)]
# =============================================================== UNTERSCHENKEL, KREUZGELENK, FUSS
T_('Unterschenkel'); gewachsen('unterschenkel', 'unterschenkel', BE, 2, minus=cyl((0, -9, 0), Y, 92, 3.2, seg=80)-cyl((0, -9, 0), Y, 43.6, 20, seg=80)); pin('unterschenkel', BE, (0, 0, 0), Y, 7.6, 28); AN = np.array([0, 0, -416.])
FX_, FY_, GZ = kn.FUSS_X, kn.FUSS_Y, kn.FUEHR_Z
for (w, s, a, b), (_, s2, c, d) in zip(kn.wadenseile_oben(), kn.wadenseile_unten()):
    x, z, _ = OS[w]; y, r = kn.KNIE_ROLLE[w]; T = tangenten((x, 0, z), 15, (0, 0, -416), r, Y); t = max(T, key=lambda q: s*q[0][0]); p1, p2 = t[0]+[0, kn.SPULE_Y[w], 0], t[1]+[0, y, 0]; k_ = p2-KP; ang = np.arctan2(k_[2], k_[0])
    ende = 0. if s > 0 else np.pi; ang = ang if s > 0 else ang % (2*np.pi)
    voll = [np.array([r*np.cos(f), y+(u-.5)*2.4, r*np.sin(f)]) for u, f in zip(np.linspace(0, 1, 26), np.linspace(ang, ende-s*2*np.pi, 26))]   # eine volle Umschlingung
    seil([('oberschenkel', p1), ('oberschenkel', p2)], 'Wade', BE, r=1.0); seil([('unterschenkel', p) for p in voll]+[('unterschenkel', d), ('fuss', (d[0], d[1], -4))], 'Wade', BE, r=1.0)
for sx in (1, -1):
    bone('unterschenkel', BE, union([hull(cyl((sx*FX_, sy*FY_, GZ+2), Z, 6, 8, fase=1), cyl((sx*18, sy*20, GZ+4), Z, 8, 10, fase=1))-cyl((sx*FX_, sy*FY_, GZ), Z, 1.8, 30, seg=16) for sy in (1, -1)]))
    with als('Seilanker Fuß'): K.add('fuss', 'servo', 'blau', 'Fuss', union([cyl((sx*FX_, sy*FY_, -5), Z, 5, 9, fase=1) for sy in (1, -1)]))
T_('Kreuzgelenk Knöchel'); K.add('kreuz', 'knochen', 'stahl', 'Fuss', cyl((0, 0, 0), Y, 5, 66, fase=.6)+cyl((0, 0, 0), X, 5, 62, fase=.6)); bone('kreuz', 'Fuss', hull(cyl((0, 0, 0), Y, 10, 30, fase=1.5), cyl((0, 0, 0), X, 10, 30, fase=1.5)), 'blau')
T_('Fuß'); gewachsen('fuss', 'fuss', 'Fuss', 2); [kappe('unterschenkel', BE, AN+[0, q*33.5, 0], Y, 11, 3) for q in (-1, 1)]
def sohle(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; t = np.clip((x+30)/160, 0, 1); d = np.hypot(np.where(x < -30, x+30, np.where(x > 146, x-146, 0)), y)-(33+9*t*t*(3-2*t)); return smax(d, np.abs(z+64.5)-3.4, 1.5)
T_('Sohle'); K.add('fuss', 'knochen', 'gummisohle', 'Fuss', sdf(sohle, (-70, -52, -72), (196, 52, -56), 1.8))

# =============================================================== STROM: Verteiler, Wandler, Not-Aus, Handplatine (Kabel selbst: kabel.py)
def kasten(fr, reg, c, a, b, h, teil, mat='schwarz', quer=False):
    """Elektronikkasten um c mit Deckelrippen."""
    T_(teil); M = box(a, b, h, 2.5).translate([float(c[0]), float(c[1]), c[2]-h/2]); K.add(fr, 'servo', mat, reg, M); u = [box(a*.62, 2.2, 1.6, .4).translate([float(c[0]), float(c[1]+q*b*.2), c[2]+h/2-.6]) for q in (-1, 0, 1)]
    K.add(fr, 'servo', 'blau', reg, union(u))
SEITE[0] = 'C'
for q, n_ in ((-1, 'Stromverteiler'), (1, 'Spannungswandler')):
    kasten('rumpf', 'Rumpf', (40, q*66, 234), 52, 34, 22, n_); K.add('rumpf', 'servo', 'schwarz', 'Rumpf', union([cyl((x, q*76, 221), Z, 3, 8, seg=16) for x in (22, 58)]))
T_('Not-Aus'); K.add('rumpf', 'servo', 'schwarz', 'Rumpf', box(8, 24, 24, 2).translate([-49.6, 0., 376.])); K.add('rumpf', 'servo', 'rot', 'Rumpf', cyl((-56, 0, 388), X, 6, 9, seg=40)+cyl((-62, 0, 388), X, 10.5, 6, seg=56, fase=2))
SEITE[0] = 'L'; T_('Handplatine'); K.add('unterarm', 'servo', 'schwarz', 'Arm', box(30, 9, 50, 1.5).translate([-4., -34., -174.])); K.add('unterarm', 'servo', 'blau', 'Arm', union([box(20, 1.6, 2.2, .4).translate([-4., -38.8, float(z)]) for z in (-160, -150, -140)]))
# ---------- Kabel (kabel.py): Stecker, mitgedruckte Kabelhalter, Rillen im Knochen ----------
KJ = os.path.join(SK2, 'build', 'kabel.json'); KAB = json.load(open(KJ, encoding='utf8')) if os.path.exists(KJ) and not os.environ.get('OHNE_KABEL') else dict(kabel=[], klemmen=[], stecker=[]); KREG = lambda f: next((r for r, L_ in dict(Kopf=('kopf', 'kiefer'), Hals=('hals',), Rumpf=('rumpf', 'taille'), Huefte=('becken', 'h1', 'h2'), Bein=('oberschenkel', 'unterschenkel'), Fuss=('fuss', 'kreuz'), Schulter=('s1', 's2')).items() if f in L_), 'Arm')
def quader(c, u, v, a, b, h):
    """Quader mit Mitte c, Laenge a laengs u, Breite b laengs v, Dicke h quer dazu."""
    u = nrm(u); v = nrm(np.asarray(v, float)-u*np.dot(u, v)); return box(a, b, h, .8).translate([0, 0, -h/2]).transform(np.column_stack([u, v, np.cross(u, v), c]).astype(float))
def halter(q):
    """Oese zum Eindruecken: Ring um das Kabel, Steg zum naechsten Knochenpunkt, Schlitz auf der Gegenseite."""
    p, t, k, r = np.array(q['p']), nrm(q['t']), np.array(q['k']), q['r']; e = k-p; l = np.linalg.norm(e); e = e/l; q_ = nrm(e-t*np.dot(e, t)) if abs(np.dot(e, t)) < .95 else nrm(np.cross(t, (.3, .5, .8)))
    M = cyl(p, t, r+2.0, 6, seg=28, fase=.5)+hull(cyl(p+q_*(r+.9), t, 1.8, 5, seg=16), ball(k+e*1.2, 2.8, 16)); return M-cyl(p, t, r+.25, 30, seg=28)-hull(cyl(p, t, r*.72, 30, seg=16), cyl(p-q_*(r+5), t, r*.95, 30, seg=16))
for q in KAB['klemmen']: SEITE[0] = q['seite']; T_('Kabelhalter'); bone(q['f'], KREG(q['f']), halter(q))
for q in KAB['stecker']:
    c, n, d = (np.array(q[k], float) for k in 'cnd'); t = n if q['w'] == 'n' else np.cross(n, d); SEITE[0] = q['seite']; T_('Motorstecker'); m_ = c+d*(q['r']+4.5); K.add(q['frame'], 'kabel', 'stecker', KREG(q['frame']), quader(m_, t, d, 16.5, 11, 7.5)); K.add(q['frame'], 'kabel', 'schwarz', KREG(q['frame']), quader(c+d*(q['r']+8.6), t, d, 13, 3.4, 5.5))
RIL = {}
for c in KAB['kabel']:
    SEITE[0] = c['seite']; T_('Gerätestecker'); Q = c['pts']; r = c['r']
    for i, j in ((0, 1), (-1, -2)):
        if c['enden'][i]: a, b = np.array(Q[i][1:]), np.array(Q[j][1:]); K.add(Q[i][0], 'kabel', 'stecker' if c['mat'] == 'strom' else 'schwarz', KREG(Q[i][0]), quader(a+nrm(b-a)*2, nrm(b-a), np.cross(nrm(b-a), (.31, .12, .94)), 7, 2*r+4, 2*r+2.6))
    i = 0
    for j in [*c['frei'], len(Q)-1]:                                          # feste Stuecke: Rille im Druckteil, wo das Kabel anliegt
        P_ = [np.array(q[1:]) for q in Q[i:j+1]]; P_ = P_[::2]+([P_[-1]] if len(P_) % 2 == 0 else []); RIL.setdefault((Q[i][0], c['seite']), []).append(rohrweg(P_, r+.45)) if len(P_) > 1 else None; i = j+1
RIL = {k: union(v) for k, v in RIL.items()}
# ---------- Schelle auf dem Ellbogenteil: Gleitlager fuer die Drehung des Unterarms ----------
SCH = cyl((0, 0, -B2), Z, 50, 9, seg=80, fase=1.5)-cyl((0, 0, -B2), Z, 46.8, 30, seg=80)
# Gabel ausserhalb des Oberarms: Nabe auf der Ellbogenachse, je zwei Streben zur Schelle
GAB = union([cyl((0, q*44.6, 0), Y, 10, 5, seg=48, fase=1) for q in (-1, 1)]+[sweep([(q2*2, q*44.6, 0, 7, 5), (q2*9, q*45, -20, 7.5, 5), (q2*15, q*46.6, -56, 7.5, 5), (q2*16.5, q*46.8, -B2, 8, 5)], p=2.8, n=7, k=20, ref=(1, 0, 0)) for q in (-1, 1) for q2 in (-1, 1)])
T_('Ellbogenteil'); bone('elle', 'Arm', union([SCH, GAB]))

# ---------- Seilkanaele: jedes Seil bekommt in Hand, Unterarm, Brust und Ellbogen eine Bohrung (PTFE-Rohr 2 mm aussen) ----------
def kanaele():
    W0 = K.fk({j[0]: j[4] for f in K.frames.values() for j in f['joints']}); I0 = {n: np.linalg.inv(T) for n, T in W0.items()}; C = {}; ap = lambda T, x: T[:3, :3] @ x+T[:3, 3]      # in Ruhehaltung (Daumen steht schraeg)
    for s in K.seile:
        if s['mat'] != 'seil': continue
        w = [ap(W0[p[0]], np.asarray(p[1], float)) for p in s['pts']]
        for (fa, _), (fb, _), a, b in zip(s['pts'], s['pts'][1:], w, w[1:]):
            L = np.linalg.norm(b-a)
            if L < 6: continue
            e = (b-a)/L
            for f in {fa, fb} & {'hand', 'unterarm', 'elle', 'rumpf', 'da', 'oberschenkel'}: C.setdefault((f, s['seite']), []).append(hull(ball(ap(I0[f], a), s['r']+.8, 8), ball(ap(I0[f], b+e*.5), s['r']+.8+(0 if fa == fb else .8), 8)))
    for sd in ('L',): C[('oberarm', sd)] = [cyl((a+b)/2, b-a, 2.2, np.linalg.norm(b-a)+30, seg=20) for a, b in [(kn.armseil(q, kn.ROHR_Z[0]), kn.armseil(q, kn.ROHR_Z[1])) for q in (1, -1)]]
    return {k: union(v) for k, v in C.items()}
def roehrchen():
    """Finger- und Handgelenkseile: PTFE-Rohr 2 mm aussen, ueberall wo das Seil laenger als 12 mm im selben Knochen laeuft."""
    for s in list(K.seile):
        if s['mat'] != 'seil' or s['region'] not in ('Hand',) and s['muskel'] != 'Handgelenk': continue
        i = 0; P = s['pts']
        while i < len(P):
            j = i
            while j+1 < len(P) and P[j+1][0] == P[i][0]: j += 1
            Q = [np.asarray(q[1], float) for q in P[i:j+1]]
            if P[i][0] in ('unterarm', 'hand') and len(Q) > 1:
                if P[i][0] == 'unterarm' and i == 0: d = Q[1]-Q[0]; Q[0] = Q[0]+d*min(.45, 16/np.linalg.norm(d))      # erst hinter der Servospule
                if sum(np.linalg.norm(b-a) for a, b in zip(Q, Q[1:])) > 12: rohr(P[i][0], Q, s['region'], s['r']+.42, s['r']+.12)
            i = j+1
roehrchen()
CK = kanaele(); KK_ = rohrweg(kn.KANAL_KOPF[1:], 2.4)                              # Kamerakabel im Schaedel
for (fr_, layer, mat, regs), Ms in K.parts.items():
    if layer == 'knochen' and mat in ('knochen', 'schwarz') and not regs.endswith('Kabelhalter'):
        for (f_, sd), R_ in RIL.items():
            if f_ == fr_: Ms[:] = [(M-R_)-R_.mirror((0, 1, 0)) if sd == 'L' and regs.split('|')[1] == 'C' else M-R_ for M in Ms]
    if layer == 'knochen' and mat in ('knochen', 'schwarz'):
        for sd in ('L', 'C'):
            if (fr_, sd) in CK: Ms[:] = [M-CK[fr_, sd] for M in Ms]
            if fr_ == 'kopf' and sd == 'C': Ms[:] = [M-KK_ for M in Ms]
            if fr_ == 'rumpf' and sd == 'L': Ms[:] = [M-CK['rumpf', 'L'].mirror((0, 1, 0)) if regs.split('|')[1] == 'C' else M for M in Ms]
# ---------- Kontrollen gegen den Plan ----------
soll = plan2.zaehle(); ist = {}
for L in MOTOREN.values():
    for t, _, sd in L: ist[t] = ist.get(t, 0)+(2 if sd == 'L' else 1)
print('Motoren Plan/Modell:', 'stimmt' if dict(soll) == ist else (dict(soll), ist), sum(ist.values()))
for name, g, u in RIEMEN: n = plan2.ANTRIEB[g][2]; print(f'  Ringseil {name:18s} Uebersetzung {u:.2f}  Plan {n:.2f}  {"ok" if abs(u-n) < .02*n else "<<<"}')
print('Knochen gewachsen (kg je Stueck):', {k: round(v[0], 3) for k, v in GEW.items()}, 'zusammen', round(sum(a*b for a, b in GEW.values()), 2), 'kg')
# ---------- Export ----------
arr, teile, vol = {}, [], {}
for i, ((fr, layer, mat, regs), Ms) in enumerate(K.parts.items()):
    reg, seite, teil = regs.split('|'); V, F, o = [], [], 0
    for M in Ms:
        v, f = tri(M); V.append(v); F.append(f+o); o += len(v)
        if layer == 'knochen' and mat in ('knochen', 'schwarz', 'blau'): vol[fr] = vol.get(fr, 0)+M.volume()/1000
    arr[f'v{i}'], arr[f'f{i}'] = np.vstack(V).astype(np.float32), np.vstack(F).astype(np.int32); teile.append(dict(i=i, frame=fr, layer=layer, mat=mat, region=reg, seite=seite, teil=teil, nf=int(len(arr[f'f{i}']))))
ZIEL = os.path.join(SK2, 'build', 'modell_roh' if os.environ.get('OHNE_KABEL') else 'modell'); np.savez_compressed(ZIEL+'.npz', **arr)
fr = {n: dict(parent=f['parent'], off=list(map(float, f['pos']-(K.frames[f['parent']]['pos'] if f['parent'] else 0))), joints=[[j[0], list(map(float, j[1])), j[2], j[3], j[4]] for j in f['joints']]) for n, f in K.frames.items()}
seile = [dict(pts=[[p[0], *[round(float(q), 2) for q in p[1]]] for p in s['pts']], r=s['r'], mat=s['mat'], muskel=s['muskel'], region=s['region'], seite=s['seite'], glatt=s.get('glatt', 0)) for s in K.seile]
json.dump(dict(frames=fr, stecker=STECKER, kabel=KAB['kabel'], klemmen=len(KAB['klemmen']), teile=teile, seile=seile, volumen_cm3={k: round(v, 1) for k, v in vol.items()}, motoren={k: [[t, f, s] for t, f, s in v] for k, v in MOTOREN.items()}, gewachsen={k: [round(a, 4), b] for k, (a, b) in GEW.items()}, riemen=RIEMEN, rohre_m=round(sum(q[1] for q in ROHRE)/1000, 2)), open(ZIEL+'.json', 'w', encoding='utf-8'), ensure_ascii=False)
print('Gleitroehrchen je Seite:', len(ROHRE), 'Stueck,', round(sum(q[1] for q in ROHRE)/1000, 2), 'm'); print('Dreiecke', sum(t['nf'] for t in teile), 'Teile', len(teile), 'Seile', len(seile)); print('Volumen cm3 je Frame:', {k: round(v) for k, v in vol.items()})
