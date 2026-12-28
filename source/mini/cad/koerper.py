"""SK-2 Mini: der ganze Koerper in 90 cm, eigene Knochen, Motoren in echter Groesse. Koordinaten je Frame lokal in mm, Neutralstellung, linke Seite; rechts gespiegelt.
python -X utf8 koerper.py   -> build/modell.npz + build/modell.json      OHNE_KABEL=1: ohne Kabel (Grundlage fuer kabel.py)      OHNE_KNOCHEN=1: nur Motoren und Gelenke"""
import os, sys, json
HIER = os.path.dirname(os.path.abspath(__file__)); MINI = os.path.dirname(HIER); SK = os.path.dirname(MINI); os.environ['KOERPER'] = MINI; GROSS = os.path.join(SK, 'sk2', 'cad'); sys.path[:0] = [HIER, GROSS]
import numpy as np
from bau import *
import knochen as kn
from masse import *
q2 = open(os.path.join(GROSS, 'koerper2.py'), encoding='utf-8').read(); ab2 = lambda a, b: q2[q2.index(a):q2.index(b)]
exec(ab2('Y, YN, X, XN, Z, ZN', 'H, KN, FU, S, EL, HG')); exec(ab2('# ---------- Bausteine ----------', "print('Knochen aus dem Dichtefeld"))      # Achsen, Namen, Stifte, Seile, Rohre: dieselben Bausteine wie beim Grossen
SR = .6                                                                        # Seil 1,2 mm
FRN.update(oberarm='Oberarm', elle='Ellbogen')
# ---------- Frames: Gelenknamen und Achsen wie beim Grossen (Handgelenk und Kopfneigen entfallen) ----------
K.frame('becken', None, HUEFTE*[1, 0, 1]); K.frame('taille', 'becken', TAILLE, [('rumpf_dreh', Z, -35, 35, 0)]); K.frame('rumpf', 'taille', LENDE, [('rumpf_nick', Y, -15, 45, 0)])
K.frame('hals', 'rumpf', NACKEN, [('kopf_dreh', Z, -60, 60, 0)]); K.frame('kopf', 'hals', KOPFNICK, [('kopf_nick', Y, -25, 30, 0)]); K.frame('kiefer', 'kopf', KOPFNICK, [('kiefer', Y, 0, 0, 0)])
K.frame('h1', 'becken', HUEFTE, [('huefte_dreh', Z, -30, 22, 0)]); K.frame('h2', 'h1', HUEFTE, [('huefte_seit', X, -15, 35, 0)]); K.frame('oberschenkel', 'h2', HUEFTE, [('huefte_vor', YN, -25, 95, 0)])
K.frame('unterschenkel', 'oberschenkel', KNIE, [('knie', Y, 0, kn.KNIE_MAX, 0)]); K.frame('kreuz', 'unterschenkel', KNOECHEL, [('fuss_nick', YN, -40, 30, 0)]); K.frame('fuss', 'kreuz', KNOECHEL, [('fuss_seit', X, -15, 15, 0)])
K.frame('s1', 'rumpf', SCHULTER, [('schulter_vor', YN, -40, 135, 0)]); K.frame('s2', 's1', SCHULTER, [('schulter_seit', X, 0, 90, 7)]); K.frame('oberarm', 's2', SCHULTER, [('schulter_dreh', Z, -70, 70, 0)])
K.frame('elle', 'oberarm', ELLBOGEN, [('ellbogen', YN, 0, 100, 14)]); K.frame('unterarm', 'elle', ELLBOGEN, [('unterarm_dreh', Z, -170, 5, -78)]); K.frame('hand', 'unterarm', HANDGELENK)
FING = [('f1', 14.5, -46, 25, 25, 'Zeige'), ('f2', 0, -48, 28, 27, 'Mittel'), ('f3', -14.5, -46, 24, 24, 'Ring')]; D0 = A(5, 19, -19)
for n, y, z, a, b, _ in FING:
    q = HANDGELENK+[0, y, z]; K.frame(n+'a', 'hand', q, [(n+'_spreiz', X, -18, 18, {'f1': 6, 'f2': 0, 'f3': -6}[n]), (n+'_grund', YN, -5, 85, 12)]); K.frame(n+'b', n+'a', q-[0, 0, a], [(n+'_mitte', YN, 0, 90, 16)])
K.frame('da', 'hand', HANDGELENK+D0, [('daumen_ab', X, 10, 70, 46), ('daumen_opp', YN, 0, 60, 26), ('daumen_rolle', Z, -80, -80, -62), ('daumen_grund', YN, -10, 50, 6)]); K.frame('db', 'da', HANDGELENK+D0-[0, 0, 26], [('daumen_mitte', YN, 0, 60, 14)])
W = lambda fr, *p: np.array(p, float)-K.frames[fr]['pos']

# ---------- Bausteine des Kleinen ----------
MASS.clear(); MASS.update(E05=(2*RM, LM))
def spule(fr, c, ax, r, reg, w=6., speichen=0, welle=None, mat='blau', loch=0, von=None):
    """Seilscheibe: Rille auf Radius r, Bordscheiben."""
    alt_ = TEIL[0]; T_('Seilscheibe '+(von or ANTR[0])); ax = nrm(ax); c = np.asarray(c, float); M = cyl(c, ax, r-.5, w, seg=72)+cyl(c+ax*(w/2-.8), ax, r+1.8, 1.6, seg=72, fase=.4)+cyl(c-ax*(w/2-.8), ax, r+1.8, 1.6, seg=72, fase=.4)
    u = nrm(np.cross(ax, (.13, .31, .94))); v = np.cross(ax, u)
    for q in range(speichen): a = (q+.5)*2*np.pi/speichen; M -= cyl(c+(u*np.cos(a)+v*np.sin(a))*r*.62, ax, r*.22, w*3, seg=28)
    if loch: M -= cyl(c, ax, loch, w*3, seg=48)
    K.add(fr, 'servo', mat, reg, M)
    if welle: K.add(fr, 'servo', 'stahl', reg, cyl(c, ax, welle, w+1.6, seg=32, fase=.4))
    T_(alt_)
def motor(fr, front, n, reg, name, nr='', trommel=None, ebene=PL):
    """EduLite 05 nach der Zeichnung im Handbuch. trommel: Seilradius -> Fussring (6 x M4 + 3 Stifte im Abtrieb) und davor die Seiltrommel, mit 4 x M3 von vorn verschraubt."""
    n = nrm(n); f = np.asarray(front, float); alt_ = TEIL[0]; T_('Motor '+name+nr); ANTR[0] = name; STECKER.append(dict(name=name+nr, typ='E05', frame=fr, front=f.tolist(), n=n.tolist(), r=RM, l=LM, seite=SEITE[0]))
    u = nrm(np.cross(n, (.13, .31, .94))); w = np.cross(n, u); um = lambda r, k, a0=0: [f+(u*np.cos(a)+w*np.sin(a))*r for a in np.arange(k)*2*np.pi/k+a0]
    g = cyl(f-n*LM/2, n, RM, LM, seg=72, fase=1.)
    for k in np.linspace(.22, .62, 6): g -= cyl(f-n*LM*k, n, RM+3, 1.4, seg=72)-cyl(f-n*LM*k, n, RM-1.0, 3, seg=72)
    K.add(fr, 'servo', 'servo', reg, g); K.add(fr, 'servo', 'servo2', reg, cyl(f+n*.2, n, 18., .8, seg=64, fase=.2)); K.add(fr, 'servo', 'stahl', reg, union([cyl(p+n*1.4, n, 2., 2.8, seg=16) for p in um(8.85, 3)]))
    K.add(fr, 'servo', 'stahl', reg, union([cyl(p+n*(PLATTE+.9), n, 2.7, 1.8, seg=18, fase=.3) for p in um(20.75, 8, .39)])) if fr != 's2' else None      # 8 x M3 durch die Platte
    if trommel:
        T_('Seiltrommel '+name+nr); K.add(fr, 'servo', 'stahl', reg, cyl(f+n*2.3, n, 15.4, 3.4, seg=64, fase=.4)); l0 = ebene-3.; K.add(fr, 'servo', 'blau', reg, cyl(f+n*(4+l0)/2, n, trommel-1, l0-4+.6, seg=64)) if l0 > 4.3 else None
        T_(alt_); ANTR[0] = name; spule(fr, f+n*ebene, n, trommel, reg, w=6., speichen=0, von=name); T_('Seiltrommel '+name+nr); K.add(fr, 'servo', 'stahl', reg, union([cyl(p+n*(ebene+3.4), n, 2.4, 1.6, seg=16, fase=.3) for p in um(trommel*.55, 4)]))
    MOTOREN.setdefault(name, []).append(('E05', fr, SEITE[0])); T_(alt_)
