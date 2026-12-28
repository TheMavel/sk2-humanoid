"""Armfeder in der Brust: eine Stahlfeder haelt ueber eine Schneckenscheibe (wie in alten Uhrwerken) auf der Spule von 'Schulter vor' den Arm nach vorn hoch.
Kein Seil laeuft aussen am Arm. Vorher trug ein Seilpaar von der Schulterhoehe zum Unterarm den Arm exakt, schnitt aber beim Heben zur Seite durch Gelenk und Oberarm.
Gesucht: Federmoment am Gelenk c*sin(Winkel+phi), am besten passend zum Gewichtsmoment ueber viele Armstellungen; Hebelarm der Schnecke p = Motormoment/Federkraft.  -> schwerelos.json"""
import os, sys, json, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(os.path.dirname(H), 'cad')]
import pose2, plan2
B = plan2.baue(); ix = B['idx']; GL = ['schulter_vor', 'schulter_seit', 'schulter_dreh', 'ellbogen']; TEILE = (('s1', 's1L'), ('s2', 's2L'), ('oberarm', 'oberarmL'), ('elle', 'unterarmL'))
def lage(p, last=0.):
    W = pose2.fk(p, 1); E = sum(B['m'][ix[f]]*9.81*(W[n]@[*(B['c'][ix[f]]*1000), 1])[2] for n, f in TEILE)/1000
    return E+last*9.81*(W['hand']@[0, 0, -60, 1])[2]/1000
def gewicht(th, last=0.):
    """Gewichtsmoment (Nm) in den vier Armgelenken; th in Grad."""
    return np.array([(lage(dict(zip(GL, th+d)), last)-lage(dict(zip(GL, th-d)), last))/np.radians(2) for d in np.eye(4)])
UEB = 2.; D, d, NW = .015, .0026, 25.; X_MAX, P_MAX = .053, .0165; GM = 81.5e9; LO, HI = -40., 135.
if __name__ == '__main__':
    rng = np.random.default_rng(2); lo, hi = np.array([-40, 0, -60, 0.]), np.array([130, 90, 60, 110.]); TH = lo+(hi-lo)*rng.beta(1.2, 1.6, (400, 4)); T = np.array([gewicht(t) for t in TH]); w = np.radians(TH[:, 0])
    a, b = np.linalg.lstsq(np.c_[np.sin(w), np.cos(w)], T[:, 0], rcond=None)[0]; c, phi = np.hypot(a, b), np.arctan2(b, a)
    soll = lambda g: c*np.sin(np.maximum(np.radians(g)+phi, 0.)); k = GM*d**4/(8*D**3*NW)      # Nm am Gelenk; unterhalb von -phi laeuft das Seil durch die Achse, die Feder drueckt nicht
    g = np.linspace(LO, HI, 1401); ph = np.radians(g)*UEB; s = soll(g)/UEB; x, p = np.zeros_like(g), np.zeros_like(g); x[0] = X_MAX
    s_ = lambda y, i: min(s[i]/(k*y), P_MAX)                                                        # Hebelarm der Schnecke; oben begrenzt, sonst wird die Scheibe zu gross
    for i in range(len(g)): p[i] = s_(x[i], i); x[min(i+1, len(g)-1)] = x[i]-(p[i]*(ph[1]-ph[0]) if i < len(g)-1 else 0)
    F = k*x; Mf = p*F*UEB; moment = lambda q_: np.interp(q_, g, Mf); E = .5*k*(x[0]**2-x[-1]**2); dp = np.gradient(p, ph)
    C = D/d; tau = 8*F.max()*D/(np.pi*d**3)*((4*C-1)/(4*C-4)+.615/C)
    # Schneckenkontur bei haengendem Arm: Seil laeuft hinten senkrecht nach unten. Einhuellende der Seilgeraden, zurueckgedreht um den Spulenwinkel (Heben nach vorn = Drehung um -y)
    P = np.stack([-p, dp], 1); cs, sn = np.cos(ph), np.sin(ph); K = np.stack([P[:, 0]*cs+P[:, 1]*sn, -P[:, 0]*sn+P[:, 1]*cs], 1)      # (x, z) in m
    R = T.copy(); R[:, 0] -= moment(TH[:, 0]); q = lambda M: np.percentile(np.abs(M), 95, axis=0)
    vor90, vor90k = gewicht(np.array([90., 6, 0, 0]))[0], gewicht(np.array([90., 6, 0, 0]), 1.)[0]; f90 = float(moment(90.))
    print(f'Gewicht Arm gestreckt nach vorn {vor90:.2f} Nm, mit 1 kg {vor90k:.2f} Nm; Feder {f90:.2f} Nm, bleibt {vor90-f90:.2f} / {vor90k-f90:.2f} Nm')
    print(f'Federmoment {c:.2f} Nm * sin(Winkel + {np.degrees(phi):.0f} Grad); Energie {E:.2f} J; Federrate {k/1000:.2f} N/mm aus Draht {d*1e3:.1f} x D {D*1e3:.0f} x {NW:.0f} Windungen; Kraft {F.min():.0f} bis {F.max():.0f} N; Schub {tau/1e6:.0f} MPa; Federlaenge gespannt {(NW*d+.016+x.max())*1e3:.0f} mm')
    print('95 % Haltemoment ohne', q(T).round(2), 'mit', q(R).round(2), ' rms', np.sqrt((T**2).mean(0)).round(2), np.sqrt((R**2).mean(0)).round(2), f' Motorwaerme Schulter vor: {100*(R[:, 0]**2).mean()/(T[:, 0]**2).mean():.0f} % von vorher')
    print(f'Schnecke: Hebelarm {p.min()*1e3:.1f} bis {p.max()*1e3:.1f} mm, Kontur bis Radius {np.hypot(*K.T).max()*1e3:.1f} mm; Seilweg {(x.max()-x.min())*1e3:.0f} mm'); assert tau < 850e6 and x[-1] > .003
    haengt = float(np.interp(0., g, p)); json.dump(dict(c=c, phi=float(np.degrees(phi)), k=k, F=[float(F.min()), float(F.max())], tau=tau, D=D, d=d, nw=NW, moment=np.interp(np.arange(-40, 136, 5), g, Mf).round(3).tolist(), hub=float(x.max()-x.min()), x0=float(np.interp(0., g, x)), p0=haengt, E=float(E), kontur=(K[g >= -np.degrees(phi)][::12]*1000).tolist(), ohne=q(T).tolist(), mit=q(R).tolist(),
        vor90=[float(vor90), float(vor90-f90)], vor90_1kg=[float(vor90k), float(vor90k-f90)], waerme=float((R[:, 0]**2).mean()/(T[:, 0]**2).mean())), open(os.path.join(H, 'schwerelos.json'), 'w'), indent=1)
