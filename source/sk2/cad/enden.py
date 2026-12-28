"""Sucht Streben, die im Leeren enden (beim Glaetten abgerissen).  python -X utf8 enden.py [name ...]"""
import sys, numpy as np, bau, knochen, manifold3d as m3
from multiprocessing import Pool
from scipy.ndimage import convolve, distance_transform_edt, label
from skimage.morphology import skeletonize
def raster(M, lo, n, h):                                                     # Koerper -> Voxel, Schnittflaeche je Hoehe
    from skimage.draw import polygon2mask
    o = np.zeros(n, bool)
    for k in range(n[2]):
        for p in M.slice(float(lo[2]+(k+.5)*h)).to_polygons(): o[:, :, k] ^= polygon2mask(n[:2], (np.asarray(p)-lo[:2])/h-.5)
    return o
def suche(a):
    nm, iso = a; h = 1.6; M = bau.wuchs(nm, iso=iso); T = knochen.ALLE[nm](); b = np.array(M.bounding_box()).reshape(2, 3); lo = b[0]-3*h; n = tuple(np.ceil((b[1]-b[0])/h+6).astype(int)); V = raster(M, lo, n, h); F = raster(bau.exakt(T['fest']), lo, n, h)
    S = skeletonize(V); nb = convolve(S.astype(int), np.ones((3, 3, 3)))-1; E = np.argwhere(S & (nb == 1)); dk = distance_transform_edt(V)*h; dF = distance_transform_edt(~F)*h; out = []
    for e in E:                                                              # Laenge des freien Astes bis zur naechsten Verzweigung
        p = tuple(e); L = 0; war = {p}
        while L < 400:
            q = [tuple(np.array(p)+d) for d in np.ndindex(3, 3, 3) for d in [np.array(d)-1] if any(d)]; q = [x for x in q if S[x] and x not in war]
            if len(q) != 1: break
            p = q[0]; war.add(p); L += 1
        if L*h > 14+dk[p] and dF[tuple(e)] > 9: out.append(((lo+h*(e+.5)).round().tolist(), round(L*h)))
    return nm, iso, round(M.volume()*1.27e-3), out
if __name__ == '__main__':
    J = [(a.split('@')[0], float(a.split('@')[1]) if '@' in a else bau.ISO.get(a, .42)) for a in (sys.argv[1:] or knochen.ALLE)]
    with Pool(4) as p:
        for r in p.imap(suche, J): print(f'{r[0]:14s} iso {r[1]:.2f} {r[2]} g  lose Enden:', r[3] or 'keine', flush=True)
