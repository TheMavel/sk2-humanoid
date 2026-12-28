"""Erweiterung von dyn.py fuer Bewegungen mit Umgebung: Stufen, Stuhl, beliebige Kontaktpunkte, aeussere Kraefte (Ball, Stoss)."""
import numpy as np, numba as nb
from dyn import kin, dynamik, jac, kreuz, rodr
@nb.njit(cache=True)
def hoehe(x, y, K):
    """Hoehe der Oberflaeche unter (x, y): Boden 0 oder hoechster Kasten [x0, x1, y0, y1, z]."""
    h = 0.
    for i in range(len(K)):
        if K[i, 0] <= x <= K[i, 1] and K[i, 2] <= y <= K[i, 3] and K[i, 4] > h: h = K[i, 4]
    return h
@nb.njit(cache=True)
def schritt(p, R0, q, v, th, om, tau, anker, dt, sub, par, off, ax, m, c, I, Jm, kS, dS, kb, kp, kw, kasten, mu, fb, fx, fF):
    """kb/kp/kw: Koerper, Ort, Werte (kn, bn, kt, bt) je Kontaktpunkt. fb/fx/fF: Koerper, Weltpunkt, Kraft je aeusserer Kraft."""
    n = len(par); K = len(kb); F = np.zeros((K, 3)); tS = np.zeros(n-1); tief = 0.
    for _ in range(sub):
        R, P, A = kin(p, R0, q, par, off, ax); M, b, V, ac = dynamik(R, P, A, v, par, m, c, I); r = -b
        tS = kS*(th-q)+dS*(om-v[6:]); r[6:] += tS
        for k in range(K):
            i = kb[k]; x = P[i]+R[i]@kp[k]; F[k] = 0; h = hoehe(x[0], x[1], kasten); d = x[2]-h
            if d < 0:
                if d < -.03 and kw[k, 0] > 2e4: tief = min(tief, d); anker[k, 2] = 0; continue      # seitlich in eine Stufe gelaufen: melden, keine Kraft nach oben
                J = jac(i, x, P, A, par)[3:]; vx = J@v
                if anker[k, 2] == 0: anker[k, 0], anker[k, 1], anker[k, 2] = x[0], x[1], 1.
                kn, bn, kt, bt = kw[k]; N_ = max(0., -kn*d-bn*vx[2]*(1. if kw[k, 0] > 2e4 else min(1., -d/.01))); tx, ty = kt*(anker[k, 0]-x[0])-bt*vx[0], kt*(anker[k, 1]-x[1])-bt*vx[1]; T = np.hypot(tx, ty)
                if T > mu*N_:
                    g = mu*N_/max(T, 1e-9); tx *= g; ty *= g; anker[k, 0] = x[0]+(tx+bt*vx[0])/kt; anker[k, 1] = x[1]+(ty+bt*vx[1])/kt
                F[k] = np.array([tx, ty, N_]); r += J.T@F[k]
            else: anker[k, 2] = 0
        for a in range(len(fb)): r += jac(fb[a], fx[a], P, A, par)[3:].T@fF[a]
        for i in range(n-1): M[i+6, i+6] += 1e-4+dS[i]*dt
        a_ = np.linalg.solve(M, r); v = v+a_*dt; q = q+v[6:]*dt; p = p+v[:3]*dt; w = v[3:6]; W = np.linalg.norm(w)
        if W > 1e-9: R0 = rodr(w/W, W*dt)@R0
        om = om+(tau-tS)/Jm*dt; th = th+om*dt
    x = R0[:, 0]/np.linalg.norm(R0[:, 0]); y = R0[:, 1]-x*(x@R0[:, 1]); y /= np.linalg.norm(y); R1 = np.zeros((3, 3)); R1[:, 0] = x; R1[:, 1] = y; R1[:, 2] = kreuz(x, y)
    return p, R1, q, v, th, om, F, tS, tief
