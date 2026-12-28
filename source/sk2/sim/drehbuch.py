"""Drehbuecher der Bewegungen fuer bewegung.py. Zeiten in s, Winkel in Grad, Orte in m. Fuss: (x, y, Drehung rad, Hoehe). Kurven laufen weich durch die Stuetzpunkte."""
import numpy as np
F0 = {0: (0, .085, 0, 0), 1: (0, -.085, 0, 0)}
def beide(d): return {k+s: v for k, v in d.items() for s in 'LR'}
def welle(t0, t1, hz, mitte, hub, ph=0.):
    """Schwingung um mitte, weich ein- und ausgeblendet, als Stuetzpunkte."""
    T = np.arange(t0, t1+1e-6, .25/hz); return [(float(t), float(mitte+hub*np.sin(2*np.pi*hz*(t-t0)+ph)*min(1, (t-t0)*2*hz, (t1-t)*2*hz))) for t in T]
def gruss():
    A = dict(schulter_vorR=[(0, 0), (.5, 0), (1.4, 32), (3.9, 32), (4.8, 0), (5.2, 2), (6.1, 38), (7.4, 38), (8.4, 0)], schulter_seitR=[(0, 8), (.5, 8), (1.4, 34), (3.9, 34), (4.8, 8), (6.1, 8), (7.4, 8), (8.4, 8)], schulter_drehR=[(0, 0), (.5, 0)]+welle(1.4, 3.9, 1.5, 48, 17)+[(4.8, 0), (5.2, 0), (6.1, -48), (7.4, -48), (8.4, 0)], ellbogenR=[(0, 16), (.5, 16)]+welle(1.4, 3.9, 1.5, 92, 7, 1.2)+[(4.8, 16), (5.2, 18), (6.1, 88), (7.4, 88), (8.4, 16)])
    return dict(T=8.8, gewicht=[(0, .5, 0), (.4, .5, 0), (1.3, .80, 0), (3.9, .80, 0), (4.8, .5, 0), (8.8, .5, 0)], kurven=dict(hoehe=[(0, .858), (5, .858), (6.2, .84), (7.3, .84), (8.3, .858)], b_seit=[(0, 0), (.4, 0), (1.3, 3), (3.9, 3), (4.8, 0)], b_dreh=[(0, 0), (.4, 0), (1.3, -5), (3.9, -5), (4.8, 0)], r_dreh=[(0, 0), (.4, 0), (1.3, -7), (3.9, -7), (4.8, 0)],
        b_nick=[(0, 0), (5.1, 0), (6.2, 20), (7.2, 20), (8.3, 0)], r_nick=[(0, 3), (5.1, 3), (6.2, 42), (7.2, 42), (8.3, 3)], schulter_vorL=[(0, 0), (5.2, 0), (6.2, -12), (7.3, -12), (8.3, 0)], kopf_dreh=[(0, 0), (.5, 0), (1.3, -12), (3.9, -12), (4.8, 0)], kopf_nick=[(0, 0), (5.1, 0), (6.1, 14), (7.2, 14), (8.3, 0)], **A,
        unterarm_drehR=[(0, -78), (.5, -78), (1.4, -158), (3.9, -158), (4.8, -78), (6.1, -120), (7.4, -120), (8.4, -78)], griffR=[(0, .3), (.6, .3), (1.3, 0), (3.9, 0), (4.8, .3)]))
def hocke(h1=.56, h2=.50, bn=26, rn=42):
    T = [0, .5, 1.7, 2.1, 3.2, 3.6, 4.7, 5.0, 6.1, 6.6]; H = [.858, .858, h1, h1, .865, .865, h2, h2, .860, .858]; f = lambda a, b: [(t, a if h > .7 else b) for t, h in zip(T, H)]
    return dict(T=6.8, kurven=dict(hoehe=list(zip(T, H)), b_nick=f(0, bn), r_nick=f(3, rn), **beide(dict(schulter_vor=f(2, 84), ellbogen=f(16, 14), schulter_seit=f(8, 10))), kopf_nick=f(0, -20)))