SERVOS = []
def servo(fr, achse, n, lng, reg, name):
    """ST3215: achse = Mitte des Abtriebs auf der Stirnseite, n Abtriebsrichtung, lng vom Gehaeuse zum Abtrieb."""
    n, lng = nrm(n), nrm(lng); l, w, h = SV; b = np.asarray(achse, float)-n*h-lng*11.3; alt_ = TEIL[0]; T_('Servo '+name); P = lambda M, c: place(M, c, n, lng)
    K.add(fr, 'servo', 'servo', reg, P(box(l, w, h*.72, .8), b)); K.add(fr, 'servo', 'servo2', reg, P(box(l-.6, w-.6, h*.27, 1.2), b+n*h*.73)); K.add(fr, 'servo', 'stahl', reg, cyl(np.asarray(achse, float)+n*.9, n, 10, 1.9, seg=40, fase=.3)); MOTOREN.setdefault(name, []).append(('M', fr, SEITE[0])); SERVOS.append((name, fr, (b+n*h/2).tolist(), SEITE[0])); T_(alt_)
def lagerring(fr, p, n, reg, name):
    """Kugellager 6805 (25 x 37 x 7), Mitte p."""
    with als('Kugellager '+name): K.add(fr, 'knochen', 'stahl', reg, cyl(p, n, 18.4, 7, seg=72, fase=.4)-cyl(p, n, 15.9, 9, seg=64)+(cyl(p, n, 15.2, 7, seg=64, fase=.3)-cyl(p, n, 12.55, 9, seg=64)))
def rs(*a, **k): ringseil(*a, r=SR, **k)

OHNE = os.environ.get('OHNE_KNOCHEN')
import hashlib
def merken(name, teile, bauen):
    """Ergebnis auf Platte halten, solange sich Eingaben und Code nicht aendern (Aufraeumen und Schaedel dauern am laengsten)."""
    h = hashlib.md5(b''.join(teile)).hexdigest(); p = os.path.join(MINI, 'build', f'zw_{name}.npz')
    if os.path.exists(p):
        with np.load(p) as Q:
            if str(Q['h']) == h: return m3.Manifold(m3.Mesh(Q['v'], Q['f']))
    M = bauen(); q = M.to_mesh(); np.savez_compressed(p, h=h, v=np.asarray(q.vert_properties, np.float32)[:, :3], f=np.asarray(q.tri_verts, np.uint32)); return M
print('Knochen aus dem Dichtefeld ...', flush=True); GEW = {}
def gewachsen(name, fr, reg, seiten, **k):
    if OHNE or not os.path.exists(os.path.join(MINI, 'build', f'wuchs_{name}.npz')): print('  ohne', name); return m3.Manifold()
    M = merken(name, [open(os.path.join(MINI, 'build', f'wuchs_{name}.npz'), 'rb').read(), open(os.path.join(GROSS, 'bau.py'), 'rb').read(), repr((SAUBER[name], ISO[name])).encode(), *[np.round(tri(v)[0], 2).tobytes() for v in k.values()]], lambda: wuchs(name, **k)); GEW[name] = (M.volume()*1.27e-6, seiten); bone(fr, reg, M); return M

# =============================================================== HUEFTE: h1 (haengt am Drehmotor), h2 (Hueftkreuz)
SEITE[0] = 'L'; HU = 'Huefte'; HY = float(HUEFTE[1])
T_('Hüftgelenk oben'); Zo, Zu = 38.2, 32.2; PX = SEIT_X
H1 = union([cyl((0, 0, 39.7), Z, 15.4, 4.3, seg=64, fase=.5), hull(cyl((0, 0, (Zo+Zu)/2), Z, 17, Zo-Zu, fase=1), box(6.5, 50, Zo-Zu, 1).translate([-30.6, 0, Zu])),                       # Teller unter dem Drehmotor
            cyl((-26.5, 0, 0), X, 14, 21, seg=64, fase=1), hull(cyl((-32.2, 0, 0), X, 14, 9.6, fase=1), box(9.6, 36, 5, 1).translate([-32.2, 0, Zu])),                           # Lagerrohr mit zwei 6801, Steg nach oben
            *[hull(box(6.5, 8, 9, 1).translate([-30.6, q*22, Zu-3.5]), box(3.6, 8, 16, 1).translate([PX+1.8, q*21.5, 28.5])) for q in (-1, 1)],                                    # zwei Arme um das Ringseil herum
            cyl((PX+PLATTE/2, 0, SEIT_Z), X, 25.6, PLATTE, seg=72, fase=.6)])
