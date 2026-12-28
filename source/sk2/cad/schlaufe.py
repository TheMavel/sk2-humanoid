"""Freies Kabelstueck fester Laenge zwischen zwei Klemmen. Eigene Datei, weil Modell, Bilder und Pruefung dieselbe Form brauchen."""
import numpy as np, numba
NK, IT = 17, 220                                                              # Punkte je Schlaufe, Durchlaeufe
@numba.njit(cache=True)
def schlaufe(a, ta, b, tb, L, w):
    """Biegeweiches Kabel fester Laenge L zwischen zwei Klemmen (Lage a, b, Laufrichtungen ta, tb). Startform mit Bauch in Richtung w, dann abwechselnd
    Biegung ausgleichen und Laenge halten. Genau dieselbe Rechnung laeuft in der Web-Ansicht (vorlage2.html, schlaufe)."""
    d = np.sqrt(((b-a)**2).sum()); m = .85*d+.12*max(0., L-d); P = np.zeros((NK, 3)); n = NK
    e = (b-a)/max(d, 1e-6); w = w-e*(w*e).sum()*.8; w = w/(np.sqrt((w*w).sum())+1e-9)
    def form(h):
        Q = np.zeros((NK, 3))
        for i in range(NK):
            u = i/(NK-1); Q[i] = (2*u**3-3*u**2+1)*a+(u**3-2*u**2+u)*m*ta+(3*u**2-2*u**3)*b+(u**3-u**2)*m*tb+np.sin(np.pi*u)**2*h*w
        return Q
    def lang(Q):
        l = 0.
        for i in range(NK-1): l += np.sqrt(((Q[i+1]-Q[i])**2).sum())
        return l
    P = form(0.); l0 = lang(P)
    if L <= 0: return P, l0
    if l0 < L:
        lo, hi = 0., L
        for _ in range(14):
            h = (lo+hi)/2
            if lang(form(h)) < L: lo = h
            else: hi = h
        P = form(lo)
    s = L/(NK-1); P[1] = a+ta*s; P[NK-2] = b-tb*s
    for it in range(IT):
        for i in range(2, NK-2): P[i] += .5*((-P[i-2]+4*P[i-1]+4*P[i+1]-P[i+2])/6-P[i])
        for z in range(4):
            for i in range(1, NK-2):
                v = P[i+1]-P[i]; q = np.sqrt((v*v).sum())+1e-9; f = (q-s)/q; g0 = 0. if i == 1 else 1.; g1 = 0. if i+1 == NK-2 else 1.; g = g0+g1
                if g > 0: P[i] += v*f*g0/g; P[i+1] -= v*f*g1/g
    return P, lang(P)