def kiste(kg=3., h=.50, bn=27, rn=36):
    tg, tl = 2.45, 7.55; y = .178; z0 = .31                                 # Griffe seitlich an der Kiste
    def hd(s): return dict(s='L' if s > 0 else 'R', punkte=[(.9, (.24, s*.24, .62)), (1.8, (.33, s*.235, .40)), (2.4, (.33, s*y, z0)), (tg+.4, (.33, s*y, z0)), (3.7, (.30, s*y, .66)), (4.4, (.27, s*y, .93)), (5.6, (.27, s*y, .93)), (6.3, (.30, s*y, .66)), (7.1, (.33, s*y, z0)), (tl+.1, (.33, s*y, z0)), (8.2, (.33, s*.235, .42)), (9.0, (.24, s*.24, .62))])
    return dict(T=10.2, haende=[hd(1), hd(-1)], last=[(tg, tl, kg)], kiste=dict(t=(tg, tl), kg=kg, gr=(.24, .33, .30), z=z0-.15), arm_kp=120.,
        kurven=dict(hoehe=[(0, .858), (.4, .858), (1.9, h), (2.8, h), (4.4, .85), (5.7, .85), (7.2, h), (7.8, h), (9.5, .858)], b_nick=[(0, 0), (.4, 0), (1.9, bn), (2.8, bn), (4.4, 0), (5.7, 0), (7.1, bn), (7.6, bn), (9.5, 0)], r_nick=[(0, 3), (.4, 3), (1.9, rn), (2.8, rn), (4.4, 0), (5.7, 0), (7.1, rn), (7.6, rn), (9.5, 3)],
        **beide(dict(ellbogen=[(0, 16), (1.9, 20), (2.8, 20), (4.2, 75), (5.7, 75), (7.2, 20), (9.5, 16)], schulter_vor=[(0, 0), (1.9, 62), (2.8, 62), (4.4, 15), (5.7, 15), (7.2, 62), (9.5, 0)], schulter_seit=[(0, 8), (9.5, 8)], griff=[(0, .2), (1.6, 0), (2.4, 0), (2.6, .75), (7.6, .75), (7.9, 0), (9.2, .3)])), kopf_nick=[(0, 0), (1.5, 10), (2.8, 10), (4.4, 12), (5.7, 12), (7.2, 10), (9.5, 0)]))
def sitzen(zs=.46, xs=-.235, rn=54, auf=1.9, bn=30):
    a, b = 2.35, 5.3; h0, h1 = zs+.028, zs+.052; te = b+auf               # Sitzhoehe wie ein normaler Stuhl
    return dict(T=te+1.4, kasten=[(-.72, -.12, -.27, .27, zs)], stuhl=dict(x=(-.60, -.12), y=(-.23, .23), z=zs), sitz=[(a, b)], sitz_xy=(xs, 0.), arm_kp=120.,
        kurven=dict(hoehe=[(0, .858), (.4, .858), (2.2, h1), (2.8, h0), (4.7, h0), (b, h1), (te, .858)], b_nick=[(0, 0), (.4, 0), (1.9, 28), (2.35, 27), (3.2, -6), (4.0, -6), (4.95, bn), (b+.5, bn), (te, 0)], r_nick=[(0, 3), (.4, 3), (1.9, 50), (2.35, 48), (3.2, 4), (4.0, 4), (4.95, rn), (b+.5, rn-4), (te, 3)],
        **beide(dict(schulter_vor=[(0, 0), (.4, 0), (1.9, 75), (2.4, 70), (3.3, 22), (4.0, 22), (4.95, 85), (b+.5, 80), (te, 0)], ellbogen=[(0, 16), (1.9, 15), (2.4, 20), (3.3, 62), (4.0, 62), (4.95, 12), (te, 16)], schulter_seit=[(0, 8), (7, 8)])), kopf_nick=[(0, 0), (1.9, -18), (3.2, 0), (4.0, 0), (4.95, -20), (te, 0)], kopf_dreh=[(0, 0), (3.1, 0), (3.6, 22), (4.0, 0)]))
