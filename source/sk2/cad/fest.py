"""Festigkeit der fertigen Form (nach dem Aufraeumen), nicht des Rohfelds: Koerper fein vernetzt, gleiche Lastfaelle wie beim Wachsen.  python -X utf8 fest.py <knochen> [teiler]  -> build/fest_<name>.json
Zellen am Rand zaehlen mit ihrem Fuellgrad. Spannung: 99,5-%-Wert ausserhalb der Einspannung und der Lastflaechen."""
import sys, os, json, time, numpy as np
import numba; numba.set_num_threads(int(os.environ.get('FAEDEN', '3')))
import bau, topo, knochen, duenn                                               # bau zuerst: es waehlt mit KOERPER den Ordner fuer knochen
from geo import tri
def fertig(name):
    """FERTIG=1: Knochen aus build/modell.npz, also mit Rillen fuer Kabel, Seile und Federn."""
    from geo import man
    MOD = json.load(open(f'{bau.SK2}/build/modell.json', encoding='utf8')); Z = np.load(f'{bau.SK2}/build/modell.npz')
    if os.environ.get('KOERPER'):                                             # Kleiner: am Knochen haengen schon Halter und Lagerteile, deshalb der groesste Koerper im Frame
        c = [man(Z[f"v{t['i']}"], Z[f"f{t['i']}"]) for t in MOD['teile'] if t['mat'] == t['layer'] == 'knochen' and t['frame'] == name]; m = max((x for y in c for x in y.decompose()), key=lambda x: x.volume()); return m
    W = bau.wuchs(name); b = np.array(W.bounding_box())
    d, i = min((np.abs(np.r_[Z[f"v{t['i']}"].min(0), Z[f"v{t['i']}"].max(0)]-b).max(), t['i']) for t in MOD['teile'] if t['mat'] == t['layer'] == 'knochen'); assert d < .5, (name, d); return man(Z[f'v{i}'], Z[f'f{i}'])
def rechne(name, teil=2, ohne=()):
    t0 = time.time(); T = knochen.ALLE[name](); D = np.load(f'{bau.SK2}/build/wuchs_{name}.npz'); h = float(D['h'])/teil; lo = np.array(D['lo']); n = np.array(D['x'].shape)*teil; M = fertig(name) if os.environ.get('FERTIG') else bau.wuchs(name); v, f = tri(M); u = 3 if h < 2.4 else 4; g = h/u
    S, l0 = duenn.voxel(v, f, g); ix = np.stack(np.meshgrid(*[np.floor((l0[i]+(np.arange(S.shape[i])+.5)*g-lo[i])/h).astype(int) for i in range(3)], indexing='ij'), -1)[S]; ok = ((ix >= 0) & (ix < n)).all(1); E = np.zeros(n); np.add.at(E, tuple(ix[ok].T), 1./u**3); E = np.clip(E, 0, 1); E[E < .12] = 0
    P = np.stack(np.meshgrid(*[lo[i]+h*(np.arange(n[i])+.5) for i in range(3)], indexing='ij'), -1); Q = np.stack(np.meshgrid(*[lo[i]+h*np.arange(n[i]+1) for i in range(3)], indexing='ij'), -1)
    if 'gast' in T: E = np.maximum(E, T['gast'](P)*1.)
    from scipy.ndimage import label
    lb, k = label(E > 0); gr = np.bincount(lb.ravel()); gr[0] = 0; E[lb != gr.argmax()] = 0; frei = np.where(T['lager'](Q)[..., None], 0., 1.)*np.ones(3)
    for mk, a in T.get('stuetze', []): frei[..., a] = np.where(mk(Q), 0., frei[..., a])
    akt = np.zeros(tuple(n+1), bool); vol = E > .5
    for l in range(8): a, b, c = l >> 2, (l >> 1) & 1, l & 1; akt[a:n[0]+a, b:n[1]+b, c:n[2]+c] |= vol
    MGR = topo.MG(E, frei); fe = T['fest'](P); out = []
    for i, (mk, kr, gw) in enumerate(T['lasten']):
        m = mk(Q) & akt; assert m.any(), i; F = np.zeros(Q.shape); F[m] = kr(Q[m]); u_, it = topo.loese(MGR, F, np.zeros(Q.shape), 1e-3, 260); u_ = u_/(2000.*h); w = np.zeros(E.shape+(24,))
        for l in range(8): a, b, c = l >> 2, (l >> 1) & 1, l & 1; w[..., 3*l:3*l+3] = u_[a:n[0]+a, b:n[1]+b, c:n[2]+c]
        sg = (w@topo.DB.T)*2000./h; vm = np.sqrt(.5*((sg[..., 0]-sg[..., 1])**2+(sg[..., 1]-sg[..., 2])**2+(sg[..., 2]-sg[..., 0])**2)+3*(sg[..., 3:]**2).sum(-1)); mm = (E > .5) & ~fe & (~T['gast'](P) if 'gast' in T else True); q = vm[mm]; k = np.unravel_index(np.where(mm, vm, 0).argmax(), vm.shape)
        out.append(dict(weg=float(np.linalg.norm(u_, axis=-1)[m].max()), s995=float(np.percentile(q, 99.5)), smax=float(q.max()), ort=np.round(P[k]).tolist(), it=int(it)))
    json.dump(dict(g=M.volume()*1.27e-3, faelle=out), open(f'{bau.SK2}/build/fest_{name}.json', 'w'), indent=1); print(f"{name:13s} {M.volume()*1.27e-3:5.0f} g  max {max(o['s995'] for o in out):.1f} MPa (Spitze {max(o['smax'] for o in out):.0f} bei {max(out, key=lambda o: o['smax'])['ort']}), Weg {max(o['weg'] for o in out):.1f} mm  | "+' '.join(f"{o['weg']:.1f}/{o['s995']:.0f}" for o in out)+f"  {time.time()-t0:.0f} s, it {max(o['it'] for o in out)}", flush=True)
if __name__ == '__main__': rechne(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2)
