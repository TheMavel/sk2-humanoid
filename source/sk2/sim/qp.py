"""Ganzkoerper-QP: min |Aufgaben|^2 ueber qdd und Eckkraefte rho >= 0 (Reibpyramide), Bewegungsgleichung der freien Basis exakt."""
import numpy as np, numba as nb
@nb.njit(cache=True)
def nnqp(Q, c, x, maxit=80):
    """min .5 x'Qx + c'x, x >= 0 (Lawson-Hanson, Warmstart ueber x > 0)."""
    n = len(c); P = x > 0; x = x*P
    for it in range(maxit):
        while True:
            ix = np.nonzero(P)[0]; k = len(ix); z = np.zeros(n)
            if k:
                A = np.zeros((k, k)); b = np.zeros(k)
                for a in range(k):
                    b[a] = -c[ix[a]]
                    for d in range(k): A[a, d] = Q[ix[a], ix[d]]
                s = np.linalg.solve(A, b)
                for a in range(k): z[ix[a]] = s[a]
            t = 1.; neg = False
            for a in ix:
                if z[a] <= 1e-10:
                    neg = True; d = x[a]-z[a]
                    if d > 1e-14: t = min(t, x[a]/d)
                    else: t = 0.
            if not neg: x = z; break
            x = x+t*(z-x)
            for a in ix:
                if x[a] <= 1e-9: x[a] = 0.; P[a] = False
            if not P.any(): break
        g = Q@x+c; j = -1; mn = -1e-7
        for a in range(n):
            if not P[a] and g[a] < mn: mn = g[a]; j = a
        if j < 0: break
        P[j] = True; x[j] = 1e-9
    return x
@nb.njit(cache=True)
def loese(H, g, Mu, bu, Ju, Gm, eps, x0):
    """H, g: Normalform der Aufgaben. Mu qdd + bu = Ju' f, f = Gm rho. Rueckgabe qdd, rho."""
    Hi = np.linalg.inv(H); y = Hi@g; HE = Hi@Mu.T; S = np.linalg.inv(Mu@HE); B = Ju.T@Gm; r0 = -bu-Mu@y
    SB = S@B; Q = B.T@SB; c = SB.T@r0
    for i in range(len(eps)): Q[i, i] += eps[i]
    rho = nnqp(Q, c, x0); return y+HE@(S@(B@rho+r0)), rho