def treppe(h=.17, l=.29, n=3, TS=1.60, dsp=.50, lehn=30, ab0=1.0):
    """Stufe um Stufe. Der Knoechel laesst nur 30 Grad zu, darum hebt zuerst die Ferse ab und die Fussspitze zeigt nach unten, bis der Fuss vor dem Knie ist."""
    x0 = .205; K = [(x0+l*i, 3., -.4, .4, h*(i+1)) for i in range(n)]; S, t = [], ab0; f = 1; W = TS-dsp; H = [(0, .858), (.4, .858), (ab0-.1, .850), (ab0+W, .850)]; k0 = -1; ort = {0: (0., 0.), 1: (0., 0.)}
    for i in range(n+1):
        k = min(i, n-1); sg = 1 if f == 0 else -1; y = sg*.085; xs, zs = ort[1-f]; xa, za = ort[f]; xe, ze = x0+l*k+.075, h*(k+1); z = lambda r: .0668+r
        if i == n: B = [(.20, xa-.02, z(za+.13), 34), (.38, xa+.02, z(zs+.13), 38), (.60, xs-.10, z(zs+.14), 28), (.82, xs-.02, z(zs+.06), 8)]
        elif i == 0: B = [(.22, xs-.03, z(zs+.07), 34), (.45, xs-.01, z(zs+h+.055), 30), (.66, xs+.10, z(zs+h+.062), 8), (.85, xe-.03, z(ze+.03), 0)]
        else: B = [(.20, xa-.02, z(za+.13), 34), (.36, xa+.02, z(zs+.13), 40), (.52, xs-.09, z(zs+.17), 36), (.64, xs-.01, z(zs+h+.055), 26), (.77, xs+.10, z(zs+h+.062), 8), (.90, xe-.03, z(ze+.03), 0)]
        S.append(dict(f=f, ab=t, auf=t+W, zu=(xe, y, 0, ze), ds=dsp-.03, sig=.045, bahn=[(t+W*u, x, y, zz, ni, 0) for u, x, zz, ni in B])); ort[f] = (xe, ze)
        if i < n: H += [(t+W+dsp, .868+h*i), (t+W+dsp+W*.55, .850+h*(i+1)), (t+TS+W, .850+h*(i+1))]
        t += TS; f = 1-f
    H = H[:-1]+[(t+.7, .858+h*n)]; te = ab0+TS*n
    arm = lambda s: [(0, 0), (.6, 0)]+[(ab0+TS*i+W, (22 if (i % 2 == 0) == (s > 0) else -14)) for i in range(n+1)]+[(t+.7, 0)]
    return dict(T=t+1.3, kasten=K, stufen=dict(x0=x0, h=h, l=l, n=n), schritte=S, sigs=dict(hoehe=.06), kurven=dict(hoehe=H, b_nick=[(0, 0), (ab0-.1, 10), (te, 10), (t+.6, 0)], r_nick=[(0, 3), (ab0-.1, lehn), (te, lehn), (t+.6, 3)], schulter_vorL=arm(1), schulter_vorR=arm(-1), **beide(dict(ellbogen=[(0, 16), (.8, 42), (t-.2, 42), (t+.7, 16)])), kopf_nick=[(0, 0), (.6, 2), (t-.4, 2), (t+.6, 0)]))
