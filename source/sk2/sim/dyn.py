"""Starrkoerperdynamik mit freier Basis (numba): CRBA + RNEA in Weltkoordinaten, nachgiebiger Fusskontakt, elastische Seile."""
import numpy as np, numba as nb
G = 9.81
@nb.njit(cache=True)
def kreuz(a, b): return np.array([a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]])
@nb.njit(cache=True)
def rodr(a, q):
    c, s = np.cos(q), np.sin(q); x, y, z = a; C = 1-c
    return np.array([[c+x*x*C, x*y*C-z*s, x*z*C+y*s], [y*x*C+z*s, c+y*y*C, y*z*C-x*s], [z*x*C-y*s, z*y*C+x*s, c+z*z*C]])
@nb.njit(cache=True)
def kin(p, R0, q, par, off, ax):
    n = len(par); R = np.zeros((n, 3, 3)); P = np.zeros((n, 3)); A = np.zeros((n, 3)); R[0] = R0; P[0] = p
    for i in range(1, n):
        j = par[i]; P[i] = P[j]+R[j]@off[i]; A[i] = R[j]@ax[i]; R[i] = R[j]@rodr(ax[i], q[i-1])
    return R, P, A
@nb.njit(cache=True)
def dynamik(R, P, A, v, par, m, c, I):
    """M (n+5 x n+5) und Bias h (Coriolis + Gewicht). v = [v_basis, w_basis, qd]; Raeumliche Vektoren [w; v0] im Weltursprung (verschoben auf Basis)."""
    n = len(par); N = n+5; o = P[0].copy(); S = np.zeros((N, 6)); S[:3, 3:] = np.eye(3); S[3:6, :3] = np.eye(3)
    Ic = np.zeros((n, 6, 6)); V = np.zeros((n, 6)); ac = np.zeros((n, 6)); f = np.zeros((n, 6))
    V[0, :3] = v[3:6]; V[0, 3:] = v[:3]; ac[0, 3:] = kreuz(v[:3], v[3:6]); ac[0, 5] += G       # d/dt(v0) mit mitbewegtem Bezug
    for i in range(n):
        if i:
            r = P[i]-o; S[i+5, :3] = A[i]; S[i+5, 3:] = kreuz(r, A[i]); s = S[i+5]; qd = v[i+5]; j = par[i]
            V[i] = V[j]+s*qd; w, u = V[i, :3], V[i, 3:]
            ac[i, :3] = ac[j, :3]+kreuz(w, s[:3])*qd; ac[i, 3:] = ac[j, 3:]+(kreuz(w, s[3:])+kreuz(u, s[:3]))*qd
        cw = P[i]-o+R[i]@c[i]; C = np.array([[0, -cw[2], cw[1]], [cw[2], 0, -cw[0]], [-cw[1], cw[0], 0.]]); Iw = R[i]@I[i]@R[i].T
        Ic[i, :3, :3] = Iw+m[i]*(C@C.T); Ic[i, :3, 3:] = m[i]*C; Ic[i, 3:, :3] = m[i]*C.T; Ic[i, 3:, 3:] = m[i]*np.eye(3)
        h = Ic[i]@V[i]; w, u = V[i, :3], V[i, 3:]
        f[i] = Ic[i]@ac[i]; f[i, :3] += kreuz(w, h[:3])+kreuz(u, h[3:]); f[i, 3:] += kreuz(w, h[3:])
    M = np.zeros((N, N)); b = np.zeros(N)
    for i in range(n-1, 0, -1):
        j = par[i]; F = Ic[i]@S[i+5]; b[i+5] = S[i+5]@f[i]; k = i
        while k > 0:
            M[i+5, k+5] = M[k+5, i+5] = S[k+5]@F; k = par[k]
        for e in range(6): M[i+5, e] = M[e, i+5] = S[e]@F
        Ic[j] += Ic[i]; f[j] += f[i]
    for e in range(6):
        b[e] = S[e]@f[0]
        for g in range(6): M[e, g] = S[e]@Ic[0]@S[g]
    return M, b, V, ac
@nb.njit(cache=True)
def jac(i, x, P, A, par):
    """6 x N: [Winkel; Punkt x] des Koerpers i."""
    N = len(par)+5; J = np.zeros((6, N)); r = x-P[0]
    for e in range(3): J[e, 3+e] = 1.; J[3+e, e] = 1.
    J[3, 4], J[3, 5], J[4, 3], J[4, 5], J[5, 3], J[5, 4] = r[2], -r[1], -r[2], r[0], r[1], -r[0]
    while i > 0: J[:3, i+5] = A[i]; J[3:, i+5] = kreuz(A[i], x-P[i]); i = par[i]
    return J