H1 = H1-cyl((-26, 0, 0), X, 7.2, 40, seg=48)-union([cyl((x, 0, 0), X, 10.6, 5.2, seg=56) for x in (-18.4, -34.5)])-cyl((PX+PLATTE/2, 0, SEIT_Z), X, 18.6, 20, seg=64)-cyl((SEIT_E, 0, SEIT_Z), X, RS+4.2, 7.4, seg=64)-hull(cyl((SEIT_E, 0, SEIT_Z), X, RS+2.4, 6.6), cyl((SEIT_E, 0, 0), X, RG+2.6, 6.6))-union([hull(cyl((0, q*24, 0), Y, 27.4, 17), cyl((0, q*24, -30), Y, 27.4, 17)) for q in (-1, 1)])      # nur neben dem Lagerrohr frei: das vordere Lager braucht seinen Sitz
bone('h1', HU, H1); [K.add('h1', 'knochen', 'stahl', HU, cyl((x, 0, 0), X, 10.4, 5, seg=48, fase=.3)-cyl((x, 0, 0), X, 6.1, 9, seg=40)) for x in (-18.4, -34.5)]
motor('h1', (SEIT_X, 0, SEIT_Z), X, HU, 'Huefte seitlich', trommel=RS); rs('h1', (SEIT_E, 0, SEIT_Z), RS, (SEIT_E, 0, 0), RG, X, HU, 'Huefte seitlich', 'huefte_seit')
T_('Hüftkreuz'); spule('h2', (SEIT_E, 0, 0), X, RG, HU, speichen=6, von='Huefte seitlich'); pin('h2', HU, (-24.6, 0, 0), X, 6, 38)
bone('h2', HU, union([cyl((-1, 0, 0), X, 12.8, 28.4, seg=56, fase=1.4), cyl((0, -2.6, 0), Y, 12.8, 30, seg=56, fase=1.4)])-cyl((-20, 0, 0), X, 6, 30, seg=40)-cyl((0, 0, 0), Y, 5, 60, seg=40))
spule('h2', (0, YS, 0), Y, RGH, HU, speichen=6, loch=5, von='Huefte vor'); pin('h2', HU, (0, -5.8, 0), Y, 5, 53.6); kappe('h2', HU, (0, -33.8, 0), Y, 7.5, 2); kappe('h2', HU, (0, 21.6, 0), Y, 7.5, 2); K.add('h2', 'knochen', 'stahl', HU, cyl((13.6, 0, 0), X, 4.2, 3, seg=6, fase=.4))      # M5 durch Steckachse und Hueftkreuz in die Rollachse: haelt alles zusammen
# =============================================================== BECKEN + TAILLE
SEITE[0] = 'C'; T_('Becken'); HZ = A(0, HY, 0)
FR_ = union([cyl((SEIT_X-LM/2, 0, SEIT_Z), X, RM+1, LM+1, seg=40), cyl((SEIT_X+5, 0, SEIT_Z), X, 27, 11, seg=40), box(24, 58, 16, 1).translate([-38, 0, 27.5]), cyl((0, 0, 35), Z, 18.6, 7.6, seg=48)]); FREI = union([FR_.rotate([0, 0, float(w)]).translate([0, HY, 0]) for w in np.linspace(-31, 23, 13)])      # Freischnitt fuer das drehende Hueftgelenk
gewachsen('becken', 'becken', 'Huefte', 1, minus=FREI+FREI.mirror((0, 1, 0))+union([cyl((0, q*HY, 37.2), Z, 33, 3.4, seg=72) for q in (-1, 1)]))      # Unterseite plan, darunter dreht das Hueftgelenk
motor('becken', (0, 0, RD_Z), Z, 'Rumpf', 'Rumpf drehen')
T_('Knotenplatine Becken'); K.add('becken', 'servo', 'schwarz', 'Rumpf', box(9, 38, 26, 1).translate([30.5, 0, 48.])); K.add('becken', 'servo', 'blau', 'Rumpf', union([box(1.4, 26, 2, .3).translate([35.4, 0, z]) for z in (54., 61., 68.)]))
T_('Becken'); bone('becken', 'Rumpf', union([hull(ball(a_, r1, 24), ball(b_, r2, 24)) for q in (-1, 1) for a_, r1, b_, r2 in [((26.9, q*17.9, 76), 2., (29, q*15.5, 74.6), 1.6), ((28.4, q*21.6, 47.2), 2., (28.4, q*18.6, 48.6), 1.4)]])-box(9.3, 38.3, 26.3, 1).translate([30.5, 0, 47.85])+union([box(6, 7, 6.8, .4).translate([33.4, q*9, 75.6]) for q in (-1, 1)]))      # vier Auflagen und zwei Schraubsitze fuer die Platine
T_('Knotenplatine Becken'); K.add('becken', 'servo', 'schwarz', 'Rumpf', union([box(3.6, 6.4, 3.2, .3).translate([36.4, q*9, 70.7])+box(1.6, 6.4, 11.4, .3).translate([37.4, q*9, 70.7]) for q in (-1, 1)])); K.add('becken', 'servo', 'stahl', 'Rumpf', union([cyl((38.7, q*9, 79), X, 1.9, 1.2, seg=24, fase=.2) for q in (-1, 1)])); T_('Becken')
SEITE[0] = 'L'; motor('becken', (0, HY, HD_Z), ZN, HU, 'Huefte drehen'); SEITE[0] = 'C'
T_('Taillengelenk'); LT = float((LENDE-TAILLE)[2])
bone('taille', 'Rumpf', union([cyl((0, 0, 2.6), Z, 15.4, 3.9, seg=64, fase=.5), cyl((0, 0, 6.1), Z, 24, 3.8, seg=72, fase=.8), hull(cyl((-22, -13, 6.1), Z, 6, 3.8, fase=.8), cyl((-22, 13, 6.1), Z, 6, 3.8, fase=.8), cyl((-31, 0, 6.1), Y, 2.6, 27, fase=.6))]+[hull(cyl((0, q*14.4, 7), Z, 13, 3), cyl((0, q*14.4, LT), Y, 11, 5.6, seg=48, fase=1)) for q in (-1, 1)])-cyl((0, 0, LT), Y, 5, 80, seg=40)-hull(cyl((0, 0, LT-4), X, 6, 60), cyl((0, 0, 14), X, 9, 60)))
spule('taille', (0, NICK_E, LT), Y, RGN, 'Rumpf', speichen=6, loch=5, von='Rumpf beugen'); pin('taille', 'Rumpf', (0, 0, LT), Y, 5, 76); [kappe('taille', 'Rumpf', (0, q*38.6, LT), Y, 7.5, 2) for q in (-1, 1)]
# =============================================================== RUMPF
T_('Brustkorb'); BRUST = gewachsen('rumpf', 'rumpf', 'Rumpf', 1, minus=union([hull(cyl((0, NICK_E, NICK_Z), Y, RSN+1.8, 6.4, seg=64), cyl((0, NICK_E, 0), Y, RGN+1.6, 6.4, seg=64))]+[hull(cyl((-31.2, q*17, 60.5), Z, 3.2, 3), cyl((-31.2, q*13.5, 60.5), Z, 3.2, 3), cyl((-37, q*16.5, 30), Z, 3.4, 3), cyl((-37, q*10.5, 30), Z, 3.4, 3), cyl((-40, q*14, 45), Z, 4, 20)) for q in (-1, 1)]))      # Platz fuer das Ringseil zur Taille
motor('rumpf', (0, NICK_Y, NICK_Z), Y, 'Rumpf', 'Rumpf beugen', trommel=RSN); rs('rumpf', (0, NICK_E, NICK_Z), RSN, (0, NICK_E, 0), RGN, Y, 'Rumpf', 'Rumpf beugen', 'rumpf_nick')
(a0, a1), (p0, p1), (s0, s1) = AKKU, PI, STROM
T_('Akku'); K.add('rumpf', 'servo', 'schwarz', 'Rumpf', box(*(a1-a0), 3).translate([*(a0+a1)[:2]/2, a0[2]])); K.add('rumpf', 'servo', 'blau', 'Rumpf', union([box(1.6, 60, 3, .5).translate([a1[0]+.4, 0, z]) for z in (86., 104., 122.)]))
T_('Rechner'); xp = -31.; K.add('rumpf', 'servo', 'servo', 'Rumpf', box(1.6, 56, 85, .3).translate([xp, 0, 69.])); K.add('rumpf', 'servo', 'servo2', 'Rumpf', union([box(5, 17, 17, .5).translate([xp-3, 0, 104.]), box(9, 50, 5, .5).translate([xp+4.6, 0, 74.]), *[box(8, 15, 20, .6).translate([xp-4.6, y, 132.5]) for y in (-18, 0, 18)]])); K.add('rumpf', 'servo', 'blau', 'Rumpf', box(4, 32, 30, .6).translate([xp-3, 0, 99.])-box(9, 20, 20, .4).translate([xp-3, 0, 104.]))
zm = (s0[2]+s1[2])/2
for q, n_ in ((-1, 'Stromverteiler'), (1, 'Wandler 12 V')):
    T_(n_); K.add('rumpf', 'servo', 'schwarz', 'Rumpf', union([box(24, 35, 42, 1.4).translate([(s0[0]+s1[0])/2, q*18.6, s0[2]+1])]+[cyl((26.4, q*31, z), X, 2.6, 2.9, fase=.2) for z in (25.6, 61.4)])); K.add('rumpf', 'servo', 'blau', 'Rumpf', union([box(1.4, 24, 2, .3).translate([s1[0]-.6, q*18.6, z]) for z in (32., 42., 52.)]))