def schuss():
    return dict(T=4.6, schritte=[dict(f=1, ab=1.35, auf=3.1, zu=(0, -.085, 0, 0), ds=.85, zmp_d=(0, .006), fest=2.2, sig=.035, bahn=[(1.75, -.20, -.10, .16, 22, 0), (2.02, -.31, -.105, .24, 38, 0), (2.22, -.02, -.105, .115, 4, 0), (2.34, .30, -.105, .16, -14, 0), (2.46, .43, -.10, .24, -24, 0), (2.75, .14, -.09, .16, -6, 0)])], ball=dict(x=(.335, -.105, .11), r=.11, m=.42, f=1),
        kurven=dict(hoehe=[(0, .858), (.5, .858), (1.3, .848), (3.1, .848), (4., .858)], b_nick=[(0, 0), (1.3, 2), (2.0, 10), (2.4, -4), (3.1, 0)], r_nick=[(0, 3), (1.3, 5), (2.0, 13), (2.4, 9), (3.2, 3)], b_dreh=[(0, 0), (1.4, 0), (2.0, -14), (2.4, 12), (3.1, 0)], r_dreh=[(0, 0), (1.4, 0), (2.0, 10), (2.4, -14), (3.1, 0)],
        schulter_vorL=[(0, 0), (1.4, 5), (2.0, 48), (2.4, -28), (3.2, 0)], schulter_vorR=[(0, 0), (1.4, 0), (2.0, -34), (2.4, 38), (3.2, 0)], schulter_seitL=[(0, 8), (1.4, 28), (2.4, 34), (3.4, 8)], schulter_seitR=[(0, 8), (1.4, 18), (2.4, 24), (3.4, 8)], **beide(dict(ellbogen=[(0, 16), (1.4, 30), (2.4, 35), (3.4, 16)])), kopf_nick=[(0, 0), (1.2, 18), (2.3, 18), (2.9, -4), (3.6, 0)]))
def waage():
    a, b = 1.7, 6.2
    return dict(T=9.2, schritte=[dict(f=1, ab=a, auf=8.0, zu=(0, -.085, 0, 0), ds=1.1, frei=6.9, hub=.03, gipfel=.25)], kurven=dict(hoehe=[(0, .858), (1.5, .85), (4., .845), (6., .845), (8, .85), (8.8, .858)], b_nick=[(0, 0), (1.7, 0), (4.0, 28), (5.4, 28), (7.3, 0)], r_nick=[(0, 3), (1.7, 3), (4.0, 60), (5.4, 60), (7.3, 3)],
        huefte_vorR=[(0, 15), (1.7, 24), (2.05, 27), (2.8, 6), (4.0, -23), (5.4, -23), (6.4, 6), (7.0, 22)], knieR=[(0, 36), (1.7, 58), (2.05, 68), (2.8, 58), (4.0, 7), (5.4, 7), (6.4, 56), (7.0, 58)], fuss_nickR=[(0, 18), (2.05, 18), (4.0, -30), (5.4, -30), (6.4, 10), (7.0, 16)], huefte_seitR=[(0, 0), (4, 2), (7, 0)], huefte_drehR=[(0, 0)], fuss_seitR=[(0, 0)],
        **beide(dict(schulter_seit=[(0, 8), (1.2, 10), (3.4, 82), (5.6, 82), (7.6, 8)], ellbogen=[(0, 16), (3.4, 5), (5.6, 5), (7.6, 16)], griff=[(0, .3), (3, .05), (5.6, .05), (7.6, .3)])), kopf_nick=[(0, 0), (1.7, 0), (4, -25), (5.4, -25), (7.3, 0)]))
