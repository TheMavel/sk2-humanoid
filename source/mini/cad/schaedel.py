"""Schaedel des Kleinen als eigenes Standmodell: gleiche Form wie am Roboter, dazu steckbare Augen, Kiefer mit Achsstiften, Wirbelsaeule als Staender.
python -X utf8 schaedel.py  -> mini/schaedel/teile/<farbe>_<name>.stl (Druckmasse, Einbaulage), pruefung.json.  Koordinaten: Frame 'kopf' (x vorn, z oben), mm."""
import os, sys, json, numpy as np, manifold3d as m3
HIER = os.path.dirname(os.path.abspath(__file__)); MINI = os.path.dirname(HIER); sys.path.insert(0, os.path.join(os.path.dirname(MINI), 'cad'))
from geo import smin, smax, ell, cap, rbox
from skimage.measure import marching_cubes
AUS = os.path.join(MINI, 'schaedel', 'teile'); os.makedirs(AUS, exist_ok=True)
KF, G0 = .58, np.array([-13., 0, 1560]); gross = lambda P: (P+[.5, 0, 0])/KF+G0      # kopf-Frame -> Koordinaten von SK-1
klein = lambda *p: (np.array(p, float)-G0)*KF-[.5, 0, 0]
def koerper(fn, lo, hi, st=.5, tol=.012):
    """Vorzeichenabstand -> Manifold (eigene Rasterung: feiner als am Roboter, kein nachtraegliches Glaetten, darum keine Zacken)."""
    lo = np.array(lo, float)+.137*st; ax = [np.arange(lo[i], hi[i], st) for i in range(3)]; D = np.empty([len(a) for a in ax], np.float32)
    for k in range(0, len(ax[0]), 24): D[k:k+24] = fn(np.stack(np.meshgrid(ax[0][k:k+24], ax[1], ax[2], indexing='ij'), -1))
    D[np.abs(D) < 1e-4] = 1e-4; v, f, _, _ = marching_cubes(D, 0., spacing=(st,)*3); M = m3.Manifold(m3.Mesh(np.float32(v+lo), np.uint32(f[:, ::-1])))
    if M.volume() < 0: M = m3.Manifold(m3.Mesh(np.float32(v+lo), np.uint32(f)))
    assert M.status() == m3.Error.NoError and M.volume() > 0, M.status(); T = M.decompose(); assert len(T) == 1 or sorted(t.volume() for t in T)[-2] < .5, [round(t.volume(), 2) for t in T]
    return max(T, key=lambda t: t.volume()).simplify(tol)
def zyl(c, ax, r, l, seg=64, fase=0., r2=None):
    """Zylinder, Mitte c, Achse 'x' 'y' 'z', Laenge l, Fase an beiden Enden."""
    M = m3.Manifold.cylinder(l, r, r if r2 is None else r2, seg, True) if not fase else m3.Manifold.batch_hull([m3.Manifold.cylinder(l-2*fase, r, r, seg, True), m3.Manifold.cylinder(l, r-fase, r-fase, seg, True)])
    return M.rotate(dict(x=(0, 90, 0), y=(-90, 0, 0), z=(0, 0, 0))[ax]).translate([float(q) for q in c])
def quader(lo, hi, f=0.):
    lo, hi = np.array(lo, float), np.array(hi, float); e = hi-lo; W = lambda d: m3.Manifold.cube([float(q) for q in d], True)
    return (W(e) if not f else m3.Manifold.batch_hull([W(e-[2*f, 2*f, 0]), W(e-[2*f, 0, 2*f]), W(e-[0, 2*f, 2*f])])).translate([float(q) for q in (lo+hi)/2])
sechs = lambda sw, z0, z1, x=0.: m3.Manifold.cylinder(z1-z0, sw/3**.5, sw/3**.5, 6).rotate([0, 0, 30]).translate([x, 0, z0])      # Sechskant, Schluesselweite sw
summe = lambda L: m3.Manifold.batch_boolean(L, m3.OpType.Add)

