"""Bewegungen in der eigenen Physik: Drehbuch (Fussorte, Haltungskurven, Handwege, Lasten, Kaesten) -> Ganzkoerper-QP -> Motoren mit Grenzen -> Koerper.
Gleiche Bausteine wie gang.py. Neu: die zwei Wadenmotoren werden einzeln begrenzt, Stufen, Stuhl, Last in den Haenden, Flugphasen.
python -X utf8 bewegung.py <name|alle> ; Drehbuecher in drehbuch.py, Ergebnis bew_<name>.npz
"""
import sys, os, json, time, numpy as np
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d
import plan2, dyn, dyn2, qp, gang as g
from gang import B, par, off, ax, m, c, I, n, N, IX, GEL, J_, KS, DS, FUSS, ECK, G, IR, HB, pd_rot, glatt, RAND
PK, DA, W0, JM, PV = g.PK, g.DA, g.W0, g.JM, g.PV
HIER = os.path.dirname(os.path.abspath(__file__)); GR = np.radians
LO, HI = g.LO, g.HI
UA = [IX['unterarmL'], IX['unterarmR']]; HAND = np.array([-.004, 0, -.305])      # Griffmitte im Unterarm
WADE = [(J_['fuss_nick'+s], J_['fuss_seit'+s]) for s in 'LR']; RD = DA/PK          # Dauerkraft als Anteil der Spitzenkraft
ARMG = [j for j, x in enumerate(GEL) if x.startswith(('schulter', 'ellbogen'))]
# Sitzflaeche: Rueckseite der Oberschenkel und Unterkante der Huefte; Stuhl mit Polster
SITZ = [(IX['oberschenkel'+s], (-.062, y, z)) for s in 'LR' for y in (-.02, .05) for z in (-.09, -.21)]+[(IX['h2'+s], (x, y, -.040)) for s in 'LR' for x in (-.055, .03) for y in (-.03, .045)]
KB = np.array([f for f in FUSS for _ in ECK]+[b for b, _ in SITZ]); KP = np.array([e for _ in FUSS for e in ECK]+[x if B['L'][b][0][-1] == 'L' else (x[0], -x[1], x[2]) for b, x in SITZ], float); KW = np.array([(4e4, 250., 4e4, 150.)]*8+[(3.5e3, 90., 5e3, 60.)]*len(SITZ))
D4 = np.array([(.5, 0, 1), (-.5, 0, 1), (0, .5, 1), (0, -.5, 1.)]); ECKR = np.array([(e[0]+(RAND if e[0] < 0 else -RAND), e[1]+(RAND if e[1] < 0 else -RAND), e[2]) for e in ECK])

def motoren(tm, om):
    """Gelenkmomente -> Anteil der Spitzenkraft je Motor (Waden als zwei Motoren: Summe nickt, Differenz kippt), begrenzt auf die Kennlinie."""
    x, y = tm/PK, om/W0
    for a, b in WADE: x[a], x[b] = x[a]+x[b], x[a]-x[b]; y[a], y[b] = y[a]+y[b], y[a]-y[b]
    gr = np.where(x*y > 0, np.clip(2*(1-abs(y)), 0, 1), 1.); xr = x.copy(); x = np.clip(x, -gr, gr); t = x.copy()
    for a, b in WADE: t[a], t[b] = (x[a]+x[b])/2, (x[a]-x[b])/2
    return t*PK, x, y, float(np.max(abs(xr)-gr))
class Kurve:
    def __init__(s, P, tt, sig=.05):
        P = sorted(P); T = np.array([p[0] for p in P], float); Y = np.array([p[1] for p in P], float); dt = tt[1]-tt[0]
        y = np.interp(tt, T, Y) if len(P) == 1 else PchipInterpolator(T, Y, extrapolate=False)(np.clip(tt, T[0], T[-1])); s.y = gaussian_filter1d(y, sig/dt, mode='nearest', axis=0); s.v = np.gradient(s.y, dt, axis=0); s.a = np.gradient(s.v, dt, axis=0)
def drehlage(yaw, nick, seit):
    """Rz(yaw) Ry(nick) Rx(seit) als Feld, dazu Winkelgeschwindigkeit und -beschleunigung in Weltachsen."""
    cy, sy, cp, sp, cr, sr = np.cos(yaw), np.sin(yaw), np.cos(nick), np.sin(nick), np.cos(seit), np.sin(seit)
    R = np.stack([np.stack([cy*cp, cy*sp*sr-sy*cr, cy*sp*cr+sy*sr], -1), np.stack([sy*cp, sy*sp*sr+cy*cr, sy*sp*cr-cy*sr], -1), np.stack([-sp, cp*sr, cp*cr], -1)], -2); return R
