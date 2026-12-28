"""SK-1: ganzer Koerper in Lebensgroesse (1,70 m), Konzeptmodell mit echter Kinematik.

Koordinaten Neutralstellung mm: x vorn, y links, z oben, Boden z=0. Linke Seite wird gebaut, rechts gespiegelt.
python -I -X utf8 cad/koerper.py   -> build/modell.npz + build/modell.json
"""
import os, sys, json
HIER = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HIER)
sys.path[:0] = [HIER, os.path.join(ROOT, 'sim')]
import numpy as np
from geo import *
import plan

K = Koerper()
SEITE = ['C']
_add = K.add
K.add = lambda fr, layer, mat, reg, M: _add(fr, layer, mat, reg+'|'+SEITE[0], M)
class _L(list):
    def append(s, d): d['seite'] = SEITE[0]; list.append(s, d)
K.seile = _L()
Y = (0, 1, 0); YN = (0, -1, 0); X = (1, 0, 0); XN = (-1, 0, 0); Z = (0, 0, 1)

# ---------- Frames: (name, achse, min, max, neutral) ----------
K.frame('becken', None, (0, 0, 900))
K.frame('rumpf', 'becken', (-22, 0, 1085), [('rumpf_nick', Y, -10, 25, 0), ('rumpf_roll', X, -15, 15, 0), ('rumpf_dreh', Z, -30, 30, 0)])
K.frame('kopf', 'rumpf', (-16, 0, 1500), [('kopf_dreh', Z, -60, 60, 0), ('kopf_nick', Y, -30, 35, 0), ('kopf_roll', X, -25, 25, 0)])
K.frame('kiefer', 'kopf', (-2, 0, 1572), [('kiefer', Y, 0, 18, 2)])
K.frame('oberarm', 'rumpf', (-5, 190, 1388), [('schulter_vor', YN, -45, 150, 0), ('schulter_seit', X, 0, 130, 6), ('schulter_dreh', Z, -70, 70, 0)])
K.frame('elle', 'oberarm', (-5, 190, 1072), [('ellbogen', YN, 0, 125, 12)])
K.frame('unterarm', 'elle', (-5, 190, 1072), [('unterarm_dreh', Z, -170, 5, -78)])
K.frame('hand', 'unterarm', (-5, 190, 824), [('hand_nick', YN, -60, 70, 0), ('hand_seit', X, -25, 30, 0)])
FING = [('f1', 30, -93, 43, 26, 23, 'Zeige'), ('f2', 10, -97, 48, 30, 24, 'Mittel'), ('f3', -10, -93, 45, 28, 24, 'Ring'), ('f4', -29, -84, 35, 21, 21, 'Klein')]
for n, y, z, a, b, c, _ in FING:
    y0, z0 = 190+y, 824+z
    K.frame(n+'a', 'hand', (-5, y0, z0), [(n+'_spreiz', X, -18, 18, {'f1': 5, 'f2': 1, 'f3': -4, 'f4': -10}[n]), (n+'_grund', YN, -15, 90, 8)])
    K.frame(n+'b', n+'a', (-5, y0, z0-a), [(n+'_mitte', YN, 0, 100, 12)])
    K.frame(n+'c', n+'b', (-5, y0, z0-a-b), [(n+'_mitte', YN, 0, 60, 8)])
D0 = np.array([4, 190+27, 824-26.])
K.frame('da', 'hand', D0, [('daumen_ab', X, 10, 70, 44), ('daumen_opp', YN, 0, 60, 22), ('daumen_rolle', Z, -80, -80, -62), ('daumen_grund', YN, -10, 50, 6)])
K.frame('db', 'da', D0+[0, 0, -44], [('daumen_mitte', YN, 0, 60, 10)])
K.frame('dc', 'db', D0+[0, 0, -78], [('daumen_spitze', YN, 0, 80, 12)])
K.frame('oberschenkel', 'becken', (0, 85, 900), [('huefte_vor', YN, -20, 95, 0), ('huefte_seit', X, -10, 35, 2), ('huefte_dreh', Z, -30, 40, 6)])
K.frame('unterschenkel', 'oberschenkel', (0, 85, 484), [('knie', Y, 0, 110, 4)])
K.frame('fuss', 'unterschenkel', (0, 85, 66), [('fuss_nick', Y, -25, 40, -4), ('fuss_seit', X, -15, 15, -2)])

def bone(fr, reg, M, mat='knochen'): K.add(fr, 'knochen', mat, reg, M)
def pin(fr, reg, c, ax, r, l): K.add(fr, 'knochen', 'stahl', reg, cyl(c, ax, r, l, seg=28, fase=min(.4, r*.2)))
def kappe(fr, reg, c, ax, r, l): K.add(fr, 'knochen', 'blau', reg, cyl(c, ax, r, l, seg=40, fase=min(1.0, l*.3)))
def slot(c, ax, lang, l, w, t):
    """Langloch-Schneider: Richtung ax, lange Achse lang."""
    q = nrm(np.cross(nrm(ax), nrm(lang)))
    a = [cyl(np.asarray(c, float)+nrm(lang)*s*(l-w)/2, ax, w/2, t, seg=28) for s in (-1, 1)]
    return hull(*a)

# =============================================================== BECKEN
def becken_sdf(P):
    Q = P.copy(); Q[..., 1] = np.abs(Q[..., 1])
    x, y, z = Q[..., 0], Q[..., 1], Q[..., 2]
    # Darmbeinschaufel: gebogene Platte
    w = np.abs(ell(Q, (6, 20, 20), (118, 108, 112)))-4.5
    w = smax(w, -(y-50+.18*(x+20)), 5)
    w = smax(w, rbox(Q, (-10, 90, 78), (74, 90, 52), 34), 6)
    for c, r in (((-52, 0, 82), 11), ((38, 0, 86), 10)):
        w = smax(w, -(np.hypot(x-c[0], z-c[2])-r), 2)
    # Pfanne + Pfeiler
    d = smin(w, sph(Q, (3, 88, -2), 37), 14)
    d = smin(d, cap(Q, (-6, 88, 12), (-50, 62, 62), 13, 12), 14)
    d = smin(d, cap(Q, (12, 82, 6), (52, 16, -22), 10, 9), 9)            # Schambein
    d = smin(d, cap(Q, (52, 16, -22), (50, -4, -24), 10, 10), 5)
    d = smin(d, cap(Q, (-10, 80, -14), (-26, 54, -62), 12, 11), 9)        # Sitzbein
    d = smin(d, cap(Q, (-26, 54, -62), (44, 16, -34), 7.5, 7.5), 7)
    # Kreuzbein
    s = smax(rbox(Q, (-50, 0, 58), (15, 52, 50), 12), (y-20-.36*(z-4)), 8)
    s = smax(s, -(np.hypot(y-17, (z-70)*.8)-6), 2); s = smax(s, -(np.hypot(y-14, (z-42)*.8)-5), 2)
    d = smin(d, s, 10)
    d = smax(d, -sph(Q, (6, 92, -4), 26.5), 1)
    return d
