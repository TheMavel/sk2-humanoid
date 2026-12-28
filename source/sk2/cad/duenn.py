"""Findet duenne Stege und lose Enden an allen gedruckten Teilen.  python -X utf8 duenn.py [grenze_mm] -> build/pruef_duenn.json
Skelett des Koerpers (Voxel 1 mm), je Skelettpunkt die Wandstaerke = 2 x Abstand zur Oberflaeche."""
import sys, os, json, numpy as np, trimesh
from multiprocessing import Pool
from scipy import ndimage as nd
from skimage.morphology import skeletonize
HIER = os.path.dirname(os.path.abspath(__file__)); SK2 = os.path.dirname(HIER)
def voxel(v, f, g):
    """Voxelgitter (gefuellt) eines geschlossenen Netzes: Strahlen laengs z, Paritaet."""
    import manifold3d as m3
    lo = v.min(0)-3*g; n = np.ceil((v.max(0)+3*g-lo)/g).astype(int); M = m3.Manifold(m3.Mesh(v.astype(np.float32), f.astype(np.uint32))); S = np.zeros(n, bool)
    from skimage.draw import polygon2mask
    for k in range(n[2]):
        c = M.slice(float(lo[2]+(k+.5)*g)); P = c.to_polygons()
        if not P: continue
        s = np.zeros(n[:2], np.int8)
        for q in P: q = np.asarray(q); a = np.sum(q[:, 0]*np.roll(q[:, 1], -1)-np.roll(q[:, 0], -1)*q[:, 1]); s += (1 if a > 0 else -1)*polygon2mask(n[:2], (q-lo[:2])/g-.5).astype(np.int8)
        S[:, :, k] = s > 0
    return S, lo
def stege(S, g, grenze):
    """Skelettstuecke duenner als grenze: Liste (Mitte, kleinste Staerke, Laenge, Art)."""
    D = nd.distance_transform_edt(S)*g; K = skeletonize(S); nb = nd.convolve(K.astype(np.int8), np.ones((3, 3, 3), np.int8), mode='constant')-1; t = K & (2*D-g < grenze); lb, n = nd.label(t, np.ones((3, 3, 3))); out = []
    for i, sl in enumerate(nd.find_objects(lb), 1):
        m = lb[sl] == i; P = np.argwhere(m)+[s.start for s in sl]; d = 2*D[tuple(P.T)]-g; ende = (nb[tuple(P.T)] <= 1).any(); L = len(P)*g; out.append((P.mean(0), P[d.argmin()], float(d.min()), L, 'Ende' if ende else 'Steg'))
    return out
def lauf(a):
    name, v, f, grenze, g = a; S, lo = voxel(v, f, g); return name, [((q*g+lo+g/2).round().tolist(), round(d, 1), round(L), art) for _, q, d, L, art in stege(S, g, grenze) if L >= (3 if art == 'Steg' else 6)]
if __name__ == '__main__':
    gr = float(sys.argv[1]) if len(sys.argv) > 1 else 4.; MOD = json.load(open(SK2+'/build/modell.json', encoding='utf8')); Z = np.load(SK2+'/build/modell.npz'); J = []
    import manifold3d as m3
    for t in MOD['teile']:
        if t['layer'] != 'knochen' or t['mat'] not in ('knochen', 'schwarz', 'blau') or t['frame'][0] == 'f' and t['frame'] != 'fuss' or t['frame'] in ('kopf', 'kiefer', 'da', 'db', 'dc'): continue
        v, f = Z[f"v{t['i']}"], Z[f"f{t['i']}"]
        for j, c in enumerate(m3.Manifold(m3.Mesh(v, f.astype(np.uint32))).decompose()):
            if c.volume() < 300: continue
            me = c.to_mesh(); J.append((f"{t['frame']}/{t.get('teil', t['region'])}/{t['mat']}{j}", np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), gr, 1.0))
    with Pool(10) as p: E = p.map(lauf, sorted(J, key=lambda q: -np.prod(np.ptp(q[1], 0))), chunksize=1)
    out = {}
    for n, L in E:
        if L: out[n] = L; print(n); [print('    ', art, 'bei', q, f'{d} mm dick, {l} mm lang') for q, d, l, art in sorted(L, key=lambda x: x[1])[:14]]
    json.dump(out, open(SK2+'/build/pruef_duenn.json', 'w'), indent=1); print(sum(len(L) for L in out.values()), 'Stellen')