T_('Ladebuchse'); K.add('rumpf', 'servo', 'schwarz', 'Rumpf', union([box(9, 21, 13, 1.2).translate([-31, 0, 47.]), box(1.4, 25, 16, .5).translate([-29.75, 0, 45.4])]+[box(1.4, 3, 6, .4).translate([-25., q*11, 50.5]) for q in (-1, 1)]+[box(4.6, 1, 6).translate([-26.6, q*10.2, 50.5]) for q in (-1, 1)])); K.add('rumpf', 'servo', 'stecker', 'Rumpf', box(6, 16, 8.4, 1).translate([-35.4, 0, 49.3])-union([cyl((-37, q*3.8, 53.5), X, 2.1, 6, seg=20) for q in (-1, 1)]))
T_('Brustkorb'); bone('rumpf', 'Rumpf', hull(box(3, 27, 19, 1).translate([-27.4, 0, 44.]), box(3, 22, 5, 1).translate([-27.4, 0, 64.]))-box(30, 21.6, 13.6, .5).translate([-28, 0, 46.7]))      # Rahmen der Ladebuchse
for q in (-1, 1): gummi([('rumpf', (-30, q*17.5, 66)), ('rumpf', (-37, q*13.5, 32)), ('taille', (-33.4, q*11, 6.6))], 'Rumpf', 'Aufrichtfeder', 2, 2.0, (2.6, 3.0, 2.6), quer=Y)
# ---------- Rueckgrat: Deckel ueber dem Rechner, vier Wirbel mit Dornfortsaetzen ----------
T_('Brustkorb'); YE = 33.5; HALT = [box(2.6, 18, 18, .8).translate([-36.2, 0, 156.5]), hull(box(2.6, 10, 3, .5).translate([-36.2, 0, 171.]), box(4, 10, 2.6, .5).translate([-23.5, 0, 178.9]))]      # feste Halter: vier Schraubpunkte neben dem Rechner, Bogen und Platte fuer den Not-Aus
for q in (-1, 1): HALT += [hull(cyl((-40.2, q*YE, z), X, 4.2, 7.4, fase=.5), ball((-37, q*YE, z), 3.6, 24)) for z in (76, 144)]+[hull(ball((-38, q*YE, 75), 3.4, 24), ball((-13, q*39, 68.3), 2., 24)), hull(ball((-38, q*YE, 144.5), 3.4, 24), ball((-13, q*39, 144), 2.4, 24)), hull(ball((-40.5, q*YE, 146), 2.9, 24), ball((-41, q*29.5, 157), 2.6, 24)), hull(ball((-41, q*29.5, 157), 2.6, 24), ball((-36.6, q*8.5, 172), 2.2, 24))]
FRONT_ = [(30, 44.6, 72), (30, 44.6, 141), (46, 20, 147.8)]                  # Schrauben der vorderen Brustkorbhaelfte
for q in (-1, 1): HALT += [hull(cyl((x-1, q*y, z), X, 3.9, 8.4, fase=.3), cyl((x-9, q*min(y, 41.5), 68.35 if z < 100 else 143.7), X, 1.3, 16)) for x, y, z in FRONT_]
bone('rumpf', 'Rumpf', union(HALT)-box(63.2, 80.8, 72.6, .4).translate([17, 0, 69.7])-box(30, 57.2, 90, .4).translate([-28, 0, 69.2]).trim_by_plane((0, 0, -1), -154.))
T_('Rückgrat'); WB = []
for i, z in enumerate((80., 100., 120., 140.)):
    x0 = -45.5; WB += [hull(cyl((x0, -16+i, z), X, 5.5, 3, fase=.7), cyl((x0, 16-i, z), X, 5.5, 3, fase=.7))-hull(cyl((x0, -13, z), X, 2., 9), cyl((x0, -5, z), X, 2., 9))-hull(cyl((x0, 13, z), X, 2., 9), cyl((x0, 5, z), X, 2., 9)), hull(cyl((x0-.4, 0, z+7), Y, 2.2, 8, fase=.6), cyl((x0-.4, 0, z-8), Y, 2.2, 8, fase=.6), cyl((x0-9, 0, z-7), Y, 2, 4.4, fase=.6))]
WB += [hull(cyl((-45.5, q*8, 78), X, 3, 3, fase=.6), cyl((-45.5, q*8, 144), X, 3, 3, fase=.6)) for q in (-1, 1)]+[hull(cyl((-45.5, q*15, z), X, 3.6, 3, fase=.6), cyl((-45.5, q*YE, z2), X, 4.2, 3, fase=.6)) for q in (-1, 1) for z, z2 in ((80, 76), (140, 144))]
for q in (-1, 1):                                                           # vier Stehbolzen innen am Deckel: hier ist der Rechner angeschraubt (Lochbild 49 x 57 mm)
    for z, (y1, z1) in ((72.5, (17, 79)), (129.6, (15.5, 122))): WB += [hull(cyl((-45.5, q*24.5, z), X, 3.6, 3, fase=.5), cyl((-45.5, q*y1, z1), X, 3.6, 3, fase=.5)), cyl((-38.1, q*24.5, z), X, 2.4, 12.4)]
bone('rumpf', 'Rumpf', union(WB)); K.add('rumpf', 'knochen', 'stahl', 'Rumpf', union([cyl((-47.6, q*YE, z), X, 2.6, 1.8, seg=6, fase=.3) for q in (-1, 1) for z in (76, 144)]+[cyl((-47.4, q*24.5, z), X, 2.2, 1.6, seg=6, fase=.3) for q in (-1, 1) for z in (72.5, 129.6)]))
# ---------- vordere Brustkorbhaelfte: Rippen und Brustbein, vier Schrauben, dahinter kommt der Akku heraus ----------
def huelle(z): z_ = z-kn.CB[2]; k = np.sqrt(max(.05, 1-(max(abs(z_)-34, 0)/(62. if z_ > 0 else 95.))**2)); return np.interp(z_, [-100, -50, 20, 60], [38, 52, 58, 46])*k, np.interp(z_, [-100, -50, 10, 45, 70], [37, 58, 82, 86, 74])*k
def rippe(q, zs, zf, w0=84):
    P = []
    for w in np.radians(np.linspace(w0, 2.5, 12)): z = zf+(zs-zf)*np.sin(w)**1.3; a, b = huelle(z); P.append((kn.CB[0]+(a+1.5)*np.cos(w)**.92, q*(b+1)*np.sin(w)**.9, z, 3.4, 5.2))
    return sweep(P, p=2.6, n=4, k=14, ref=(0, 0, 1))
T_('Rippen und Brustbein'); RP_ = [(150, 156), (133, 140), (115, 124), (97, 108), (79, 92)]; BB = sweep([(46, 0, 174, 30, 6), (55, 0, 162, 24, 5), (60.5, 0, 145, 15, 4.6), (61.5, 0, 125, 14, 4.6), (59.5, 0, 104, 14, 4.6), (55.5, 0, 88, 8, 4)], p=3, n=6, k=28, ref=(1, 0, .2))
VORN = [BB]+[rippe(q, *r) for q in (-1, 1) for r in RP_]; lasche = lambda x, y, z, q: hull(cyl((x+4.6, q*y, z), X, 4, 2.6, fase=.5), cyl((x+6.5, q*(y+(9 if y > 30 else 4)), z+2), X, 3.2, 2.6, fase=.5))
def zur_rippe(x, y, z, q):
    """Lasche von der Schraube zum naechsten Punkt der Rippen."""
    p = A(x+4.6, q*y, z); best = min(((np.linalg.norm(v-p), tuple(v)) for M in VORN for v in tri(M)[0] if v[1]*q > -2), key=lambda t: t[0]); v = np.array(best[1]); return hull(cyl(p, X, 4.2, 2.8, fase=.5), ball(v+(p-v)*.06, 2.2, 16))