# ---------- Schaedelschale ----------
def aussen(P):
    Q = gross(P); Q[..., 1] = np.abs(Q[..., 1]); d = ell(Q, (-8, 0, 1628), (92, 71, 74)); d = smin(d, ell(Q, (36, 0, 1606), (52, 52, 58)), 20)
    d = smin(d, cap(Q, (66, 34, 1590), (2, 65, 1592), 7.5, 6), 10); d = smin(d, rbox(Q, (60, 0, 1566), (22, 25, 18), 12), 14); d = smin(d, cap(Q, (82, 0, 1634), (68, 41, 1639), 7.5, 6), 12)
    d = smax(d, -(Q[..., 2]-1552-.10*(60-Q[..., 0])), 5); d = smax(d, -rbox(Q, (92, 29, 1613), (34, 18.5, 14.5), 11), 4)
    d = smax(d, -smax(cap(Q, (100, 0, 1602), (92, 0, 1583), 7, 11), -(Q[..., 1]-1.4), 1), 2); d = smax(d, -rbox(Q, (22, 80, 1622), (24, 14, 20), 11), 5); return d*KF
TIEF = 1.5                                                                    # Rillentiefe; am Roboter gingen die Rillen bisher durch
def schale(P):
    d0 = aussen(P); Q = gross(P); x, y, z = Q[..., 0], np.abs(Q[..., 1]), Q[..., 2]
    rille = np.minimum(np.maximum(np.abs(np.hypot(x+16, z-1604)-62)-1.4, 36-y), np.maximum(np.abs(y)-1.2, 1650-z))*KF
    d = smax(d0, -np.maximum(rille, -(d0+TIEF)), .35); d = np.maximum(d, -ell(Q, (-12, 0, 1628), (84, 64.5, 67.5))*KF); return d
ACHSE = np.array([8., 0, 7.]); X0 = -3.                                       # Kieferachse; Mitte der Oeffnung unten
AU = klein(60, 29, 1613); innen = lambda P: ell(gross(P), (-12, 0, 1628), (84, 64.5, 67.5))*KF
S = koerper(schale, (-54, -45, -9), (66, 45, 86)); S = S-quader((-26, -24.7, -30), (20, 24.7, -4), 2)-m3.Manifold.batch_hull([zyl((0, 0, 0), 'y', 13, 49.4), zyl((0, 0, -20), 'y', 20, 49.4)])      # Oeffnung wie am Roboter
fuell = koerper(lambda P: np.maximum(innen(P)-.8, np.abs(P[..., 0]-40.2)-1.2), (36, -40, 0), (44, 40, 80), .5)      # Wand hinter den Augen, 2,4 mm
S += fuell^summe([quader((38, q*AU[1]-13.4, AU[2]-11.4), (43, q*AU[1]+13.4, AU[2]+11.4), 2) for q in (-1, 1)])
S += summe([zyl((ACHSE[0], q*26.65, ACHSE[2]), 'y', 5.6, 4.1, fase=.6) for q in (-1, 1)])      # Augen fuer die Achsstifte
AX, AH = 41.4, 46.5                                                            # Augenkasten: Rueckwand, Vorderkante
kasten = lambda q, s, x1=AH, x0=AX: quader((x0, q*AU[1]-10.7-s, AU[2]-8.45-s), (x1, q*AU[1]+10.7+s, AU[2]+8.45+s), 2.3)
S -= summe([quader((AX, q*AU[1]-10.9, AU[2]-8.65), (70, q*AU[1]+10.9, AU[2]+8.65), 2.3) for q in (-1, 1)]);      # nach vorn offen: das Auge kommt von vorn hinein
S -= summe([quader((-6, -2.2, -2.2), (6, 2.2, 2.2)).rotate([45, 0, 0]).translate([40, float(q*AU[1]), float(AU[2])]) for q in (-1, 1)])      # Kabelloch auf der Spitze: druckt ohne Stuetze
VK = lambda s, y0, y1, q: quader((ACHSE[0]-2.5-s, min(q*y0, q*y1), ACHSE[2]-2.5-s), (ACHSE[0]+2.5+s, max(q*y0, q*y1), ACHSE[2]+2.5+s))      # Vierkant 5 mm
S -= summe([VK(.1, 18, 34, q) for q in (-1, 1)])
ST = [(36., 11.5), (36., -11.5), (48., 0.)]; S -= summe([zyl((x, y, -1), 'z', 2.1, 13, 32)+m3.Manifold.cylinder(1.9, 2.1, .25, 32).translate([x, y, 5.49]) for x, y in ST])      # drei Loecher fuer den Gaumen, oben spitz
n_ = np.array([.1, 0, 1])/1.01**.5; S = S.trim_by_plane([float(q) for q in n_], float((np.asarray(S.to_mesh().vert_properties)[:, :3]@n_).min())+.5)      # Gaumenflaeche plan: liegt beim Drucken auf
T = sorted(S.decompose(), key=lambda t: -t.volume()); print('Schaedel lose Teile', [round(t.volume(), 3) for t in T[1:]]); S = T[0]
versatz = lambda M, s: summe([M.translate([a*s, b*s, c*s]) for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))])
S2 = versatz(S, .2)                                                            # Schaedel mit 0,2 mm Luft

