"""Rueckengummi des Kleinen, gerechnet wie beim Grossen (sk2/sim/gummi.py).  MODELL=modell_roh python -X utf8 gummi_klein.py [Laenge ohne Zug mm] -> gummi.json"""
import os, sys, json, numpy as np
HIER = os.path.dirname(os.path.abspath(__file__)); MINI = os.path.dirname(HIER); os.environ['KOERPER'] = MINI; SK2 = os.path.join(os.path.dirname(MINI), 'sk2'); sys.path[:0] = [SK2+'/sim', SK2+'/cad']
import gummi as gu
d, L0 = 4., float(sys.argv[1]) if len(sys.argv) > 1 else 40.; gu.FED = {'Aufrichtfeder': (d, L0)}; N = list(range(-15, 46, 5)); M = [gu.moment('Aufrichtfeder', 'rumpf_nick', dict(rumpf_nick=w)) for w in N]; La, Lb = gu.laengen('Aufrichtfeder', {}), gu.laengen('Aufrichtfeder', dict(rumpf_nick=45))
print(f'{len(La)} Straenge {d:.0f} mm, {L0:.0f} mm lang ohne Zug, liegen {La.min():.0f}, vorgebeugt {Lb.max():.0f} mm: gedehnt auf {La.min()/L0:.2f} bis {Lb.max()/L0:.2f}-fach, zusammen {gu.kraft(La, d, L0).sum():.0f} bis {gu.kraft(Lb, d, L0).sum():.0f} N; Nm', dict(zip(N, np.round(M, 2).tolist())))
json.dump(dict(nick=N, ruecken=M, d=d, L0=L0, straenge=len(La), dehnung=[float(La.min()/L0), float(Lb.max()/L0)]), open(HIER+'/gummi.json', 'w'))