bone('becken', 'Huefte', sdf(becken_sdf, (-90, -150, -90), (100, 150, 145), 2.0))

SEITE[0] = 'L'
def m(fr, typ, base, n, lng, reg, mus, **k): return K.servo(fr, typ, base, n, lng, reg, mus, **k)
for y in (42, 72):
    s = m('becken', 'M', (-79, y, 62+(y-42)*.35), (-1, .12, .05), Z, 'Huefte', 'Gesaess gross')
    K.zug(s, [('@oberschenkel', (0, 0, 0), 46), ('oberschenkel', (-15, 36, -95+(y-42)*.4))], 4, 9)
s = m('becken', 'M', (6, 62, 74), (1, -.05, 0), Z, 'Huefte', 'Hueftbeuger')
K.zug(s, [('becken', (59, 72, 16)), ('oberschenkel', (18, 22, -62))], 4, 6, rollen=(0,))
for x in (-34, -5):
    s = m('becken', 'M', (x, 132, 76), (0, 1, .1), Z, 'Huefte', 'Gesaess mittel')
    K.zug(s, [('oberschenkel', (-6+(x+20)*.3, 62, -18))], 4, 7)
s = m('becken', 'M', (52, 44, -12), (1, .25, 0), (0, .75, .35), 'Huefte', 'Adduktoren')
K.zug(s, [('oberschenkel', (6, 6, -225))], 5, 34)
s = m('becken', 'M', (-52, 46, -8), (-1, 0, 0), Y, 'Huefte', 'Hueftdreher')
K.zug(s, [('oberschenkel', (-24, 52, -30))], 3, 5)
for i in range(9):                                                        # Hueftkapsel
    a = i/9*2*np.pi; e1, e2 = np.array([1, 0, 0]), nrm(np.cross(nrm((-.05, .85, -.5)), (1, 0, 0)))
    K.band([('becken', np.array([2, 100, -10])+31*(np.cos(a)*e1+np.sin(a)*e2)), ('oberschenkel', np.array([-2, 36, -20])+19*(np.cos(a+.35)*e1+np.sin(a+.35)*e2))], 'Huefte', 2.0)
SEITE[0] = 'C'

# =============================================================== WIRBELSAEULE
SP = catmull(np.array([(-40, 992), (-22, 1040), (-20, 1090), (-36, 1160), (-60, 1240), (-68, 1310), (-58, 1380), (-40, 1435), (-22, 1480), (-14, 1515), (-10, 1548)], float), 20)
SPl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(SP, axis=0), axis=1))]
def sp_at(t):
    u = t*SPl[-1]; p = np.array([np.interp(u, SPl, SP[:, i]) for i in (0, 1)])
    q = np.array([np.interp(min(u+3, SPl[-1]), SPl, SP[:, i]) for i in (0, 1)])-np.array([np.interp(max(u-3, 0), SPl, SP[:, i]) for i in (0, 1)])
    return p, nrm((q[0], 0, q[1]))
groesse = [1.0]*5+list(np.linspace(.92, .66, 12))+list(np.linspace(.52, .46, 7))
g = np.array(groesse); tz = (np.cumsum(g)-g/2)/g.sum()
WIRBEL = []
for i, (t, s) in enumerate(zip(tz, groesse)):
    p, ax = sp_at(t); w = np.array([p[0], 0, p[1]]); h = SPl[-1]*s/g.sum()
    fr = 'becken' if w[2] < 1075 else 'rumpf' if w[2] < 1492 else 'kopf'
    reg = 'Rumpf' if i < 17 else 'Hals'
    f = K.loc(fr, w); vor = nrm(np.cross((0, 1, 0), ax)); WIRBEL.append((fr, w, ax, s, vor))
    B, Dp = 52*s if i < 5 else 46*s+2, 40*s if i < 5 else 38*s+1
    body = [cyl(f+ax*q*h*.33, ax, 1, .1) for q in ()]
    koer = sweep([(*(f-ax*h*.37), Dp, B), (*(f-ax*h*.2), Dp*.86, B*.86), (*(f+ax*h*.2), Dp*.86, B*.86), (*(f+ax*h*.37), Dp, B)], p=2.6, n=5)
    dorn = sweep([(*(f-vor*Dp*.35), 9*s+3, h*.55), (*(f-vor*(Dp*.5+12*s+4)-ax*h*.12), 7*s+3, h*.5), (*(f-vor*(Dp*.5+26*s+4)-ax*h*.38), 6*s+2.5, h*.42)], ref=tuple(ax), p=3.2, n=5, k=24)
    quer = hull(*[cyl(f-vor*Dp*.42+np.array([0, q*B*.35, 0]), Y, h*.23, 4, seg=24) for q in (-1, 1)])
    quer += union([hull(cyl(f-vor*Dp*.42+np.array([0, q*B*.4, 0]), Y, h*.22, 3, seg=24), cyl(f-vor*(Dp*.42+7*s)+np.array([0, q*(B*.5+14*s), 0]), Y, h*.13, 2, seg=24)) for q in (-1, 1)])
    bone(fr, reg, union([koer, dorn, quer]))
    if i < 23:
        K.add(fr, 'gummi', 'gummi', reg, sweep([(*(f+ax*h*.36), Dp*.9, B*.9), (*(f+ax*h*.5), Dp*.98, B*.98), (*(f+ax*h*.64), Dp*.9, B*.9)], p=2.4, n=4))

# =============================================================== BRUSTKORB
SEITE[0] = 'L'
rs = [.56, .76, .89, .97, 1.01, 1.03, 1.03, 1.01, .98, .93]
RIPPE_VORN = []
for i, s in enumerate(rs):
    fr, w, ax, gs, vor = WIRBEL[16-i]
    cx = w[0]+88*s-4; zv = w[2]; drop = 34+6.2*i
    ende = 166 if i < 7 else (152, 138, 124)[i-7]
    pts = []
    for th in np.linspace(9, ende, 11):
        a = np.radians(th); q = (1-np.cos(a))/2
        pts.append((cx-86*s*np.cos(a)*(1 if th < 90 else .98), 133*s*np.sin(a)**.92, zv-drop*q**1.15+5*np.sin(a), 6.0, 12.5-1.5*q))
    P = np.array(pts); P[:, :3] -= K.frames['rumpf']['pos']
    bone('rumpf', 'Rumpf', sweep(P, p=3.4, n=4, k=20, ref=(.12, 0, 1)))
    RIPPE_VORN.append(P[-1, :3]+K.frames['rumpf']['pos'])
