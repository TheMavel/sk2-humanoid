"""Wo liegt der Schwerpunkt beim Gehen? Schwerpunkt und Druckpunkt ueber dem Standfuss, je Schrittphase.  python -X utf8 haltung.py <npz>"""
import sys, numpy as np, plan2, dyn, gang
def messe(L, zeige=False):
    B = plan2.baue(); ix = B['idx']; m, c = B['m'], B['c']; T = float(L['T']); t0 = float(L['t_geh'][0]); out = []
    for kk in np.flatnonzero((L['t'] > t0+4*T) & (L['t'] < t0+10*T)):
        R, P, A = dyn.kin(L['p'][kk], L['R'][kk], L['q'][kk], gang.par, gang.off, gang.ax); x = sum(m[i]*(P[i]+R[i]@c[i]) for i in range(len(m)))/m.sum(); sw = int(L['sw'][kk]); f = [P[ix['fussL']], P[ix['fussR']]]
        F = L['fz'][kk]; ecken = np.array([P[gang.FUSS[e//4]]+R[gang.FUSS[e//4]]@gang.ECK[e % 4] for e in range(8)]); fz = F[:, 2]; cop = (ecken[:, 0]*fz).sum()/max(fz.sum(), 1); st = f[1-sw] if sw >= 0 else max(f, key=lambda q: q[0]); ph = ((L['t'][kk]-t0) % T)/T
        br = R[ix['rumpf']]; out.append((sw >= 0, ph, x[0]-st[0], cop-st[0], x[0]-(f[0][0]+f[1][0])/2, x[0]-L['p'][kk][0], np.degrees(np.arctan2(br[0, 2], br[2, 2])), min(ecken[e, 0] for e in range(8) if fz[e] > 5)-0 if (fz > 5).any() else np.nan, cop, max((ecken[e, 0] for e in range(8) if fz[e] > 5), default=np.nan)))
    o = np.array(out, float); ein = o[o[:, 0] > 0]; mitte = ein[abs(ein[:, 1]-.6) < .06]
    r = dict(sp_mittel=o[:, 4].mean()*1000, sp_mittstand=mitte[:, 2].mean()*1000, druck_mittel=ein[:, 3].mean()*1000, druck_min=np.percentile(ein[:, 3], 3)*1000, druck_max=np.percentile(ein[:, 3], 97)*1000, sp_becken=o[:, 5].mean()*1000, neigung=o[:, 6].mean(), rand_hinten=np.nanpercentile(o[:, 8]-o[:, 7], 3)*1000, rand_vorn=np.nanpercentile(o[:, 9]-o[:, 8], 3)*1000)
    if zeige:
        for a in np.linspace(0, .9, 10): s = o[(o[:, 1] >= a) & (o[:, 1] < a+.1)]; print(f"Phase {a:.1f}  {'ein' if s[:,0].mean()>.5 else 'zwei'}beinig  Schwerpunkt vor Standknoechel {s[:, 2].mean()*1000:6.0f}  Druckpunkt {s[:, 3].mean()*1000:6.0f}  Schwerpunkt vor Mitte der Knoechel {s[:, 4].mean()*1000:5.0f} mm")
    return {k: round(float(v), 1) for k, v in r.items()}
ALT = dict(rollen=(.05, .05), neig=0., lehnen=0., eil=.8, seitl=0.)                                    # Gang bis 23.12. frueh: Druckpunkt stand fest unter der Fussmitte, Oberkoerper senkrecht
def kipptest(a):
    """Dauerzug nach hinten am Brustkorb (N) oder Oberkoerper hinten schwerer als der Regler glaubt (mm)."""
    nm, kw, zug, mm = a; import konzept, types; s0 = dyn.schritt; g = gang
    if mm:
        c2 = g.c.copy(); c2[g.IR][0] -= mm/1000; d = types.SimpleNamespace(**{k: getattr(dyn, k) for k in dir(dyn) if not k.startswith('__')}); d.schritt = lambda *b: s0(*b[:13], b[13], c2, *b[15:]); g.dyn = d
    L = g.laufe(zeige=False, feder=konzept.feder_fn(g), **{**konzept.NENN, 'n_schritt': 12, **kw, **(dict(stoss=float(zug), richtung=(-1, 0, 0), t_stoss=.5, d_stoss=60.) if zug else {})}); g.dyn = dyn; return nm, zug, mm, bool(L['ok']), float(L['strecke']), None if zug or mm else messe(L)
if __name__ == '__main__':
    import json
    if sys.argv[1] == 'test':
        from multiprocessing import Pool
        J = [(n, dict(k, n_schritt=ns), z, 0) for z in (3, 5, 7, 10, 12, 15) for ns in (11, 12) for n, k in (('alt', ALT), ('neu', {}))]+[(n, k, 0, mm) for mm in (90, 120, 150) for n, k in (('alt', ALT), ('neu', {}))]+[(n, k, 0, 0) for n, k in (('alt', ALT), ('neu', {}))]      # letzte zwei: ungestoerter Gang, alter und neuer Regler im selben Koerper
        with Pool(10) as p: E = p.map(kipptest, J, chunksize=1)
        for e in E: print(e[:5])
        a, b = (next(e[5] for e in E if e[0] == n and e[5]) for n in ('alt', 'neu')); json.dump(dict(alt=a, neu=b, test=[e[:5] for e in E if not e[5]]), open('k_haltung.json', 'w'), indent=1); print(a); print(b)
    else: print(messe(dict(np.load(sys.argv[1])), True))