def drehrate(R, dt):
    D = np.gradient(R, dt, axis=0)@np.swapaxes(R, 1, 2); w = np.stack([D[:, 2, 1]-D[:, 1, 2], D[:, 0, 2]-D[:, 2, 0], D[:, 1, 0]-D[:, 0, 1]], 1)/2; return w, np.gradient(w, dt, axis=0)

def spiele(S, feder=None, stoer=None, mu=.7, dt=2.5e-4, sub=4, zeige=True, k_dcm=3.5, lehnen=.6, tot=.012):
    """S: Drehbuch (dict). Felder: T, fuss {0,1: (x, y, yaw, z)}, schritte [...], gewicht [(t, Anteil links, dx)], kurven {name: [(t, Wert)]}, haende [...], last [(t0, t1, kg)], kasten [...], flug [(t_ab, t_auf)], sitz [(t0, t1)], ball {...}."""
    dtc = dt*sub; K = int(S['T']/dtc); tt = np.arange(K+1)*dtc; KU = S.get('kurven', {}); sig = S.get('sig', .05); KA = np.array(S.get('kasten', []), float).reshape(-1, 5); t_w = time.time()
    f0 = {k: np.array(v, float) for k, v in S.get('fuss', {0: (0, .085, 0, 0), 1: (0, -.085, 0, 0)}).items()}; ku = lambda nm, d=0.: Kurve([(t, x) for t, x in KU.get(nm, [(0, d)])], tt, S.get('sigs', {}).get(nm, sig))
    # ---- Fussplan: Stand (Ort, Drehung, Hoehe) je Fuss ueber der Zeit, Schwungphasen ----
    st = {0: [(0., f0[0])], 1: [(0., f0[1])]}; SW = sorted(S.get('schritte', []), key=lambda s: s['ab'])
    for s in SW: s['zu'] = np.array(s['zu'], float); st[s['f']].append((s['auf'], s['zu']))
    def stand(f, t): return [p for a, p in st[f] if a <= t+1e-9][-1]
    ZO = np.array([S.get('zmp_x', .050), 0.]); dreh = lambda y: np.array([[np.cos(y), -np.sin(y)], [np.sin(y), np.cos(y)]]); mi = lambda p: p[:2]+dreh(p[2])@ZO
    # ---- Druckpunkt-Plan: Mitte zwischen den Fuessen, vor jedem Abheben ganz auf den Standfuss ----
    if 'zmp' in S: kt, kz = zip(*S['zmp'])
    else:
        ds = S.get('ds', .35); kt, kz = [0.], [(mi(f0[0])+mi(f0[1]))/2]; ge = S.get('gewicht')
        for i, s in enumerate(SW):
            zst = mi(stand(1-s['f'], s['ab']))+np.array(s.get('zmp_d', (0, 0))); vor = kt[-1]; a = s['ab']-s.get('ds', ds)
            if a > vor+.05: kt.append(a); kz.append(kz[-1])
            kt.append(s['ab']-.01); kz.append(zst); kt.append(s['auf']+.01); kz.append(zst); nx = SW[i+1] if i+1 < len(SW) else None; de = s['auf']+s.get('ds', ds)
            if nx is None or nx['ab']-nx.get('ds', ds) > de-.02: kt.append(de); kz.append((mi(s['zu'])+mi(stand(1-s['f'], s['auf'])))/2)
        kt.append(S['T']+3); kz.append(kz[-1])
        if S.get('gewicht1'):                                             # Gewichtsverlagerung nur im ersten Teil (Tanz), danach fuehren die Schritte
            Q, bis = S['gewicht1']; a_, b_ = mi(f0[0]), mi(f0[1]); j_ = [i for i, t_ in enumerate(kt) if t_ > bis]; kt = [t_ for t_, *_ in Q]+[kt[i] for i in j_]; kz = [w*a_+(1-w)*b_ for _, w, _ in Q]+[kz[i] for i in j_]
    kz = np.array(kz); zr = np.stack([np.interp(tt, kt, kz[:, e]) for e in (0, 1)], 1)
    if S.get('gewicht'):
        Q = S['gewicht']; wl = Kurve([(z[0], z[1]) for z in Q], tt, .06).y; dx = Kurve([(z[0], z[2]) for z in Q], tt, .06).y
        for k in range(K+1):
            a, b2 = stand(0, tt[k]), stand(1, tt[k]); zr[k] = wl[k]*mi(a)+(1-wl[k])*mi(b2)+dreh((a[2]+b2[2])/2)@np.array([dx[k], 0])
    zr = gaussian_filter1d(zr, .03/dtc, axis=0, mode='nearest')
    # ---- Haltungskurven ----
    hz = Kurve(KU.get('hoehe', [(0, .858)]), tt, S.get('sigs', {}).get('hoehe', sig)); fy = np.array([(stand(0, t)[2]+stand(1, t)[2])/2 for t in tt]); fy = gaussian_filter1d(fy, S.get('sig_dreh', .18)/dtc, mode='nearest')
    RB = drehlage(fy+GR(ku('b_dreh').y), GR(ku('b_nick').y), GR(ku('b_seit').y)); wB, aB = drehrate(RB, dtc); RT = drehlage(fy+GR(ku('r_dreh').y), GR(ku('r_nick').y), GR(ku('b_seit').y)); wT, aT = drehrate(RT, dtc)
    RUH = {'schulter_seit': 8., 'ellbogen': 16.}; AK = {j: ku(GEL[j], RUH.get(plan2.basis(GEL[j]), 0.)) for j in ARMG}; HA = []
    for h in S.get('haende', []): P_ = h['punkte']; HA.append(dict(s='LR'.index(h['s']), k=Kurve([(t, x) for t, x in P_], tt, h.get('sig', .06)), w=np.interp(tt, [P_[0][0]-.3, P_[0][0], P_[-1][0], P_[-1][0]+.3], [0, 1, 1, 0]), t=(P_[0][0]-.3, P_[-1][0]+.3), rel=h.get('rel', False)))
    # ---- Startlage: Beine per Newton auf Fussorte und Beckenlage bringen ----
    q = np.zeros(n-1); [q.__setitem__(j, GR(k.y[0])) for j, k in AK.items()]; R0 = RB[0].copy(); xy = zr[0].copy()
    for s in 'LR': q[J_['knie'+s]] = .5; q[J_['huefte_vor'+s]] = .25; q[J_['fuss_nick'+s]] = .25
    p = np.array([xy[0]-.03, xy[1], hz.y[0]+KA[:, 4].max(initial=0)*0]); BEIN = [J_[x+s] for s in 'LR' for x in ('huefte_dreh', 'huefte_seit', 'huefte_vor', 'knie', 'fuss_nick', 'fuss_seit')]
    for it in range(200):
        R, P, A = dyn.kin(p, R0, q, par, off, ax); E_, JJ = [], []
        for f in (0, 1): i = FUSS[f]; z = f0[f]; J = dyn.jac(i, P[i], P, A, par); E_ += [pd_rot(R[i], drehlage(z[2], 0., 0.), np.zeros(3), np.zeros(3), 1., 0.), np.array([z[0], z[1], z[3]+.068-.0011])-P[i]]; JJ.append(J)
        x, Jc = dyn.schwerpunkt(R, P, A, par, m, c); E_ += [(zr[0]-x[:2]), [hz.y[0]-p[2]]]; JJ += [Jc[:2], np.eye(N)[2:3]]; Jt = dyn.jac(IR, P[IR], P, A, par)[:3]; E_.append(pd_rot(R[IR], RT[0], np.zeros(3), np.zeros(3), 1., 0.)); JJ.append(Jt)
        fr = [0, 1, 2]+[6+j for j in BEIN]+[6+J_['rumpf_dreh'], 6+J_['rumpf_nick']]; J = np.vstack(JJ)[:, fr]; e = np.concatenate(E_); d = J.T@np.linalg.solve(J@J.T+1e-6*np.eye(len(e)), e); d *= min(1, .2/max(abs(d).max(), 1e-9)); p = p+d[:3]; q[[k-6 for k in fr[3:]]] += d[3:]
        if abs(e).max() < 1e-6: break
    v = np.zeros(N); R, P, A = dyn.kin(p, R0, q, par, off, ax); x, _ = dyn.schwerpunkt(R, P, A, par, m, c); zc = S.get('zc', x[2]); w_ = np.sqrt(G/zc); zoff = p[2]-hz.y[0]
    xi = np.zeros_like(zr); xi[-1] = zr[-1]; a = np.exp(-w_*dtc)
    for k in range(K-1, -1, -1): xi[k] = zr[k]+(xi[k+1]-zr[k])*a
    th = q.copy(); om = np.zeros(n-1); ank = np.zeros((len(KB), 3)); Fk = np.zeros((len(KB), 3)); tS = np.zeros(n-1); warm = np.zeros(32); dz = np.zeros(2); xd_ = np.zeros(2); mph, cph, Iph = (m, c, I) if stoer is None else stoer; ok = True; tief = 0.; zf = hz.y[0]
    log = {k: [] for k in ('t', 'p', 'R', 'q', 'tm', 'om', 'mx', 'my', 'com', 'zd', 'cop', 'fz', 'sitz', 'hand', 'obj', 'fv')}; satt = np.zeros(n-1); start = {}; geland = {}; ball = dict(S['ball'], x=np.array(S['ball']['x'], float), v=np.zeros(3)) if 'ball' in S else None; grund = ''; anl = 0.
    for kr in range(K):
        t = tt[kr]; R, P, A = dyn.kin(p, R0, q, par, off, ax); kg = sum(l[2]*min(1., (t-l[0])/.4, (l[1]-t)/.4) for l in S.get('last', []) if l[0] <= t < l[1])/2; mr, cr, mp_, cp_ = m, c, mph, cph
        if kg:                                                            # Last in den Haenden: Punktmasse an der Griffmitte, Regler kennt sie
            mr, cr = m.copy(), c.copy(); mp_, cp_ = mph.copy(), cph.copy()
            for a_, b2 in ((mr, cr), (mp_, cp_)):
                for i in UA: b2[i] = (b2[i]*a_[i]+HAND*kg)/(a_[i]+kg); a_[i] += kg
        MT = mr.sum(); M, b, V, ac = dyn.dynamik(R, P, A, v, par, mr, cr, I); x, Jc = dyn.schwerpunkt(R, P, A, par, mr, cr); xd = Jc@v; xi_m = x[:2]+xd[:2]/w_
        flug = next((fl for fl in S.get('flug', []) if fl[0] <= t < fl[1]), None); sitz = next((s for s in S.get('sitz', []) if s[0] <= t < s[1]), None); FS = Fk[8:]; sN = FS[:, 2].sum()
        if lehnen and not flug and not sitz and sN < 5:
            fz_ = Fk[:8, 2]; su = fz_.sum()
            if su > .3*MT*G and kr > 40: E8 = np.array([(P[FUSS[e//4]]+R[FUSS[e//4]]@ECK[e % 4])[:2] for e in range(8)]); roh = (xd[:2]-xd_)/dtc/w_**2-(x[:2]-(E8*fz_[:, None]).sum(0)/su)*su/(MT*G); dz += (np.clip(roh, -.1, .1)-dz)*dtc/lehnen
            dz = np.clip(dz, -.06, .06); xi_m = xi_m+np.sign(dz)*np.maximum(abs(dz)-tot, 0)
        else: dz *= .995
        xd_ = xd[:2].copy(); akt = next((s for s in SW if s['ab'] <= t < s['auf']+.25), None); sw = -1
        if akt:
            i = SW.index(akt); fN = Fk[akt['f']*4:akt['f']*4+4, 2].sum()
            if i not in geland and (t > akt['ab']+.6*(akt['auf']-akt['ab']) and fN > 25): geland[i] = t
            if i not in geland: sw = akt['f']
            if i not in start: start[i] = (P[FUSS[akt['f']]].copy(), np.arctan2(R[FUSS[akt['f']]][1, 0], R[FUSS[akt['f']]][0, 0]))
        fs = [] if flug and not (t > flug[0]+.6*(flug[1]-flug[0]) and Fk[:8, 2].sum() > 60) else [f for f in (0, 1) if f != sw]; azr = hz.a[kr]; w2 = np.clip(G+azr, 3, 25)/max(x[2]-min([P[FUSS[f]][2]-.068 for f in fs], default=0), .3)
        err = xi_m-xi[kr]; zd = zr[kr]+(1+k_dcm/w_)*err; H = np.eye(N)*.02; gv = -.02*.8*v
        def add(J, r, w):
            nonlocal H, gv; JW = J.T*w; H += JW@J; gv += JW@r
        JE, GE, ep = [], [], []
        if fs:
            F_ = np.array([P[FUSS[f]][:2]+R[FUSS[f]][:2, :2]@np.array(e) for f in fs for e in ((-.047, -.030), (-.047, .030), (.167, -.034), (.167, .034))]); zd = np.clip(zd, F_.min(0), F_.max(0)); comb = sum(mr[i]*dyn.jdqd(i, P[i]+R[i]@cr[i], P, V, ac)[3:] for i in range(n))/MT
            zz = hz.y[kr]+zoff
            for f in fs:                                                  # Bein nicht durchstrecken
                if akt and t < akt['ab'] and f == akt['f']: continue
                i = FUSS[f]; hp = P[HB[f]]; d_ = P[i]-hp; zz = min(zz, p[2]-hp[2]+P[i][2]+np.sqrt(max(.822**2-d_[0]**2-d_[1]**2, .1)))
            gedeckt = zz < hz.y[kr]+zoff-1e-4; zf += (zz-zf)*min(1., dtc/.03) if gedeckt else (zz-zf)*min(1., dtc/.008); sfak = 1. if not sitz else .0
            if S.get('comz') is not None: ZR = S['comz']; zt, zv, za = (np.interp(t, ZR[0], ZR[k]) for k in (1, 2, 3)); add(Jc[2:], np.array([za+90*(zt-x[2])+18*(zv-xd[2])])-comb[2:], np.array([600.]))
            else: add(np.eye(N)[2:3], np.array([hz.a[kr]*(not gedeckt)+100*(zf-p[2])+20*(hz.v[kr]*(not gedeckt)-v[2])])-dyn.jdqd(0, P[0], P, V, ac)[5:], np.array([500. if not sitz else 60.]))
            if sitz: qx = P[0][:2]; add(np.eye(N)[:2], 60*(np.array(S['sitz_xy'])-qx)-14*v[:2], np.array([60., 60.]))
            else: add(Jc[:2], w2*(x[:2]-zd)-comb[:2], np.array([900., 900.]))
        else:                                                             # Flug: Fuesse relativ zum Schwerpunkt fuehren
            u = (t-flug[0])/(flug[1]-flug[0]); an = S.get('anziehen', .05)*np.sin(np.pi*u)**2
            for f in (0, 1): i = FUSS[f]; Jx = dyn.jac(i, P[i], P, A, par); Jr = Jx.copy(); Jr[3:] -= Jc; vv = Jr@v; z_ = stand(f, flug[1]); zi = np.array([*(z_[:2]-zr[kr]), S['l_flug']+an]); xr = P[i]-x; add(Jr, np.r_[pd_rot(R[i], drehlage(z_[2], 0., 0.), (Jx@v)[:3], np.zeros(3), 500, 45), 350*(zi-xr)-37*vv[3:]]-np.r_[dyn.jdqd(i, P[i], P, V, ac)[:3], np.zeros(3)], np.array([20., 20, 20, 60, 60, 60]))
        for f in fs:
            i = FUSS[f]; s_ = P[i]+R[i]@np.array([.06, 0, -.068]); Jx = dyn.jac(i, s_, P, A, par); vv = Jx@v; z6 = -dyn.jdqd(i, s_, P, V, ac); z6[3:] -= 25*vv[3:]; ya = np.arctan2(R[i][1, 0], R[i][0, 0]); z6[:3] += pd_rot(R[i], drehlage(ya, 0., 0.), vv[:3], np.zeros(3), 100, 30); add(Jx, z6, np.array([2e3, 2e3, 2e3, 2e4, 2e4, 2e4])); zs = 1.
            if len(fs) == 2: a_, b2 = (P[FUSS[k]][:2]+R[FUSS[k]][:2, :2]@ZO for k in (0, 1)); r_ = np.clip(((zd-a_)@(b2-a_))/max((b2-a_)@(b2-a_), 1e-6), .01, .99); zs = [1-r_, r_][f]
            for e in range(4): JE.append(dyn.jac(i, P[i]+R[i]@ECKR[e], P, A, par)[3:]); GE.append((f, e)); ep.append(4e-5/zs**2)
        if sw >= 0:
            i = FUSS[sw]; s = akt; TT = s['auf']-s['ab']; t1 = s.get('t1', s['ab']); TT = s['auf']-t1; u = min((t-t1)/TT, 1.); p0, y0 = start[SW.index(s)]; zi = np.array([s['zu'][0], s['zu'][1], s['zu'][3]+.0668]); nick = 0.
            if 'frei' in s and t < s['frei']:                             # Schwungbein nach Gelenkwinkeln fuehren (Waage)
                for nm_ in ('huefte_dreh', 'huefte_seit', 'huefte_vor', 'knie', 'fuss_nick', 'fuss_seit'):
                    j = J_[nm_+'LR'[sw]]; k_ = s.setdefault('kq', {}).get(nm_); u_ = glatt((t-s['ab'])/.5)[0]
                    if k_ is None: k_ = s['kq'][nm_] = (ku(nm_+'LR'[sw]), q[j])
                    z_ = GR(k_[0].y[kr])*u_+k_[1]*(1-u_); H[6+j, 6+j] += 60; gv[6+j] += 60*(GR(k_[0].a[kr])*u_+160*(z_-q[j])+24*(GR(k_[0].v[kr])*u_-v[6+j]))
                start[SW.index(s)] = (P[i].copy(), np.arctan2(R[i][1, 0], R[i][0, 0])); s['t1'] = t; s['n1'] = np.arcsin(np.clip(-R[i][2, 0], -1, 1))
            elif 'bahn' in s:                                               # eigene Fussbahn (Schuss, Waage): Stuetzpunkte (t, x, y, z, nick, yaw)
                if 'kv' not in s: Q = [(s['ab'], *p0, 0., y0)]+[tuple(z) for z in s['bahn']]+[(s['auf'], *zi, 0., s['zu'][2])]; s['kv'] = Kurve([(z[0], z[1:]) for z in Q], tt, s.get('sig', .04))
                kv = s['kv']; pz, vz, az, nick, yw, wn, wy = kv.y[kr][:3], kv.v[kr][:3], kv.a[kr][:3], GR(kv.y[kr][3]), kv.y[kr][4], GR(kv.v[kr][3]), kv.v[kr][4]
                if u >= 1: pz = np.array([zi[0], zi[1], P[i][2]-.01]); vz = np.array([0, 0, -.12]); az = np.zeros(3)
            else:
                uh = np.clip((u-s.get('spaet', .0))/(1-s.get('spaet', .0)-.04), 0, 1); T1 = TT*(1-s.get('spaet', .0)-.04); s5, d5, dd5 = glatt(uh); pz = p0+(zi-p0)*s5; vz = (zi-p0)*d5/T1; az = (zi-p0)*dd5/T1**2; zo = max(p0[2], zi[2])+s.get('hub', .05); uo = s.get('gipfel', .42)
                if u < uo: a5, b5, c5 = glatt(u/uo); pz[2] = p0[2]+(zo-p0[2])*a5; vz[2] = (zo-p0[2])*b5/(uo*TT); az[2] = (zo-p0[2])*c5/(uo*TT)**2
                else: a5, b5, c5 = glatt((u-uo)/(1-uo)); pz[2] = zo+(zi[2]-zo)*a5; vz[2] = (zi[2]-zo)*b5/((1-uo)*TT); az[2] = (zi[2]-zo)*c5/((1-uo)*TT)**2
                if u >= 1: pz[2] = P[i][2]-.01; vz = np.array([0, 0, -.12]); az = np.zeros(3)
                yw = y0+(s['zu'][2]-y0)*s5; wy = (s['zu'][2]-y0)*d5/T1; wn = 0.; nick = GR(s.get('nick', 0))*np.sin(np.pi*u)**2+s.get('n1', 0.)*(1-glatt(u/.8)[0])
            Jx = dyn.jac(i, P[i], P, A, par); vv = Jx@v; gf = s.get('fest', 1.); 'frei' in s and t < s['frei'] or add(Jx, np.r_[pd_rot(R[i], drehlage(yw, nick, 0.), vv[:3], np.array([0, wn, wy]), 700, 50), az+600*gf*(pz-P[i])+48*np.sqrt(gf)*(vz-vv[3:])]-dyn.jdqd(i, P[i], P, V, ac), np.array([60., 60, 60, 220, 220, 220])*s.get('gew', 1.))
        fw = 1. if fs else .25; Jb = dyn.jac(0, P[0], P, A, par)[:3]; add(Jb, aB[kr]+pd_rot(R[0], RB[kr], v[3:6], wB[kr], 200, 28)-dyn.jdqd(0, P[0], P, V, ac)[:3], np.full(3, 40.*fw))
        Jr = dyn.jac(IR, P[IR], P, A, par)[:3]; add(Jr, aT[kr]+pd_rot(R[IR], RT[kr], Jr@v, wT[kr], 200, 28)-dyn.jdqd(IR, P[IR], P, V, ac)[:3], np.full(3, 25.*fw))
        hw = [0., 0.]
        for h in HA:
            if h['t'][0] < t < h['t'][1]:
                i = UA[h['s']]; xh = P[i]+R[i]@HAND; Jh = dyn.jac(i, xh, P, A, par)[3:]; hw[h['s']] = max(hw[h['s']], h['w'][kr]); add(Jh, h['k'].a[kr]+260*(h['k'].y[kr]-xh)+32*(h['k'].v[kr]-Jh@v)-dyn.jdqd(i, xh, P, V, ac)[3:], np.full(3, 30*h['w'][kr]))
        for j, k in AK.items():
            w = 4.*(1-.93*hw['LR'.index(GEL[j][-1])]); kp = S.get('arm_kp', 220.); H[6+j, 6+j] += w; gv[6+j] += w*(GR(k.a[kr])+kp*(GR(k.y[kr])-q[j])+1.8*np.sqrt(kp)*(GR(k.v[kr])-v[6+j]))
        qv = np.degrees(q+v[6:]*.05)
        for j in range(n-1):                                              # Anschlaege: rechtzeitig bremsen
            for gz, vz_ in ((HI[j]-1.5, 1), (LO[j]+(1.5 if LO[j] else .5), -1)):
                if vz_*(qv[j]-gz) > 0: w = 150.; H[6+j, 6+j] += w; gv[6+j] += w*(-400*np.radians(np.degrees(q[j])-gz)-40*v[6+j])
        ext = (sum(dyn.jac(KB[8+k], P[KB[8+k]]+R[KB[8+k]]@KP[8+k], P, A, par)[3:].T@FS[k] for k in range(len(FS)) if FS[k, 2] > 0) if sN > 0 else 0)
        be = b-ext; nk = len(JE)
        if nk:
            JJ = np.vstack(JE); Gm = np.zeros((3*nk, 4*nk))
            for a_ in range(nk): Gm[3*a_:3*a_+3, 4*a_:4*a_+4] = D4.T
            qdd, rho = qp.loese(H, gv, M[:6].copy(), be[:6].copy(), JJ[:, :6].copy(), Gm, np.repeat(np.array(ep), 4), warm[:4*nk].copy()); warm[:] = 0; warm[:4*nk] = rho; tau = M[6:]@qdd+be[6:]-JJ[:, 6:].T@(Gm@rho)
        else:
            Hi = np.linalg.inv(H); y = Hi@gv; HE = Hi@M[:6].T; qdd = y-HE@np.linalg.solve(M[:6]@HE, be[:6]+M[:6]@y); tau = M[6:]@qdd+be[6:]; warm[:] = 0
        fd = feder(q, fs) if feder is not None else 0.
        tm = tau+JM*qdd[6:]-1.2*np.sqrt(KS*JM)*(om-v[6:])-fd; tm, mx, my, ue = motoren(tm, om); anl = max(anl, ue)
        fb, fx, fF = [], [], []
        for s0 in S.get('stoss', []):
            if s0['t'] <= t < s0['t']+s0['d']: fb.append(IR); fx.append(P[IR]+R[IR]@c[IR]); fF.append(np.array(s0['F'], float))
        if ball is not None:                                              # Ball: Feder zwischen Fussspitze und Kugel
            i = FUSS[ball['f']]; sp_ = P[i]+R[i]@np.array([.175, 0, -.035]); e = ball['x']-sp_; d = np.linalg.norm(e); Fb = np.zeros(3)
            if d < ball['r']+.012: nrm_ = e/d; vf = (dyn.jac(i, sp_, P, A, par)[3:]@v); Fb = nrm_*max(0., 1.4e4*(ball['r']+.012-d)-18*((ball['v']-vf)@nrm_)); fb.append(i); fx.append(sp_); fF.append(-Fb)
            ball['v'] = ball['v']+(Fb/ball['m']+np.array([0, 0, -G]))*dtc; ball['x'] = ball['x']+ball['v']*dtc
            if ball['x'][2] < ball['r']: ball['x'][2] = ball['r']; ball['v'][2] = max(0, -.6*ball['v'][2]) if ball['v'][2] < -.3 else 0; ball['v'][:2] *= 1-.25*dtc
        if kr % 5 == 0:
            Fz = Fk[:8, 2]; E8 = np.array([(P[FUSS[e//4]]+R[FUSS[e//4]]@ECK[e % 4])[:2] for e in range(8)]); hp = [P[i]+R[i]@HAND for i in UA]
            for a_, b2 in (('t', t), ('p', p.copy()), ('R', R0.copy()), ('q', q.copy()), ('tm', tm.copy()), ('om', om.copy()), ('mx', mx.copy()), ('my', my.copy()), ('com', x.copy()), ('zd', zd.copy()), ('cop', (E8*Fz[:, None]).sum(0)/Fz.sum() if Fz.sum() > 5 else np.full(2, np.nan)), ('fz', Fk[:8].copy()), ('sitz', sN), ('hand', np.array(hp)), ('obj', ball['x'].copy() if ball is not None else np.zeros(3)), ('fv', np.array([dyn.jac(i, P[i], P, A, par)[3:]@v for i in FUSS]))): log[a_].append(b2)
        nf = len(fb); p, R0, q, v, th, om, Fk, tS, tf = dyn2.schritt(p, R0, q, v, th, om, tm+fd, ank, dt, sub, par, off, ax, mp_, cp_, Iph, JM, KS, DS, KB, KP, KW, KA, mu, np.array(fb, int) if nf else np.zeros(0, int), np.array(fx) if nf else np.zeros((0, 3)), np.array(fF) if nf else np.zeros((0, 3))); tief = min(tief, tf)
        if not np.isfinite(p).all(): ok = False; grund = 'instabil'; break
        if p[2] < .25 or R0[2, 2] < -.2 or (x[2]-min(P[FUSS[0]][2], P[FUSS[1]][2]) < .28): ok = False; grund = 'gestuerzt'; break
        if tf < -.03: ok = False; grund = 'Fuss in Stufe'; break
    L = {a_: np.array(b2) for a_, b2 in log.items()}
    if ok:                                                                # am Ende ruhig stehen, auf den geplanten Fussorten
        if np.linalg.norm(v[:3]) > .25: ok = False; grund = 'steht am Ende nicht ruhig'
        for f in (0, 1):
            if np.linalg.norm(P[FUSS[f]][:2]-stand(f, S['T'])[:2]) > .08: ok = False; grund = f'Fuss {f} {np.linalg.norm(P[FUSS[f]][:2]-stand(f, S["T"])[:2])*100:.0f} cm neben dem Plan'
    L.update(ok=ok, grund=grund, anl=anl)
    if zeige: bericht(L); print('OK' if ok else 'FEHLER: '+grund, f"t={L['t'][-1]:.2f} s, Rechenzeit {time.time()-t_w:.0f} s")
    return L
def kennzahl(L):
    i = L['t'] > .3; mx = abs(L['mx'][i]); last = mx/RD; e = np.sqrt((last**2).mean(0)); P_ = L['tm'][i]*L['om'][i]+PV*L['tm'][i]**2; Pg = P_.sum(1); qg = np.degrees(L['q'][i]); return dict(ok=bool(L['ok']), dauer=float(L['t'][-1]), last={mname(j): float(e[j]) for j in range(n-1)}, spitze={mname(j): float(mx[:, j].max()) for j in range(n-1)}, satt={mname(j): float((mx[:, j] > .995).mean()) for j in range(n-1)}, W=float(Pg.mean()), Wmax=float(Pg.max()), grenze={GEL[j]: (float(qg[:, j].min()), float(qg[:, j].max())) for j in range(n-1)})
def mname(j): x = GEL[j]; return x.replace('fuss_nick', 'wade1').replace('fuss_seit', 'wade2')
def bericht(L):
    z = kennzahl(L); print(f"Motor           Dauerlast  Spitze   Winkel        (Leistung {z['W']:.0f} W, Spitze {z['Wmax']:.0f} W)")
    for j in range(n-1):
        k = mname(j); a, b = z['grenze'][GEL[j]]; w = '<<< Anschlag' if a < LO[j]-1 or b > HI[j]+1 else ''; s = '<<< voll' if z['satt'][k] > .002 else ''
        if z['last'][k] > .25 or z['spitze'][k] > .4 or w: print(f"{k:15s} {z['last'][k]*100:6.0f} % {z['spitze'][k]*100:6.0f} %  {a:5.0f} .. {b:4.0f}  {GEL[j]} {w}{s}")
def stoer(seed, dm=.15, dc=.01):
    """Echter Koerper weicht vom Plan des Reglers ab: jede Masse +-dm, jeder Schwerpunkt +-dc Meter."""
    r = np.random.default_rng(seed); f = 1+r.uniform(-dm, dm, n); return m*f, c+r.uniform(-dc, dc, c.shape), I*f[:, None, None]
def _fehl(a):
    import warnings; warnings.filterwarnings('ignore'); import drehbuch, konzept; nm, s = a; L = spiele(drehbuch.STUECKE[nm](), feder=konzept.feder_fn(g), stoer=stoer(s), zeige=False); return nm, s, bool(L['ok']), str(L['grund']), float(L['t'][-1])
if __name__ == '__main__':
    import warnings; warnings.filterwarnings('ignore'); import drehbuch, konzept; os.chdir(HIER); w = sys.argv[1]
    if w == 'fehler':
        from multiprocessing import Pool
        nn = sys.argv[2:] or list(drehbuch.STUECKE); E = {x: [] for x in nn}
        with Pool(12) as po:
            for x, s, ok, gr, t in po.imap_unordered(_fehl, [(x, s) for s in range(1, 5) for x in nn], chunksize=1): E[x].append((s, ok, gr, round(t, 2)))
        for x in nn: print(f"{x:8s} {sum(z[1] for z in E[x])}/{len(E[x])}", [z[2:] for z in sorted(E[x]) if not z[1]])
        json.dump({x: [sum(z[1] for z in E[x]), len(E[x])] for x in nn}, open('k_bewfehler.json', 'w')) if len(nn) > 5 else None
    elif w == 'alle':
        from multiprocessing import Pool
        with Pool(9) as po: po.map(drehbuch.lauf, sys.argv[2:] or list(drehbuch.STUECKE), chunksize=1)
    else: L = spiele(drehbuch.STUECKE[w](), feder=konzept.feder_fn(g)); np.savez_compressed(f'bew_{w}.npz', **L)