@nb.njit(cache=True)
def jdqd(i, x, P, V, ac):
    """Beschleunigungsanteil des Punkts x ohne qdd: Winkel, linear (klassisch). ac enthaelt +G."""
    r = x-P[0]; w, u = V[i, :3], V[i, 3:]; vx = u+kreuz(w, r); o = np.zeros(6); o[:3] = ac[i, :3]; o[3:] = ac[i, 3:]+kreuz(ac[i, :3], r)+kreuz(w, vx); o[5] -= G
    return o
@nb.njit(cache=True)
def schwerpunkt(R, P, A, par, m, c):
    n = len(par); x = np.zeros(3); J = np.zeros((3, n+5)); mt = m.sum()
    for i in range(n):
        ci = P[i]+R[i]@c[i]; x += m[i]*ci; J += m[i]*jac(i, ci, P, A, par)[3:]
    return x/mt, J/mt
@nb.njit(cache=True)
def schritt(p, R0, q, v, th, om, tau, anker, dt, sub, par, off, ax, m, c, I, Jm, kS, dS, fuss, ecken, mu, stoss, kStoss, qlo, qhi):
    """sub Teilschritte mit konstantem Motormoment. Motor -> Seilfeder (kS, dS) -> Gelenk. Gummipuffer an den Anschlaegen qlo, qhi (rad): 600 Nm/rad, 3 Nms/rad."""
    n = len(par); fz = np.zeros(len(fuss)*4); F = np.zeros((len(fuss)*4, 3)); tS = np.zeros(n-1)
    kn, bn, kt, bt = 4e4, 250., 4e4, 150.
    for _ in range(sub):
        R, P, A = kin(p, R0, q, par, off, ax); M, b, V, ac = dynamik(R, P, A, v, par, m, c, I); r = -b
        tS = kS*(th-q)+dS*(om-v[6:]); r[6:] += tS
        for i in range(n-1):
            if q[i] > qhi[i]: r[6+i] += min(0., -600.*(q[i]-qhi[i])-3.*v[6+i])
            elif q[i] < qlo[i]: r[6+i] += max(0., -600.*(q[i]-qlo[i])-3.*v[6+i])
        for a in range(len(fuss)):
            i = fuss[a]
            for e in range(4):
                k = a*4+e; x = P[i]+R[i]@ecken[e]; F[k] = 0; fz[k] = 0
                if x[2] < 0:
                    J = jac(i, x, P, A, par)[3:]; vx = J@v
                    if anker[k, 2] == 0: anker[k, 0], anker[k, 1], anker[k, 2] = x[0], x[1], 1.
                    N_ = max(0., -kn*x[2]-bn*vx[2]); tx, ty = kt*(anker[k, 0]-x[0])-bt*vx[0], kt*(anker[k, 1]-x[1])-bt*vx[1]; T = np.hypot(tx, ty)
                    if T > mu*N_:
                        g = mu*N_/max(T, 1e-9); tx *= g; ty *= g; anker[k, 0] = x[0]+(tx+bt*vx[0])/kt; anker[k, 1] = x[1]+(ty+bt*vx[1])/kt
                    F[k] = np.array([tx, ty, N_]); fz[k] = N_; r += J.T@F[k]
                else: anker[k, 2] = 0
        if kStoss >= 0: r += jac(kStoss, P[kStoss]+R[kStoss]@c[kStoss], P, A, par)[3:].T@stoss
        for i in range(n-1): M[i+6, i+6] += 1e-4+dS[i]*dt                  # Seildaempfung implizit
        a_ = np.linalg.solve(M, r); v = v+a_*dt; q = q+v[6:]*dt; p = p+v[:3]*dt; w = v[3:6]; W = np.linalg.norm(w)
        if W > 1e-9: R0 = rodr(w/W, W*dt)@R0
        om = om+(tau-tS)/Jm*dt; th = th+om*dt
    # Basis neu orthogonalisieren
    x = R0[:, 0]/np.linalg.norm(R0[:, 0]); y = R0[:, 1]-x*(x@R0[:, 1]); y /= np.linalg.norm(y); R1 = np.zeros((3, 3)); R1[:, 0] = x; R1[:, 1] = y; R1[:, 2] = kreuz(x, y)
    return p, R1, q, v, th, om, F, tS