# Knorpelbogen (Rippen 8-10 an 7)
kb = [RIPPE_VORN[9], RIPPE_VORN[8], RIPPE_VORN[7], RIPPE_VORN[6]+[0, -2, -4]]
bone('rumpf', 'Rumpf', sweep([(*K.loc('rumpf', p), 6, 10) for p in kb], p=3, n=6, k=20, ref=(.6, .5, .4)), 'blau')
SEITE[0] = 'C'
st = [K.loc('rumpf', (RIPPE_VORN[k][0]+2, 0, RIPPE_VORN[k][2]+dz)) for k, dz in ((0, 22), (0, 0), (2, 0), (4, 0), (6, -4))]
stern = sweep([(*st[0], 9, 40), (*st[1], 10, 54), (*st[2], 10, 34), (*st[3], 10, 40), (*st[4], 8, 26)], p=3.6, n=8, ref=Y)
for k in (1, 2, 3): stern -= slot((st[k]+st[k+1])/2, X, Z, 26, 8, 60)
bone('rumpf', 'Rumpf', stern)
# Innenrahmen fuer die Servos im Brustkorb
R = lambda x, y, z: K.loc('rumpf', (x, y, z))
for z in (1376, 1318, 1260):
    bone('rumpf', 'Schulter', box(8, 176 if z > 1300 else 150, 9, 1.5).translate(list(map(float, R(8, 0, z-4.5)))), 'schwarz')
for y in (-80, 80):
    bone('rumpf', 'Schulter', box(8, 9, 126, 1.5).translate(list(map(float, R(8, y, 1255)))), 'schwarz')
bone('rumpf', 'Schulter', hull(cyl(R(8, 0, 1318), X, 13, 8), cyl(R(-44, 0, 1318), X, 13, 8)), 'schwarz')

SEITE[0] = 'L'
# Schluesselbein
bone('rumpf', 'Schulter', sweep([(*R(RIPPE_VORN[0][0]+2, 24, RIPPE_VORN[0][2]+16), 13, 14), (*R(46, 70, 1424), 10, 11), (*R(18, 118, 1434), 10, 11), (*R(-10, 168, 1430), 12, 16)], p=2.8, n=9, ref=Z))
# Schulterblatt
def skap(P):
    p = P-np.array([-74, 118, 1345.]); th = np.radians(26)
    u = p[..., 1]*np.cos(th)-p[..., 0]*-np.sin(th)*-1; v = p[..., 2]
    u = p[..., 1]*np.cos(th)+p[..., 0]*np.sin(th); n = -p[..., 1]*np.sin(th)+p[..., 0]*np.cos(th)
    def seg(a, b):
        e = np.array(b, float)-a; return ((u-a[0])*e[1]-(v-a[1])*e[0])/np.linalg.norm(e)
    A, B, C = (-44, 62), (48, 44), (-14, -92)
    tri2 = smax(smax(-seg(np.array(A), B), -seg(np.array(B), C), 10), -seg(np.array(C), A), 10)
    d = smax(np.abs(n)-3.6, tri2, 2)
    d = smax(d, -(np.hypot(u+8, (v+34)*.62)-12), 2)
    d = smin(d, smax(np.abs(n+5)-7, np.maximum(np.abs(v-34-.12*u)-4.5, np.abs(u)-44), 3), 5)
    d = smin(d, cap(P, (-62, 156, 1392), (-34, 184, 1428), 8, 8), 8)       # Akromion
    d = smin(d, cap(P, (-34, 184, 1426), (-4, 196, 1430), 8, 8), 7); d = smin(d, cap(P, (-4, 196, 1430), (22, 172, 1424), 8, 7), 6)
    d = smin(d, cap(P, (-52, 152, 1376), (-22, 160, 1388), 11, 13), 9)      # Pfannenhals
    d = smin(d, smax(sph(P, (-5, 190, 1388), 33), (P[..., 1]-170)+.25*(P[..., 0]+5), 3), 6)
    d = smin(d, cap(P, (-34, 150, 1398), (14, 156, 1404), 7, 6), 6)         # Rabenschnabel
    d = smax(d, -sph(P, (-5, 190, 1388), 27), .8)
    return d
bone('rumpf', 'Schulter', sdf(skap, (-140, 50, 1235), (35, 225, 1450), 1.8).translate(list(map(float, -K.frames['rumpf']['pos']))))

def rm(typ, w, n, lng, reg, mus, **k): return K.servo('rumpf', typ, R(*w), n, lng, reg, mus, **k)
# vorn im Brustkorb
s = rm('M', (16, 62, 1347), X, Z, 'Schulter', 'Deltamuskel (3 Koepfe)')
K.zug(s, [('rumpf', R(22, 178, 1428)), ('@oberarm', (0, 0, 0), 34), ('oberarm', (15, 13, -118))], 5, 9, rollen=(0,))
s = rm('M', (16, 62, 1289), X, Z, 'Schulter', 'Brustmuskel')
K.zug(s, [('oberarm', (18, 2, -78))], 7, 26)
s = rm('M', (16, 30, 1289), X, (0, 0, -1), 'Schulter', 'Deltamuskel (3 Koepfe)')
K.zug(s, [('rumpf', R(-4, 204, 1438)), ('@oberarm', (0, 0, 0), 34), ('oberarm', (2, 18, -122))], 5, 10, rollen=(0,))
s = rm('M', (16, 30, 1347), X, Z, 'Hals', 'Kopfwender vorn')
K.zug(s, [('rumpf', R(44, 24, 1412)), ('kopf', K.loc('kopf', (-14, 54, 1560)))], 4, 5, rollen=(0,))
# hinten am Schulterblatt
for y, z, zi in ((92, 1322, -14), (120, 1326, -34)):
    s = rm('M', (-84-(-y+118)*.42*-1*-1, y, z), (-.9, .42, 0), Z, 'Schulter', 'Rotatoren')
    K.zug(s, [('oberarm', (-24, 10, zi))], 4, 7)