def boxen():
    G_ = dict(vorL=52, vorR=46, ell=98); s_vL, s_vR, s_eL, s_eR, s_r, s_sL = ([(0, x), (.8, y)] for x, y in ((0, 52), (0, 46), (16, 98), (16, 98), (0, 6), (8, 12))); w = [(0, .5, 0), (.8, .5, 0)]
    def schlag(t, v, x, h1, h2, r, wo):                                   # Arm strecken in .28 s, .06 s halten, .34 s zurueck
        v.extend([(t, x), (t+.28, 86), (t+.34, 86), (t+.68, x)]); h1.extend([(t, 98), (t+.28, 8), (t+.34, 8), (t+.68, 98)]); h2.extend([(t-.05, 6), (t+.31, r), (t+.68, 6)]); w.extend([(t-.05, .5, 0), (t+.31, wo, 0), (t+.68, .5, 0)])
    def jab(t): schlag(t, s_vL, 52, s_eL, s_r, -6, .57)
    def cross(t): schlag(t, s_vR, 46, s_eR, s_r, 21, .62)
    def haken(t): s_sL.extend([(t, 12), (t+.24, 64), (t+.42, 64), (t+.78, 12)]); s_vL.extend([(t, 52), (t+.24, 60), (t+.42, 72), (t+.78, 52)]); s_eL.extend([(t, 98), (t+.24, 86), (t+.42, 86), (t+.78, 98)]); s_r.extend([(t-.05, 6), (t+.16, 14), (t+.50, -10), (t+.85, 6)]); w.extend([(t-.05, .5, 0), (t+.45, .43, 0), (t+.85, .5, 0)])
    jab(1.2); jab(2.1); cross(2.85); jab(4.0); cross(4.75); haken(5.5); e = 7.0
    for s, x in ((s_vL, 0), (s_vR, 0), (s_eL, 16), (s_eR, 16), (s_r, 0), (s_sL, 8)): s.extend([(e-.2, s[-1][1]), (e+.8, x)])
    w.extend([(8., .5, 0)]); hb = welle(1., 6.8, 1.4, .80, .008)
    return dict(T=8.4, fuss={0: (.13, .10, 0, 0), 1: (-.13, -.12, -.33, 0)}, gewicht=w, arm_kp=400., sig=.04, sigs=dict(hoehe=.05), kurven=dict(hoehe=[(0, .845), (.7, .80)]+hb[1:-1]+[(6.9, .80), (7.8, .845)], r_dreh=s_r, r_nick=[(0, 3), (.8, 12), (6.9, 12), (7.8, 3)], b_nick=[(0, 0), (.8, 4), (6.9, 4), (7.8, 0)], schulter_vorL=s_vL, schulter_vorR=s_vR, ellbogenL=s_eL, ellbogenR=s_eR, schulter_seitL=s_sL, schulter_seitR=[(0, 8), (.8, 12), (6.9, 12), (7.8, 8)], schulter_drehL=[(0, 0), (.8, -8), (5.5, -8), (5.74, -42), (5.92, -42), (6.28, -8), (6.9, -8), (7.8, 0)], schulter_drehR=[(0, 0), (.8, -8), (6.9, -8), (7.8, 0)], **beide(dict(griff=[(0, .3), (.7, 1), (7, 1), (7.8, .3)])), kopf_nick=[(0, 0), (.8, 8), (7, 8), (7.8, 0)]))