VORN = union(VORN+[zur_rippe(x, y, z, q) for x, y, z in FRONT_ for q in (-1, 1)]); VORN = VORN-box(200, 81, 72.6, .5).translate([0-48., 0, 69.7]) if False else VORN; bone('rumpf', 'Rumpf', VORN); K.add('rumpf', 'knochen', 'stahl', 'Rumpf', union([cyl((x+6.6, q*y, z), X, 2.6, 1.8, seg=6, fase=.3) for x, y, z in FRONT_ for q in (-1, 1)]))
# =============================================================== SCHULTER
SEITE[0] = 'L'; SC = 'Schulter'; Sy = float(S[1])
servo('rumpf', S*[1, 0, 1]+[0, 78.3, 0], Y, Z, SC, 'Schulter vor'); lagerring('rumpf', S*[1, 0, 1]+[0, 85.5, 0], Y, SC, 'Schulter')
T_('Schulterkopf'); y0 = 78.3-Sy                                              # Stirn des Servos im Frame s1
SK1_ = union([cyl((0, y0+7.3, 0), Y, 12.4, 10.6, seg=64, fase=.4), cyl((0, y0+13.2, 0), Y, 15, 1.6, seg=64), hull(cyl((0, -17.4, 0), Y, 18, 5, seg=64, fase=1), box(30, 5, 30, 1.5).translate([0, -15.6, -3])),
              hull(box(30, 31.5, 4, 1.5).translate([0, 0, 34.6]), box(34, 26, 3, 1).translate([0, 0, 33.6])), *[box(31, 3, 41, 1).translate([0, q*14.3, -5.]) for q in (-1, 1)]])-box(60, 25.1, 45.6, .3).translate([0, 0, -11.5])-hull(cyl((0, 14, 0), Y, 7, 9), cyl((0, 14, 10), Y, 7, 9))-box(24, 12, 9, 1).translate([-15., 0, 30.])      # hinten oben offen: Servostecker
KAPPE = (ball((0, 0, 0), 1, 96).scale([28., 25., 33.])-ball((0, 0, 0), 1, 96).scale([26., 23., 31.])).translate([0, 1.5, 9.]).trim_by_plane((0, 0, 1), 16.5).trim_by_plane((0, 1, 0), -20.8); KAPPE -= union([hull(cyl((x, 0, 26), Y, 1.6, 90, seg=16), cyl((x*.8, 0, 60), Y, 1.6, 90, seg=16)) for x in (-17, -10.5, 10.5, 17)])
bone('s1', SC, SK1_); T_('Schulterkappe'); bone('s1', SC, KAPPE, 'blau'); servo('s1', (17.5, 0, 0), X, ZN, SC, 'Schulter seitlich'); T_('Schulterkopf'); K.add('s1', 'servo', 'stahl', SC, cyl((-18.4, 0, 0), X, 10, 1.8, seg=40, fase=.3))
def drehmodul(fest, dreh, reg, name, z=0.):
    """Servo mit Abtrieb nach unten in einem Kaefig, darunter ein Lager 6805: das Lager traegt, der Servo dreht nur. Gleich fuer Oberarm und Unterarm."""
    servo(fest, (0, 0, z-54.3), ZN, X, reg, name); lagerring(fest, (0, 0, z-61.5), Z, reg, name)
    L = [cyl((0, 0, z-61.5), Z, 22, 8.2, seg=72, fase=.8), cyl((0, 0, z-56), Z, 21, 3.4, seg=72, fase=.5), hull(box(46.5, 26, 2.6, .8).translate([-11.3, 0, z-57.7]), cyl((0, 0, z-56.4), Z, 20, 2.6)), box(47, 27.4, 4, 1).translate([-11.3, 0, z-19.])]
    L += [hull(box(3.4, 5.5, 3, .5).translate([x, y, z-19.4]), box(3.4, 5.5, 3, .5).translate([x2, y2, z-57.])) for x, y, x2, y2 in ((-35.4, -11, -35.4, 3), (-35.4, 11, -35.4, -3), (12.9, -11, 12.9, 3), (12.9, 11, 12.9, -3))]
    M = union(L)-box(45.6, 25.1, 35.4, .3).translate([-11.3, 0, z-54.5])-cyl((0, 0, z-56), Z, 13.4, 8, seg=56)-cyl((0, 0, z-61.7), Z, 18.6, 8.4, seg=72); bone(fest, reg, M)
    bone(dreh, reg, union([cyl((0, 0, z-61.7), Z, 12.4, 10.6, seg=64, fase=.4), cyl((0, 0, z-66.6), Z, 15, 1.8, seg=64)]))
T_('Schultergabel'); bone('s2', SC, union([hull(cyl((q*21.6, 0, 0), X, 12, 4, seg=56, fase=.8), box(4, 26, 4, .8).translate([q*21.6, 0, -21.2])) for q in (-1, 1)]+[box(47, 27.4, 4, 1).translate([0, 0, -21.2])])-union([cyl((q*21.6, 0, 0), X, 4, 9, seg=32) for q in (-1, 1)])); [kappe('s2', SC, (q*24.1, 0, 0), X, 8.5, 1.4) for q in (-1, 1)]; drehmodul('s2', 'oberarm', SC, 'Oberarm drehen', -2.2)
# =============================================================== OBERARM, ELLBOGEN, UNTERARM
T_('Oberarm'); gewachsen('oberarm', 'oberarm', 'Arm', 2); servo('oberarm', (0, 17.55, OA_SERVO), Y, Z, 'Arm', 'Ellbogen'); ANTR[0] = 'Ellbogen'
spule('oberarm', (0, 24, OA_SERVO), Y, RS, 'Arm', w=6, von='Ellbogen'); rs('oberarm', (0, 24, OA_SERVO), RS, (0, 24, ELL), RS, Y, 'Arm', 'Ellbogen', 'ellbogen')
T_('Ellbogenteil'); bone('elle', 'Arm', union([hull(cyl((0, 17.4, 0), Y, 11, 5.6, seg=56, fase=1), box(26, 5.6, 4, .8).translate([0, 17.4, -19])), hull(cyl((0, -17.4, 0), Y, 11, 5.6, seg=56, fase=1), box(26, 5.6, 4, .8).translate([0, -17.4, -19])), box(47, 40.4, 4, 1).translate([-11.3+4, 0, -19.])])-cyl((0, 0, 0), Y, 3, 60, seg=32))
spule('elle', (0, 24, 0), Y, RS, 'Arm', w=6, speichen=5, loch=3); pin('elle', 'Arm', (0, 3.6, 0), Y, 3, 50); kappe('elle', 'Arm', (0, -20.8, 0), Y, 5.5, 1.4); kappe('elle', 'Arm', (0, 28.2, 0), Y, 5.5, 1.4); drehmodul('elle', 'unterarm', 'Arm', 'Unterarm drehen')
T_('Unterarm'); gewachsen('unterarm', 'unterarm', 'Arm', 2); servo('unterarm', (11, 0, kn.UA_SERVO), X, Z, 'Arm', 'Greifen'); ANTR[0] = 'Greifen'; spule('unterarm', (17.2, 0, kn.UA_SERVO), X, 9., 'Arm', w=5., von='Greifen')
# =============================================================== HAND: drei Finger und Daumen, ein Servo, Wippen verteilen die Kraft
T_('Hand'); Hn = 'Hand'
palm = sweep([(0, 0, -.6, 18, 34), (0, 0, -7, 19, 38), (0, 0, -22, 19.5, 45), (0, 0, -38, 18, 46), (0, 0, -45, 13, 44)], p=3.4, n=8, k=48); palm -= box(16, 33, 27, 1.5).translate([8., 0, -36.])+cyl((0, 0, -46), Y, 7.6, 60, seg=40)-union([cyl((0, y, -46), Y, 9, 3.2) for y in (-23, 23)])
palm += union([hull(cyl((0, y, z), Y, 5.4, 2.6, fase=.4), cyl((0, y, z+9), Y, 5, 2.6, fase=.4)) for _, yf, z, *_r in FING for y in (yf-7.1, yf+7.1)]); palm -= ball(D0+[0, 1, 0], 8.6, 32); bone('hand', Hn, palm); bone('hand', Hn, hull(cyl(D0-[6.2, 0, 0], X, 5.5, 2.4, fase=.4), cyl(D0-[6.2, 8, -5], X, 6, 2.4, fase=.4)))
def glied(fr, L_, w, d, ende):
    """Fingerglied: Zunge oben, Gabel unten, weiche Kuppe am letzten Glied."""
    B = sweep([(0, 0, -5, d*.92, w*.86), (0, 0, -L_*.45, d*.86, w*.84), (0, 0, -L_+(4.5 if ende else 6.5), d*.78, w*.8)], p=2.8, n=6, k=32)+hull(cyl((0, 0, 0), Y, d*.44, w*.42, fase=.4), cyl((0, 0, -7), Y, d*.42, w*.42, fase=.4))
    if ende: B = B+ball((0, 0, -L_+w*.42), w*.41, 32); K.add(fr, 'knochen', 'blau', Hn, hull(ball((1.6, 0, -L_+w*.45), w*.40, 28), ball((1.8, 0, -L_*.5), w*.33, 28)).trim_by_plane((1, 0, 0), 2.2))
    else: B = B-hull(cyl((0, 0, -L_), Y, d*.5, w*.46), cyl((0, 0, -L_-9), Y, d*.5, w*.46))+union([hull(cyl((0, q*w*.35, -L_), Y, d*.42, w*.2, fase=.4), cyl((0, q*w*.35, -L_+8), Y, d*.40, w*.2, fase=.4)) for q in (-1, 1)]); pin(fr, Hn, (0, 0, -L_), Y, 1., w*.94)
    B = B-cyl((d*.18, 0, -L_/2), Z, .9, L_*(1.6 if not ende else .9), seg=12); bone(fr, Hn, B); K.add(fr, 'knochen', 'blau', Hn, cyl((0, 0, 0), Y, d*.46, w*.46, fase=.4)) if False else None