s = rm('M', (-104, 62, 1262), (-1, .15, 0), Z, 'Schulter', 'Breiter Rueckenmuskel')
K.zug(s, [('oberarm', (-14, -12, -92))], 7, 24)
s = rm('M', (-90, 40, 1322), (-1, 0, 0), Z, 'Schulter', 'Deltamuskel (3 Koepfe)')
K.zug(s, [('rumpf', R(-36, 184, 1430)), ('@oberarm', (0, 0, 0), 34), ('oberarm', (-12, 18, -116))], 5, 9, rollen=(0,))
s = rm('M', (-84, 42, 1376), (-1, 0, .1), Z, 'Schulter', 'Trapez')
K.zug(s, [('rumpf', R(-46, 150, 1424))], 5, 16)
s = rm('M', (-70, 17, 1424), (-1, 0, .2), Z, 'Hals', 'Nackenstrecker')
K.zug(s, [('kopf', K.loc('kopf', (-74, 20, 1566)))], 5, 9)
# Ruecken unten
for y in (20, 50):
    s = m('becken', 'M', (-62, y, 128), (-1, 0, .1), Z, 'Rumpf', 'Rueckenstrecker')
    K.zug(s, [('rumpf', R(-82, y+4, 1215))], 5, 8)
s = rm('M', (30, 20, 1172), (1, 0, 0), (0, 0, -1), 'Rumpf', 'Bauch gerade')
K.zug(s, [('becken', (60, 16, -12))], 5, 8)
s = rm('M', (34, 66, 1158), (.8, .6, 0), (0, 0, -1), 'Rumpf', 'Bauch schraeg')
K.zug(s, [('becken', (54, -90, 62))], 7, 20)
bone('rumpf', 'Rumpf', hull(cyl(R(26, 0, 1172), X, 9, 8), cyl(R(26, 34, 1172), X, 9, 8)), 'schwarz')
bone('rumpf', 'Rumpf', hull(cyl(R(26, 30, 1172), X, 9, 8), cyl(R(32, 66, 1160), (.8, .6, 0), 9, 8)), 'schwarz')
SEITE[0] = 'C'
bone('rumpf', 'Rumpf', hull(cyl(R(26, 0, 1172), X, 11, 8), cyl(R(-18, 0, 1165), X, 11, 8)), 'schwarz')
SEITE[0] = 'L'
bone('rumpf', 'Rumpf', hull(cyl(R(30, 66, 1168), (.8, .6, 0), 7, 7), ball(R(*(RIPPE_VORN[8]-[0, 0, 0])), 5, 20)), 'schwarz')

# =============================================================== KOPF
SEITE[0] = 'C'
Kp = K.frames['kopf']['pos']
def schaedel(P):
    Q = P+Kp; Q[..., 1] = np.abs(Q[..., 1]); x, y, z = Q[..., 0], Q[..., 1], Q[..., 2]
    d = ell(Q, (-8, 0, 1628), (92, 71, 74))
    d = smin(d, ell(Q, (36, 0, 1606), (52, 52, 58)), 20)                    # Gesicht
    d = smin(d, cap(Q, (66, 34, 1590), (2, 65, 1592), 7.5, 6), 10)          # Jochbogen
    d = smin(d, rbox(Q, (60, 0, 1566), (22, 25, 18), 12), 14)               # Oberkiefer
    d = smin(d, cap(Q, (82, 0, 1634), (68, 41, 1639), 7.5, 6), 12)          # Brauen
    d = smax(d, -(z-1552-.10*(60-x)), 5)
    d = smax(d, -rbox(Q, (92, 29, 1613), (34, 18.5, 14.5), 11), 4)          # Augenhoehlen, eckig
    d = smax(d, -smax(cap(Q, (100, 0, 1602), (92, 0, 1583), 7, 11), -(y-1.4), 1), 2)
    d = smax(d, -rbox(Q, (22, 80, 1622), (24, 14, 20), 11), 5)              # Schlaefe
    d = smax(d, -(np.maximum(np.abs(np.hypot(x+16, z-1604)-62)-1.4, 36-y)), 1.0)       # Trennfuge Deckel
    d = smax(d, -(np.maximum(np.abs(y)-1.2, 1650-z)), .8)                     # Mittelfuge
    d = smax(d, -ell(Q, (-12, 0, 1628), (80, 60, 63)), .5)
    d = smax(d, -cap(Q, (-14, 0, 1540), (-14, 0, 1582), 20), 2)
    return d
bone('kopf', 'Kopf', sdf(schaedel, (-104, -86, 34), (115, 86, 210), 1.4))
def kief(P):
    Q = P+K.frames['kiefer']['pos']; Q[..., 1] = np.abs(Q[..., 1]); x, y, z = Q[..., 0], Q[..., 1], Q[..., 2]
    d = cap(Q, (0, 59, 1578), (8, 53, 1538), 8, 9)
    d = smin(d, cap(Q, (8, 53, 1538), (74, 20, 1528), 9, 9.5), 8)
    d = smin(d, cap(Q, (74, 20, 1528), (82, -3, 1527), 9.5, 10.5), 6)
    d = smin(d, rbox(Q, (80, 0, 1521), (10, 14, 10), 6), 9)
    d = smax(d, np.where(x > 24, z-1545.5-.10*(60-x), -40), 1.2)
    return d
bone('kiefer', 'Kopf', sdf(kief, (-16, -76, -82), (102, 76, 22), 1.4))
bone('kopf', 'Kopf', sweep([(*(np.array([44, -27, 1550])-Kp), 5, 9), (*(np.array([72, -17, 1549])-Kp), 5, 9), (*(np.array([80, 0, 1548])-Kp), 5, 9), (*(np.array([72, 17, 1549])-Kp), 5, 9), (*(np.array([44, 27, 1550])-Kp), 5, 9)], p=4, n=6, k=20, ref=Z), 'schwarz')
SEITE[0] = 'L'
A = np.array([60, 29, 1613.])-Kp
K.add('kopf', 'knochen', 'schwarz', 'Kopf', place(box(37, 29, 16, 4), A-[8, 0, 0], X, Y))
K.add('kopf', 'knochen', 'servo2', 'Kopf', cyl(A+[10, 0, 0], X, 11.5, 9, seg=48, fase=1.5))
K.add('kopf', 'knochen', 'augering', 'Kopf', cyl(A+[14.6, 0, 0], X, 8.6, 1.6, seg=48)-cyl(A+[14.6, 0, 0], X, 7.3, 4, seg=48))
K.add('kopf', 'knochen', 'linse', 'Kopf', ball(A+[10.8, 0, 0], 7.0))
kappe('kopf', 'Kopf', np.array([-2, 68, 1572])-Kp, Y, 13, 9)
pin('kopf', 'Kopf', np.array([-2, 72, 1572])-Kp, Y, 4, 6)
SEITE[0] = 'C'
s = K.servo('kopf', 'S', np.array([-34, 0, 1552])-Kp, X, Y, 'Kopf', 'Kiefer'); K.zug(s, [('kiefer', (56, 0, -44))], 2, 3)
for y in (-13, 13):
    s = K.servo('kopf', 'S', np.array([4, y, 1640])-Kp, X, Z, 'Kopf', 'Augen'); K.zug(s, [('kopf', np.array([50, y*2.2, 1613])-Kp)], 2, 2)