def tanz(b=.55):
    """Viertel = b Sekunden. Teil 1: Hueftschwung mit Armen, Teil 2: Seittipps, Teil 3: Welle durch beide Arme."""
    t0 = .6; B = lambda i: t0+b*i; wg, hh, bs, bd, rd = [(0, .5, 0), (t0, .5, 0)], [(0, .858), (t0, .845)], [(0, 0), (t0, 0)], [(0, 0), (t0, 0)], [(0, 0), (t0, 0)]
    for i in range(1, 9): s = 1 if i % 2 else -1; wg.append((B(i), .5+s*.25, 0)); hh += [(B(i)-b/2, .842), (B(i), .820)]; bs.append((B(i), s*3.5)); bd.append((B(i), -s*9)); rd.append((B(i), s*12))
    S = []; t = B(9)+.05
    for i in range(4): f = 1 if i % 2 == 0 else 0; sg = 1 if f == 0 else -1; S += [dict(f=f, ab=t, auf=t+.40, zu=(.03, sg*.205, sg*.18, 0), hub=.045, ds=.33), dict(f=f, ab=t+.80, auf=t+1.18, zu=(0, sg*.085, 0, 0), hub=.045, ds=.30)]; t += 1.62
    te = t; vL, vR, eL, eR, sL, sR = ([(0, a), (t0, a)] for a in (0, 0, 16, 16, 8, 8))
    for i in range(1, 9): s = i % 2; vL.append((B(i), 58 if s else 8)); vR.append((B(i), 8 if s else 58)); eL.append((B(i), 88 if s else 50)); eR.append((B(i), 50 if s else 88)); sL.append((B(i), 14)); sR.append((B(i), 14))
    for i in range(4): a = B(9)+.05+1.62*i; r = i % 2 == 0; (sR if r else sL).extend([(a+.45, 72), (a+1.2, 20)]); (sL if r else sR).extend([(a+.45, 24), (a+1.2, 20)]); [q.extend([(a+.45, 30), (a+1.2, 15)]) for q in (vL, vR)]; (eR if r else eL).extend([(a+.45, 12), (a+1.2, 60)]); (eL if r else eR).extend([(a+.45, 92), (a+1.2, 60)])
    w0 = te+.2
    for q in (sL, sR): q.append((w0+.5, 80))
    for q in (vL, vR): q.append((w0+.5, 5))
    dL, dR = [(0, 0), (w0, 0)], [(0, 0), (w0, 0)]
    for k in range(2):                                                    # Welle: rechter Ellbogen, rechte Schulter, Rumpf, linke Schulter, linker Ellbogen
        a = w0+.7+k*1.5
        for q, d, x0, x1 in ((eR, 0, 10, 62), (sR, .18, 80, 56), (sL, .52, 80, 56), (eL, .70, 10, 62)): q.extend([(a+d, x0), (a+d+.24, x1), (a+d+.50, x0)])
        bs.extend([(a+.30, -4), (a+.60, 4)]) if k else bs.extend([(a-.05, 0), (a+.30, -4), (a+.60, 4)])
        dR.extend([(a, 0), (a+.24, 40), (a+.5, 0)]); dL.extend([(a+.7, 0), (a+.94, 40), (a+1.2, 0)])
    e = w0+3.9
    for q, x in ((sL, 8), (sR, 8), (vL, 0), (vR, 0), (eL, 16), (eR, 16), (dL, 0), (dR, 0), (bs, 0), (rd, 0), (bd, 0)): q.append((e+.8, x))
    bs.insert(2+8, (B(9), 0)); bd.insert(2+8, (B(9), 0)); rd.insert(2+8, (B(9), 0)); wg += [(B(9), .5, 0)]; hh += [(B(9), .838), (te, .842), (e+.6, .858)]
    # Gewicht gilt nur im ersten Teil, danach fuehren die Schritte
    return dict(T=e+1.2, tanz=True, gewicht1=(wg, B(9)), schritte=S, ds=.33, sig=.045, kurven=dict(hoehe=hh, b_seit=sorted(bs), b_dreh=sorted(bd), r_dreh=sorted(rd), r_nick=[(0, 3)], schulter_vorL=vL, schulter_vorR=vR, ellbogenL=eL, ellbogenR=eR, schulter_seitL=sL, schulter_seitR=sR, schulter_drehL=dL, schulter_drehR=dR, kopf_dreh=[(0, 0)]+[(B(i), (-1)**i*14) for i in range(1, 9)]+[(B(9), 0), (w0+.7, -25), (w0+1.4, 25), (w0+2.2, -25), (w0+2.9, 25), (e+.6, 0)]))
def drehen(w=36., n=5, TS=.78):
    S, t = [], .9; r = .085
    for i in range(1, n+1):
        a = np.radians(w*i)
        for f in (0, 1): sg = 1 if f == 0 else -1; c = np.array([.05, 0]); m = c-np.array([np.cos(a), np.sin(a)])*.05; S.append(dict(f=f, ab=t, auf=t+TS-.34, zu=(m[0]-sg*r*np.sin(a), m[1]+sg*r*np.cos(a), a, 0), hub=.04, ds=.31)); t += TS
    arm = lambda s: [(0, 0), (.8, 0)]+[(x['auf'], (14 if (x['f'] == 1) == (s > 0) else -12)) for x in S]+[(t+.5, 0)]
    return dict(T=t+1., schritte=S, sig_dreh=.25, kurven=dict(hoehe=[(0, .858), (.7, .85), (t, .85), (t+.7, .858)], r_dreh=[(0, 0), (.6, 0), (1.1, 12), (t-1., 12), (t, 0)], r_nick=[(0, 3)], schulter_vorL=arm(1), schulter_vorR=arm(-1), **beide(dict(ellbogen=[(0, 16), (.8, 34), (t-.2, 34), (t+.6, 16)])), kopf_dreh=[(0, 0), (.6, 0), (1., 28), (t-1.3, 28), (t-.2, 0)]))