for n, y, z, a, b, _ in FING: glied(n+'a', a, 13.2, 12.4, False); glied(n+'b', b, 12.6, 11.6, True); pin('hand', Hn, (0, y, z), Y, 1., 17)
glied('da', 26, 14, 13, False); glied('db', 27, 13.4, 12.4, True); pin('da', Hn, (0, 0, 0), Y, 1.2, 13)
T_('Kraftwippe'); wi = lambda a, b, r=2.: hull(cyl(a, X, r, 2.6, seg=20, fase=.4), cyl(b, X, r, 2.6, seg=20, fase=.4)); WX = 5.
K.add('hand', 'servo', 'blau', Hn, union([wi((WX, -9, -15), (WX, 9, -15)), wi((WX+3.2, 2.5, -24), (WX+3.2, 14.5, -24)), wi((WX+3.2, -14.5, -24), (WX+3.2, -2.5, -24))])); K.add('hand', 'servo', 'stahl', Hn, union([cyl((WX+1.6, y, z), X, .9, 8, seg=14) for y, z in ((0, -15), (-9, -15), (9, -15), (2.5, -24), (14.5, -24), (-14.5, -24), (-2.5, -24))]))
seil([('unterarm', (17.2, 9, kn.UA_SERVO)), ('unterarm', (15.5, 4, -118)), ('unterarm', (10.6, .6, -127)), ('hand', (WX+1.5, 0, -15))], 'Greifen', Hn, r=.5)
for (y0_, y1_, z1_) in ((9, 8.5, -24), (-9, -8.5, -24)): seil([('hand', (WX+1.6, y0_, -15)), ('hand', (WX+3.2, y1_, -24))], 'Greifen', Hn, r=.4)
for f, y1_ in (('f1', 12.), ('f2', -2.5), ('f3', -14.5)):
    q_ = [x for x in FING if x[0] == f][0]; seil([('hand', (WX+3.2, y1_, -24)), ('hand', (5, q_[1], q_[2]+7)), (f+'a', (4.6, 0, -6)), (f+'a', (3.6, 0, -q_[3]+6)), (f+'b', (4.2, 0, -5)), (f+'b', (2.6, 0, -10))], 'Greifen', Hn, r=.4)
    seil([('hand', (-6.4, q_[1], q_[2]+9)), (f+'a', (-6.2, 0, -5)), (f+'a', (-5.4, 0, -q_[3]+5)), (f+'b', (-5.4, 0, -6))], 'Fingergummi', Hn, r=.7, mat='gummi')
seil([('hand', (WX+3.2, 2.5, -24)), ('hand', tuple(D0+[3, -4, -3])), ('da', (4.6, 0, -7)), ('da', (3.8, 0, -19)), ('db', (4.2, 0, -5)), ('db', (2.6, 0, -10))], 'Greifen', Hn, r=.4)
# =============================================================== HALS und KOPF
SEITE[0] = 'C'; HL = 'Hals'; servo('rumpf', NACKEN-LENDE-[0, 0, 5.1], Z, Y, HL, 'Kopf drehen'); T_('Hals'); hk = float((KOPFNICK-NACKEN)[2])
bone('hals', HL, union([cyl((0, 0, -.6), Z, 14, 5, seg=56, fase=.8), cyl((0, 0, 3.4), Z, 17, 3, seg=56, fase=.8), hull(cyl((0, 0, 3.4), Z, 12, 3), box(18, 46.4, 3.4, .8).translate([0, 0, 4.4]))]+[hull(box(18, 3.6, 4, .8).translate([0, q*21.4, 4.4]), cyl((0, q*21.4, hk), Y, 8.5, 3.6, seg=48, fase=.6)) for q in (-1, 1)])-union([cyl((0, q*21.4, hk), Y, 3, 9, seg=24) for q in (-1, 1)]), 'schwarz'); [kappe('hals', HL, (0, q*23.7, hk), Y, 6, 1.2) for q in (-1, 1)]
q1 = open(os.path.join(SK, 'cad', 'koerper.py'), encoding='utf-8').read(); KF = .58; ANK = A(-13., 0, 1560.), A(-6.5, 0, 808.)      # Schaedel aus SK-1, 58 %; Ankerpunkt gross -> klein
def kopf():
    """Schaedelform aus SK-1 zeichnen lassen und verkleinert uebernehmen."""
    ns = dict(globals()); K0 = Koerper(); K0.frame('kopf', None, (-16, 0, 1500)); K0.frame('kiefer', 'kopf', (-2, 0, 1572)); se = ['C']; K0.seile = []
    ns.update(K=K0, SEITE=se, bone=lambda fr, reg, M, mat='knochen': K0.add(fr, 'knochen', mat, reg, M), pin=lambda fr, reg, c, ax, r, l: K0.add(fr, 'knochen', 'stahl', reg, cyl(c, ax, r, l, seg=32, fase=.4)), kappe=lambda fr, reg, c, ax, r, l: K0.add(fr, 'knochen', 'blau', reg, cyl(c, ax, r, l, seg=48, fase=1)))
    K0.servo = lambda *a, **k: None; K0.zug = lambda *a, **k: None; exec(q1[q1.index('# =============================================================== KOPF'):q1.index('# =============================================================== OBERARM')], ns); return K0