# ---------- Kiefer ----------
def kief(P):
    Q = gross(P); Q[..., 1] = np.abs(Q[..., 1]); d = cap(Q, (0, 59, 1578), (8, 53, 1538), 8, 9); d = smin(d, cap(Q, (8, 53, 1538), (74, 20, 1528), 9, 9.5), 8); d = smin(d, cap(Q, (74, 20, 1528), (82, -3, 1527), 9.5, 10.5), 6)
    d = smin(d, rbox(Q, (80, 0, 1521), (10, 14, 10), 6), 9); return smax(d, np.where(Q[..., 0] > 24, Q[..., 2]-1545.5-.10*(60-Q[..., 0]), -40), 1.2)*KF
J = koerper(kief, (-4, -44, -34), (66, 44, 20), .45); J -= S2; J -= summe([zyl((ACHSE[0], q*41.8, ACHSE[2]), 'y', 7.9, 10) for q in (-1, 1)])+summe([VK(.15, 20, 50, q) for q in (-1, 1)]); J = max(J.decompose(), key=lambda t: t.volume())
def kieferwinkel(M):
    b = lambda w: (lambda v: abs(v[v[:, 0] > 45, 2].min()-v[v[:, 0] < 28, 2].min()))(np.asarray(M.rotate([0, float(w), 0]).to_mesh().vert_properties)[:, :3]); return float(min(np.arange(-25, 25, .25), key=b))
KW = kieferwinkel(J); J = J.rotate([0, KW, 0]); J = J.trim_by_plane([0, 0, 1], J.bounding_box()[2]+.6).rotate([0, -KW, 0])      # Kinn und Kieferwinkel liegen beim Drucken auf, dort je eine kleine Standflaeche
# ---------- Achsstift mit Kappe (blau), aussen Sechskant wie eine Schraube ----------
def stift(q):
    M = zyl((ACHSE[0], q*39.45, ACHSE[2]), 'y', 7.5, 5.1, fase=.9)-m3.Manifold.cylinder(2.4, 3.5, 3.5, 6, True).rotate([90, 0, 0]).translate([ACHSE[0], q*42, ACHSE[2]])
    M += m3.Manifold.batch_hull([VK(-.05, 25, 38, q), VK(-.8, 23.6, 30, q)]); return M+summe([zyl((ACHSE[0]+a*2.45, q*32.2, ACHSE[2]+b*2.45), 'y', .32, 13, 12) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))])      # vier Quetschrippen gegen Spiel