# =============================================================== OBERARM
SEITE[0] = 'L'
hum = union([ball((0, 0, 0), 25.5), sweep([(0, -2, -2, 34, 34), (2, 6, -26, 36, 38), (2, 5, -70, 26, 27), (1, 3, -150, 23, 24), (2, 0, -230, 24, 30), (0, 0, -280, 24, 48), (0, 0, -300, 22, 56)], p=2.9, n=9)])
hum += union([hull(cyl((0, q*25, -316), Y, 15.5, 9, fase=1.5), cyl((0, q*22, -286), Y, 11, 9, fase=1.5)) for q in (-1, 1)])
for z in (-80, -232): hum -= slot((0, 3, z), Y, Z, 46, 9, 90)
bone('oberarm', 'Oberarm', hum)
pin('oberarm', 'Oberarm', (0, 0, -316), Y, 4, 66); [kappe('oberarm', 'Oberarm', (0, q*31, -316), Y, 11, 5) for q in (-1, 1)]
for y in (-14, 17):
    s = m('oberarm', 'M', (17, y, -148), X, Z, 'Oberarm', 'Bizeps + Brachialis')
    K.zug(s, [('elle', (22, y*.4, -44))], 4, 5)
s = m('oberarm', 'M', (-15, 2, -118), XN, Z, 'Oberarm', 'Trizeps')
K.zug(s, [('oberarm', (-29, 0, -262)), ('@elle', (0, 0, 0), 25, (-1, 0, 0)), ('elle', (-19, 0, -21))], 5, 8, rollen=(0,))
s = m('oberarm', 'M', (-15, 2, -180), XN, Z, 'Oberarm', 'Unterarmdreher')
K.zug(s, [('elle', (-20, 27, -10)), ('unterarm', (-4, 33, -40))], 2, 2)
for i in range(8):                                                         # Schulterkapsel
    a = i/8*2*np.pi+.2
    K.band([('rumpf', R(-5+24*np.cos(a), 176, 1388+24*np.sin(a))), ('oberarm', (20*np.cos(a), 12+4*np.sin(a), 20*np.sin(a)-14))], 'Schulter', 1.8)

# =============================================================== UNTERARM
elle = union([cyl((0, 0, 0), Y, 17, 39, fase=2), hull(cyl((0, 0, 0), Y, 14, 34), cyl((0, 0, -20), Z, 21, 5, fase=1)), cyl((0, 0, 0), Y, 23, 17, fase=2)])
bone('elle', 'Unterarm', elle)
kappe('elle', 'Unterarm', (0, 0, -24.2), Z, 27, 4); pin('elle', 'Unterarm', (0, 0, -27.4), Z, 24, 2.4)
U = 'Unterarm'
ulna = sweep([(0, -22, -31, 22, 14), (0, -31, -52, 15, 11), (0, -34, -105, 13, 10), (0, -33, -150, 13, 10), (0, -26, -200, 14, 12), (0, -17, -232, 18, 14)], p=3.2, n=8)
radi = sweep([(0, 22, -31, 22, 14), (0, 31, -52, 15, 11), (2, 36, -100, 13, 11), (2, 34, -150, 14, 11), (0, 25, -200, 16, 13), (0, 15, -232, 20, 15)], p=3.2, n=8)
bone('unterarm', U, union([ulna, radi, cyl((0, 0, -31), Z, 28, 5, fase=1)]))
pl = box(7, 62, 126, 1.2).translate([0., 0., -157.])
for z in (-48,): pl -= slot((0, 0, z), X, Y, 30, 9, 40)
bone('unterarm', U, pl, 'schwarz')
pl2 = m3.Manifold.cylinder(4.5, 31, 31, 56, True).scale([.86, 1.0, 1]).translate([0., 0., -174.])
pl2 -= m3.Manifold.cylinder(20, 8, 8, 32, True).translate([0., 0., -174.])
loch = [(14, -21+6*i) for i in range(8)]+[(-14, -17.5+7*i) for i in range(6)]
for x, y in loch: pl2 -= m3.Manifold.cylinder(20, 1.5, 1.5, 14, True).translate([float(x), float(y), -174.])
bone('unterarm', U, pl2)
for q in (-1, 1):
    bone('unterarm', U, hull(cyl((0, q*17, -248), Y, 8, 6, fase=1), cyl((0, q*17, -230), Y, 10, 9, fase=1)))
    kappe('unterarm', U, (0, q*21, -248), Y, 7, 3)
s = m('unterarm', 'M', (4, 0, -59), X, Z, U, 'Handgelenk'); K.zug(s, [('unterarm', (20, 0, -174)), ('hand', (15, 0, -10))], 2, 3, r=.9)
s = m('unterarm', 'M', (-4, 0, -59), XN, Z, U, 'Handgelenk'); K.zug(s, [('unterarm', (-20, 0, -174)), ('hand', (-15, 0, -10))], 2, 3, r=.9)
ROW = lambda i: -95-17.2*i
vorn = []
for i in range(4):
    for q in (-1, 1): vorn.append(((4, q*13, ROW(i)), (0, q*(1 if i % 2 else -1), 0)))
hint = []
for i in range(3):
    for q in (-1, 1): hint.append(((-4, q*13, ROW(i)), (0, q*(1 if i % 2 else -1), 0)))
FX = {'f1': 30, 'f2': 10, 'f3': -10, 'f4': -29}
# vorn: aussen Grundgelenk, innen Spitze, Zuordnung nach y sortiert -> keine Kreuzung am Leitring
vs = sorted(range(8), key=lambda k: vorn[k][0][1]*100+vorn[k][0][2]*.01)
for idx, k in enumerate(vs):
    base, lng = vorn[k]; f = ['f4', 'f4', 'f3', 'f3', 'f2', 'f2', 'f1', 'f1'][idx]; spitze = idx % 2
    s = K.servo('unterarm', 'S', base, X, lng, U, 'Finger Mittel + Spitze' if spitze else 'Finger Grundgelenk', halter=False)
    lx, ly = loch[idx]; y = FX[f]; L1 = [q for q in FING if q[0] == f][0]
    w = [('unterarm', (lx, ly, -174)), ('hand', (1.5, y*.12, 4)), ('hand', (0, y*.9+(1.5 if spitze else -1.5), -52))]
    if spitze: w += [(f+'a', (0, 0, 2)), (f+'a', (6.0, 0, -L1[3]+9)), (f+'b', (6.0, 0, -8)), (f+'b', (5.4, 0, -L1[4]+6)), (f+'c', (5.2, 0, -7))]
    else: w[-1] = ('hand', (6, y*.9-1.5, -52)); w += [('hand', (9.4, y, L1[2]+13)), (f+'a', (9.0, 0, -13)), (f+'a', (7.0, 0, -17))]
    K.zug(s, w, 2, .8, r=.5)