K0 = kopf(); pf_ = list(sys.path); import schaedel as sd; sys.path[:] = pf_      # Schale, Kiefer, Gaumen, Augenkasten und Stifte kommen aus schaedel.py: fein gerastert, mit Luft zueinander und dort auf Einbau geprueft
hohl = ball((0, 0, 0), 1, 64).scale([88*KF, 67*KF, 70*KF]).translate([float(v) for v in (A(-12, 0, 1628)-ANK[0])*KF+ANK[1]-KOPFNICK])
SEITE[0] = 'C'; T_('Kopf'); bone('kopf', 'Kopf', sd.S+(union([box(30, 74, 3.4, .8).translate([0, 0, 34.4])-box(20, 9, 9, 1).translate([0, -8.5, 32.]), *[box(30, 3, 12, .8).translate([0, q*19.5, 25.]) for q in (-1, 1)], box(2, 9, 12, .4).translate([-14.2, 16.5, 25.])])^hohl))      # Ablage mit zwei Rippen neben dem Servo (35 mm hoch, je 0,5 mm Luft)
bone('kopf', 'Kopf', sd.GA, 'schwarz'); T_('Kiefer'); bone('kiefer', 'Kopf', sd.J); SEITE[0] = 'L'; T_('Kopf'); K.add('kopf', 'knochen', 'blau', 'Kopf', sd.stift(1))
kam = {mat: Ms[0].translate([float(v) for v in K0.frames[fr]['pos']-ANK[0]]).scale([KF]*3).translate([float(v) for v in ANK[1]-KOPFNICK]) for (fr, layer, mat, reg), Ms in K0.parts.items() if mat in ('linse', 'augering', 'servo2')}
kam['servo2'] = kam['servo2']-kam['linse']; K.add('kopf', 'knochen', 'schwarz', 'Kopf', sd.kasten(1, 0)-kam['servo2']-kam['linse']-cyl((41, float(sd.AU[1]), float(sd.AU[2])), X, 3.2, 14, seg=32)); T_('Kamera'); [K.add('kopf', 'knochen', m_, 'Kopf', M) for m_, M in kam.items()]
T_('Kopf'); bone('kopf', 'Kopf', union([box(19, 12, 2.2, .4).translate([21.5, 0, 34.4]), box(2.4, 12, 18, .4).translate([29.6, 0, 34.4])])); T_('Kamera'); K.add('kopf', 'servo', 'servo', 'Kopf', box(1.6, 25, 20, .3).translate([27.4, 0, 37.])); K.add('kopf', 'servo', 'stahl', 'Kopf', union([cyl((26.2, q*4.2, 49), X, 1.7, 1, seg=24) for q in (-1, 1)]))      # Kameraplatine auf einem Winkel hinter den Augen
SEITE[0] = 'C'; servo('kopf', (0, 17.5, 0), Y, ZN, 'Kopf', 'Kopf nicken'); T_('Kopf'); K.add('kopf', 'servo', 'stahl', 'Kopf', cyl((0, -18.4, 0), Y, 10, 1.8, seg=40, fase=.3))
# =============================================================== BEIN
SEITE[0] = 'L'; BE = 'Bein'; WADFREI = union([hull(*[cyl(tuple(np.array(a)+(np.array(b)-np.array(a))*u), Y, 2.3, 4.6, seg=20) for u in (0, .4)]).rotate([0, float(w), 0]).translate([0, 0, -BEIN]) for _, _, a, b in kn.wade_unten() for w in np.linspace(92, kn.KNIE_MAX+2, 14)])      # Wadenseile bei stark gebeugtem Knie
USQ = (wuchs('unterschenkel')^box(120, 60, 74, .1).translate([0, 0, -88]))-cyl((0, 0, 0), Y, 25, 80) if not OHNE and os.path.exists(os.path.join(MINI, 'build', 'wuchs_unterschenkel.npz')) else m3.Manifold()
BEUG = union([USQ.translate([dx, 0, dz]).rotate([0, float(w), 0]).translate([0, 0, -BEIN]) for w in np.linspace(94, kn.KNIE_MAX+1, 10) for dx, dz in ((-.5, 0), (.5, 0), (0, -.5), (0, .5))]) if not USQ.is_empty() else USQ      # Weg des Unterschenkels bei ganz gebeugtem Knie
T_('Oberschenkel'); gewachsen('oberschenkel', 'oberschenkel', BE, 2, minus=WADFREI+BEUG); KP = A(0, 0, -BEIN); mp = lambda k, y: A(OS[k][0], y, OS[k][1])
motor('oberschenkel', mp('vor', YI), YN, BE, 'Huefte vor', trommel=RSH); rs('oberschenkel', mp('vor', YS), RSH, (0, YS, 0), RGH, Y, BE, 'Huefte vor', 'huefte_vor')
motor('oberschenkel', mp('knie', YI), YN, BE, 'Knie', trommel=RS); rs('oberschenkel', mp('knie', YS), RS, KP+[0, YS, 0], RG, Y, BE, 'Knie', 'knie')
for w in ('w1', 'w2'): motor('oberschenkel', mp(w, YA), Y, BE, 'Wade', ' '+w[1], trommel=RS, ebene=WADE_Y[w]-YA); spule('unterschenkel', (0, WADE_Y[w], 0), Y, WADE_R[w], BE, w=5, loch=5.2, von='Wade')
[K.add('oberschenkel', 'knochen', 'stahl', BE, cyl((0, y, 0), Y, 9.4, 5, seg=48, fase=.3)-cyl((0, y, 0), Y, 5.1, 9, seg=40)) for y in (-29.5, 16.8)]
pin('oberschenkel', BE, KP+[0, 6.6, 0], Y, 5, 82); [kappe('oberschenkel', BE, KP+[0, y, 0], Y, 8, 2.2) for y in (-34.8, 48.4)]
KNIEFREI = union([cyl((OS['w2'][0], 9, OS['w2'][1]+BEIN), Y, RM+1.2, 52, seg=56).rotate([0, -float(w), 0]) for w in np.linspace(90, 117, 10)])      # Wadenmotor bei ganz gebeugtem Knie
T_('Unterschenkel'); gewachsen('unterschenkel', 'unterschenkel', BE, 2, minus=cyl((0, YS, 0), Y, 60, 2.4, seg=80)-cyl((0, YS, 0), Y, RG-.6, 20, seg=80)+KNIEFREI); [K.add('unterschenkel', 'knochen', 'stahl', BE, cyl((0, y, 0), Y, 9.4, 5, seg=48, fase=.3)-cyl((0, y, 0), Y, 5.1, 9, seg=40)) for y in (-14.3, 15.8)]; FN = A(0, 0, -BEIN)
for (w, s, a, b), (_, s2, c, d) in zip(wade_oben(), wade_unten()):
    y, r = WADE_Y[w], WADE_R[w]; x, z = OS[w]; T = tangenten((x, 0, z), RS, (0, 0, -BEIN), r, Y); t = max(T, key=lambda q: s*q[0][0]); p1, p2 = t[0]+[0, y, 0], t[1]+[0, y, 0]; k_ = p2-KP; ang = np.arctan2(k_[2], k_[0]); ende = 0. if s > 0 else np.pi; ang = ang if s > 0 else ang % (2*np.pi)
    voll = [np.array([r*np.cos(f), y+(u-.5)*1.5, r*np.sin(f)]) for u, f in zip(np.linspace(0, 1, 26), np.linspace(ang, ende-s*2*np.pi, 26))]      # eine volle Umschlingung
    seil([('oberschenkel', p1), ('oberschenkel', p2)], 'Wade', BE, r=SR); seil([('unterschenkel', p) for p in voll]+[('unterschenkel', d), ('fuss', (d[0], d[1], -2.4))], 'Wade', BE, r=SR)
