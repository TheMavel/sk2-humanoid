"""SK-2 geht: Schrittplan + DCM-Regler + Ganzkoerper-QP in der eigenen Physik (dyn.py), Motorgrenzen und Seildehnung aktiv.
python -X utf8 gang.py '{"sl":0.4,"T":0.46}' [ausgabe.npz]
"""
import sys, os, time, json, numpy as np, plan2, dyn, qp
B = plan2.baue(); par, off, ax, m, c, I = (B[k] for k in ('par', 'off', 'ax', 'm', 'c', 'I')); n = len(par); N = n+5; IX = B['idx']; GEL = B['gel']; J_ = {g: i for i, g in enumerate(GEL)}
PK, DA, W0, JM, PV = plan2.grenzen(GEL)
KS = np.array([{'huefte_dreh': 3000, 'huefte_seit': 3000, 'huefte_vor': 3000, 'knie': 1800, 'fuss_nick': 1200, 'fuss_seit': 500}.get(plan2.basis(g), 800.) for g in GEL]); DS = KS*.004
FUSS = np.array([IX['fussL'], IX['fussR']]); ECK = np.array([(x, y, -.068) for x, y in plan2.SOHLE]); G = 9.81; MT = m.sum(); IR = IX['rumpf']; HB = [IX['h1L'], IX['h1R']]
ARM = [J_[g+s] for g in ('schulter_vor', 'schulter_seit', 'schulter_dreh', 'ellbogen') for s in 'LR']; Y_ = np.array([0., 1, 0])
LG = .20                                                                   # so weit lehnt er sich hoechstens gegen einen Dauerzug (m)
_L = {j[0]: (j[2], j[3]) for f in json.load(open((os.environ.get('KOERPER') or os.path.dirname(os.path.abspath(__file__))+'/..')+'/build/modell.json', encoding='utf8'))['frames'].values() for j in f['joints']}
LO = np.array([_L[plan2.basis(x)][0] for x in GEL], float); HI = np.array([_L[plan2.basis(x)][1] for x in GEL], float)      # Gelenkgrenzen in Grad aus dem Modell
LOr, HIr = np.radians(LO), np.radians(HI)
RAND = .008                                                                # Druckpunkt bleibt so weit innerhalb der Sohle

def pd_rot(R, Rz, w, wz, kp, kd):
    E = Rz@R.T; return kp*.5*np.array([E[2, 1]-E[1, 2], E[0, 2]-E[2, 0], E[1, 0]-E[0, 1]])+kd*(wz-w)
def glatt(u): u = np.clip(u, 0, 1); return u**3*(10-15*u+6*u*u), 30*u*u*(1-u)**2, 60*u*(1-u)*(1-2*u)