hs = sorted(range(6), key=lambda k: hint[k][0][1]*100+hint[k][0][2]*.01)
for idx, k in enumerate(hs):
    base, lng = hint[k]; lx, ly = loch[8+idx]
    f = ['f4', 'f3', 'f2', 'f1', 'd', 'd'][idx]
    if f == 'd':
        s = K.servo('unterarm', 'S', base, XN, lng, U, 'Daumenspitze + Daumenbeuger', halter=False)
        w = [('unterarm', (lx, ly, -174)), ('hand', (-1.5, 3, 4)), ('da', (0, 0, 0))] + ([('da', (6, 0, -34)), ('db', (6, 0, -8)), ('db', (5.5, 0, -26)), ('dc', (5, 0, -8))] if idx == 5 else [('da', (7, 0, -16))])
    else:
        s = K.servo('unterarm', 'S', base, XN, lng, U, 'Finger spreizen', halter=False); y = FX[f]
        w = [('unterarm', (lx, ly, -174)), ('hand', (-1.5, y*.12, 4)), ('hand', (-3, y*.85, -50)), (f+'a', (-3, 0, 4))]
    K.zug(s, w, 2, 5 if f != 'd' else .8, r=.5)

# =============================================================== HAND
Hn = 'Hand'
pin('hand', Hn, (0, 0, 0), Y, 3, 40); pin('hand', Hn, (0, 0, 0), X, 3, 26)
bone('hand', Hn, union([hull(cyl((q*10, 0, 0), X, 7.5, 5, fase=1), cyl((q*8, 0, -13), X, 13, 7, fase=1)) for q in (-1, 1)]))
palm = sweep([(0, 0, -11, 25, 42), (0, 1, -22, 27, 54), (1, 2, -48, 28, 74), (0, 1, -70, 26, 82), (-1, .5, -84, 20, 80)], p=3.6, n=9, k=48)
for _, y, z, *_r in FING: palm -= cyl((0, y, z), Y, 12.5, 19.6, seg=40)
palm -= hull(cyl((3, 28, -26), (0, .8, -.5), 11, 26), cyl((12, 34, -34), (0, .8, -.5), 11, 26))
fen = box(30, 33, 58, 3).translate([18., -2., -72.]); palm -= fen                       # Fenster Handteller
for _, y, z, *_r in FING: palm -= slot((-14, y*.86, -56), X, (0, y*.12, -30), 34, 5.2, 16)
palm -= sweep([(0, 0, -5, 12, 26), (0, 1, -48, 14, 50), (0, .5, -78, 9, 66)], p=3, n=6)
bone('hand', Hn, palm)
for z in (-33, -57):
    s = K.servo('hand', 'S', (7, -18, z), Y, (0, 0, 1 if z > -40 else -1), Hn, 'Daumensattel', halter=False)
    K.zug(s, [('da', (4 if z > -40 else -4, 0, -13))], 2, 2, r=.5)
bone('hand', Hn, box(3.5, 40, 58, 1).translate([-2.2, -2., -73.]), 'schwarz')

def glied(fr, L_, w, dpt, ende, reg=Hn):
    r = w*.43
    B = sweep([(0, 0, -7, dpt*.92, w*.92), (.2, 0, -L_*.4, dpt*.86, w*.9), (.2, 0, -L_+(8 if not ende else 9), dpt*.84, w*.9)], p=3.0, n=6, k=36)
    if ende:
        B = hull(B.trim_by_plane((0, 0, -1), L_*.3), ball((.4, 0, -L_+w*.42), w*.44)) + B
    zunge = hull(cyl((0, 0, 0), Y, r, w*.42, fase=.6), cyl((0, 0, -9), Y, r*.95, w*.42, fase=.6))
    B += zunge
    if not ende:
        B -= hull(cyl((0, 0, -L_), Y, r+1, w*.48), cyl((0, 0, -L_-9), Y, r+1, w*.48))
        B += union([hull(cyl((0, q*w*.365, -L_), Y, r, w*.2, fase=.8), cyl((0, q*w*.365, -L_+11), Y, r*.95, w*.2, fase=.8)) for q in (-1, 1)])
        B -= slot((0, 0, -L_*.48), X, Z, L_*.40, w*.32, 40)
        B -= slot((-.5, 0, -L_*.46), Y, Z, L_*.34, dpt*.28, 40)
        pin(fr, reg, (0, 0, -L_), Y, 1.6, w*.98)
        for q in (-1, 1): kappe(fr, reg, (0, q*w*.475, -L_), Y, r*.62, 1.6)
    else:
        pad = hull(ball((1.6, 0, -L_+w*.46), w*.42, 40), ball((1.9, 0, -L_*.52), w*.36, 40)).trim_by_plane((1, 0, 0), 2.4)
        K.add(fr, 'knochen', 'blau', reg, pad)
    bone(fr, reg, B)
for n, y, z, a, b, c, _ in FING:
    w = 17.2 if n != 'f4' else 15.4
    K.add(n+'a', 'knochen', 'blau', Hn, cyl((0, 0, 0), Y, 8.6, w*.98, fase=1.4)); pin(n+'a', Hn, (0, 0, 0), Y, 2.4, w+2)
    glied(n+'a', a, w, 17.5, False); glied(n+'b', b, w*.94, 16, False); glied(n+'c', c+3, w*.9, 14.5, True)
K.add('da', 'knochen', 'blau', Hn, cyl((0, 0, 0), Y, 10.5, 20, fase=1.6)); pin('da', Hn, (0, 0, 0), Y, 3, 23)
glied('da', 44, 20, 20, False); glied('db', 34, 18.5, 18, False); glied('dc', 32, 18, 16.5, True)