for sx in (1, -1):
    bone('unterschenkel', BE, union([hull(cyl((sx*FUSS_X, sy*FUSS_Y, FUEHR_Z+1), Z, 3.6, 5, fase=.6), cyl((sx*9, sy*12.5, FUEHR_Z+3), Z, 4.6, 7, fase=.6))-cyl((sx*FUSS_X, sy*FUSS_Y, FUEHR_Z), Z, 1.1, 30, seg=16) for sy in (1, -1)]))
    with als('Seilanker Fuß'): K.add('fuss', 'servo', 'blau', 'Fuss', union([cyl((sx*FUSS_X, sy*FUSS_Y, -2.4), Z, 3, 5.4, fase=.6) for sy in (1, -1)]))
T_('Kreuzgelenk Knöchel'); K.add('kreuz', 'knochen', 'stahl', 'Fuss', cyl((0, 0, 0), Y, 3, 37, fase=.4)+cyl((0, 0, 0), X, 3, 35, fase=.4)); bone('kreuz', 'Fuss', hull(cyl((0, 0, 0), Y, 6.2, 18, fase=1), cyl((0, 0, 0), X, 6.2, 18, fase=1)), 'blau')
T_('Fuß'); gewachsen('fuss', 'fuss', 'Fuss', 2); [kappe('unterschenkel', BE, FN+[0, q*19., 0], Y, 6.5, 1.8) for q in (-1, 1)]
def sohle(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; f = LAM; t = np.clip((x+30*f)/(160*f), 0, 1); d = np.hypot(np.where(x < -30*f, x+30*f, np.where(x > 146*f, x-146*f, 0)), y)-(33+9*t*t*(3-2*t))*f; return smax(d, np.abs(z+34.2)-1.8, .8)
T_('Sohle'); K.add('fuss', 'knochen', 'gummisohle', 'Fuss', sdf(sohle, (-38, -28, -38), (104, 28, -30), .9))
# =============================================================== Not-Aus, Knotenplatinen
SEITE[0] = 'C'; T_('Not-Aus'); K.add('rumpf', 'servo', 'schwarz', 'Rumpf', box(7, 17, 17, 1.4).translate([-41., 0., 157.])); K.add('rumpf', 'servo', 'rot', 'Rumpf', cyl((-45.4, 0, 165.5), X, 4, 6, seg=36)+cyl((-49.4, 0, 165.5), X, 7.5, 4.4, seg=56, fase=1.4))
SEITE[0] = 'L'; T_('Knotenplatine Bein')
KNP = A(*kn.KNOTEN); K.add('oberschenkel', 'servo', 'schwarz', BE, box(5, 26, 20, .8).translate([float(KNP[0]), float(KNP[1]), float(KNP[2]-10)])); T_('Oberschenkel'); PL_ = box(5.3, 26.3, 20.3, .8).translate([float(KNP[0]), float(KNP[1]), float(KNP[2]-10.15)]); SCH = lambda z: box(8, 29, 2.8, .7).translate([float(KNP[0]), float(KNP[1]), float(KNP[2])+z])
bone('oberschenkel', BE, union([SCH(-12.2), SCH(9.4), *[hull(ball(a, 1.9, 24), ball(b, 2.1, 24)) for a, b in [((35.4, -5.4, -93), (37, -7.6, -99)), ((35.6, 20.6, -93), (36.8, 31, -98.5)), ((35.4, -5.4, -71), (34.6, -12.6, -65.4)), ((35.6, 20.6, -71), (37, 33.6, -72.4))]]])-PL_)      # zwei Nutschienen: die Platine wird von der Seite eingeschoben
T_('Knotenplatine Bein'); K.add('oberschenkel', 'servo', 'blau', BE, union([box(1.2, 16, 1.8, .3).translate([float(KNP[0])+2.4, float(KNP[1]), float(KNP[2])+z]) for z in (-5., 0., 5.)]))
exec(ab2('# ---------- Kabel (kabel.py): Stecker', '# ---------- Schelle auf dem Ellbogenteil').replace("os.path.join(SK2, 'build', 'kabel.json')", "os.path.join(MINI, 'build', 'kabel.json')").replace("RIL = {}", "RIL = {}", 1))
for (fr_, layer, mat, regs), Ms in K.parts.items():
    if layer == 'knochen' and (mat in ('knochen', 'schwarz') or (fr_, mat) == ('s1', 'blau')) and not regs.endswith('Kabelhalter'):
        for (f_, sd), R_ in RIL.items():
            if f_ == fr_: Ms[:] = [(M-R_)-R_.mirror((0, 1, 0)) if sd == 'L' and regs.split('|')[1] == 'C' else M-R_ for M in Ms]
# ---------- Kontrolle und Ausgabe ----------
ist = {}
for L in MOTOREN.values():
    for t, _, sd in L: ist[t] = ist.get(t, 0)+(2 if sd == 'L' else 1)
print('Motoren:', ist, sum(ist.values())); [print(f'  Ringseil {name:18s} Uebersetzung {u:.2f}') for name, g, u in RIEMEN]; print('Knochen gewachsen (g je Stueck):', {k: round(v[0]*1000) for k, v in GEW.items()}, 'zusammen', round(sum(a*b for a, b in GEW.values()), 2), 'kg')
# Zukaufteile mit Gewicht und Einbauort: liest die Simulation (sim/klein.py). Motor 242 g laut Handbuch, Servo 55 g laut Hersteller, Rest: Datenblatt oder ANNAHME (*)
KAUF = [dict(name='Motor '+q['name'], frame=q['frame'], kg=.242, c=(np.array(q['front'])-np.array(q['n'])*LM/2).tolist(), d=[46, 46, 46], seite=q['seite'], typ='E05') for q in STECKER]+[dict(name='Servo '+n, frame=f, kg=.055, c=c, d=[35, 35, 35], seite=s, typ='M') for n, f, c, s in SERVOS]
mi = lambda q: ((q[0]+q[1])/2).tolist(); di = lambda q: (q[1]-q[0]).tolist()
KAUF += [dict(name='Akku 12S1P', frame='rumpf', kg=.68, c=mi(AKKU), d=di(AKKU), seite='C'), dict(name='Rechner', frame='rumpf', kg=.11, c=mi(PI), d=di(PI), seite='C'), dict(name='Stromverteiler und Wandler', frame='rumpf', kg=.15, c=mi(STROM), d=di(STROM), seite='C'), dict(name='Not-Aus', frame='rumpf', kg=.02, c=[-45, 0, 165], d=[10, 17, 17], seite='C'),
         dict(name='Ladebuchse', frame='rumpf', kg=.015, c=[-31, 0, 53], d=[9, 21, 13], seite='C'), dict(name='Knotenplatine Becken', frame='becken', kg=.03, c=[30, 0, 59], d=[9, 38, 28], seite='C'), dict(name='Knotenplatine Bein', frame='oberschenkel', kg=.012, c=KNP.tolist(), d=[5, 24, 18], seite='L'), dict(name='Kamera', frame='kopf', kg=.012, c=[30, 0, 45], d=[9, 25, 20], seite='C')]
json.dump(dict(frames={n: f['pos'].tolist() for n, f in K.frames.items()}, teile=KAUF), open(os.path.join(MINI, 'build', 'kauf.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=0, default=float)
SK2 = MINI; aus = q2[q2.index('# ---------- Export ----------'):]; exec(aus)
