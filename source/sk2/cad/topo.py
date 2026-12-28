"""3D-Topologieoptimierung (SIMP, OC) matrixfrei mit numba: Knochen wachsen aus den Lastfaellen. Einheiten mm, N, MPa."""
import numpy as np, numba as nb, time
from scipy.ndimage import gaussian_filter, zoom, uniform_filter
def ke(nu=.36):
    """Steifigkeit eines Wuerfels Kante 1, E = 1; 2x2x2 Gauss."""
    D = np.zeros((6, 6)); D[:3, :3] = nu; D[range(3), range(3)] = 1-nu; D[range(3, 6), range(3, 6)] = (1-2*nu)/2; D /= (1+nu)*(1-2*nu)
    N = np.array([(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]); K = np.zeros((24, 24)); g = .5/np.sqrt(3); B0 = None
    def Bm(p):
        B = np.zeros((6, 24))
        for i, n in enumerate(N):
            f = [p[k] if n[k] else 1-p[k] for k in range(3)]; s = [1 if n[k] else -1 for k in range(3)]; d = [s[0]*f[1]*f[2], s[1]*f[0]*f[2], s[2]*f[0]*f[1]]
            B[0, 3*i], B[1, 3*i+1], B[2, 3*i+2] = d; B[3, 3*i], B[3, 3*i+1] = d[1], d[0]; B[4, 3*i+1], B[4, 3*i+2] = d[2], d[1]; B[5, 3*i], B[5, 3*i+2] = d[2], d[0]
        return B
    for a in (-g, g):
        for b in (-g, g):
            for c in (-g, g): B = Bm((.5+a, .5+b, .5+c)); K += B.T@D@B/8
    return K, D@Bm((.5, .5, .5))
KE, DB = ke(); KB = KE.reshape(8, 3, 8, 3).transpose(0, 2, 1, 3).copy()
@nb.njit(parallel=True, fastmath=True, cache=True)
def mal(u, E, KB, frei, out):
    nx, ny, nz = E.shape
    for i in nb.prange(nx+1):
        for j in range(ny+1):
            for k in range(nz+1):
                a0 = a1 = a2 = 0.
                for la in range(8):
                    ei, ej, ek = i-(la >> 2), j-((la >> 1) & 1), k-(la & 1)
                    if ei < 0 or ej < 0 or ek < 0 or ei >= nx or ej >= ny or ek >= nz: continue
                    e = E[ei, ej, ek]
                    if e == 0.: continue
                    for lb in range(8):
                        x = ei+(lb >> 2); y = ej+((lb >> 1) & 1); z = ek+(lb & 1); u0, u1, u2 = u[x, y, z, 0], u[x, y, z, 1], u[x, y, z, 2]; K = KB[la, lb]
                        a0 += e*(K[0, 0]*u0+K[0, 1]*u1+K[0, 2]*u2); a1 += e*(K[1, 0]*u0+K[1, 1]*u1+K[1, 2]*u2); a2 += e*(K[2, 0]*u0+K[2, 1]*u1+K[2, 2]*u2)
                out[i, j, k, 0] = a0*frei[i, j, k, 0]; out[i, j, k, 1] = a1*frei[i, j, k, 1]; out[i, j, k, 2] = a2*frei[i, j, k, 2]
@nb.njit(parallel=True, fastmath=True, cache=True)
def energie(u, KE, nx, ny, nz):
    c = np.zeros((nx, ny, nz))
    for i in nb.prange(nx):
        v = np.zeros(24)
        for j in range(ny):
            for k in range(nz):
                for l in range(8):
                    for d in range(3): v[3*l+d] = u[i+(l >> 2), j+((l >> 1) & 1), k+(l & 1), d]
                s = 0.
                for a in range(24):
                    t = 0.
                    for b in range(24): t += KE[a, b]*v[b]
                    s += v[a]*t
                c[i, j, k] = s
    return c
# ---- Mehrgitter: exakte Galerkin-Vergroeberung je Element, gedaempfter Jacobi, groebstes Gitter direkt ----
def _pe():
    """Interpolation grobes Element (8 Knoten) -> Kind c (8 Knoten), je 24x24."""
    N = [(a, b, c) for a in (0, 1) for b in (0, 1) for c in (0, 1)]; out = np.zeros((8, 24, 24))
    for ci, c in enumerate(N):
        for l, n in enumerate(N):
            x = [(c[k]+n[k])/2 for k in range(3)]
            for m, g in enumerate(N):
                w = np.prod([x[k] if g[k] else 1-x[k] for k in range(3)])
                for d in range(3): out[ci, 3*l+d, 3*m+d] = w
    return out
PE = _pe(); PKP = np.array([P.T@KE@P for P in PE])
@nb.njit(parallel=True, fastmath=True, cache=True)
def grob0(E, frei, KE, PE, PKP):
    nx, ny, nz = E.shape[0]//2, E.shape[1]//2, E.shape[2]//2; out = np.zeros((nx, ny, nz, 24, 24))
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                K = out[i, j, k]
                for c in range(8):
                    x, y, z = 2*i+(c >> 2), 2*j+((c >> 1) & 1), 2*k+(c & 1); e = E[x, y, z]
                    if e == 0.: continue
                    fest = False
                    for l in range(8):
                        if frei[x+(l >> 2), y+((l >> 1) & 1), z+(l & 1), 0]*frei[x+(l >> 2), y+((l >> 1) & 1), z+(l & 1), 1]*frei[x+(l >> 2), y+((l >> 1) & 1), z+(l & 1), 2] == 0.: fest = True
                    if not fest: K += e*PKP[c]
                    else:
                        P = PE[c].copy()
                        for l in range(8):
                            for d in range(3):
                                if frei[x+(l >> 2), y+((l >> 1) & 1), z+(l & 1), d] == 0.: P[3*l+d] = 0.
                        K += e*(P.T@(KE@P))
    return out
@nb.njit(parallel=True, fastmath=True, cache=True)
def grob1(Kf, PE):
    nx, ny, nz = Kf.shape[0]//2, Kf.shape[1]//2, Kf.shape[2]//2; out = np.zeros((nx, ny, nz, 24, 24))
    for i in nb.prange(nx):
        for j in range(ny):
            for k in range(nz):
                for c in range(8): out[i, j, k] += PE[c].T@(Kf[2*i+(c >> 2), 2*j+((c >> 1) & 1), 2*k+(c & 1)]@PE[c])
    return out
@nb.njit(parallel=True, fastmath=True, cache=True)
def malK(u, K, out):
    nx, ny, nz = K.shape[:3]
    for i in nb.prange(nx+1):
        for j in range(ny+1):
            for k in range(nz+1):
                a0 = a1 = a2 = 0.
                for la in range(8):
                    ei, ej, ek = i-(la >> 2), j-((la >> 1) & 1), k-(la & 1)
                    if ei < 0 or ej < 0 or ek < 0 or ei >= nx or ej >= ny or ek >= nz: continue
                    M = K[ei, ej, ek]
                    for lb in range(8):
                        x = ei+(lb >> 2); y = ej+((lb >> 1) & 1); z = ek+(lb & 1); u0, u1, u2 = u[x, y, z, 0], u[x, y, z, 1], u[x, y, z, 2]; p, q = 3*la, 3*lb
                        a0 += M[p, q]*u0+M[p, q+1]*u1+M[p, q+2]*u2; a1 += M[p+1, q]*u0+M[p+1, q+1]*u1+M[p+1, q+2]*u2; a2 += M[p+2, q]*u0+M[p+2, q+1]*u1+M[p+2, q+2]*u2
                out[i, j, k, 0] = a0; out[i, j, k, 1] = a1; out[i, j, k, 2] = a2
@nb.njit(parallel=True, fastmath=True, cache=True)
def runter(r, nx, ny, nz):
    """Restriktion = transponierte trilineare Interpolation, Knotengitter."""
    out = np.zeros((nx+1, ny+1, nz+1, 3)); X, Y, Z = r.shape[:3]
    for i in nb.prange(nx+1):
        for j in range(ny+1):
            for k in range(nz+1):
                for a in range(-1, 2):
                    x = 2*i+a
                    if x < 0 or x >= X: continue
                    for b in range(-1, 2):
                        y = 2*j+b
                        if y < 0 or y >= Y: continue
                        for c in range(-1, 2):
                            z = 2*k+c
                            if z < 0 or z >= Z: continue
                            w = (.5 if a else 1.)*(.5 if b else 1.)*(.5 if c else 1.)
                            for d in range(3): out[i, j, k, d] += w*r[x, y, z, d]
    return out
@nb.njit(parallel=True, fastmath=True, cache=True)
def hoch(e, u):
    """u += P e"""
    X, Y, Z = u.shape[:3]
    for x in nb.prange(X):
        for y in range(Y):
            for z in range(Z):
                for a in range(1+(x & 1)):
                    for b in range(1+(y & 1)):
                        for c in range(1+(z & 1)):
                            w = (.5 if x & 1 else 1.)*(.5 if y & 1 else 1.)*(.5 if z & 1 else 1.)
                            for d in range(3): u[x, y, z, d] += w*e[(x >> 1)+a, (y >> 1)+b, (z >> 1)+c, d]
def diagonale(E):
    d = np.zeros(tuple(n+1 for n in E.shape)+(3,)); nx, ny, nz = E.shape
    for l in range(8):
        a, b, c = l >> 2, (l >> 1) & 1, l & 1
        for q in range(3): d[a:nx+a, b:ny+b, c:nz+c, q] += E*KE[3*l+q, 3*l+q]
    return d
class MG:
    def __init__(s, E, frei, grad=3):
        s.E, s.gr = E, grad; d = diagonale(E); s.frei = frei*(d > 0); d = d*s.frei; s.inv = [np.where(d > 0, 1/np.maximum(d, 1e-14), 0)]; s.K = []; K = grob0(E, s.frei, KE, PE, PKP)
        while True:
            nx, ny, nz = K.shape[:3]; d = np.zeros((nx+1, ny+1, nz+1, 3))
            for l in range(8):
                a, b, c = l >> 2, (l >> 1) & 1, l & 1
                for q in range(3): d[a:nx+a, b:ny+b, c:nz+c, q] += K[..., 3*l+q, 3*l+q]
            t = d.max()*1e-9; s.K.append(K); s.inv.append(np.where(d > t, 1/np.maximum(d, t), 0))
            if len(s.K) == 3 or min(nx, ny, nz) < 2 or (nx | ny | nz) & 1: break
            K = grob1(K, PE)
        K = s.K[-1]; nx, ny, nz = K.shape[:3]; id_ = np.arange((nx+1)*(ny+1)*(nz+1)*3).reshape(nx+1, ny+1, nz+1, 3); I = np.zeros((nx, ny, nz, 24), int)
        for l in range(8): a, b, c = l >> 2, (l >> 1) & 1, l & 1; I[..., 3*l:3*l+3] = id_[a:nx+a, b:ny+b, c:nz+c]
        I = I.reshape(-1, 24); A = np.zeros((id_.size,)*2); np.add.at(A, (I[:, :, None], I[:, None, :]), K.reshape(-1, 24, 24)); g = np.diag(A); A[np.diag_indices_from(A)] += np.where(g > g.max()*1e-9, g*1e-9, g.max()); s.L = np.linalg.inv(A); s.id = id_; s.lam = []
        for l in range(len(s.K)):                                            # groesster Eigenwert von D^-1 A je Ebene (Potenzmethode), sonst schaukelt der Glaetter auf
            v = np.random.default_rng(0).normal(size=s.inv[l].shape)*(s.inv[l] > 0)
            for _ in range(12): w = s.inv[l]*s.A(l, v); n = np.linalg.norm(w); v = w/n
            s.lam.append(1.15*float(n))
    def A(s, l, u):
        o = np.zeros_like(u)
        if l == 0: mal(u, s.E, KB, s.frei, o)
        else: malK(u, s.K[l-1], o)
        return o
    def glatt(s, l, r, u=None):
        """Tschebyschow-Glaetter auf [lam/6, lam]."""
        iv, hi = s.inv[l], s.lam[l]; lo = hi/6; th, de = (hi+lo)/2, (hi-lo)/2; sg = th/de; rho = 1/sg; res = r if u is None else r-s.A(l, u); d = iv*res/th; u = d.copy() if u is None else u+d
        for _ in range(s.gr-1): rn = 1/(2*sg-rho); d = rn*rho*d+2*rn/de*iv*(r-s.A(l, u)); u += d; rho = rn
        return u
    def V(s, r, l=0):
        if l == len(s.K): return (s.L@r.ravel()).reshape(r.shape)
        u = s.glatt(l, r); n = s.K[l].shape[:3]; e = s.V(runter(r-s.A(l, u), *n), l+1); hoch(e, u)
        if l == 0: u *= s.frei
        return s.glatt(l, r, u)
def loese(M, f, u, tol, itmax=300):
    f = f*M.frei; u = u*M.frei; r = f-M.A(0, u); n0 = np.linalg.norm(f); z = M.V(r); p = z.copy(); rz = (r*z).sum(); it = 0
    if np.linalg.norm(r) < tol*n0: return u, 0
    for it in range(1, itmax+1):
        Ap = M.A(0, p); a = rz/(p*Ap).sum(); u = u+a*p; r = r-a*Ap
        if np.linalg.norm(r) < tol*n0: break
        z = M.V(r); rn = (r*z).sum(); p = z+rn/rz*p; rz = rn
    return u, it
def optimiere(T, iters=34, zeige=True):
    """T: lo, hi, h, design(P), fest(P), leer(P), lager(P)->(n,3) oder Maske, lasten[(maske(P), kraft(P) -> (...,3), gewicht)], anteil"""
    t0 = time.time(); lo, h = np.array(T['lo'], float), T['h']; n = (np.ceil((np.array(T['hi'])-lo)/h/8-1e-6)*8).astype(int); sp = T.get('spiegel', False)
    if sp: lo[1] = -n[1]*h/2                                                 # Gitter symmetrisch zu y = 0: nur halbe Lastfaelle noetig
    ax = [lo[i]+h*(np.arange(n[i])+.5) for i in range(3)]; P = np.stack(np.meshgrid(*ax, indexing='ij'), -1)
    an = [lo[i]+h*np.arange(n[i]+1) for i in range(3)]; Q = np.stack(np.meshgrid(*an, indexing='ij'), -1); leer = T['leer'](P); gast = T['gast'](P) if 'gast' in T else np.zeros(P.shape[:3], bool); fest = T['fest'](P) & ~leer | gast; des = T['design'](P) & ~leer | fest      # gast: verschraubter Nachbarknochen, traegt mit, gehoert aber nicht zum Teil
    from scipy.ndimage import label
    lb, nl = label(des); gr = np.bincount(lb.ravel()); gr[0] = 0; insel = des & (lb != gr.argmax())
    if insel.any(): print(f"  {T['name']}: {int(insel.sum())} lose Voxel in {nl-1} Inseln entfernt"); des &= ~insel; fest &= ~insel
    frei = np.where(T['lager'](Q)[..., None], 0., 1.)*np.ones(3); F = []
    for mk, a in T.get('stuetze', []): frei[..., a] = np.where(mk(Q), 0., frei[..., a])      # haelt nur in Richtung a (Seilzug an Motorplatte oder Scheibe)
    akt = np.zeros(tuple(n+1), bool)
    for l in range(8): a, b, c = l >> 2, (l >> 1) & 1, l & 1; akt[a:n[0]+a, b:n[1]+b, c:n[2]+c] |= fest
    for mk, kr, gw in T['lasten']:
        m = mk(Q) & akt; assert m.any(), 'Last ohne Knoten'; f = np.zeros(Q.shape); f[m] = kr(Q[m])
        s = f[m].sum(0); F.append((f, gw))
    w = T['anteil']; x = np.where(fest, 1., np.where(des, w, 0.)); nd = (des & ~fest).sum(); U = [np.zeros(Q.shape) for _ in F]; sig = .75*T.get('filter', 1.6)/1.6; H = gaussian_filter(des.astype(float), sig)+1e-9; C = []
    NO = {}                                                                  # 'gleich': jeder Lastfall zaehlt gleich viel, sonst haengt die Optimierung schwach belastete Anschluesse ab
    for it in range(iters):
        p = min(3., 1+it*.17); xf = np.where(des, gaussian_filter(x*des, sig)/H, 0.); xf[fest] = 1.; E = np.where(des, 1e-3+xf**p*(1-1e-3), 0.); dc = np.zeros(E.shape); c = 0; M = MG(E, frei); ni = 0
        for a, (f, gw) in enumerate(F):
            U[a], k_ = loese(M, f, U[a], 1e-2 if it < 10 else 6e-3, 200 if it == 0 else 36); ni += k_; e = energie(U[a], KE, *n); gw = F[a][1]/ (NO.setdefault(a, (E*e).sum()))*1e6 if T.get('gleich') else gw; c += gw*(E*e).sum(); dc += gw*p*np.where(des, xf, 0)**(p-1)*e
        if sp: dc = .5*(dc+dc[:, ::-1])
        dc = np.where(des, gaussian_filter(dc*des/H, sig), 0.); C.append(c); l1, l2 = 0., dc.max()*10+1e-12
        fr_ = des & ~fest
        for _ in range(50):
            lm = .5*(l1+l2); xn = np.clip(x*np.sqrt(dc/max(lm, 1e-30)), np.maximum(x-.2, .001), np.minimum(x+.2, 1.)); xn = np.where(fr_, xn, x)
            if xn[fr_].mean() > w: l1 = lm
            else: l2 = lm
        dx = abs(xn-x).max(); x = xn
        if zeige and it % 5 == 0: print(f"  {T['name']:14s} it {it:2d} Nachgiebigkeit {c:.3g}  CG {ni}  {time.time()-t0:.0f} s", flush=True)
    xf = np.where(des, gaussian_filter(x*des, sig)/H, 0.); xf[fest] = 1.
    return dict(x=xf, lo=lo, h=h, n=n, des=des, fest=fest, leer=leer, gast=gast, F=F, frei=frei, U=U, C=C)
def nachweis(R, T, E_mod, iso=.4):
    """Schwarz-weiss-Nachrechnung: Verformung und von-Mises-Spannung (99,5 %-Wert ausserhalb der Einspannung)."""
    s = (R['x'] > iso) & R['des'] | R['fest']; E = s*1.; out = []; M = MG(E, R['frei']); n = R['n']; h = R['h']
    for (f, gw), u0 in zip(R['F'], R['U']):
        u, it = loese(M, f, u0, 1e-4, 500); u = u/(E_mod*h); v = np.zeros(E.shape+(24,))
        for l in range(8):
            a, b, c = l >> 2, (l >> 1) & 1, l & 1; v[..., 3*l:3*l+3] = u[a:n[0]+a, b:n[1]+b, c:n[2]+c]
        sg = (v@DB.T)*E_mod/h; vm = np.sqrt(.5*((sg[..., 0]-sg[..., 1])**2+(sg[..., 1]-sg[..., 2])**2+(sg[..., 2]-sg[..., 0])**2)+3*(sg[..., 3:]**2).sum(-1)); m = s & ~R['fest']
        out.append((float(np.linalg.norm(u, axis=-1)[f.any(-1)].max()), float(np.percentile(vm[m], 99.5)) if m.any() else 0., it))
    return out, float(s.sum()*h**3)

def putzen(R, T, runden=2, iso=.4, grenze=.05):
    """Was in keinem Lastfall traegt, faellt weg: Voxel mit weniger als 5 % der typischen Spannung, dann lose Teile."""
    from scipy.ndimage import label
    n = R['n']; weg = 0
    for _ in range(runden):
        s = (R['x'] > iso) & R['des'] | R['fest']; E = s*1.; M = MG(E, R['frei']); mx = np.zeros(E.shape)
        for (f, gw), u0 in zip(R['F'], R['U']):
            u, _i = loese(M, f, u0, 3e-3, 300); v = np.zeros(E.shape+(24,))
            for l in range(8): a, b, c = l >> 2, (l >> 1) & 1, l & 1; v[..., 3*l:3*l+3] = u[a:n[0]+a, b:n[1]+b, c:n[2]+c]
            sg = v@DB.T; vm = np.sqrt(.5*((sg[..., 0]-sg[..., 1])**2+(sg[..., 1]-sg[..., 2])**2+(sg[..., 2]-sg[..., 0])**2)+3*(sg[..., 3:]**2).sum(-1)); mx = np.maximum(mx, vm/np.percentile(vm[s], 90))
        if T.get('spiegel'): mx = np.maximum(mx, mx[:, ::-1])
        d = s & ~R['fest'] & (mx < grenze); R['x'][d] = 0; weg += int(d.sum()); s &= ~d; lb, k = label(s); g = np.bincount(lb.ravel()); g[0] = 0; lose = s & (lb != g.argmax()) & ~R['fest']; R['x'][lose] = 0; weg += int(lose.sum())
    print(f"  {T['name']}: {weg} von {int(s.sum())+weg} Voxeln ohne Last entfernt", flush=True)