# ---------- Augen: schwarzer Kasten mit Linse, blauer Ring ----------
def auge(q):
    c = lambda x: (x, q*AU[1], AU[2]); M = kasten(q, 0)+zyl(c(47.9), 'x', 6.7, 5, fase=.8)+m3.Manifold.sphere(4.06, 64).translate(c(48.3)); M -= zyl(c(50), 'x', 5.45, 2.6)-zyl(c(50), 'x', 3.85, 4)
    return M+summe([zyl((AX+2.6, q*AU[1]+a, AU[2]+b*8.45), 'x', .35, 4.4, 12) for a in (-5, 5) for b in (-1, 1)])
ring = lambda q: zyl((50., q*AU[1], AU[2]), 'x', 5.35, 2.5, fase=.3)-zyl((50, q*AU[1], AU[2]), 'x', 3.95, 6)
# ---------- Gaumen (schwarz), Zapfen nach oben ----------
def gaum(P):
    Q = gross(P); Q[..., 1] = np.abs(Q[..., 1]); A_ = [(44, 27), (72, 17), (80, -1)]; d = np.full(P.shape[:-1], 1e9)
    for (a, b), (c, e) in zip(A_[:-1], A_[1:]): p = np.stack([Q[..., 0]-a, Q[..., 1]-b], -1); u = np.array([c-a, e-b], float); h = np.clip(p@u/(u@u), 0, 1); d = np.minimum(d, np.linalg.norm(p-h[..., None]*u, axis=-1))
    zahn = np.maximum(0, np.cos(np.arctan2(Q[..., 1], Q[..., 0]-34)*13))**8; return smax(d-5.4+1.9*zahn, np.maximum(1543.6-Q[..., 2], Q[..., 2]-1556.5), 1.6)*KF
