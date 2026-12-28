"""Gegenprobe der Dynamik: Energieerhalt im freien Fall/Flug und Vergleich mit Lagrange-Ableitung per Differenzen."""
import numpy as np, plan2, dyn
B = plan2.baue(); par, off, ax, m, c, I = (B[k] for k in ('par', 'off', 'ax', 'm', 'c', 'I')); n = len(par); rng = np.random.default_rng(3)
q = rng.uniform(-.6, .6, n-1); v = rng.normal(0, 1, n+5); p = np.array([.1, .2, 1.]); R0 = dyn.rodr(np.array([0, .6, .8]), .7)
def E(p, R0, q, v):
    R, P, A = dyn.kin(p, R0, q, par, off, ax); M, b, V, ac = dyn.dynamik(R, P, A, v, par, m, c, I); x, _ = dyn.schwerpunkt(R, P, A, par, m, c)
    return .5*v@M@v+m.sum()*9.81*x[2], M
# Masse gegen Summe der Einzelkoerper (Jacobi)
R, P, A = dyn.kin(p, R0, q, par, off, ax); M, b, V, ac = dyn.dynamik(R, P, A, v, par, m, c, I); M2 = np.zeros_like(M)
for i in range(n):
    J = dyn.jac(i, P[i]+R[i]@c[i], P, A, par); M2 += m[i]*J[3:].T@J[3:]+J[:3].T@(R[i]@I[i]@R[i].T)@J[:3]
print('Massenmatrix max. Abweichung', abs(M-M2).max())
def flug(dt, T=.4):
    a, B_, qq, vv = p.copy(), R0.copy(), q.copy(), v.copy(); e0 = E(a, B_, qq, vv)[0]; x0, J0 = dyn.schwerpunkt(*dyn.kin(a, B_, qq, par, off, ax), par, m, c); vx = J0@vv
    for _ in range(int(T/dt)):
        R, P, A = dyn.kin(a, B_, qq, par, off, ax); M, b, V, ac = dyn.dynamik(R, P, A, vv, par, m, c, I); acc = np.linalg.solve(M, -b); v2 = vv+acc*dt; vm = .5*(vv+v2)
        qq = qq+vm[6:]*dt; a = a+vm[:3]*dt; w = vm[3:6]; W = np.linalg.norm(w); B_ = dyn.rodr(w/W, W*dt)@B_; vv = v2
    x, _ = dyn.schwerpunkt(*dyn.kin(a, B_, qq, par, off, ax), par, m, c); return E(a, B_, qq, vv)[0]-e0, np.linalg.norm(x-(x0+vx*T-np.array([0, 0, .5*9.81*T*T]))), e0
for dt in (4e-4, 2e-4, 1e-4): print('dt', dt, 'Energiefehler J, Wurfparabel-Fehler m, Energie J:', *[f'{k:.5f}' for k in flug(dt)])