# =============================================================== OBERSCHENKEL
O = 'Oberschenkel'
fem = union([ball((6, 7, -4), 25.5), sweep([(4, 6, -4, 34, 34), (0, 30, -16, 27, 32), (-4, 50, -26, 34, 30)], p=2.6, n=8, ref=X),
             hull(ball((-6, 52, -14), 14), ball((-5, 49, -44), 14)),
             sweep([(-4, 48, -22, 34, 32), (0, 44, -60, 35, 33), (6, 33, -130, 30, 30), (9, 21, -215, 29, 29), (6, 10, -300, 33, 35), (0, 2, -360, 44, 58), (-4, 0, -396, 48, 74)], p=2.8, n=10)])
fem += union([hull(cyl((-5, q*24, -416), Y, 27, 25, fase=3), cyl((0, q*22, -388), Y, 20, 24, fase=3)) for q in (-1, 1)])
fem -= hull(cyl((-36, 0, -430), Y, 14, 20), cyl((-12, 0, -440), Y, 14, 20)); fem -= cyl((30, 0, -404), Z, 11, 70)
for z, y in ((-100, 38), (-178, 26), (-262, 15), (-326, 6)): fem -= slot((4, y, z), Y, (.02, .12, 1), 52, 11, 120)
bone('oberschenkel', O, fem)
pin('oberschenkel', O, (0, 0, -416), Y, 6, 88); [kappe('oberschenkel', O, (-3, q*38, -416), Y, 17, 5) for q in (-1, 1)]
for z in (-196, -252):
    for q in (-1, 1):
        yb = 23+(-(z+196))*-.14
        s = m('oberschenkel', 'M', (25-abs(z+196)*.02, yb+q*15.5, z), (1, q*.12, .02), Z, O, 'Quadrizeps (4 Koepfe)')
        K.zug(s, [('oberschenkel', (42, q*9, -372)), ('unterschenkel', (46, q*7, 14))], 4, 5)
s = m('oberschenkel', 'M', (-9, 22, -212), XN, Z, O, 'Beinbeuger')
K.zug(s, [('oberschenkel', (-40, 6, -380)), ('unterschenkel', (-26, 6, -52))], 6, 20, rollen=(0,))
bone('oberschenkel', O, box(10, 62, 118, 2).translate([17., 21., -283.]), 'schwarz')

# =============================================================== UNTERSCHENKEL
US = 'Unterschenkel'
tib = union([sweep([(-2, 0, -15, 50, 80), (0, 0, -34, 44, 66), (6, -3, -70, 36, 38), (8, -5, -150, 28, 27), (6, -5, -260, 26, 26), (2, -4, -350, 30, 32), (0, -4, -390, 38, 44)], p=2.8, n=10),
             hull(ball((24, 0, -50), 9), ball((14, 0, -86), 9), ball((12, 0, -36), 11))])
tib += hull(cyl((0, -27, -416), Y, 13, 9, fase=2), cyl((0, -22, -380), Y, 13, 9, fase=2))
for z in (-120, -200, -290): tib -= slot((7, -4, z), Y, Z, 56, 9, 90)
fib = sweep([(-12, 36, -38, 18, 17), (-14, 37, -80, 12, 12), (-12, 33, -200, 11, 11), (-6, 28, -330, 12, 11), (0, 27, -394, 18, 11), (0, 27, -418, 24, 10)], p=2.8, n=9)
bone('unterschenkel', US, union([tib, fib]))
pat = hull(ball((44, 0, 16), 11), ball((42, 13, 20), 7), ball((42, -13, 20), 7), ball((43, 0, 2), 7)); pat -= cyl((60, 0, 10), Z, 7, 60)
K.add('unterschenkel', 'knochen', 'blau', US, pat)
for q in (-1, 1):
    K.band([('unterschenkel', (46, q*5, 2)), ('unterschenkel', (26, q*4, -56))], US, 2.6)       # Kniescheibenband
    K.band([('oberschenkel', (-3, q*44, -410)), ('unterschenkel', (-4, q*41, -42))], O, 2.6)    # Seitenbaender
    K.band([('oberschenkel', (-3, q*42, -402)), ('unterschenkel', (6, q*38, -44))], O, 2.0)
pin('unterschenkel', US, (0, 2, -418), Y, 5, 66); [kappe('unterschenkel', US, (0, q*32+1, -418), Y, 12, 5) for q in (-1, 1)]
for z in (-98, -154):
    for q in (-1, 1):
        s = m('unterschenkel', 'M', (-14, 6+q*15.5, z), (-1, q*.14, 0), Z, US, 'Wade')
        K.zug(s, [('unterschenkel', (-48, 3+q*4, -310)), ('fuss', (-60, q*5, -24))], 4, 5)
bone('unterschenkel', US, box(10, 60, 112, 2).translate([-10., 6., -182.]), 'schwarz')
s = m('unterschenkel', 'M', (23, 8, -176), (.8, .6, 0), Z, US, 'Schienbeinmuskel')
K.zug(s, [('unterschenkel', (30, -2, -384)), ('fuss', (50, -14, -20))], 4, 4, rollen=(0,))
s = m('unterschenkel', 'M', (-4, 40, -150), (0, 1, 0), Z, US, 'Wadenbeinmuskel')
K.zug(s, [('unterschenkel', (-16, 36, -410)), ('fuss', (38, 32, -40))], 3, 3, rollen=(0,))
K.add('unterschenkel', 'servo', 'stahl', US, cyl((-48, 3, -310), Y, 4, 18, fase=.6))

# =============================================================== FUSS
Fu = 'Fuss'
fu = [cyl((0, 0, 0), Y, 19, 40, fase=2.5), hull(cyl((0, 0, -4), Y, 16, 40, fase=3), cyl((4, 0, -24), Y, 14, 44, fase=3)),
      sweep([(4, 0, -22, 30, 44), (-22, 0, -34, 34, 38), (-46, 0, -40, 34, 36), (-62, 0, -40, 22, 28)], p=2.8, n=8, ref=Y), hull(ball((-52, 0, -26), 10), ball((-54, 0, -42), 14)),
      sweep([(0, 0, -20, 34, 44), (28, 0, -28, 30, 58), (54, 1, -36, 24, 66)], p=3, n=8, ref=Y)]
bone('fuss', Fu, union(fu))
ZEH = [(-26, 122, 13, 34), (-9, 128, 9.5, 27), (6, 124, 9, 24), (20, 116, 8.5, 21), (33, 104, 8.5, 18)]
for i, (y, xe, w, lz) in enumerate(ZEH):
    ys = y*.72+1
    bone('fuss', Fu, sweep([(46, ys, -34, 15, w+2), (74, (ys+y)/2, -44, 12.5, w), (xe-8, y, -53, 12.5, w+1), (xe, y, -54, 13, w+2)], p=2.8, n=7, k=24, ref=Y))
    kappe('fuss', Fu, (xe+4, y*1.02, -54), Y, 6.4, w+2)
    yo = y*1.02+(3 if i == 0 else 0)
    bone('fuss', Fu, sweep([(xe+9, y*1.02, -54.5, 11, w+1), (xe+9+lz*.6, yo, -56, 10, w+1), (xe+9+lz, yo, -57, 7, w-1)], p=2.6, n=6, k=24, ref=Y))