def sprung(v0=1.0, dz=0.):                                                    # dz: Schwerpunkt anderer Koerper liegt hoeher oder tiefer
    """Hocksprung: Schwerpunkt holt aus, drueckt mit wachsender Kraft ab, fliegt, faengt ab."""
    import bewegung as b
    g = 9.81; dt = .001; z0 = None; tf = 2*v0/g; ta, tb, tc = .5, 1.4, 1.45; ts = .26; T = 4.6
    # Schwerpunkt: Stand z0 -> Hocke zl -> Absprung za mit v0, a = -g -> Flug -> Landung za mit -v0 -> Hocke zl2 -> Stand
    def quint(t, T_, a, b2):                                              # Rand: Ort, Tempo, Beschleunigung
        M = np.array([[1, 0, 0, 0, 0, 0], [0, 1, 0, 0, 0, 0], [0, 0, 2, 0, 0, 0], [1, T_, T_**2, T_**3, T_**4, T_**5], [0, 1, 2*T_, 3*T_**2, 4*T_**3, 5*T_**4], [0, 0, 2, 6*T_, 12*T_**2, 20*T_**3]]); c = np.linalg.solve(M, np.r_[a, b2]); p = np.polynomial.polynomial; return p.polyval(t, c), p.polyval(t, p.polyder(c)), p.polyval(t, p.polyder(c, 2))
    zs, zl, za, zl2 = .985+dz, .865+dz, .995+dz, .86+dz; t1 = tc+ts; t2 = t1+tf; tt = np.arange(0, T+dt, dt); Z = np.zeros((3, len(tt))); Z[0] = zs
    for a, e, A, E in ((ta, tb, (zs, 0, 0), (zl, 0, 0)), (tb, tc, (zl, 0, 0), (zl, 0, 0)), (tc, t1, (zl, 0, 0), (za, v0, 0)), (t2, t2+.42, (za, -v0, 6.), (zl2, 0, 2.)), (t2+.42, t2+1.5, (zl2, 0, 2.), (zs, 0, 0))):
        i = (tt >= a) & (tt < e); Z[:, i] = quint(tt[i]-a, e-a, A, E)
    i = (tt >= t1) & (tt < t2); u = tt[i]-t1; Z[:, i] = za+v0*u-g*u*u/2, v0-g*u, -g+0*u
    return dict(T=T, flug=[(t1, t2)], comz=(tt, *Z), l_flug=-(za-.068)+.008, anziehen=.05, arm_kp=300., kurven=dict(hoehe=[(0, .858)], b_nick=[(0, 0), (ta, 0), (tb, 14), (tc, 14), (t1, 2), (t2, 4), (t2+.42, 14), (t2+1.4, 0)], r_nick=[(0, 3), (ta, 3), (tb, 32), (tc, 32), (t1, 6), (t2, 8), (t2+.42, 28), (t2+1.4, 3)], **beide(dict(schulter_vor=[(0, 0), (ta, 0), (tb, -22), (tc+.05, -20), (t1+.05, 60), (t2, 50), (t2+.4, 40), (t2+1.4, 0)], ellbogen=[(0, 16), (tb, 16), (t1, 50), (t2+.4, 40), (t2+1.4, 16)], schulter_seit=[(0, 8), (t1, 12), (t2+1.4, 8)])), kopf_nick=[(0, 0), (tb, -16), (t1, -8), (t2+.4, -10), (t2+1.4, 0)]))
STUECKE = dict(gruss=gruss, hocke=hocke, kiste=kiste, sitzen=sitzen, treppe=treppe, schuss=schuss, waage=waage, boxen=boxen, tanz=tanz, drehen=drehen, sprung=sprung)
def lauf(n):
    import bewegung as b, konzept, gang, io, contextlib, os, warnings; warnings.filterwarnings('ignore'); os.chdir(b.HIER); o = io.StringIO()
    with contextlib.redirect_stdout(o): L = b.spiele(STUECKE[n](), feder=konzept.feder_fn(gang)); np.savez_compressed(f'bew_{n}.npz', **L)
    print('====', n, '\n'+o.getvalue(), flush=True)