GA = koerper(gaum, (24, -24, -14), (60, 24, 10), .4); GA = GA+m3.Manifold.batch_hull([zyl((x, y, -7.2), 'z', 4.2, 4.6) for x, y in ST[:2]])+m3.Manifold.batch_hull([zyl((36, 0, -7.2), 'z', 4.2, 4.6), zyl((48, 0, -7.2), 'z', 4.2, 4.6)])      # Steg traegt die Zapfen
unter = lambda M, d: summe([M]+[M.translate([0, 0, h]) for h in d])            # nach oben verschmiert: einsetzbar von unten
GA -= unter(S2, (1.5, 3, 4.5, 6, 7.5, 9, 10.5, 12)); GA = max(GA.decompose(), key=lambda t: t.volume()); GA += summe([zyl((x, y, -2.), 'z', 1.95, 11.4, 32, fase=.5) for x, y in ST]); GA -= J
# ---------- Schaedelbasis (schwarz): Oberseite als Abdruck der Schale, von unten einsetzbar ----------
ZB = -9.; tri = S.to_mesh(); import trimesh; TM = trimesh.Trimesh(np.asarray(tri.vert_properties)[:, :3], np.asarray(tri.tri_verts), process=False)
def basis():
    st = .5; xs = np.arange(-33, 25+st, st); ys = np.arange(-28.5, 28.5+st, st); X, Y_ = np.meshgrid(xs, ys, indexing='ij'); H = np.full(X.shape, 99.)
    T_ = TM.triangles; n = TM.face_normals; T_ = T_[(n[:, 2] < -1e-3) & (T_[:, :, 2].min(1) < 24)]                              # nur nach unten zeigende Flaechen
    for t in T_:
        i0, i1 = np.searchsorted(xs, [t[:, 0].min(), t[:, 0].max()]); j0, j1 = np.searchsorted(ys, [t[:, 1].min(), t[:, 1].max()])
        if i0 >= i1 or j0 >= j1: continue
        x, y = X[i0:i1, j0:j1], Y_[i0:i1, j0:j1]; a, b, c = t; D = (b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(D) < 1e-9: continue
        u = ((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/D; v = ((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/D; w = 1-u-v; z = np.where((u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6), u*a[2]+v*b[2]+w*c[2], 99.); H[i0:i1, j0:j1] = np.minimum(H[i0:i1, j0:j1], z)
    from scipy.ndimage import minimum_filter, gaussian_filter
    H = minimum_filter(H, footprint=np.ones((3, 3)))-.2; r = np.hypot(X-X0, Y_); mitte = np.where(r < 13.5, 17., 17-(r-13.5)*1.1); oben = np.minimum(H, np.maximum(mitte, 8.5)); oben = np.maximum(oben, ZB+1.2)
    n0, n1 = X.shape; V = np.r_[np.c_[X.ravel(), Y_.ravel(), oben.ravel()], np.c_[X.ravel(), Y_.ravel(), np.full(X.size, ZB)]]; I = np.arange(X.size).reshape(n0, n1); a, b, c, d = I[:-1, :-1].ravel(), I[1:, :-1].ravel(), I[1:, 1:].ravel(), I[:-1, 1:].ravel(); N = X.size
    F = [np.c_[a, b, c], np.c_[a, c, d], np.c_[a, c, b]+N, np.c_[a, d, c]+N]; rand = np.r_[I[:, 0], I[-1, 1:], I[-2::-1, -1], I[0, -2:0:-1]]; p, q = rand, np.roll(rand, -1); F += [np.c_[p, q+N, q], np.c_[p, p+N, q+N]]
    M = m3.Manifold(m3.Mesh(np.float32(V), np.uint32(np.vstack(F)))); assert M.status() == m3.Error.NoError, M.status(); M = M if M.volume() > 0 else None
    huelle = m3.Manifold.batch_hull([zyl((X0, 0, ZB+.5), 'z', 16.2, 1, 96), m3.Manifold.cylinder(18, 1, 1, 128).scale([27.6, 26.4, 1]).translate([-4.2, 0, 3.2])]); return M.simplify(.01)^huelle      # Schale wie eine Schaedelbasis: unten rund wie die Bandscheibe, 45 Grad nach aussen
BA = basis(); BA = BA-sechs(13.25, ZB-1, 13.5, X0)-m3.Manifold.cylinder(4, 13.25/3**.5, 3.6, 6).rotate([0, 0, 30]).translate([X0, 0, 13.49]); BA += summe([zyl((X0+6.725*np.cos(a), 6.725*np.sin(a), 2.5), 'z', .35, 20, 12) for a in np.radians([0, 120, 240])]); BA -= versatz(J, .4);      # Quetschrippen gegen Spiel, in der Basis, damit die Wirbel frei ueber die Saeule gehen
BA -= summe([VK(.35, 22, 40, q) for q in (-1, 1)]); BA = max(BA.decompose(), key=lambda t: t.volume())
# ---------- Wirbel (weiss) und Scheiben (blau) ----------
HW, HS, NW = 11., 4., 3
def wirbel_f(P):
    x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]; r = np.hypot(x, y); d = np.maximum(r-(13.2-1.9*np.cos((z-HW/2)/HW*np.pi)), np.abs(z-HW/2)-HW/2); Q = np.stack([x, y, z], -1)
    d = smin(d, cap(Q, (-5, 9, 3.6), (-13.5, 22, 2.6), 4.4, 2.7), 4); d = smin(d, cap(Q, (-9, 5, 3.8), (-19, 0, 3.4), 3.6, 3.8), 4); d = smin(d, cap(Q, (-19, 0, 3.4), (-32, 0, 2.6), 3.8, 2.4), 3)
    d = smax(d, -(np.hypot(x+15.2, y)-2.6), 1.); return np.maximum(smax(d, z-HW, .8), -z)
W0 = koerper(wirbel_f, (-37, -27, -1), (17, 27, 13), .4); W0 -= sechs(13.3, -1, HW+1)
scheibe = zyl((0, 0, HS/2), 'z', 13.2, HS, 96, fase=1.1)-sechs(13.3, -1, HS+1)
Z0 = ZB-NW*HW-(NW+1)*HS                                                        # Oberseite der Fussplatte
wz = [Z0+HS+k*(HW+HS) for k in range(NW)]; sz = [Z0+k*(HW+HS) for k in range(NW+1)]
# ---------- Fuss (schwarz): Ring mit gewachsenen Armen, Saeule, schraege Flaeche fuer das Schild ----------
XF = 7.; NEIG = 28.; PL = np.array([49.5, 0, 6.4])
def fuss_f(P):
    x, y, z = P[..., 0], P[..., 1], P[..., 2]; r = np.hypot(x-XF, y); d = np.linalg.norm(np.maximum(np.stack([np.abs(r-41)-3.2, np.abs(z-2)-2.6], -1), 0), axis=-1)-2.2
    for a in np.radians([0, 72, 144, 216, 288]): d = smin(d, cap(P, (X0+8*np.cos(a), 8*np.sin(a), 5), (XF+41*np.cos(a), 41*np.sin(a), 2.6), 5.4, 3.6), 7)
    d = smin(d, np.maximum(np.hypot(x-X0, y)-(17-.35*z), np.abs(z)-9), 5); c, s = np.cos(np.radians(NEIG)), np.sin(np.radians(NEIG)); u = np.stack([(x-PL[0])*c-(z-PL[2])*s, y, (x-PL[0])*s+(z-PL[2])*c], -1)
    d = smin(d, rbox(u, (0, 0, -4.2), (7.6, 30.5, 4.2), 1.6), 3); return np.maximum(np.maximum(d, z-9), -z)
F0 = koerper(fuss_f, (-45, -52, -1), (62, 52, 12), .5); schraeg = lambda M: M.rotate([0, NEIG, 0]).translate([float(q) for q in PL])
from matplotlib.textpath import TextPath; from matplotlib.font_manager import FontProperties
def schrift(t, h):
    p = TextPath((0, 0), t, size=100, prop=FontProperties(fname='C:/Windows/Fonts/bahnschrift.ttf')); C = m3.CrossSection([np.float32(q[:-1]) for q in p.to_polygons()], m3.FillRule.NonZero); b = C.bounds(); k = h/(b[3]-b[1]); return C.translate([-(b[0]+b[2])/2, -(b[1]+b[3])/2]).scale([k, k])
TX = schrift('SK-2 MINI', 6.4).offset(.22, m3.JoinType.Round); tx = lambda z0, h: m3.Manifold.extrude(TX, h).rotate([0, 0, 90]).translate([0, 0, z0])      # liest von vorn (+x)
SL, SB, SD = 54., 11.2, 1.8; F0 -= schraeg(quader((-SB/2-.15, -SL/2-.15, -SD+.4), (SB/2+.15, SL/2+.15, 6)))
SCH = schraeg(quader((-SB/2, -SL/2, -SD+.45), (SB/2, SL/2, .45), .4)-tx(-5, 10)); F0 = F0.translate([0, 0, Z0-9]); SCH = SCH.translate([0, 0, Z0-9]); F0 += sechs(13., Z0-1, 12.4, X0)+m3.Manifold.cylinder(1, 13/3**.5, 13/3**.5-.8, 6).rotate([0, 0, 30]).translate([X0, 0, 12.4])

TEILE = dict(w_schaedel=S, w_kiefer=J, k_gaumen=GA, k_basis=BA, k_fuss=F0, b_schild=SCH, **{f'b_stift_{n}': stift(q) for n, q in (('L', 1), ('R', -1))}, **{f'k_auge_{n}': auge(q) for n, q in (('L', 1), ('R', -1))}, **{f'b_ring_{n}': ring(q) for n, q in (('L', 1), ('R', -1))},
             **{f'w_wirbel_{k+1}': W0.translate([X0, 0, z]) for k, z in enumerate(wz)}, **{f'b_scheibe_{k+1}': scheibe.translate([X0, 0, z]) for k, z in enumerate(sz)})
if __name__ == '__main__':
    import glob; [os.remove(p) for p in glob.glob(AUS+'/*.stl')]; ges = 0
    for n, M in TEILE.items():
        q = M.to_mesh(); t = trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False); t.export(f'{AUS}/{n}.stl'); b = np.array(M.bounding_box()).reshape(2, 3); ges += M.volume()
        print(f'{n:14s} {M.volume()/1000:6.1f} cm3  Stuecke {len(M.decompose())}  x {b[0][0]:.1f}..{b[1][0]:.1f}  y {b[0][1]:.1f}..{b[1][1]:.1f}  z {b[0][2]:.1f}..{b[1][2]:.1f}  {len(t.faces)}')
    print('massiv', round(ges*1.27e-3), 'g  Hoehe', round(max(M.bounding_box()[5] for M in TEILE.values())-min(M.bounding_box()[2] for M in TEILE.values()), 1), 'mm')
    N = list(TEILE); schwer = [(a, b, round((TEILE[a]^TEILE[b]).volume(), 2)) for i, a in enumerate(N) for b in N[i+1:]]; print('Ueberschneidungen mm3:', [q for q in schwer if q[2] > .01])
    def weg(namen, gegen, u, von=.4, bis=40, n=24):
        A = summe([TEILE[k] for k in namen]); B_ = summe([TEILE[k] for k in gegen]); u = np.array(u, float); v = [(round(float(h), 1), round((A.translate([float(q) for q in u*h])^B_).volume(), 2)) for h in np.linspace(von, bis, n)]; mx = max(v, key=lambda t: t[1]); return f'groesste Beruehrung {mx[1]} mm3 bei {mx[0]} mm'
    W3 = [k for k in TEILE if k[:8] in ('w_wirbel', 'b_scheib')]
    P = {'1 Gaumen von unten in den Schaedel': weg(['k_gaumen'], ['w_schaedel'], (0, 0, -1)), '2 Ringe in die Augen': weg(['b_ring_L'], ['k_auge_L'], (1, 0, 0), bis=6), '3 Augen von vorn': weg(['k_auge_L', 'k_auge_R', 'b_ring_L', 'b_ring_R'], ['w_schaedel'], (1, 0, 0)),
         '4 Kiefer von unten': weg(['w_kiefer'], ['w_schaedel', 'k_gaumen'], (0, 0, -1)), '5 Stifte von aussen': weg(['b_stift_L'], ['w_schaedel', 'w_kiefer'], (0, 1, 0)), '6 Schild': weg(['b_schild'], ['k_fuss'], (np.sin(np.radians(NEIG)), 0, np.cos(np.radians(NEIG))), bis=8),
         '7 Wirbel und Scheiben auf die Saeule': weg(W3, ['k_fuss'], (0, 0, 1), bis=80), '8 Basis auf die Saeule': weg(['k_basis'], ['k_fuss', 'b_scheibe_4'], (0, 0, 1)), '9 Kopf auf die Basis': weg(['w_schaedel', 'w_kiefer', 'k_gaumen', 'b_stift_L', 'b_stift_R'], ['k_basis', 'k_fuss'], (0, 0, 1), bis=60)}
    print('Zusammenbau:'); [print('  ', k, '->', v) for k, v in P.items()]
    m = np.array([M.volume() for M in TEILE.values()]); c = np.array([trimesh.Trimesh(np.asarray(M.to_mesh().vert_properties)[:, :3], np.asarray(M.to_mesh().tri_verts), process=False).center_mass for M in TEILE.values()]); print('Schwerpunkt', (m@c/m.sum()).round(1), 'Fussmitte x', XF)
