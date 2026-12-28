"""Echtes Tempo (Schwerpunkt, eingeschwungen) und Dauerlast: SK-1-Antrieb gegen SK-2, gleicher Koerper und Regler. python tempo.py sk1|sk2 """
import sys, json, numpy as np, warnings; warnings.filterwarnings('ignore'); wer = sys.argv[1]; out = []
if wer == 'sk1': h = open('sk1_vergleich.py', encoding='utf8').read(); exec(h[:h.index('for sl, T in')]); DA = g.DA.copy(); [DA.__setitem__(g.J_[b+s], P1.moment(mu, 'dauer')) for b, (mu, _) in M.items() for s in ('L', 'R', '') if b+s in g.J_]
else: import gang as g; DA = g.DA
for sl, T in ((.34, .48), (.45, .46), (.55, .46)) if wer == 'sk2' else ((.15, .9), (.25, .7), (.34, .48), (.45, .46), (.45, .6)):
    L = g.laufe(sl=sl, T=T, n_schritt=14, abr=18 if wer == 'sk2' else 0, hub=.045 if wer == 'sk2' else .03, zeige=False)
    if not L['ok']: print(wer, sl, T, 'faellt nach', round(L['t'][-1]-1, 1), 's'); out.append(dict(sl=sl, T=T, ok=False)); continue
    i0, i1 = np.searchsorted(L['t'], [1+4*T, 1+10*T]); v = (L['com'][i1, 0]-L['com'][i0, 0])/(L['t'][i1]-L['t'][i0]); tm = L['tm'][i0:i1]; e = np.sqrt((tm**2).mean(0))/DA; j = int(e.argmax()); fr = []
    for k in range(i0, i1, 4):
        if L['sw'][k] >= 0: R, Q, A_ = g.dyn.kin(L['p'][k], L['R'][k], L['q'][k], g.par, g.off, g.ax); i = g.FUSS[L['sw'][k]]; fr.append(min((Q[i]+R[i]@c_)[2] for c_ in g.ECK))
    print(f"{wer} Soll {sl/T:.2f} m/s -> echt {v:.2f} m/s, hoechste Dauerauslastung {e[j]:.2f} ({g.GEL[j]}), Bodenfreiheit Schwungfuss {np.percentile(fr, 90)*1e3:.0f} mm", flush=True); out.append(dict(sl=sl, T=T, ok=True, v=float(v), last=float(e[j]), gel=g.GEL[j], frei=float(np.percentile(fr, 90))))
json.dump(out, open(f'tempo_{wer}.json', 'w'))