def laufe(sl=.35, T=.5, n_schritt=14, ds_t=.10, fy=.080, hoehe=.858, stoss=0., richtung=(0, 1, 0), t_stoss=None, d_stoss=.1, abr=0., hub=.045, k_dcm=3.5, muc=.5, mu=.7, dt=2.5e-4, sub=4, zeige=True, rampe=2, eil=.8, feder=None, verzug=0, rollen=(.05, .05), neig=0., becken=0., lehnen=.6, tot=.012, seitl=0., amax=None, hd=0., fgw=60., kmin=.5, lmax=.820):
    hh = hoehe; l1 = l2 = .416; d = hh-.068; kn = np.pi-np.arccos((l1*l1+l2*l2-d*d)/(2*l1*l2)); q = np.zeros(n-1); ro = np.arcsin(np.clip((fy-.095)/d, -1, 1))
    for s in 'LR':
        q[J_['knie'+s]] = kn; q[J_['huefte_vor'+s]] = kn/2; q[J_['fuss_nick'+s]] = kn/2; q[J_['huefte_seit'+s]] = ro; q[J_['fuss_seit'+s]] = -ro; q[J_['schulter_seit'+s]] = .12; q[J_['ellbogen'+s]] = .45
    q0 = q.copy(); p = np.array([0, 0, hh]); R0 = np.eye(3); v = np.zeros(N); R, P, A = dyn.kin(p, R0, q, par, off, ax); p[2] -= min((P[i]+R[i]@e)[2] for i in FUSS for e in ECK)+.0011
    R, P, A = dyn.kin(p, R0, q, par, off, ax); x, _ = dyn.schwerpunkt(R, P, A, par, m, c); zc = x[2]; w_ = np.sqrt(G/zc); ZO = np.array([.050, 0.]); fx0 = P[FUSS[0]][0]; p[0] += -.050-fx0+0; dx = x[0]-fx0-.05
    # ---- Schrittplan (Fussorte = Knoechel); Schwerpunkt startet ueber der Fussmitte ----
    pos = {0: np.array([-.05, fy]), 1: np.array([-.05, -fy])}; t0 = 1.; tr = []; cur = dict(pos); t = t0; t_stoss = t_stoss or t0+5.35*T
    for i in range(n_schritt):
        sw = i % 2; f = min(1, (i+1)/(rampe+1), (n_schritt-1-i)/rampe if i >= n_schritt-rampe else 1); zi = cur[sw].copy(); zi[0] = cur[1-sw][0]+sl*f
        tr.append(dict(sw=sw, t_ds=t, t_ab=t+ds_t, t_auf=t+T, zu=zi, z=cur[1-sw])); cur = {**cur, sw: zi}; t += T
    Tend = t+1.2; endz = (cur[0]+cur[1])/2+ZO; dtc = dt*sub; K = int(Tend/dtc); tt = np.arange(K+1)*dtc; a0 = (pos[0]+pos[1])/2+ZO; kt, kz = [0, t0], [a0, a0]
    for s in tr: kt += [s['t_ab'], s['t_auf']]; kz += [s['z']+[rollen[0], 0], s['z']+[rollen[1], 0]]      # Druckpunkt rollt im Einbeinstand von der Ferse zum Ballen
    kt += [t+ds_t*2, Tend+1]; kz += [endz, endz]; zr = np.stack([np.interp(tt, kt, [z[e] for z in kz]) for e in (0, 1)], 1); xi = np.zeros_like(zr); xi[-1] = zr[-1]; a = np.exp(-w_*dtc)
    for k in range(K-1, -1, -1): xi[k] = zr[k]+(xi[k+1]-zr[k])*a
    # ---- Reibpyramide je Ecke ----
    D4 = np.array([(muc, 0, 1), (-muc, 0, 1), (0, muc, 1), (0, -muc, 1.)]); eck_r = np.array([(e[0]+(RAND if e[0] < 0 else -RAND), e[1]+(RAND if e[1] < 0 else -RAND), e[2]) for e in ECK])
    th = q.copy(); om = np.zeros(n-1); ank = np.zeros((8, 3)); shift = np.zeros(2); neu = np.zeros(2); t_b = -1; Fk = np.zeros((8, 3)); tS = np.zeros(n-1); ok = True; grund = ''; zf = zc; warm = np.zeros(32); fziel = [None, None]
    log = {k: [] for k in ('t', 'p', 'R', 'q', 'qd', 'tau', 'tm', 'com', 'xi', 'xir', 'zd', 'fz', 'om', 'sw', 'pk')}; t_w = time.time(); gestuerzt = None
    tp = 0.; rate = 1.; kr = 0; puffer = []; dz = np.zeros(2); xd_ = np.zeros(2)
    for kr in range(K):
        tr_ = tt[kr]; tp += dtc*rate; k = min(int(tp/dtc), K-1); t = tp; R, P, A = dyn.kin(p, R0, q, par, off, ax); M, b, V, ac = dyn.dynamik(R, P, A, v, par, m, c, I); x, Jc = dyn.schwerpunkt(R, P, A, par, m, c); xd = Jc@v; xi_m = x[:2]+xd[:2]/w_
        if lehnen:                                                        # Gleichgewichtssinn: dauernder Zug oder falsch geglaubter Schwerpunkt -> Unterschied zwischen erwarteter und gemessener Beschleunigung, langsam gemittelt
            fz_ = Fk[:, 2]; su = fz_.sum()
            if su > .3*MT*G and kr > 40: E8 = np.array([(P[FUSS[e//4]]+R[FUSS[e//4]]@ECK[e % 4])[:2] for e in range(8)]); roh = (xd[:2]-xd_)/dtc/w_**2-(x[:2]-(E8*fz_[:, None]).sum(0)/su)*su/(MT*G); dz += (np.clip(roh, -LG*2, LG*2)-dz)*dtc/lehnen
            xd_ = xd[:2].copy(); dz = np.clip(dz, -LG, LG); xi_m = xi_m+np.sign(dz)*np.maximum(abs(dz)-tot, 0)*np.array([1., seitl])
        akt = next((s for s in tr if s['t_ds'] <= t < s['t_auf']), None); sw = -1; ph = 0.; Ts = T-ds_t
        if akt and t >= akt['t_ab']: sw = akt['sw']; ph = (t-akt['t_ab'])/Ts
        if sw >= 0 and sw != t_b: t_b = sw; neu = shift.copy(); start = P[FUSS[sw]].copy(); start_n = np.arctan2(-R[FUSS[sw]][2, 0], R[FUSS[sw]][0, 0])
        if sw < 0 and t_b >= 0: shift = neu.copy(); t_b = -1
        err = xi_m-(xi[k]+shift)
        if sw >= 0 and ph < .8:                                           # Ausfallschritt: Restfehler bei der Landung, den der Fussdruck nicht schafft
            rest = akt['t_auf']-t; ex = np.exp(w_*rest); e_ = err*ex; ka = np.array([.05, .018])*(ex-1); ue = np.sign(e_)*np.maximum(abs(e_)-ka, 0); st_ = P[FUSS[1-sw]][:2]; sf = 1 if sw == 0 else -1
            zi = akt['zu']+shift+ue; zi[1] = st_[1]+sf*np.clip(sf*(zi[1]-st_[1]), .12, .45); zi[0] = np.clip(zi[0], st_[0]-.50, st_[0]+.68); dn = (zi-akt['zu']-neu)*min(1., dtc/.02); neu = neu+dn
        ez = np.hypot(*(err*np.exp(w_*max(akt['t_auf']-t, 0)))/np.array([.22, .11])) if sw >= 0 and .12 < ph < .9 else 0; rate += (1+np.clip(ez-.45, 0, 1)*eil-rate)*min(1., dtc/.03)
        zd = zr[k]+shift+(1+k_dcm/w_)*err; fs = [f for f in (0, 1) if f != sw]; F_ = np.array([P[FUSS[f]][:2] for f in fs]); zd = np.clip(zd, F_.min(0)+[-.050, -.036], F_.max(0)+[.168, .036])
        zz = zc
        for f in fs:                                                          # Rumpf senkt sich, bevor ein Bein durchgestreckt ist
            if abr and f != (akt['sw'] if akt else -1) or not abr: i = FUSS[f]; hp = P[HB[f]]; d_ = P[i]-hp; zz = min(zz, x[2]-hp[2]+P[i][2]+np.sqrt(max(lmax**2-d_[0]**2-d_[1]**2, .1)))
        zf += (zz-zf)*min(1., dtc/.04); acm = np.array([*(w_**2*(x[:2]-zd)), 90*(zf-x[2])-18*xd[2]])
        H = np.eye(N)*.02; g = -.02*.8*v
        def add(J, r, w):
            nonlocal H, g; JW = J.T*w; H += JW@J; g += JW@r
        comb = sum(m[i]*dyn.jdqd(i, P[i]+R[i]@c[i], P, V, ac)[3:] for i in range(n))/MT; add(Jc, acm-comb, np.array([900., 900, 600])); JE, GE, ep = [], [], []
        for f in fs:
            i = FUSS[f]; rollt = abr > 0 and akt is not None and sw < 0 and f == akt['sw']; s_ = P[i]+R[i]@np.array([.170 if rollt else .06, 0, -.068]); Jx = dyn.jac(i, s_, P, A, par); vv = Jx@v; z6 = -dyn.jdqd(i, s_, P, V, ac); w6 = np.array([2e3, 2e3, 2e3, 2e4, 2e4, 2e4])
            z6[3:] -= 25*vv[3:]; nz_, wz_ = 0., 0.
            if rollt: u = (t-akt['t_ds'])/ds_t; nz_, wz_ = np.radians(abr)*u*u, 2*np.radians(abr)*u/ds_t
            z6[:3] += pd_rot(R[i], dyn.rodr(Y_, nz_), vv[:3], np.array([0, wz_, 0]), 300 if rollt else 100, 30); add(Jx, z6, w6)
            zs = 1.
            if len(fs) == 2: a_, b2 = F_[0]+ZO, F_[1]+ZO; r_ = np.clip(((zd-a_)@(b2-a_))/max((b2-a_)@(b2-a_), 1e-6), .01, .99); zs = [1-r_, r_][f]
            for e in range(4):
                if rollt and e < 2: continue
                JE.append(dyn.jac(i, P[i]+R[i]@eck_r[e], P, A, par)[3:]); GE.append((f, e)); ep.append(4e-5/zs**2)
        if sw >= 0:
            i = FUSS[sw]; TT = .95*Ts; u = min(ph/.95, 1); s5, d5, dd5 = glatt(u); uz = min(u/.92, 1); ziel = np.array([*(akt['zu']+neu), .0668]); pz = start+(ziel-start)*s5; vz = (ziel-start)*d5/TT; az = (ziel-start)*dd5/TT**2
            h1 = 16*u*u*(1-u)**2; pz[2] += hub*h1; vz[2] += hub*32*u*(1-u)*(1-2*u)/TT; az[2] += hub*32*(1-6*u+6*u*u)/TT**2
            if u >= 1: vz = np.array([0, 0, -.10]); pz[2] -= .10*(ph-.95)*Ts; az = np.zeros(3)
            fr = 1-glatt(u/.6)[0]; nz_ = start_n*fr-np.radians(5 if abr else 0)*glatt((u-.5)/.4)[0]*(1-glatt((u-.9)/.1)[0])
            Jx = dyn.jac(i, P[i], P, A, par); vv = Jx@v; jd = dyn.jdqd(i, P[i], P, V, ac)
            aw = az*rate**2+600*(pz-P[i])+48*(vz*rate-vv[3:])
            if amax: aw[:2] *= min(1., amax/max(np.linalg.norm(aw[:2]), 1e-9))        # nicht mehr verlangen, als die Hueftmotoren hergeben
            add(Jx, np.r_[pd_rot(R[i], dyn.rodr(Y_, nz_), vv[:3], np.zeros(3), 700, 50), aw]-jd, np.array([60., 60, fgw, 220, 220, 220]))
        Jb = dyn.jac(0, P[0], P, A, par)[:3]; add(Jb, pd_rot(R[0], dyn.rodr(Y_, np.radians(becken)*min(1, tr_)), v[3:6], np.zeros(3), 160, 24)-dyn.jdqd(0, P[0], P, V, ac)[:3], np.full(3, 30.))
        Jr = dyn.jac(IR, P[IR], P, A, par)[:3]; add(Jr, pd_rot(R[IR], dyn.rodr(Y_, np.radians(neig)*min(1, tr_)), Jr@v, np.zeros(3), 120, 20)-dyn.jdqd(IR, P[IR], P, V, ac)[:3], np.full(3, 12.))
        qz = q0.copy(); gx = np.clip((P[FUSS[1]][0]-P[FUSS[0]][0])*.9, -.6, .6); qz[J_['schulter_vorL']] = gx+.05; qz[J_['schulter_vorR']] = -gx+.05; qz[J_['ellbogenL']] += max(gx, 0)*.5; qz[J_['ellbogenR']] += max(-gx, 0)*.5
        for j in ARM: H[6+j, 6+j] += 4; g[6+j] += 4*(90*(qz[j]-q[j])-16*v[6+j])
        if hd:                                                            # Hueftdrehung ruhig halten: der Motor ist schwach, das schwingende Bein reisst sie sonst herum
            for s in 'LR': j = J_['huefte_dreh'+s]; H[6+j, 6+j] += hd; g[6+j] += hd*(-250*q[j]-30*v[6+j])
        qv = np.degrees(q+v[6:]*.05)
        for j in range(n-1):                                              # Anschlaege: rechtzeitig bremsen
            for gz, vz_ in ((HI[j]-1.5, 1), (LO[j]+(1.5 if LO[j] else kmin), -1)):        # kmin: Knie nie ganz durchstrecken, sonst klemmt das Bein beim Abstossen
                if vz_*(qv[j]-gz) > 0: H[6+j, 6+j] += 150.; g[6+j] += 150.*(-400*np.radians(np.degrees(q[j])-gz)-40*v[6+j])
        nk = len(JE); JJ = np.vstack(JE) if nk else np.zeros((0, N)); Gm = np.zeros((3*nk, 4*nk))
        for a_ in range(nk): Gm[3*a_:3*a_+3, 4*a_:4*a_+4] = D4.T
        qdd, rho = qp.loese(H, g, M[:6].copy(), b[:6].copy(), JJ[:, :6].copy(), Gm, np.repeat(np.array(ep), 4), warm[:4*nk].copy()); warm[:] = 0; warm[:4*nk] = rho
        tau = M[6:]@qdd+b[6:]-JJ[:, 6:].T@(Gm@rho); tm = tau+JM*qdd[6:]-1.2*np.sqrt(KS*JM)*(om-v[6:])
        if feder is not None: tm = tm-feder(q, fs)
        lim = np.where(tm*om > 0, PK*np.clip(2*(1-abs(om)/W0), 0, 1), PK); tm = np.clip(tm, -lim, lim); sto = np.array(richtung, float)*(stoss if t_stoss <= tr_ < t_stoss+d_stoss else 0.)
        if kr % 5 == 0:
            for a_, b2 in (('t', tr_), ('p', p.copy()), ('R', R0.copy()), ('q', q.copy()), ('qd', v[6:].copy()), ('tau', tS.copy()), ('tm', tm.copy()), ('com', x), ('xi', xi_m), ('xir', xi[k]+shift), ('zd', zd), ('fz', Fk.copy()), ('om', om.copy()), ('sw', sw), ('pk', lim)): log[a_].append(b2)
        if verzug: puffer.append(tm); tm = puffer.pop(0) if len(puffer) > verzug else tm      # Rechenzeit + Datenleitung: Stellwert kommt 'verzug' Takte spaeter
        tq = tm+(feder(q, fs) if feder is not None else 0)
        p, R0, q, v, th, om, Fk, tS = dyn.schritt(p, R0, q, v, th, om, tq, ank, dt, sub, par, off, ax, m, c, I, JM, KS, DS, FUSS, ECK, mu, sto, IR if stoss else -1, LOr, HIr)
        if not np.isfinite(p).all() or p[2] < .5 or R0[2, 2] < .6: ok = False; grund = 'gestuerzt'; break
        ue_ = np.maximum(np.degrees(q)-HI, LO-np.degrees(q))
        if ue_.max() > 6.: ok = False; grund = 'Gelenk ueberdreht: '+GEL[int(ue_.argmax())]; break       # 6 Grad in den Puffer = ueber 60 Nm auf den Anschlag, das zaehlt als Bruch
    L = {a: np.array(b2) for a, b2 in log.items()}; L.update(ok=ok, grund=grund, strecke=p[0], t_geh=np.array((t0, t0+T*n_schritt)), T=T, sl=sl)
    if zeige: print(('OK   ' if ok else 'STURZ'), f"t={L['t'][-1]:.2f} s  Strecke {p[0]:.2f} m  Tempo {sl/T:.2f} m/s  Rechenzeit {time.time()-t_w:.1f} s")
    return L
def auswerten(L):
    i0, i1 = np.searchsorted(L['t'], [L['t_geh'][0]+4*L['T'], L['t_geh'][1]-4*L['T']]); s = slice(i0, i1); om, tm = L['om'][s], L['tm'][s]; mech = tm*om; heiz = PV*tm**2; T = {}
    print(f"{'Gelenk':16s} Spitze  Eff.  dauernd erlaubt   Spitze erlaubt  max Grad/s  erlaubt")
    for g in GEL:
        if g[-1] == 'R': continue
        j = J_[g]; e = np.sqrt((tm[:, j]**2).mean()); T[g] = dict(spitze=abs(tm[:, j]).max(), eff=e, dauer=DA[j], pk=PK[j], w=np.degrees(abs(om[:, j]).max()), w0=np.degrees(W0[j]), saett=float((abs(tm[:, j]) > .99*L['pk'][s][:, j]).mean())); z = T[g]
        print(f"{g:16s} {z['spitze']:6.1f} {e:6.1f} {DA[j]:8.1f} {PK[j]:14.1f} {z['w']:12.0f} {z['w0']:9.0f}  {'' if e < DA[j] and z['saett'] < .002 else '<<<'}")
    v_ = L['sl']/L['T']; Pm = np.maximum(mech, 0).sum(1).mean(); Pn = np.minimum(mech, 0).sum(1).mean(); Ph = heiz.sum(1).mean(); print(f'mechanisch +{Pm:.0f} / {Pn:.0f} W, Kupferwaerme {Ph:.0f} W')
    return T, dict(mech_plus=Pm, mech_minus=Pn, heiz=Ph, v=v_)
if __name__ == '__main__':
    a = sys.argv[1:]; L = laufe(**json.loads(a[0]) if a else {})
    if L['ok']: auswerten(L)
    if len(a) > 1: np.savez_compressed(a[1], **L)