def sohle(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    t = np.clip((x+46)/150, 0, 1); d = np.hypot(np.where(x < -46, x+46, np.where(x > 104, x-104, 0)), y-1.5*t)-(25+17*t*t*(3-2*t))
    return smax(d, np.abs(z+61.5)-4.4, 1.5)
K.add('fuss', 'knochen', 'gummisohle', Fu, sdf(sohle, (-90, -60, -72), (175, 60, -52), 1.6))

# =============================================================== GUMMISEILE (tragen das Gewicht, Servos bewegen)
SEITE[0] = 'L'
for a in (-55, -18, 18, 55):                                               # Deltamuskel ueber der Schulterkappe
    c, d = np.sin(np.radians(a)), np.cos(np.radians(a))
    K.gummi([('rumpf', R(-6+26*c, 186+10*d, 1434-3*abs(c))), ('oberarm', (30*c, 6+29*d, -6)), ('oberarm', (24*c+2, 8+23*d, -62)), ('oberarm', (8*c+2, 8+10*d, -128))], 'Schulter', 2, 2.6, (2.6, 5, 2.6), quer=(d, -c, 0))
K.gummi([('oberschenkel', (6, 60, -66)), ('oberschenkel', (34, 60, -190)), ('oberschenkel', (44, 32, -330)), ('unterschenkel', (42, 15, 20))], O, 4, 3.0, (4, 10, 7, 3), quer=(.8, -.6, 0))
K.gummi([('oberschenkel', (22, 20, -110)), ('oberschenkel', (38, -18, -240)), ('oberschenkel', (44, -22, -345)), ('unterschenkel', (42, -15, 18))], O, 4, 3.0, (3, 9, 8, 3), quer=(.75, .66, 0))
for y0, y1, y2 in ((-6, -22, -26), (12, 52, 32)):                          # Beinbeuger
    K.gummi([('becken', (-34, 58+y0*.6, -58)), ('oberschenkel', (-46, y1, -190)), ('oberschenkel', (-50, y1*.8, -330)), ('unterschenkel', (-22, y2, -58))], O, 4, 3.0, (3, 10, 8, 3), quer=(.5, .86, 0))
for q, yb in ((-1, -34), (1, 46)):                                         # Zwillingswade
    K.gummi([('oberschenkel', (-28, q*17, -384)), ('unterschenkel', (-42, yb, -70)), ('unterschenkel', (-50, yb*.92, -160)), ('unterschenkel', (-47, q*12+3, -285)), ('fuss', (-60, q*12, -22))], US, 4, 3.0, (3, 9, 10, 4, 2.6), quer=(.8, -q*.6, 0))
K.gummi([('becken', (-62, 62, 34)), ('becken', (-56, 98, 6)), ('oberschenkel', (-22, 50, -62))], 'Huefte', 5, 3.0, (14, 13, 9), quer=(.2, .3, -1))
K.gummi([('kopf', K.loc('kopf', (-66, 30, 1572))), ('rumpf', R(-62, 44, 1490)), ('rumpf', R(-52, 120, 1430))], 'Hals', 3, 2.4, (4, 6, 9), quer=(.7, .3, .4))
K.gummi([('oberarm', (-24, 12, -40)), ('oberarm', (-27, 36, -150)), ('oberarm', (-30, 16, -262)), ('oberarm', (-27, 9, -316)), ('elle', (-19, 8, -22))], 'Oberarm', 3, 2.6, (3, 6, 3), quer=(.7, .7, 0))
K.gummi([('oberarm', (-22, 2, -40)), ('oberarm', (-24, -30, -150)), ('oberarm', (-30, -14, -262)), ('oberarm', (-27, -9, -316)), ('elle', (-19, -8, -22))], 'Oberarm', 3, 2.6, (3, 6, 3), quer=(.7, -.7, 0))

# ---------- Kontrolle gegen den Muskelplan ----------
soll = {a[1]: a[4]*(1 if a[7] == 1 else 1) for a in plan.MUSKELN}
ist = K.muskel_n
fehl = {k: (v, ist.get(k, 0)) for k, v in soll.items() if ist.get(k, 0) != v}
print('Muskelplan gegen CAD:', 'stimmt' if not fehl else fehl)

# ---------- Export ----------
os.makedirs(os.path.join(ROOT, 'build'), exist_ok=True)
arr, teile, vol = {}, [], {}
for i, ((fr, layer, mat, regs), Ms) in enumerate(K.parts.items()):
    reg, seite = regs.split('|')
    V, F, o = [], [], 0
    for M in Ms:
        v, f = tri(M); V.append(v); F.append(f+o); o += len(v)
        if layer == 'knochen' and mat in ('knochen', 'schwarz', 'blau'):
            key = (reg, mat); vol[key] = vol.get(key, 0)+M.volume()/1000*(2 if seite == 'L' else 1)
    arr[f'v{i}'], arr[f'f{i}'] = np.vstack(V).astype(np.float32), np.vstack(F).astype(np.int32)
    teile.append(dict(i=i, frame=fr, layer=layer, mat=mat, region=reg, seite=seite, nf=int(len(arr[f'f{i}']))))
np.savez_compressed(os.path.join(ROOT, 'build', 'modell.npz'), **arr)
fr = {n: dict(parent=f['parent'], off=list(map(float, f['pos']-(K.frames[f['parent']]['pos'] if f['parent'] else 0))),
              joints=[[j[0], list(map(float, j[1])), j[2], j[3], j[4]] for j in f['joints']]) for n, f in K.frames.items()}
seile = [dict(pts=[[p[0], *[round(float(q), 2) for q in p[1]], *p[2:]] for p in s['pts']], r=s['r'], mat=s['mat'], muskel=s['muskel'], region=s['region'], seite=s['seite'], glatt=s.get('glatt', 0)) for s in K.seile]
json.dump(dict(frames=fr, teile=teile, seile=seile, volumen_cm3={f'{a}/{b}': round(v) for (a, b), v in sorted(vol.items())}),
          open(os.path.join(ROOT, 'build', 'modell.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('Dreiecke', sum(t['nf'] for t in teile), 'Teile', len(teile), 'Seile', len(seile))
print({f'{a}/{b}': round(v) for (a, b), v in sorted(vol.items())})
